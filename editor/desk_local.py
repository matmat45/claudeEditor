"""The Review Desks without Claude's artifacts: the same page, served from this machine, its notes in a local file.

For any agent that has no claude.ai Artifact tools (Antigravity, Gemini CLI, Codex …). The desk pages talk to a small
database API (`window.claude.use('db')`: collections notes / verdicts / votes, onSnapshot, add, set, delete). Here a
shim with the same API is injected into the page and backed by a JSON file, so the user gets the full desk: notes at a
frame or over a section, drawn marks, shot ratings, blind picks, and the agent's replies under each note.

    python -m editor desk serve <p> [--kind video|audio] [--port 8765] [--host 127.0.0.1]   # prints the link; keeps serving
    python -m editor desk notes <p> [--kind video|audio] [--round rK] [--out rounds/video/notes_rK.json]
    python -m editor desk reply <p> <note id> "what it was, what I did, where it is now" [--kind video] [--status done]
    python -m editor desk import <p> <file|->     the notes a claude.ai desk exported ("Notes to go" on its page), from a file
                                                  the user saved or the text they pasted (`-` reads stdin)

<p> is a project folder name, or `practice` for the practice desk. The store is
`projects/<p>/rounds/video/desk_db.json` (video) or `projects/<p>/rounds/desk_db.json` (audio, where the voice rounds
live): text, kept in git, so notes survive the machine. The page is the round built
by `python -m editor round` (video) or `python -m pacer round` (audio). If Antigravity runs on a remote machine (the
Studio), open the port through its port forwarding; on the user's own computer the link opens directly.
"""
import argparse, http.server, json, os, sys, threading, time, uuid
from . import Project

KINDS = {'video': ('video_desk', ('rounds', 'video')), 'audio': ('desk', ('rounds',))}

SHIM = r"""
(function(){
  // Local stand-in for the claude.ai artifact database (editor/desk_local.py). Same calls the desks make.
  let snap = {rev: -1, c: {notes: {}, verdicts: {}, votes: {}}}; const subs = [];
  const docsOf = name => Object.entries(snap.c[name] || {}).map(([id, d]) => ({id, data: () => d}));
  function emit(){ for (const s of subs) { try { s.cb({docs: docsOf(s.name), metadata: {fromCache: false}}); } catch(e) {} } }
  async function pull(force){
    try { const r = await fetch('__db?rev=' + (force ? -1 : snap.rev)); const j = await r.json();
      if (j.rev !== snap.rev) { snap = j; emit(); } }
    catch(e) { for (const s of subs) if (s.err) s.err({code: 'offline'}); }
  }
  async function write(ops){
    const r = await fetch('__db', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(ops)});
    if (!r.ok) throw new Error('save failed'); const j = await r.json(); await pull(true); return j;
  }
  function docRef(path){
    return {
      set: (data, opts) => write([{op: (opts && opts.merge) ? 'update' : 'set', path, data}]),
      update: data => write([{op: 'update', path, data}]),
      delete: () => write([{op: 'delete', path}]),
      get: async () => { await pull(true); const [c, id] = path.split('/'); const d = (snap.c[c] || {})[id];
        return {id, exists: !!d, data: () => d}; }
    };
  }
  const db = {
    collection: name => ({
      onSnapshot(cb, err){ const s = {name, cb, err}; subs.push(s); pull(true);
        return () => { const i = subs.indexOf(s); if (i >= 0) subs.splice(i, 1); }; },
      add: async data => { const j = await write([{op: 'add', collection: name, data}]); return {id: j.ids[0]}; },
      doc: id => docRef(name + '/' + id)
    }),
    doc: path => docRef(path)
  };
  setInterval(() => pull(false), 1500);
  window.claude = window.claude || {};
  window.claude.use = async cap => cap === 'db' ? db : null;
})();
"""


