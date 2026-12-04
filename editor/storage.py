"""Storage: what the Studio, this machine and Drive hold, and what may go; and what happens when a project is finished.

    python -m editor storage [--drive <p>]    report (the Studio only when it is awake: it is never woken for this)
    python -m editor storage --clean          remove what is rebuildable and older than its rule says (nothing else)
    python -m editor storage --free <rule id>     remove an `ask` item (a project's research): only after its picks are in Drive
    python -m editor close <p> [--trash-drive]    a finished project: retro, learning, claim, storage; older rounds in Drive's versions/ only on the user's yes

Why (the user, 2026-12-04): "can you manage storage well? for example in studio, its storage gets larger, which costs
money even when idle. that's why i pay for drive." The Studio keeps what it is given: on 2026-12-04 its home held 31 GB
(score libraries 7, research footage 6, Antigravity's own history of our jobs 7.6 and growing about 0.7 a day, a Blender
nobody had touched in 598 days 1.3, reference videos 2.3, score renders 4), and nothing ever removed any of it. The rule
(docs/environment.md → storage): **Drive is the store, the Studio is a working set.** Every kind of file has a class:
`keep` (needed again and slow to make: the libraries), `auto` (rebuildable, removed when older than its days),
`ask` (belongs to a project in work: freed by `close`, after its picks are safe in Drive). Cleaning removes only `auto`.
The same scan runs where the files are: here, or on the Studio through the bridge (stdlib only, so it needs nothing there).
"""
import json, os, shutil, subprocess, sys, tempfile, time
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# (id, glob under ~, class, days, why)  — the one table; docs/environment.md → storage says it in words
RULES = [
    ('agy-conversations', '~/.gemini/antigravity-cli/conversations/*', 'auto', 3,
     "Antigravity's own history of our headless jobs: their answers are saved in research/ and the repo"),
    ('agy-brain', '~/.gemini/antigravity-cli/brain/*', 'auto', 3, 'what those jobs generated; what we keep was copied out'),
    ('blender', '~/work/blender*', 'auto', 30, 'a parked tool and its download; editor/terrain_blender.py fetches it again'),
    ('terrain', '~/work/terrain*', 'auto', 14, 'parked 3D terrain tests'),
    ('score-rounds', '~/work/r[0-9]*', 'auto', 14, 'score round outputs: re-rendered from the cue file; the desk holds what the user heard'),
    ('score-out', '~/work/score/out*', 'auto', 14, 'finished score renders: re-rendered from the cue file'),
    ('references', '~/work/refs*', 'auto', 30, 'reference videos kept for study; the link is in references/ (a month: a drill needs the frames)'),
    # the studies OF the user's references are their taste, not scratch: references/*.md point at these files and nothing
    # else holds them (Hydrogen's 318 "must study" moments of set 1, the contact sheets). Kept until archived to Drive
    # (Studio/references/<id>/), then freed by hand (lesson 85; selftest refuses an `auto` rule over a path a reference names)
    ('hydro', '~/work/hydro', 'keep', 0, "Hydrogen's moment lists of the user's references: references/*.md point here, nothing else holds them"),
    ('study', '~/work/study', 'keep', 0, "contact sheets of the user's references: references/*.md point here"),
    ('scratch', '~/work/{hooktest,coldstart,test,research,refframes,renders}', 'auto', 3, 'tests and scratch'),
    ('scout-items', '~/work/scout/items/*', 'ask', 0, 'inbox scout items: some may be waiting to be sent'),
    ('project-work', '~/work/mi', 'ask', 0, "a project's research footage: freed by `editor close <p>` once its picks are in Drive"),
    ('score-libs', '~/work/score/libs', 'keep', 0, 'the score libraries (python -m score.libs; slow to fetch)'),
    ('scout-app', '~/work/scout', 'keep', 0, 'the inbox scout and its items (python -m editor.scout deploy)'),
    ('score-code', '~/work/score', 'keep', 0, 'the score workspace (its libraries and renders are counted by their own rules)'),
    ('other-work', '~/work/*', 'ask', 0, 'anything else under work/: a new project\'s research or a tool; named in the report so it is never invisible'),
    ('gcloud', '~/google-cloud-sdk', 'keep', 0, "the bridge's own Drive sign-in tool"),
]

