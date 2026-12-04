"""The deep review's memory: what was found, how it was fixed, what guards it, and whether the guard still fires.

    python -m editor review list [--open|--class <c>]          the findings
    python -m editor review add --class <c> --where <file> --what "..." --fix "..." [--guard kind:ref] [--verify "cmd"]
                                [--found-by deep-review|user|check|cold-read] [--status fixed|open] [--date YYYY-MM-DD]
    python -m editor review recur <id> [--note "..."]          the same kind of slip happened again: the fix did not hold
    python -m editor review verify                             run every finding's verify command, then the canaries
    python -m editor review canaries                           plant each guarded fault in a scratch copy; selftest must object
    python -m editor review report                             classes, who found them, which guards exist, which fixes failed

Why (the user, 2026-12-04): "does it record its findings, mistakes corrected ... in a journal or log, so future deep
reviews will be much more efficient at doing their job, like spotting mistakes that got repeated which previous deep
review supposedly fixed?" Until then the audit log was one prose entry per review: nothing said which finding had a
guard, nothing ran the guards, and a fix that quietly stopped holding was found only by luck. Now every finding is a line
in `improve/findings.jsonl` (append-only; merged without conflicts by git's union driver), a finding that comes back is
`recur`red (a class with recurrences is a fix that did not close its class: the review must go deeper, not patch again),
and the canaries prove the mechanical guards fire: a check that nobody has ever seen fail is not yet a check
(2026-12-04: the orphan-doc check could never fire, and no one knew).
"""
import json, os, shutil, subprocess, sys, tempfile
from collections import Counter
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FILE = REPO / 'improve' / 'findings.jsonl'
CLASSES = ('stale-doc', 'contradiction', 'missed-rule', 'guard-gap', 'duplicate', 'unused', 'speed', 'privacy', 'handoff',
           'coverage', 'loading', 'storage', 'concurrency', 'bug', 'other')


def load():
    return [json.loads(l) for l in FILE.read_text(encoding='utf-8').splitlines() if l.strip()] if FILE.exists() else []


def _save(rows):
    FILE.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


def add(**k):
    rows = load()
    n = max([int(r['id'][2:]) for r in rows] or [0]) + 1
    row = dict(id=f'F-{n:04d}', date=k.get('date') or str(date.today()), found_by=k.get('found_by', 'deep-review'), cls=k.get('cls', 'other'),
               where=k.get('where', ''), what=k.get('what', ''), fix=k.get('fix', ''), guard=k.get('guard', 'none'),
               verify=k.get('verify', ''), status=k.get('status', 'fixed'), recurred=[])
    FILE.parent.mkdir(exist_ok=True)
    with open(FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def recur(fid, note=''):
    rows = load(); hit = False
    for r in rows:
        if r['id'] == fid:
            r['recurred'].append(f'{date.today()} {note}'.strip()); r['status'] = 'regressed'; hit = True
    _save(rows)
    return hit


# ---------------------------------------------------------------- canaries: plant the fault, selftest must object

def _w(d, rel, text, mode='w'):
    p = Path(d) / rel; p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, mode, encoding='utf-8') as f:
        f.write(text)


def _r(d, rel):
    return (Path(d) / rel).read_text(encoding='utf-8')


def _git(d, *a):
    subprocess.run(['git', '-C', str(d), *a], capture_output=True)