class Store:
    def __init__(self, path):
        self.path = path; self.lock = threading.Lock()
        self.data = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'rev': 0, 'c': {}}
        for k in ('notes', 'verdicts', 'votes'):
            self.data['c'].setdefault(k, {})

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + '.tmp'
        json.dump(self.data, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, self.path)

    def apply(self, ops):
        ids = []
        with self.lock:
            for o in ops:
                if o['op'] == 'add':
                    i = uuid.uuid4().hex[:20]; d = dict(o.get('data') or {}); d.setdefault('created', int(time.time() * 1000))
                    self.data['c'].setdefault(o['collection'], {})[i] = d; ids.append(i)
                    continue
                c, i = o['path'].split('/', 1); col = self.data['c'].setdefault(c, {})
                if o['op'] == 'set':
                    col[i] = o.get('data') or {}
                elif o['op'] == 'update':
                    col[i] = {**col.get(i, {}), **(o.get('data') or {})}
                elif o['op'] == 'delete':
                    col.pop(i, None)
                ids.append(i)
            self.data['rev'] += 1; self.save()
        return ids


def paths(project, kind):
    P = Project(project); sub, rounds = KINDS[kind]
    return P, P.cache(sub), P.p(*rounds, 'desk_db.json')


def serve(project, kind='video', port=8765, host='127.0.0.1'):
    P, root, dbp = paths(project, kind)
    if not os.path.exists(os.path.join(root, 'index.html')):
        raise SystemExit(f'no desk page in {root}: build the round first (python -m editor round / python -m pacer round)')
    store = Store(dbp)

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=root, **k)

        def log_message(self, *a):
            pass

        def _json(self, obj, code=200):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            if self.path.startswith('/__db'):
                return self._json(store.data)
            if self.path.split('?')[0] in ('/', '/index.html'):
                html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
                # the desk sources are artifact pages: claude.ai wraps them in a document at publish time, so here the
                # same skeleton goes first (standards mode, UTF-8, phone viewport), with the database shim before any script
                head = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                        '<script>' + SHIM + '</script>')
                html = head + (html.split('<head>', 1)[1] if '<head>' in html else html)
                b = html.encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(b))); self.end_headers(); return self.wfile.write(b)
            return super().do_GET()

        def do_POST(self):
            if not self.path.startswith('/__db'):
                return self._json({'error': 'not found'}, 404)
            n = int(self.headers.get('Content-Length') or 0)
            try:
                ids = store.apply(json.loads(self.rfile.read(n) or b'[]'))
            except Exception as e:                       # noqa: BLE001
                return self._json({'error': str(e)}, 400)
            return self._json({'ok': True, 'ids': ids, 'rev': store.data['rev']})

    srv = http.server.ThreadingHTTPServer((host, port), H)
    print(f'{kind} desk for {project}: http://{"localhost" if host in ("127.0.0.1", "0.0.0.0") else host}:{port}/', flush=True)
    print(f'notes are kept in {os.path.relpath(dbp)}; stop with Ctrl+C', flush=True)
    srv.serve_forever()