SCAN = r'''
import glob, json, os, re, shutil, sys, time
rules = json.loads(sys.argv[1]); apply = '--apply' in sys.argv
free = set(sys.argv[sys.argv.index('--free') + 1].split(',')) if '--free' in sys.argv else set()
seen = set(); sizes = {}
home = os.path.realpath(os.path.expanduser('~')); now = time.time(); rows = []
def expand(g):
    m = re.search(r'\{([^}]*)\}', g)
    if not m:
        return glob.glob(os.path.expanduser(g))
    return [p for alt in m.group(1).split(',') for p in expand(g[:m.start()] + alt + g[m.end():])]
def walk(p):
    total, newest = 0, 0.0
    if os.path.isfile(p) or os.path.islink(p):
        st = os.lstat(p); return st.st_size, st.st_mtime
    for root, _, files in os.walk(p):
        for f in files:
            try:
                st = os.lstat(os.path.join(root, f)); total += st.st_size; newest = max(newest, st.st_mtime)
            except OSError:
                pass
    return total, newest
agg = {}
for r in rules:
    A = agg.setdefault(r['id'], dict(rule=r['id'], cls=r['cls'], days=r['days'], n=0, mb=0, ready_mb=0, removed_mb=0, removed_n=0, newest=9999.0, oldest=0.0, top=[]))
    for path in sorted(set(expand(r['glob']))):
        if path in seen:
            continue
        seen.add(path)
        sz, nw = walk(path); age = (now - nw) / 86400 if nw else 9999.0
        sz = max(0, sz - sum(v for q, v in sizes.items() if q.startswith(path.rstrip('/') + '/')))   # counted by their own rules
        sizes[path] = sz
        mb = round(sz / 1e6)
        A['n'] += 1; A['mb'] += mb; A['newest'] = min(A['newest'], age); A['oldest'] = max(A['oldest'], age)
        A['top'].append((mb, path.replace(home, '~'), round(age, 1)))
        old = age >= r['days']
        if r['cls'] == 'auto' and old:
            A['ready_mb'] += mb
        real = os.path.realpath(path)
        go = (r['cls'] == 'auto' and old and apply) or (r['id'] in free and r['cls'] != 'keep')
        if go and real.startswith(home + os.sep) and not os.path.islink(path):
            try:
                shutil.rmtree(path) if os.path.isdir(path) else os.unlink(path)
                A['removed_mb'] += mb; A['removed_n'] += 1
            except OSError:
                pass
for A in agg.values():
    A['top'] = sorted(A['top'], reverse=True)[:4]
du = shutil.disk_usage(home)
print(json.dumps(dict(total_gb=round(du.total / 1e9), used_gb=round(du.used / 1e9), free_gb=round(du.free / 1e9), rules=list(agg.values()))))
'''


def _rules():
    return json.dumps([dict(id=i, glob=g, cls=c, days=d, why=w) for i, g, c, d, w in RULES])


REFETCH = {'references'}      # the only `auto` rule allowed over a path a reference names: the video comes back from its link


def rule_for(path):
    """the rule the scan applies to a `~/...` path (the first that matches, as the scan does), or None"""
    import fnmatch, re as _re

    def alts(g):
        m = _re.search(r'\{([^}]*)\}', g)
        return [g] if not m else [x for a in m.group(1).split(',') for x in alts(g[:m.start()] + a + g[m.end():])]
    for r in RULES:
        if any(fnmatch.fnmatch(path, g) for g in alts(r[1])):
            return r
    return None


def scan(where, apply=False, free=''):
    """run the scan where the files are: 'here', or 'studio' (through the bridge; a sleeping Studio is not woken)"""
    f = Path(tempfile.gettempdir()) / 'claude_storage_scan.py'
    f.write_text(SCAN)
    args = [_rules()] + (['--apply'] if apply else []) + (['--free', free] if free else [])
    if where == 'here':
        p = subprocess.run([sys.executable, str(f), *args], capture_output=True, text=True, timeout=300)
        return json.loads(p.stdout.strip().splitlines()[-1])
    from editor import bridge
    if not bridge.status().get('alive_now'):
        return None
    bridge.put(str(f), 'work/storage_scan.py')
    q = "'" + args[0].replace("'", "'\\''") + "'"
    r = bridge.run(f"python3 ~/work/storage_scan.py {q} {' '.join(args[1:])}", timeout=300, ensure=False)
    return json.loads(r['out'].strip().splitlines()[-1])


