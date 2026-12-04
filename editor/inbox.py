"""What is waiting in the Drive inbox, what each thing is, and in what order to learn from it.

    python -m editor inbox            list Studio/inbox, classify each item, propose the order (reads Drive; moves nothing)

Why (the user, 2026-12-04): "that scout to inbox, what happens after is what I am a bit confused about ... what about
sending a lot of stuff to practice or learn from? does it learn one at a time, do I choose what to learn and next, does
it suggest order?" The rules were in docs/inbox.md (classify, file, learn, clear) but said nothing about twenty items
at once, so each agent invented an order. The answer, the same for any agent:
  * **Everything is filed and given a first look in one pass**: moved to its home with its note, measured at the
    smallest size that answers the question, a card with the user's words. It is cheap, and nothing waits in the inbox.
  * **The expensive part is queued and ordered**: practice drills (hours each) wait in `practice/queue.json`, one at a
    time. The proposed order: what blocks a project, then what the project's next step needs, then the user's own
    emphasis ("first", "important"), then the cheapest. More than three drills: the user is asked which first, once.
  * **A reference teaches in sets**: one reference is a data point, so references of a channel are measured together and
    their rules stay provisional until a second one agrees (docs/learning-loop.md → rules about rules).
  * **What the client shows is a request to learn it** (the user, 2026-12-04: "the scout, I use to communicate what I
    like, what I would the editor practice to replicate or improve so can be adapted to projects and saved as specs"):
    every moment they marked in a reference or a "just sharing" item is a drill candidate by default, and "whole look"
    asks for a look learned from that video (looks/README.md). They never have to say "practice".
This command only looks: the filing and the learning are the agent's steps in docs/inbox.md.
"""
import json, os, re, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
INTENTS = ('reference', 'practice', 'tutorial', 'use', 'project', 'sharing', 'look')
EFFORT = {'project-input': 'now (it starts a video)', 'use': '5 min each (licence, filing)', 'reference': '10-20 min each (measure, card)',
          'example': '10 min each', 'practice': '1-3 h per drill', 'tutorial': '30-60 min to study, then a drill',
          'look': '2-4 h: the study, a 15-20 s proof on our material, then the client\'s verdict',
          'tool': '20 min to read before anything runs (skill borrow)', 'unknown': 'ask in one line'}
VIDEO = ('.mp4', '.mov', '.mkv', '.webm', '.m4v'); AUDIO = ('.wav', '.mp3', '.flac', '.m4a', '.aac'); IMAGE = ('.png', '.jpg', '.jpeg', '.webp', '.gif')
URL = re.compile(r'https?://\S+')


def _hint(text):
    t = (text or '').lower()
    for w in ('whole look', 'this look', 'as a look', 'tutorial', 'practice', 'reference', 'use', 'new project', 'learn this',
              'replicate', 'can you do'):
        if w in t:
            return {'new project': 'project', 'learn this': 'practice', 'replicate': 'practice', 'can you do': 'practice',
                    'whole look': 'look', 'this look': 'look', 'as a look': 'look'}.get(w, w)
    return None


def classify(item, note=''):
    """(class, why): from the scout's `intent`, a one-word note, or what the thing is"""
    name = item['name'].lower()
    if item.get('intent') in INTENTS:
        c = item['intent']
        return {'project': 'project-input', 'use': 'use', 'sharing': 'reference'}.get(c, c), 'intent from the scout'
    h = _hint(note)
    if h:
        return {'project': 'project-input'}.get(h, h), 'the note says "' + h + '"'
    if re.search(r'(take|voice|script|transcript).*(\.wav|\.md|\.json|\.txt)$', name) or name.endswith('_transcript_export.json'):
        return 'project-input', 'a take, script or transcript'
    if name.endswith(('.py', '.tsx', '.zip')) or 'skill' in name or 'plugin' in name:
        return 'tool', 'code or a skill: skill borrow'
    if URL.search(note or ''):
        return 'reference', 'a link with a note: a reference unless it says practice'
    if name.endswith(VIDEO + AUDIO + IMAGE):
        return 'unknown', 'a file with no note: ask what it is for (a reference? to use?)'
    return 'unknown', 'no note'