CANARIES = [   # (name, the lesson or finding it guards, expected words in selftest's answer, how to plant the fault)
    ('colab-asker', 'lesson 71', 'asks Colab for a machine itself',
     lambda d: _w(d, 'editor/zz_canary.py', 'import subprocess\nsubprocess.run(["col' + 'ab", "new", "--gpu", "T4"])\n')),   # split: selftest reads this file too
    ('render-loop', 'lesson 72', 'renders frames in a loop of its own',
     lambda d: _w(d, 'projects/ma-indar/picture/zz_loop.py',
                  'import subprocess\np = subprocess.Popen(["ffmpeg", "-f", "rawvideo", "-i", "-", "o.mp4"], stdin=subprocess.PIPE)\n')),
    ('email', 'privacy rule', 'an email address', lambda d: _w(d, 'docs/picture.md', '\ncontact: someone' + '@gmail.com\n', 'a')),
    ('dead-path', 'lesson 48-52 family', 'does not exist', lambda d: _w(d, 'docs/speed.md', '\nsee `editor/does_not_exist.py`\n', 'a')),
    ('dead-command', 'lesson 52 family', 'is not an editor command', lambda d: _w(d, 'docs/workflow.md', '\nrun `python -m editor frobnicate`\n', 'a')),
    ('duplicate', 'shape rule 4', 'the same passage',
     lambda d: [_w(d, f, '\nThe fastest route is chosen by projecting the time of a render from a sample of its frames before it starts, '
                         'and the render is refused when the projected time is over the budget.\n', 'a') for f in ('docs/workflow.md', 'docs/improve.md')]),
    ('skill-name', 'skill spec', 'differs from its folder',
     lambda d: _w(d, '.claude/skills/zz-bad/SKILL.md', '---\nname: wrong-name\ndescription: x\n---\nbody\n')),
    ('agents-size', 'Antigravity reads 24000 bytes', 'Antigravity reads only the first 24000',
     lambda d: _w(d, 'AGENTS.md', '\nfiller line to grow the rule file past what an agent reads of it. ' * 600, 'a')),
    ('orphan-doc', 'F-orphan-doc (2026-12-04)', 'is not on the AGENTS.md map', lambda d: _w(d, 'docs/zz_orphan.md', '# nothing points here\n')),
    ('brain-hooks', 'hooks (2026-12-04)', 'brain hook antigravity', lambda d: _w(d, '.agents/hooks.json', '{}')),
    ('docstring-command', 'F: bridge.py said `python -m editor bridge`', 'in the docstring of',
     lambda d: _w(d, 'editor/zz_doc.py', '"""usage: python -m editor frobnicate now"""\n')),
    ('backlog-types', 'F: six items had the wrong types', 'needs cost S|M|L',
     lambda d: _w(d, 'improve/backlog.json', json.dumps([dict(json.loads(_r(d, 'improve/backlog.json'))[0], cost=2)] + json.loads(_r(d, 'improve/backlog.json'))[1:]))),
    ('handbook-index', 'the handbook (2026-12-04)', 'is not listed in handbook/README.md',
     lambda d: _w(d, 'handbook/zz-page.md', '# a page nobody can find\n')),
    ('stale-state', 'lesson 76: a dated Current state in AGENTS.md', 'dated "Current state"',
     lambda d: _w(d, 'AGENTS.md', '\n## Current state (2026-12-04)\nround 99\n', 'a')),
    ('outside-fact', 'F-0032, lesson 80 (the handbook said the repo is private; it was public)', 'outside fact',
     lambda d: _w(d, 'handbook/set-up-antigravity.md', '\nThe repo is private, so GitHub asks you to log in when you copy it.\n', 'a')),
    ('tells-detector', 'the stock-tells screen (2026-12-04): a detector nobody has seen fail is not a check', 'was not found',
     lambda d: _w(d, 'editor/tells.py', _r(d, 'editor/tells.py').replace('chord >= 18)', 'chord >= 1800)'))),
    ('project-order', 'lesson 82: two projects touched the same day', 'project order',
     lambda d: _w(d, 'editor/claims.py', _r(d, 'editor/claims.py').replace("return (updated or '', _touched(name), name)", "return (updated or '', 0, '')"))),
    ('stale-checkout', 'lesson 82: a clone behind main went unnoticed', 'stale checkout',
     lambda d: _w(d, 'editor/brain.py', _r(d, 'editor/brain.py').replace("if not n.isdigit() or int(n) == 0:", "if True:"))),
    ('direction-words', 'lesson 81: the client\'s own words must bring back their dictionary row', 'do not bring back their dictionary row',
     lambda d: _w(d, 'editor/brain.py', _r(d, 'editor/brain.py').replace("if s >= floor and (hit >= 2 or direct <= 3 and hit >= 1):", "if s >= floor and hit >= 2:"))),
    ('reference-studies', 'lesson 85: the Studio tidy-up would have deleted the studies of the user\'s references', 'reference studies',
     lambda d: _w(d, 'editor/storage.py', _r(d, 'editor/storage.py').replace("('hydro', '~/work/hydro', 'keep', 0,", "('hydro', '~/work/hydro', 'auto', 7,"))),
    ('model-guard', 'lesson 84: a deep review ran on Sonnet for six hours and nothing said so', 'model guard',
     lambda d: _w(d, 'editor/brain.py', _r(d, 'editor/brain.py').replace("    if model_ln:\n        out.append(model_ln)", "    pass"))),
    ('scout-intents', 'F-0046: "Just sharing" reached the inbox as an intent nothing knew', 'scout intents',
     lambda d: _w(d, 'editor/inbox.py', _r(d, 'editor/inbox.py').replace("'project', 'sharing', 'look')", "'project')"))),
    ('media-in-git', 'AGENTS hard rule', 'media in git', lambda d: (_w(d, 'projects/ma-indar/zz_big.mp4', 'x'),
                                                                    _git(d, 'add', '-f', 'projects/ma-indar/zz_big.mp4'))),
]


def _needs_tells():
    """the tells canary needs ffmpeg and OpenCV (the agents' checkpoint has them; GitHub's bare Python does not)"""
    try:
        import cv2  # noqa: F401
    except ImportError:
        return False
    return bool(shutil.which('ffmpeg'))