def auto_allowed():
    """the user's standing permission (2026-12-04: "clean studio, the unused stuff, the brain should manage it"): studio.json"""
    try:
        return bool(json.loads((REPO / 'studio.json').read_text(encoding='utf-8')).get('lightning_studio', {}).get('auto_clean'))
    except Exception:
        return False


def auto(quiet=False):
    """clean the Studio by the rules when the user allowed it, and say in one line what went; called by `ready` while the Studio
    is awake, so the brain manages it without being asked. Only `auto` rules: nothing a project needs, nothing in Drive."""
    if not auto_allowed():
        return ''
    res = scan('studio', apply=True)
    if res is None:
        return ''
    gone = sum(r['removed_mb'] for r in res['rules']); n = sum(r['removed_n'] for r in res['rules'])
    left = sum(r['mb'] for r in res['rules'] if r['cls'] == 'auto')
    line = (f"Studio disk: {res['used_gb']} GB used; cleaned {n} rebuildable item(s), {_mb(gone)} freed; {_mb(left)} of rebuildable files "
            'kept until their age' + ('' if not [r for r in res['rules'] if r['cls'] == 'ask' and r['mb'] >= 1000] else
                                       '; a project\'s research waits for `editor close`'))
    if not quiet:
        print('  ok   ' + line)
    return line


def _mb(x):
    return f'{x / 1000:.1f} GB' if x >= 1000 else f'{x} MB'


def show(res, label):
    R = res['rules']
    print(f"{label}: {res['used_gb']} GB used of {res['total_gb']} GB ({res['free_gb']} GB free on its disk)")
    for r in R:
        if r['removed_n']:
            print(f"  removed {r['removed_n']} item(s) of rule {r['rule']}: {_mb(r['removed_mb'])}")
    keep = [r for r in R if r['cls'] == 'keep' and r['mb']]
    auto = [r for r in R if r['cls'] == 'auto' and r['mb']]
    ask = [r for r in R if r['cls'] == 'ask' and r['mb']]
    print(f"  kept, slow to make: {_mb(sum(r['mb'] for r in keep))}" + ''.join(f"  · {r['rule']} {_mb(r['mb'])}" for r in keep))
    print(f"  rebuildable: {_mb(sum(r['mb'] for r in auto))}, of which old enough to go now: {_mb(sum(r['ready_mb'] for r in auto))}")
    for r in sorted(auto, key=lambda r: -r['mb']):
        if r['mb'] >= 100:
            print(f"      {r['rule']}: {_mb(r['mb'])} in {r['n']} item(s), oldest {r['oldest']:.0f} d (goes after {r['days']} d); "
                  f"{_mb(r['ready_mb'])} ready now")
    print(f"  belongs to a project in work, asks first: {_mb(sum(r['mb'] for r in ask))}")
    for r in sorted(ask, key=lambda r: -r['mb']):
        for mb, path, age in r['top']:
            if mb >= 100:
                print(f"      {path}  {_mb(mb)}  last touched {age:.0f} d ago  (rule {r['rule']}: editor close <project>, or storage --free {r['rule']})")


def drive_sizes(p):
    """MB per Drive folder of a project (input, versions, work, final); Drive is paid for, so this is for awareness"""
    from pacer import drive
    meta = json.loads((REPO / 'projects' / p / 'project.json').read_text(encoding='utf-8'))
    out = {}
    for k in ('input', 'versions', 'work', 'final'):
        fid = (meta.get('drive') or {}).get(k)
        if not fid:
            continue
        total, n, stack = 0, 0, [fid]
        while stack:
            for f in drive.ls(stack.pop()):
                if f['mimeType'] == 'application/vnd.google-apps.folder':
                    stack.append(f['id'])
                else:
                    total += int(f.get('size') or 0); n += 1
        out[k] = (round(total / 1e6), n)
    return out


def main(argv=None):
    a = list(sys.argv[2:] if argv is None else argv)
    clean = '--clean' in a
    free = a[a.index('--free') + 1] if '--free' in a else ''
    print(f'This machine ({_machine()}): ' + _local())
    for where, label in (('studio', 'Studio'),) if _machine() == 'claude-cloud' else (('here', 'Studio (this machine)'),) if _machine() == 'lightning-studio' else ():
        try:
            res = scan(where, apply=clean, free=free)
        except Exception as e:                                       # noqa: BLE001
            print(f'{label}: could not scan ({str(e)[:90]})'); continue
        if res is None:
            print(f'{label}: asleep (not woken for this: python -m editor ready --studio, then again)')
        else:
            show(res, label)
    if '--drive' in a:
        p = a[a.index('--drive') + 1]
        try:
            sz = drive_sizes(p)
            print(f'Drive, {p}: ' + ', '.join(f'{k} {_mb(m)} in {n} file(s)' for k, (m, n) in sz.items()))
        except Exception as e:                                       # noqa: BLE001
            print(f'Drive: not read ({str(e)[:90]})')
    if not clean:
        print('\nTo free what is listed under "can go now": python -m editor storage --clean (only rebuildable, old files).')
    return 0


