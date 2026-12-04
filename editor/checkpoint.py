"""The gate every change passes before it is merged (and at the end of any turn that changed the repo).

    python -m editor checkpoint [--base origin/main]

1. **Health**: the full `selftest` must be clean (exit code 1 otherwise).
2. **Describers**: for each changed code file, the docs that describe it and were not touched by this change. Each one
   is either updated or confirmed still true: this is where "I changed A and forgot B" is caught for code, pipelines
   and tools, not only for docs.
3. **Closeout**: what was said in the conversation must reach the brain, because the next agent only reads the repo
   (lesson 48). Five questions, answered one line each in the pull request.
4. **Shape**: the brain's size numbers, so growth stays visible.

Why (2026-12-02): the user explained something in chat, and the explanation never reached their guide. The user: "the
issue is if it happened for something critical related to actual code, creativity, pipelines ... essentially the brain".
"""
import argparse, json, os, re, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from editor import selftest as ST                       # noqa: E402

# files whose change the user can notice (a phrase, a page, a step, a Drive item): GUIDE.md is asked about by name
USER_FACING = ('.claude/skills/', 'review-desk/', 'editor/scout.py', 'editor/checklist.py', 'editor/looks.py',
               'editor/studio_layout.py', 'editor/practice.py', 'editor/desk_local.py', 'setup.sh', 'looks/README.md',
               'practice/README.md', 'docs/inbox.md')
CODE = ('.py', '.tsx', '.ts', '.html', '.sh')

CLOSEOUT = [
    'Said in chat → in the brain? The user\'s words → docs/user-profile.md (History, verbatim). A question about how the '
    'brain works → marked "asked" with its GUIDE § in the profile, and the answer in that section of GUIDE.md. An '
    'explanation or promise you gave → the doc agents read (it binds the next agent too).',
    'Anything the user would notice changed (a phrase, a step, a page, a Drive item, a timing, a cost)? → GUIDE.md, and a line in handbook/whats-new.md.',
    'Did something replace an older way? → retire the old one in this same change (docs/health.md → the shape rules).',
    'Did the work move? → the project checkpoint (project.json → status; its README keeps the history; nothing else says where it stands).',
    'Retro: a slow step, a rework, a check done by hand, a better method → improve/backlog.json.',
]


def _git(*a):
    return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True).stdout


def changed(base):
    if not _git('rev-parse', '--verify', '-q', base).strip():
        base = 'HEAD'
    files = set(_git('diff', '--name-only', f'{base}...HEAD').split()) | set(_git('diff', '--name-only', 'HEAD').split())
    files |= {l[3:] for l in _git('status', '--porcelain').splitlines() if l[:2] in ('??', ' A', 'A ')}
    return sorted(f for f in files if f)


def describers(f, docs):
    """docs that name this file or its module"""
    keys = {f}
    if f.endswith('.py'):
        keys.add(f[:-3].replace('/', '.'))                 # editor/looks.py → editor.looks (python -m editor.looks)
    out = []
    for d in docs:
        if d == f or d in ST.HISTORY:                    # records of the past are not updated by later changes
            continue
        try:
            text = ST.required(open(os.path.join(REPO, d), encoding='utf-8').read())
        except OSError:
            continue
        if any(re.search(re.escape(k) + r'(?![\w/])', text) for k in keys):
            out.append(d)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor checkpoint')
    ap.add_argument('--base', default='origin/main')
    a = ap.parse_args(argv)
    ch = changed(a.base)
    print(f'Checkpoint: {len(ch)} file(s) changed against {a.base}')
    probs = ST.run(quick=False)
    print('\n1. Health: ' + ('selftest all clear' if not probs else f'{len(probs)} problem(s), fix them before merging:'))
    for p in probs:
        print('   ✗', p)
    docs = ST._all_docs(ST.tracked())
    rows = []
    for f in ch:
        if f.endswith(CODE) and os.path.exists(os.path.join(REPO, f)):
            todo = [d for d in describers(f, docs) if d not in ch]
            if todo:
                rows.append((f, todo))
    print('\n2. Described elsewhere and not touched by this change (update each, or confirm it is still true):')
    for f, todo in rows:
        print(f'   {f} → {", ".join(todo)}')
    if not rows:
        print('   nothing: every doc that names a changed file changed with it')
    gone = [f for f in ch if not os.path.exists(os.path.join(REPO, f))]
    if gone:
        print('   removed: ' + ', '.join(gone) + ' (selftest checks that no current doc still points to them)')
    print('\n3. Closeout (answer each in one line in the pull request):')
    for i, q in enumerate(CLOSEOUT, 1):
        print(f'   {i}. {q}')
    facing = [f for f in ch if f.startswith(USER_FACING)]
    if facing and 'GUIDE.md' not in ch and 'handbook/whats-new.md' not in ch:
        print(f'   ! user-facing files changed ({", ".join(facing[:5])}) and neither GUIDE.md nor handbook/whats-new.md did: confirm question 2 on purpose')
    from .improve import due
    if due():                                   # lesson 70: what made the user wait is built, not filed
        print(f'   ! speed items due before the next round (python -m editor improve): {", ".join(b["id"] for b in due())}')
    ran = 'improve/ledger.jsonl' in ch                       # jobs ran in this change: was anything learned about how they ran?
    if ran and not any(f in ch for f in ('improve/backlog.json', 'improve/findings.jsonl')) and not any(f.endswith('/retro.md') for f in ch):
        print('   ! this change logged jobs in the ledger but no backlog item, finding or retro: answer the retro questions '
              '(docs/improve.md → retro: where did the time go, what did I redo, what check was by hand, what would I build?); '
              'if nothing is worth improving, say "retro: nothing" in the pull request')
    try:
        from .improve import scoreboard
        for job, v, med, unit in scoreboard(quiet=True):
            print(f'   ! {job} regressed: the last run took {v:.1f} {unit}, its usual is {med:.1f} (python -m editor improve scoreboard)')
    except Exception:                           # noqa: BLE001
        pass
    try:
        from .storage import missing_renders
        for pr, n in missing_renders():
            print(f'   ! {pr}: the render of video desk round {n} is not recorded as kept in Drive (every version is kept: '
                  f'python -m editor keep {pr} <video> --round {n}; lesson 74)')
    except Exception:                           # noqa: BLE001
        pass
    sh = ST.shape()
    print(f"\n4. Shape: {sh['session_start_reading']} lines to read at session start · {sh['docs']} docs · {sh['modules']} "
          f"modules ({sh['code_lines']} lines) · {sh['skills']} skills · library {sh['library']}")
    if not probs:                                # what the end-of-turn gate asks about (editor/brain.py)
        try:
            from editor import brain
            brain.STATE.mkdir(parents=True, exist_ok=True)
            (brain.STATE / 'checkpoint.json').write_text(json.dumps({'sig': brain.content_sig(), 'time': time.time()}))
        except Exception:                        # noqa: BLE001
            pass
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())