def canaries(only=None):
    """each fault planted in a scratch copy of the repo; the copy's selftest must name it. Returns the list of failures"""
    bad = []
    files = subprocess.run(['git', '-C', str(REPO), 'ls-files', '-co', '--exclude-standard', '-z'], capture_output=True, text=True).stdout.split('\0')
    for name, why, expect, plant in CANARIES:
        if only and name != only:
            continue
        if name == 'tells-detector' and not _needs_tells():
            print(f'  skip canary {name}: needs ffmpeg and OpenCV (it runs in the agents\' checkpoint; GitHub\'s bare Python has neither)')
            continue
        d = tempfile.mkdtemp(prefix='canary-')
        try:
            for f in files:
                if f and (REPO / f).is_file() and (REPO / f).stat().st_size < 3_000_000:
                    (Path(d) / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(REPO / f, Path(d) / f)
            _git(d, 'init', '-q', '.'); _git(d, 'add', '-A')
            plant(d)
            if name != 'media-in-git':
                _git(d, 'add', '-A')
            out = subprocess.run([sys.executable, '-m', 'editor', 'selftest'], cwd=d, capture_output=True, text=True,
                                 env=dict(os.environ, CLAUDE_BRAIN_STATE=os.path.join(d, '.brainstate'),
                                      BRAIN_SKIP_SLOW='' if name == 'tells-detector' else '1')).stdout
            ok = expect.lower() in out.lower()
            print(f"  {'ok  ' if ok else 'FAIL'} canary {name}: {'selftest objects' if ok else 'selftest did NOT object (a guard that cannot fire)'} ({why})")
            if not ok:
                bad.append(name)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return bad


def verify():
    failed = []
    for r in load():
        if r.get('verify') and r.get('status') in ('fixed', 'regressed'):
            p = subprocess.run(r['verify'], shell=True, cwd=str(REPO), capture_output=True, text=True, timeout=120)
            ok = p.returncode == 0
            print(f"  {'ok  ' if ok else 'FAIL'} {r['id']} [{r['cls']}] {r['what'][:70]}")
            if not ok:
                failed.append(r['id'])
    bad = canaries()
    return failed, bad


def report():
    rows = load()
    if not rows:
        return print('no findings recorded yet (python -m editor review add ...)')
    by_cls = Counter(r['cls'] for r in rows)
    print(f'{len(rows)} finding(s) in {len({r["date"] for r in rows})} day(s): ' + ', '.join(f'{c} {n}' for c, n in by_cls.most_common()))
    print('found by: ' + ', '.join(f'{k} {v}' for k, v in Counter(r['found_by'] for r in rows).most_common()))
    g = [r for r in rows if r['guard'] != 'none']
    print(f'guarded: {len(g)} of {len(rows)} (a guard is a selftest check, a hook, a doctor line or a test); '
          f"verifiable by command: {len([r for r in rows if r.get('verify')])}")
    rec = [r for r in rows if r['recurred']]
    for r in rec:
        print(f"  ! {r['id']} [{r['cls']}] came back {len(r['recurred'])}x: {r['what'][:80]} → the fix did not close its class")
    open_ = [r for r in rows if r['status'] in ('open', 'regressed')]
    for r in open_:
        print(f"  · open {r['id']} [{r['cls']}] {r['what'][:90]}")
    unguarded = [r for r in rows if r['guard'] == 'none' and r['status'] == 'fixed']
    if unguarded:
        print(f'  {len(unguarded)} fixed finding(s) with no guard (the ratchet is open): ' + ', '.join(r['id'] for r in unguarded[:8]))


def main(argv=None):
    a = list(sys.argv[2:] if argv is None else argv)
    cmd = a[0] if a else 'report'
    opt = lambda k, d='': a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if cmd == 'list':
        for r in load():
            if ('--open' in a and r['status'] == 'fixed') or (opt('--class') and r['cls'] != opt('--class')):
                continue
            print(f"{r['id']} {r['date']} [{r['cls']}] ({r['found_by']}, {r['status']}) {r['where']}: {r['what']}\n      fix: {r['fix']}  guard: {r['guard']}"
                  + (f"  recurred: {r['recurred']}" if r['recurred'] else ''))
    elif cmd == 'add':
        if opt('--class') not in CLASSES:
            raise SystemExit('--class one of: ' + ', '.join(CLASSES))
        print('recorded', add(cls=opt('--class'), where=opt('--where'), what=opt('--what'), fix=opt('--fix'), guard=opt('--guard', 'none'),
                              verify=opt('--verify'), found_by=opt('--found-by', 'deep-review'), status=opt('--status', 'fixed'), date=opt('--date'))['id'])
    elif cmd == 'recur':
        print('recorded' if recur(a[1], opt('--note')) else 'no such finding')
    elif cmd == 'canaries':
        bad = canaries(opt('--only') or None); return 1 if bad else 0
    elif cmd == 'verify':
        failed, bad = verify()
        print(f'verify: {len(failed)} finding(s) no longer hold, {len(bad)} canary(ies) did not fire' if failed or bad else 'verify: every fix still holds and every canary fires')
        return 1 if failed or bad else 0
    else:
        report()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