def _machine():
    try:
        from editor import doctor
        return doctor.machine()
    except Exception:
        return 'unknown'


def _local():
    du = shutil.disk_usage(REPO)
    caches = sum(f.stat().st_size for f in (REPO / 'projects').glob('*/.cache/**/*') if f.is_file()) / 1e9
    return f'{du.free / 1e9:.0f} GB free, project caches {caches:.1f} GB (python -m editor cache --clean <p> frees a finished step)'


# ---------------------------------------------------------------- every version is kept (GUIDE §9)

def kept_file(p):
    return REPO / 'projects' / p / 'rounds' / 'video' / 'kept.json'


def keep(argv):
    """python -m editor keep <p> <video> --round N [--track id]: the round's full-quality render goes to Drive
    (versions/picture_r<N>/) and is recorded in rounds/video/kept.json. `editor round` starts it by itself, detached.
    Found 2026-12-04: nothing did this since round 8, so rounds 9-17 existed only on machines that are gone."""
    a = list(argv); p, video = a[0], a[1]
    n = a[a.index('--round') + 1]; track = a[a.index('--track') + 1] if '--track' in a else ''
    from pacer import drive
    meta = json.loads((REPO / 'projects' / p / 'project.json').read_text(encoding='utf-8'))
    folder = drive.mkdir(f'picture_r{n}', meta['drive']['versions'])
    name = os.path.basename(video); size = os.path.getsize(video)
    ex = [f for f in drive.ls(folder) if f['name'] == name and int(f.get('size') or 0) == size]
    r = ex[0] if ex else drive.upload(video, folder, name, 'video/mp4')
    kf = kept_file(p); rows = json.loads(kf.read_text()) if kf.exists() else []
    rows = [x for x in rows if not (x['round'] == f'r{n}' and x['name'] == name)]
    rows.append(dict(round=f'r{n}', track=track, name=name, drive_id=r['id'], mb=round(size / 1e6, 1), kept=str(date.today())))
    kf.write_text(json.dumps(rows, indent=1), encoding='utf-8')
    print(f'kept {name} ({size / 1e6:.0f} MB) in Drive: versions/picture_r{n}/')
    return 0