def notes(project, kind='video', rid=None, out=None):
    P, _, dbp = paths(project, kind)
    if not os.path.exists(dbp):
        raise SystemExit(f'no local desk notes yet ({dbp})')
    st = Store(dbp)
    rows = [dict(id=i, data=d, version=st.data['rev']) for i, d in st.data['c']['notes'].items() if not rid or d.get('round') == rid]
    rows.sort(key=lambda r: (r['data'].get('t', 0), r['data'].get('created', 0)))
    for r in rows:
        d = r['data']
        print(f"[{r['id']}] {d.get('round')} {d.get('t', 0):.2f}s{(' → %.2fs' % d['t2']) if d.get('t2') is not None else ''}"
              f"  {d.get('text', '')!r}" + (f"  (reply: {d['reply'][:60]!r}, {d.get('status')})" if d.get('reply') else ''))
    v = {i: d for i, d in st.data['c']['verdicts'].items() if not rid or d.get('round') == rid}
    votes = {i: d for i, d in st.data['c']['votes'].items() if not rid or d.get('round') == rid}
    if v:
        print(f'{len(v)} rating(s):', ', '.join(f"{d.get('shot', d.get('gap'))}={d.get('verdict')}" for d in v.values()))
    if votes:
        print(f'{len(votes)} blind pick(s):', ', '.join(f"{d.get('test')}={d.get('pick')}" + (f" ({d['why']!r})" if d.get('why') else '') for d in votes.values()))
    if out:
        json.dump(rows, open(P.p(out), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('saved', out)
        rp = os.path.join(os.path.dirname(P.p(out)), f"ratings_{rid or 'all'}.json")      # the skill's ratings file, same format as before
        json.dump({'verdicts': [dict(id=i, data=d) for i, d in v.items()], 'votes': [dict(id=i, data=d) for i, d in votes.items()]},
                  open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('saved', os.path.relpath(rp, P.dir))
    return rows


def import_notes(project, src):
    """a round published on claude.ai keeps its notes in that page, which only Claude can read. The page's "Notes to go"
    button gives the user their notes as text; this saves them where `desk notes --out` saves a local desk's (so `editor
    marks` and the review skills work unchanged) and puts them into the local desk too, so a rebuilt round shows them."""
    raw = sys.stdin.read() if src == '-' else open(src, encoding='utf-8').read()
    d = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])            # tolerate a pasted block with words around it
    if d.get('format') != 'studio-desk-notes-1':
        raise SystemExit('not a desk export (its "format" should be studio-desk-notes-1)')
    kind = d.get('kind') if d.get('kind') in KINDS else 'video'
    P, _, dbp = paths(project, kind)
    rid = str(d.get('round') or 'rX'); rid = rid if rid.startswith('r') else 'r' + rid
    rounds = P.p(*KINDS[kind][1]); os.makedirs(rounds, exist_ok=True)
    notes_f, rat_f = os.path.join(rounds, f'notes_{rid}.json'), os.path.join(rounds, f'ratings_{rid}.json')
    json.dump(d['notes'], open(notes_f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'verdicts': d.get('verdicts', []), 'votes': d.get('votes', [])}, open(rat_f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    st = Store(dbp)
    st.apply([{'op': 'set', 'path': f'{col}/{r["id"]}', 'data': r['data']}
              for col, key in (('notes', 'notes'), ('verdicts', 'verdicts'), ('votes', 'votes')) for r in d.get(key, [])])
    print(f"imported {len(d['notes'])} note(s), {len(d.get('verdicts', []))} rating(s), {len(d.get('votes', []))} pick(s) of {rid} "
          f"({kind} desk of {project}): {os.path.relpath(notes_f, P.dir)}, {os.path.relpath(rat_f, P.dir)}; the local desk shows them too")
    return d


def reply(project, note_id, text, kind='video', status='done'):
    _, _, dbp = paths(project, kind)
    st = Store(dbp)
    if note_id not in st.data['c']['notes']:
        raise SystemExit(f'no note {note_id}')
    st.apply([{'op': 'update', 'path': f'notes/{note_id}', 'data': {'reply': text, 'status': status, 'replied': int(time.time() * 1000)}}])
    print('replied to', note_id)


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor desk')
    ap.add_argument('action', choices=['serve', 'notes', 'reply', 'import']); ap.add_argument('project')
    ap.add_argument('rest', nargs='*'); ap.add_argument('--kind', default='video', choices=list(KINDS))
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--host', default=None, help='default 127.0.0.1; 0.0.0.0 on the Studio, so its port forwarding reaches it')
    ap.add_argument('--round'); ap.add_argument('--out'); ap.add_argument('--status', default='done')
    a = ap.parse_args(argv)
    if a.action == 'serve':
        from .doctor import machine
        serve(a.project, a.kind, a.port, a.host or ('0.0.0.0' if machine() == 'lightning-studio' else '127.0.0.1'))
    elif a.action == 'notes':
        notes(a.project, a.kind, a.round, a.out)
    elif a.action == 'import':
        if len(a.rest) != 1:
            raise SystemExit('import <p> <file>   (or - to read the pasted text from stdin)')
        import_notes(a.project, a.rest[0])
    else:
        if len(a.rest) != 2:
            raise SystemExit('reply <p> <note id> "<text>"')
        reply(a.project, a.rest[0], a.rest[1], a.kind, a.status)


if __name__ == '__main__':
    main()