def listing():
    from pacer import drive
    inbox = json.loads((REPO / 'studio.json').read_text(encoding='utf-8'))['inbox']
    items = drive.ls(inbox)
    notes = {}
    for f in items:                                              # a note beside a file: clip.mp4 + clip.txt
        if f['name'].lower().endswith(('.txt', '.md')) and not f['mimeType'].endswith('folder'):
            notes[os.path.splitext(f['name'])[0].lower()] = f
    out = []
    for f in items:
        stem = os.path.splitext(f['name'])[0].lower()
        if f['name'].lower().endswith(('.txt', '.md')) and stem in {os.path.splitext(g['name'])[0].lower() for g in items if g is not f}:
            continue                                             # it is the note of another item
        it = dict(name=f['name'], id=f['id'], mb=round(int(f.get('size') or 0) / 1e6, 1), folder=f['mimeType'].endswith('folder'),
                  modified=f.get('modifiedTime', '')[:10], intent=None, project=None, note='')
        if it['folder']:                                         # a scout package or a folder of files with a note.txt
            for g in drive.ls(f['id']):
                if g['name'] in ('note.json', 'note.txt', 'note.md'):
                    tmp = Path(tempfile.gettempdir()) / ('inbox_' + g['id'][:8])
                    try:
                        drive.download(g['id'], str(tmp)); txt = tmp.read_text(encoding='utf-8', errors='replace')
                        if g['name'] == 'note.json':
                            nj = json.loads(txt); it['intent'] = nj.get('intent'); it['project'] = nj.get('project')
                            it['note'] = (nj.get('note') or '') + ' ' + ' '.join(str(n.get('text', '')) for n in nj.get('notes', []))[:300]
                            it['moments'] = len(nj.get('notes', []))
                        else:
                            it['note'] = txt[:300]
                    except Exception:                            # noqa: BLE001
                        pass
                    finally:
                        tmp.unlink(missing_ok=True)
        elif stem in notes:
            try:
                tmp = Path(tempfile.gettempdir()) / ('inbox_' + notes[stem]['id'][:8])
                drive.download(notes[stem]['id'], str(tmp)); it['note'] = tmp.read_text(encoding='utf-8', errors='replace')[:300]; tmp.unlink(missing_ok=True)
            except Exception:                                    # noqa: BLE001
                pass
        it['cls'], it['why'] = classify(it, it['note'])
        out.append(it)
    return out


def active_project():
    try:
        from editor import claims
        o = claims.ordered()
        return o[0] if o else None
    except Exception:
        return None


def plan(items):
    """the proposed order: blocks a project → what the active project needs → the user's emphasis → cheapest first"""
    p = active_project()
    rank = {'project-input': 0, 'use': 1, 'reference': 2, 'example': 2, 'tool': 3, 'tutorial': 4, 'practice': 4, 'look': 4, 'unknown': 5}
    def key(it):
        emph = any(w in (it['note'] or '').lower() for w in ('first', 'important', 'urgent', 'asap', 'need this'))
        mine = it.get('project') == p if it.get('project') else False
        return (rank.get(it['cls'], 5), not mine, not emph, it['mb'])
    return sorted(items, key=key)


def main(argv=None):
    try:
        items = listing()
    except Exception as e:                                       # noqa: BLE001
        print(f'could not read the inbox ({str(e)[:90]}): sign in to Drive first (python -m editor ready)'); return 1
    if not items:
        print('the inbox is empty'); return 0
    ordered = plan(items)
    print(f'{len(items)} item(s) waiting in Studio/inbox (active project: {active_project() or "none"}):')
    for i, it in enumerate(ordered, 1):
        print(f"  {i:>2}. [{it['cls']}] {it['name']}  {it['mb']} MB  {it['modified']}  - {it['why']}"
              + (f"  (project {it['project']})" if it.get('project') else '') + (f"  {it['moments']} marked moment(s)" if it.get('moments') else ''))
    drills = [x for x in ordered if x['cls'] in ('practice', 'tutorial', 'look')]
    marked = sum(x.get('moments', 0) for x in ordered if x['cls'] == 'reference')
    print('\nWhat happens next (docs/inbox.md): every item is filed and given a first look now (cheap); '
          f'{len(drills)} drill(s) and look studies go to practice/queue.json in the order above, one at a time.'
          + (f' The {marked} moment(s) marked in references are drill candidates too: the client showed what they love; '
             'name the technique in each and queue the ones worth learning (say which in one line).' if marked else ''))
    if len(drills) > 3:
        print(f'More than three drills: ask the user once which to do first, or whether to follow this order ({len(drills)} x about 1-3 h).')
    unknown = [x for x in ordered if x['cls'] == 'unknown']
    if unknown:
        print(f'{len(unknown)} item(s) with no note: ask in one line what each is for, never guess.')
    print('Effort: ' + '; '.join(f'{k} {v}' for k, v in EFFORT.items() if any(x['cls'] == k for x in ordered)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