def keep_async(p, video, n, track=''):
    """start the upload without holding the round (a detached process; its log is next to the desk's)"""
    log = REPO / 'projects' / p / '.cache' / f'keep_r{n}_{track or "t"}.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([sys.executable, '-m', 'editor', 'keep', p, str(video), '--round', str(n), '--track', track], cwd=str(REPO),
                     stdout=open(log, 'w'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    return log


def missing_renders():
    """[(project, round)]: a video desk round whose render is not recorded as kept in Drive (checkpoint says so)"""
    out = []
    for f in (REPO / 'projects').glob('*/project.json'):
        try:
            m = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        n = int(((m.get('desks') or {}).get('video') or {}).get('rounds') or 0)
        p = f.parent.name
        if not n or str((m.get('status') or {}).get('stage', '')).lower().startswith('done'):
            continue
        kf = kept_file(p)
        rows = json.loads(kf.read_text()) if kf.exists() else []
        if not any(x['round'] == f'r{n}' for x in rows) and not any(f'round {n}' in str(v.get('round', '')) for v in (m.get('previews') or {}).values()):
            out.append((p, n))
    return out


# ---------------------------------------------------------------- a finished project

def _ledger_hours(p):
    rows = [json.loads(l) for l in open(REPO / 'improve' / 'ledger.jsonl', encoding='utf-8') if l.strip()]
    by = {}
    for r in rows:
        if r.get('project') == p:
            by.setdefault(r['job'], [0, 0.0]); by[r['job']][0] += 1; by[r['job']][1] += r.get('seconds', 0)
    return by


def retro_draft(p):
    by = _ledger_hours(p)
    notes = sorted((REPO / 'projects' / p / 'rounds').glob('**/notes_r*.json'))
    lines = [f'# {p}: retro (drafted by `python -m editor close {p}` on {date.today()}; the agent completes it)', '',
             '## Where the time went (improve/ledger.jsonl)']
    lines += [f'- {job}: {n} job(s), {s / 3600:.1f} h' for job, (n, s) in sorted(by.items(), key=lambda kv: -kv[1][1])] or ['- nothing logged']
    lines += ['', f'## Rounds with notes: {len(notes)}', '- per element (voice, each picture section, score): rounds to sign-off:  <fill in>',
              '', '## Notes that could have been avoided (each one is a check we did not have)', '- <fill in: the user\'s words, the check that would have caught it>',
              '', '## The three backlog items most worth doing before the next video', '- <fill in: python -m editor improve>', '']
    return '\n'.join(lines)


def close(argv):
    p = argv[0] if argv else ''
    pj = REPO / 'projects' / p / 'project.json'
    if not pj.exists():
        print('python -m editor close <project>'); return 1
    meta = json.loads(pj.read_text(encoding='utf-8'))
    print(f'Closing {p} (a finished video).')
    retro = REPO / 'projects' / p / 'retro.md'
    if not retro.exists():
        retro.write_text(retro_draft(p), encoding='utf-8'); print(f'  1. retro drafted: {retro.relative_to(REPO)} (hours from the ledger; complete the rest)')
    else:
        print(f'  1. retro exists: {retro.relative_to(REPO)}')
    print('  2. learning over the whole project: skill learn-from-feedback (what became a rule, library promoted or retired, '
          'the channel bible); the library entries this video used:')
    try:
        for e in json.loads((REPO / 'library' / 'catalog.json').read_text(encoding='utf-8')):
            if any(u.get('project') == p for u in e.get('used_in', [])):
                print(f"       {e['id']} [{e.get('status')}]")
    except Exception:
        pass
    try:
        from editor import claims
        claims.release(p, quiet=True); print('  3. claim released')
    except Exception:
        print('  3. claim not released (Drive not reachable)')
    print('  4. storage:')
    for where in (('studio',) if _machine() == 'claude-cloud' else ('here',) if _machine() == 'lightning-studio' else ()):
        try:
            res = scan(where)
            if res:
                for r in [r for r in res['rules'] if r['cls'] == 'ask' and r['mb'] >= 50]:
                    for mb, path, age in r['top']:
                        if mb >= 50:
                            print(f"       Studio {path}  {_mb(mb)}: once the picks are in Drive (assets.json drive_id) and the user "
                                  f"agrees: python -m editor storage --free {r['rule']}")
        except Exception as e:                                       # noqa: BLE001
            print('       Studio not scanned:', str(e)[:80])
    try:
        sz = drive_sizes(p)
        print('       Drive: ' + ', '.join(f'{k} {_mb(m)}' for k, (m, n) in sz.items())
              + '. Never touched: final/, input/ and work/ (the picture kit rebuilds from work/). Older round folders in versions/ '
              'can be trashed (recoverable 30 days, the newest 3 stay) ONLY when the user says yes: '
              '`python -m editor close ' + p + ' --trash-drive`.')
        if '--trash-drive' in argv:
            import re
            from pacer import drive
            vid = (meta.get('drive') or {}).get('versions')
            rounds = []
            for f in drive.ls(vid) if vid else []:
                m = re.match(r'picture_r(\d+)', f['name'])
                if m and f['mimeType'].endswith('folder'):
                    rounds.append((int(m.group(1)), f))
            for n, f in sorted(rounds)[:-3]:
                drive.trash(f['id']); print('       trashed versions/' + f['name'])
    except Exception as e:                                           # noqa: BLE001
        print('       Drive not read:', str(e)[:80])
    st = meta.setdefault('status', {})
    if not str(st.get('stage', '')).lower().startswith('done'):
        st['stage'] = f"done: finished {date.today()} (was: {str(st.get('stage', ''))[:80]})"
        st['next'] = 'nothing: closed. The next video starts with "new project"; a deep review is due after a finished project.'
        st['updated'] = str(date.today())
        pj.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
        print('  5. status set to done (project.json)')
    print('  6. then: python -m editor checkpoint, pull request, merge; and tell the user a deep review is due '
          '(a fresh chat at the highest effort: "deep review").')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
