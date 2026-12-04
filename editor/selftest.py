"""Repo health: catch rot and sprawl before they mislead the next agent (docs/health.md).

    python -m editor selftest [--quick] [--fix] [--shape]

Finds what a fresh agent (Claude, Antigravity, anyone) would trip on:
- **Paths**: a path named in the docs or skills that does not exist.
- **Commands**: an `editor`, `score` or `pacer` command named in the docs that the code does not have.
- **Data**: a JSON file that does not parse; a backlog item missing its fields.
- **Skills**: a skill that breaks the open Agent Skills spec (agentskills.io: name, description, fields), so some agent
  would not load it; the `.agents/skills` link broken (a Windows checkout turns it into a text file) or drifted from
  `.claude/skills`.
- **Borrowed**: a skill or tool in `library/skills/` without its source, pinned version, free licence file or catalog
  entry; a change of ours to it without the notice its licence asks for (library/README.md → borrowed skills).
- **Staleness**: the `AGENTS.md` current state older than a project's checkpoint; a channel bible not touched since
  that channel's round notes were saved (this is how the bible fell two rounds behind in December 2026).
- **Privacy**: tokens, keys, emails or the signed-in account's email in tracked files; media in git.
- **Outside facts**: a setup page that says the GitHub repo is public or private (GitHub decides; the doctor prints it).
- **Tells**: the stock-tells detector finds each tell planted in a synthetic clip (`editor/tells.py`).
- **Order and freshness**: two projects touched the same day come out in one order everywhere; a checkout behind main is told so.
- **Code**: every tracked Python file compiles.
- **Coupled pairs**: things that must change together (the ratchet: each pair that slipped once).
- **Shape** (growing without spaghetti): no orphan folder, doc or module (each is on the map or used); reading
  budgets on what agents must read, and `AGENTS.md` under the 24,000 bytes Antigravity reads of a rule file; no passage duplicated across docs; every skill and user phrase reachable from
  the user's guide; every question the user asked about the brain answered there.
Text under a `## History` (or `## Audit log`, or a bible's evidence log) heading is a record, not an instruction: its
paths and commands are not checked, and it does not count against a budget.
`--quick` skips the slower checks (the full staleness history). `--fix` repairs what is safe to repair: the skills link.
`--shape` prints the brain's size numbers (the deep review logs them). The doctor runs the quick version on every
session start; `python -m editor checkpoint` runs the full one before every merge.
"""
import argparse, fnmatch, glob, json, os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = (['AGENTS.md', 'README.md', 'CLAUDE.md', 'GUIDE.md'] + sorted(glob.glob(os.path.join(REPO, 'docs', '**', '*.md'), recursive=True))
        + sorted(glob.glob(os.path.join(REPO, 'handbook', '*.md')))
        + sorted(glob.glob(os.path.join(REPO, '.claude', 'skills', '*', 'SKILL.md'))) + sorted(glob.glob(os.path.join(REPO, '*', 'README.md')))
        + sorted(glob.glob(os.path.join(REPO, 'channels', '*', '*.md'))))
EXT = ('.md', '.py', '.json', '.jsonl', '.tsx', '.ts', '.html', '.sh', '.js', '.txt')
SKIP_PREFIX = ('Studio/', 'YouTube Research/', 'output/', 'versions/', 'inbox/', 'http', '~', '/', '-', '.cache', 'gs://',
               'channels/<')
PATTERN = re.compile(r'[<>{}*$…|]|\.\.\.|\b[rv][KN]\b|_[rv]?[KN]\b|[rv][KN]\.|roundK|_vN|vN\b|\bN\b|yyyy')
SECRET = re.compile(r'ya29\.[0-9A-Za-z_-]{20}|AIza[0-9A-Za-z_-]{30}|sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY'
                    r'|"refresh_token"\s*:\s*"1//|xox[bpa]-[0-9A-Za-z-]{10,}|ghp_[0-9A-Za-z]{30,}')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@(?:gmail|googlemail|outlook|hotmail|yahoo|icloud|proton(?:mail)?)\.[a-z]{2,}', re.I)
MEDIA = re.compile(r'\.(mp4|mov|mkv|webm|wav|mp3|flac|m4a|aif+|png|jpe?g|webp|gif|tif+|exr|npy|tar|zip|7z)$', re.I)


def tracked():
    """the files the repo holds, and the new ones not yet added (not ignored): a file written in this change is checked
    before it is committed, not first by GitHub (2026-12-04: editor/moves.py's docstring slipped past the local gate)"""
    try:
        out = subprocess.run(['git', '-C', REPO, 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True, check=True).stdout
        return [l for l in out.splitlines() if l and os.path.exists(os.path.join(REPO, l))]
    except Exception:
        return []


def rel(p):
    return os.path.relpath(p, REPO)


HISTORY = {'docs/lessons.md', 'docs/sound/score-attempts-2026.md', 'docs/voice/session-package.md'}   # records of the past or of a format
HISTORY_HEAD = re.compile(r'^(?:## (?:History|Audit log)\b|\d+\. \*\*Evidence log\*\*)', re.M)


def required(text):
    """the part of a doc an agent must follow: everything above its History (or Audit log, or evidence log)"""
    m = HISTORY_HEAD.search(text)
    return text[:m.start()] if m else text
SKIP_PATHS = ('.lightning_studio/', 'channels/_unassigned', 'matmat45/', 'work/', 'pacer-session/')


def _bases(doc):
    b = [REPO, os.path.dirname(doc)]
    b += [os.path.join(REPO, d) for d in os.listdir(REPO) if os.path.isdir(os.path.join(REPO, d)) and not d.startswith('.git')]
    b += glob.glob(os.path.join(REPO, 'projects', '*'))
    return b


def check_paths(problems):
    for doc in DOCS:
        doc = doc if os.path.isabs(doc) else os.path.join(REPO, doc)
        if not os.path.exists(doc) or rel(doc) in HISTORY:
            continue
        text = required(open(doc, encoding='utf-8').read()); bases = _bases(doc)
        for tok in re.findall(r'`([^`\n]+)`', text):
            t = tok.strip().rstrip('.,;:)').split('#')[0]
            if (' ' in t or '/' not in t.strip('/') or PATTERN.search(t) or t.startswith(SKIP_PREFIX + SKIP_PATHS)
                    or '=' in t or '(' in t):
                continue
            segs = [x for x in t.split('/') if x]
            if any('.' in x and not x.startswith('.') for x in segs[:-1]):
                continue                                   # a domain or module.attr, not a path
            last = segs[-1]
            if '.' in last and not last.startswith('.') and not last.endswith(EXT):
                continue                                   # module.function, not a file
            if not any(os.path.exists(os.path.join(b, t).rstrip('/')) or glob.glob(os.path.join(b, t)) for b in bases) \
                    and not _ignored(t, doc):
                problems.append(f'path: `{t}` named in {rel(doc)} does not exist')


def _ignored(t, doc):
    """a path git ignores (a cache, a local .env) exists only once something has run: a fresh checkout (GitHub's run,
    a new machine) does not have it, and that is not a broken pointer (lesson 49)"""
    cands = {t, os.path.relpath(os.path.join(os.path.dirname(doc), t), REPO) + ('/' if t.endswith('/') else '')}
    return any(subprocess.run(['git', '-C', REPO, 'check-ignore', '-q', '--no-index', c], capture_output=True).returncode == 0
               for c in cands if not c.startswith('..'))


def cli_commands():
    src = open(os.path.join(REPO, 'editor', '__main__.py'), encoding='utf-8').read()
    m = re.search(r"choices=\[([^\]]*)\]", src)
    cmds = set(re.findall(r"'([a-z-]+)'", m.group(1))) if m else set()
    cmds |= set(re.findall(r"if sub == '([a-z-]+)'", src))
    for grp in re.findall(r"if sub in \(([^)]*)\)", src):                # `if sub in ('storage', 'close'):`
        cmds |= set(re.findall(r"'([a-z-]+)'", grp))
    return cmds


def check_commands(problems):
    cmds = cli_commands()
    pacer_src = ''
    for f in glob.glob(os.path.join(REPO, 'pacer', '__main__.py')) + glob.glob(os.path.join(REPO, 'pacer', 'cli.py')):
        pacer_src += open(f, encoding='utf-8').read()
    for doc in DOCS:
        doc = doc if os.path.isabs(doc) else os.path.join(REPO, doc)
        if not os.path.exists(doc) or rel(doc) in HISTORY:
            continue
        text = required(open(doc, encoding='utf-8').read())
        for mod, sub in re.findall(r'python3? -m (editor|score|pacer)(?:\.([a-z_]+))?', text):
            if sub and not os.path.exists(os.path.join(REPO, mod, sub + '.py')):
                problems.append(f'command: `python -m {mod}.{sub}` named in {rel(doc)}: no {mod}/{sub}.py')
        for c in re.findall(r'python3? -m editor ([a-z][a-z-]+)', text):
            if c not in cmds:
                problems.append(f'command: `python -m editor {c}` named in {rel(doc)} is not an editor command')
        if pacer_src:
            for c in re.findall(r'python3? -m pacer ([a-z][a-z-]+)', text):
                if f"'{c}'" not in pacer_src and f'"{c}"' not in pacer_src:
                    problems.append(f'command: `python -m pacer {c}` named in {rel(doc)} is not a pacer command')


def check_docstrings(problems, files):
    """the usage lines at the top of a module name commands too: `python -m editor bridge` (a space) stood in editor/bridge.py
    for weeks, and an agent copying it failed"""
    cmds = cli_commands()
    for f in files:
        if not f.endswith('.py') or f.split('/')[0] not in ('editor', 'pacer', 'score'):
            continue
        m = re.match(r'\s*(?:#[^\n]*\n)*\s*(?:"""(.*?)"""|\'\'\'(.*?)\'\'\')', _read(f), re.S)
        doc = (m.group(1) or m.group(2)) if m else ''
        for c in re.findall(r'python3? -m editor ([a-z][a-z-]+)', doc):
            if c not in cmds:
                problems.append(f'command: `python -m editor {c}` in the docstring of {f} is not an editor command')


def check_json(problems, files):
    for f in files:
        if f.endswith('.json'):
            try:
                json.load(open(os.path.join(REPO, f), encoding='utf-8'))
            except Exception as e:
                problems.append(f'json: {f} does not parse ({str(e)[:80]})')
        elif f.endswith('.jsonl'):
            for i, l in enumerate(open(os.path.join(REPO, f), encoding='utf-8')):
                if l.strip():
                    try:
                        json.loads(l)
                    except Exception:
                        problems.append(f'json: {f} line {i + 1} does not parse')
    bl = os.path.join(REPO, 'improve', 'backlog.json')
    if os.path.exists(bl):
        items = json.load(open(bl, encoding='utf-8')); ids = [b.get('id') for b in items]
        for b in items:
            miss = [k for k in ('id', 'kind', 'status', 'seen', 'idea', 'gain', 'impact', 'freq', 'cost', 'try_when') if k not in b]
            if miss:
                problems.append(f"backlog: {b.get('id')} lacks {miss}")
            if b.get('status') not in ('idea', 'trying', 'adopted', 'dropped', 'ask-user'):
                problems.append(f"backlog: {b.get('id')} has status {b.get('status')!r}")
            # types: a string try_when is read letter by letter, a numeric cost scores as M, a freq of 5 outranks everything
            # (the 2026-12-04 cold read found six items like that: `improve --for` never matched them)
            if b.get('cost') not in ('S', 'M', 'L') or b.get('freq') not in (1, 2, 3) or b.get('impact') not in (1, 2, 3) \
                    or not isinstance(b.get('try_when'), list):
                problems.append(f"backlog: {b.get('id')} needs cost S|M|L, freq and impact 1-3, and try_when as a list (docs/improve.md)")
        for d in {i for i in ids if ids.count(i) > 1}:
            problems.append(f'backlog: id {d} is used twice')


def check_skills(problems, fix=False):
    src = os.path.join(REPO, '.claude', 'skills'); link = os.path.join(REPO, '.agents', 'skills')
    names = sorted(os.listdir(src)) if os.path.isdir(src) else []
    sys.path.insert(0, REPO)
    from editor.borrow import validate_skill
    for n in names:
        if not os.path.exists(os.path.join(src, n, 'SKILL.md')):
            problems.append(f'skill: {n} has no SKILL.md'); continue
        for err in validate_skill(os.path.join(src, n)):  # the open spec: Claude, Antigravity, Gemini CLI, Codex load it alike
            problems.append(f'skill: {n}/SKILL.md: {err}')
    broken = not os.path.isdir(link)
    if not broken and not os.path.islink(link):          # a copy (Windows): must match the source
        for n in names:
            a, b = os.path.join(src, n, 'SKILL.md'), os.path.join(link, n, 'SKILL.md')
            if not os.path.exists(b) or open(a, encoding='utf-8').read() != open(b, encoding='utf-8').read():
                problems.append(f'skill: .agents/skills/{n} differs from .claude/skills/{n} (a copy drifted)'); broken = True
                break
    if broken:
        if fix:
            if os.path.islink(link) or os.path.isfile(link):
                os.remove(link)
            elif os.path.isdir(link):
                shutil.rmtree(link)
            os.makedirs(os.path.dirname(link), exist_ok=True)
            try:
                os.symlink(os.path.join('..', '.claude', 'skills'), link)
            except OSError:                                # no symlinks on this system: a copy
                shutil.copytree(src, link)
            print('fixed: .agents/skills')
        else:
            problems.append('skill: .agents/skills does not show the skills (other agents cannot find them) → selftest --fix')


def _date(s):
    m = re.search(r'(20\d\d-\d\d-\d\d)', s or '')
    return m.group(1) if m else ''


def check_stale(problems, quick=True):
    # AGENTS.md used to carry a dated "Current state" that every project checkpoint had to edit: with two projects (or two
    # agents) that was one shared file everybody collided on, and it fell behind anyway. Where each project stands is
    # `python -m editor status`, generated from project.json (2026-12-04, lesson 77): nothing here compares it any more.
    agents = open(os.path.join(REPO, 'AGENTS.md'), encoding='utf-8').read()
    if re.search(r'## Current state \(20\d\d', agents):
        problems.append('stale: AGENTS.md has a dated "Current state" again: where a project stands is `python -m editor status` (project.json), said once')
    if quick:
        return
    # a channel bible must move when its projects' round notes are saved (the learn-from-feedback step)
    def last_commit(*paths):
        try:
            out = subprocess.run(['git', '-C', REPO, 'log', '-1', '--format=%ct', '--', *paths], capture_output=True, text=True).stdout.strip()
            return int(out) if out else 0
        except Exception:
            return 0
    for pj in glob.glob(os.path.join(REPO, 'projects', '*', 'project.json')):
        meta = json.load(open(pj, encoding='utf-8')); ch = meta.get('channel')
        if not ch or not os.path.exists(os.path.join(REPO, 'channels', ch, 'bible.md')):
            continue
        pdir = rel(os.path.dirname(pj))
        notes = last_commit(*[rel(f) for f in glob.glob(os.path.join(REPO, pdir, 'rounds', '**', 'notes_r*.json'), recursive=True)] or [pdir + '/rounds'])
        bible = last_commit(f'channels/{ch}/bible.md')
        if notes and bible and notes > bible:
            problems.append(f'stale: channels/{ch}/bible.md has not changed since {pdir} saved round notes (run learn-from-feedback)')


def check_privacy(problems, files):
    ids = [v for k, v in os.environ.items() if k in ('CLAUDE_CODE_USER_EMAIL',) and v and '@' in v]
    for f in files:
        p = os.path.join(REPO, f)
        if MEDIA.search(f) and not f.startswith('motion/public/'):
            problems.append(f'media in git: {f} (media lives in Drive)')
            continue
        if not os.path.isfile(p) or os.path.getsize(p) > 3_000_000:
            continue
        try:
            text = open(p, encoding='utf-8').read()
        except Exception:
            continue
        if SECRET.search(text):
            problems.append(f'privacy: something that looks like a token or key in {f}')
        if any(i in text for i in ids):
            problems.append(f"privacy: the signed-in account's email appears in {f}")
        for e in EMAIL.findall(text):
            problems.append(f'privacy: an email address in {f} ({e.split("@")[0][:2]}…@{e.split("@")[1]})')
            break


def check_code(problems, files):
    for f in files:
        if f.endswith('.py'):
            try:
                compile(open(os.path.join(REPO, f), encoding='utf-8').read(), f, 'exec')
            except SyntaxError as e:
                problems.append(f'code: {f} does not compile (line {e.lineno}: {e.msg})')


def check_one_asker(problems, files):
    """machines come only through editor/colab_gpu.py (its Ask asks again and again; a refusal is temporary): a second
    way of asking took one refusal as final (lesson 71). Only Python is read; docs may quote the command."""
    import re
    pat = re.compile(r"""['"]colab['"]\s*,\s*['"](new|run)['"]""")
    for f in files:
        if f.endswith('.py') and f != 'editor/colab_gpu.py' and pat.search(_read(os.path.join(REPO, f)) or ''):
            problems.append(f'code: {f} asks Colab for a machine itself; use colab_gpu.Ask (lesson 71)')


# frame render loops written before editor/engine.py: each moves to the engine when next touched; the list only shrinks
LEGACY_RENDER_LOOPS = {'projects/ma-indar/picture/full_shots.py', 'projects/ma-indar/picture/r8_shots.py',
                       'projects/ma-indar/picture/r9_shots.py'}


def check_render_loops(problems, files):
    """frames drawn in code are rendered by editor/engine.py (profile, budget, farm, chunk cache: docs/speed.md), never
    by a loop of one's own that pipes frames into ffmpeg (lesson 72)"""
    import re
    pat = re.compile(r"""['"]rawvideo['"][^\]]{0,300}?['"]-i['"]\s*,\s*['"]-['"]""", re.S)
    for f in files:
        if f.endswith('.py') and not f.startswith(('editor/', 'colab/')) and f not in LEGACY_RENDER_LOOPS \
                and pat.search(_read(os.path.join(REPO, f)) or ''):
            problems.append(f'code: {f} renders frames in a loop of its own; make it an engine for editor/engine.py (lesson 72)')


def check_brain(problems, quick=False):
    """the brain loads itself: both agents' hooks exist, run, and answer in time (editor/brain.py). Without them an agent
    consults the brain only if it remembers to, which is how lessons 57, 64, 70, 71 and 72 happened"""
    try:
        from editor import brain
        problems.extend('brain: ' + p for p in brain.check(run=not quick))
    except Exception as e:                                  # noqa: BLE001
        problems.append(f'brain: editor/brain.py does not run ({e})')


def check_lessons(problems):
    """lesson numbers are unique and in order: two chats working at once may both write the next one (docs/health.md → parallel work)"""
    nums = [int(n) for n in re.findall(r'^(\d+)\. \*\*', _read('docs/lessons.md'), re.M)]
    for n in sorted({x for x in nums if nums.count(x) > 1}):
        problems.append(f'lessons: number {n} is used twice in docs/lessons.md (renumber the newer one, and the places that cite it)')
    if nums and nums != sorted(nums):
        problems.append('lessons: docs/lessons.md is not in numeric order')


def check_handbook(problems):
    """the user's handbook (handbook/): its index names every page, the guide points to it, and `whats-new.md` exists: the
    page where every change the user would notice is told (docs/health.md → the ratchet; the user, 2026-12-04)"""
    pages = sorted(f for f in glob.glob(os.path.join(REPO, 'handbook', '*.md')))
    if not pages:
        return problems.append('handbook: handbook/ has no pages (the user\'s handbook: AGENTS.md → map)')
    index = _read('handbook/README.md')
    for f in pages:
        name = os.path.basename(f)
        if name != 'README.md' and name not in index:
            problems.append(f'handbook: handbook/{name} is not listed in handbook/README.md (the user would never find it)')
    if not os.path.exists(os.path.join(REPO, 'handbook', 'whats-new.md')):
        problems.append('handbook: handbook/whats-new.md is missing (every change the user would notice is told there)')
    if 'handbook/' not in _read('GUIDE.md'):
        problems.append('handbook: GUIDE.md does not point to handbook/ (the guide is the one page the user reads first)')


VISIBILITY = re.compile(r'(?:\b(?:the|this|your|our)\s+repo(?:sitory)?|\bclaudeEditor)\b[^.\n;]{0,60}?\b(?:is|are|stays|remains)\s+'
                        r'(?:still\s+)?(?:private|public)\b', re.I)
CONDITIONAL = re.compile(r'\b(?:if|when|whether|unless|once|while)\b', re.I)


def check_outside_facts(problems):
    """a setup page never states whether the GitHub repo is public or private (F-0032, lesson 80): GitHub decides, the user
    can change it any day, and the handbook once said "private" about a public repo. `python -m editor doctor` prints the live
    value; a sentence that depends on it says "if the repo is private" (a condition is not a claim)"""
    files = ['GUIDE.md', 'README.md', 'AGENTS.md', 'docs/environment.md'] + sorted(
        rel(f) for f in glob.glob(os.path.join(REPO, '.claude', 'skills', '*', 'SKILL.md'))
        + glob.glob(os.path.join(REPO, 'handbook', '*.md')) if not f.endswith('whats-new.md'))
    for f in files:
        if not os.path.exists(os.path.join(REPO, f)):
            continue
        text = required(_read(f))
        for m in VISIBILITY.finditer(text):
            clause = re.split(r'[.\n;:]', text[max(0, m.start() - 80):m.start()])[-1] + m.group(0)
            if not CONDITIONAL.search(clause):
                problems.append(f'outside fact: {f} says the repo is {m.group(0).split()[-1].lower()}: GitHub decides that and the user can '
                                f'change it any day (lesson 80); write what to do in either case and let `python -m editor doctor` print it')
                break


def check_tells(problems):
    """the stock-tells detector still finds what it is meant to find (planted in synthetic clips) and leaves a clean move
    alone: a detector nobody has seen fire is not a check (editor/tells.py). Skipped where ffmpeg or OpenCV is missing
    (the doctor says so) and inside the canaries' scratch copies, which test other guards."""
    if os.environ.get('BRAIN_SKIP_SLOW') or not shutil.which('ffmpeg'):
        return
    try:
        import cv2  # noqa: F401
        from editor import tells
    except ImportError:
        return
    problems.extend(tells.selfcheck())


def check_stale_checkout(problems):
    """a checkout that fell behind main is told so at the start of a chat (editor/brain.py → behind_note); proved on a
    throwaway origin and clone, so a change that breaks the notice is caught at the checkpoint"""
    import tempfile
    if not shutil.which('git'):
        return
    try:
        from editor import brain
        with tempfile.TemporaryDirectory() as d:
            run = lambda *a, cwd=d: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', *a], cwd=cwd,
                                                   capture_output=True, text=True)
            run('init', '-q', '--bare', '-b', 'main', 'origin.git')
            for name in ('one', 'two'):
                run('clone', '-q', 'origin.git', name)
            open(os.path.join(d, 'one', 'a.txt'), 'w').write('a'); run('add', '-A', cwd=os.path.join(d, 'one'))
            run('commit', '-q', '-m', 'first', cwd=os.path.join(d, 'one')); run('push', '-q', 'origin', 'HEAD:main', cwd=os.path.join(d, 'one'))
            run('pull', '-q', 'origin', 'main', cwd=os.path.join(d, 'two'))
            if brain.behind_note(os.path.join(d, 'two'), force=True):
                problems.append('stale checkout: a clone that is up to date was told it is behind')
            open(os.path.join(d, 'one', 'b.txt'), 'w').write('b'); run('add', '-A', cwd=os.path.join(d, 'one'))
            run('commit', '-q', '-m', 'second change', cwd=os.path.join(d, 'one')); run('push', '-q', 'origin', 'HEAD:main', cwd=os.path.join(d, 'one'))
            note = brain.behind_note(os.path.join(d, 'two'), force=True)
            if '1 commit' not in note or 'second change' not in note:
                problems.append(f'stale checkout: a clone one commit behind main was not told so (got: {note[:80] or "nothing"})')
    except Exception as e:                                             # noqa: BLE001
        problems.append(f'stale checkout: the check itself failed: {str(e)[:100]}')


def check_project_order(problems):
    """two projects touched the same day are ordered by their last change in git, the same for `ready`, the hooks and
    `status` (editor/claims.py → rank); proved on a throwaway repo (lesson 82)"""
    import tempfile
    if not shutil.which('git'):
        return
    try:
        from editor import claims, ready
        keep = claims.REPO
        with tempfile.TemporaryDirectory() as d:
            run = lambda *a, env=None: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-C', d, *a],
                                                      capture_output=True, text=True, env={**os.environ, **(env or {})})
            run('init', '-q')
            for i, name in enumerate(('alpha', 'zulu', 'mid')):        # committed in this order: mid is the newest
                os.makedirs(os.path.join(d, 'projects', name))
                json.dump({'status': {'stage': 'desk round 3', 'updated': '2026-12-04'}}, open(os.path.join(d, 'projects', name, 'project.json'), 'w'))
                run('add', '-A'); stamp = f'2026-12-04T10:0{i}:00'
                run('commit', '-q', '-m', name, env={'GIT_AUTHOR_DATE': stamp, 'GIT_COMMITTER_DATE': stamp})
            claims.REPO = __import__('pathlib').Path(d); claims._TOUCHED.clear()
            order, first = claims.ordered(), ready._project(None)
            claims.REPO = keep; claims._TOUCHED.clear()
        if order != ['mid', 'zulu', 'alpha'] or first != 'mid':
            problems.append(f'project order: same-day projects came out {order} and `ready` took {first} (expected mid first, by the last git change)')
    except Exception as e:                                             # noqa: BLE001
        problems.append(f'project order: the check itself failed: {str(e)[:100]}')


def check_reference_studies(problems):
    """the Studio's tidy-up never deletes what the user's references and drills point at (lesson 85: Hydrogen's 318 moments
    of reference set 1 and its contact sheets were one `ready` away from going, under a rule that said "the moments are in
    references/" when references/ only pointed at them). Every `~/work/...` path named in references/ or practice/ falls
    under a storage rule that keeps it or asks first; only the reference videos themselves may go, their link is the card"""
    try:
        from editor import storage
        named = set()
        for f in glob.glob(os.path.join(REPO, 'references', '**', '*.md'), recursive=True) + glob.glob(os.path.join(REPO, 'practice', '**', '*.md'), recursive=True):
            named |= set(re.findall(r'~/work/[A-Za-z0-9_.-]+', _read(rel(f))))
        for p in sorted(named):
            r = storage.rule_for(p)
            if r and r[2] == 'auto' and r[0] not in storage.REFETCH:
                problems.append(f'reference studies: {p} is named by references/ or practice/ but storage rule `{r[0]}` deletes it after '
                                f'{r[3]} days (lesson 85): keep it, or archive it to Drive first')
    except Exception as e:                                             # noqa: BLE001
        problems.append(f'reference studies: the check itself failed: {str(e)[:100]}')


def check_scout_intents(problems):
    """every choice on the scout's page is one its server accepts and the inbox understands (finding F-0046: "Just
    sharing" reached the inbox as an intent nothing knew, and a marked moment never became a drill)"""
    try:
        from editor import inbox, scout
        page = set(re.findall(r"\[\s*'([a-z]+)'\s*,\s*'[^']+'\s*,", _read('review-desk/scout.html').split('const INTENTS', 1)[1].split('];', 1)[0]))
        for i in sorted(page - set(scout.INTENTS)):
            problems.append(f'scout intents: the page offers "{i}" but editor/scout.py refuses it')
        for i in sorted(set(scout.INTENTS) - set(inbox.INTENTS)):
            problems.append(f'scout intents: the scout sends "{i}" but editor/inbox.py does not know it (the item would be guessed at)')
    except Exception as e:                                             # noqa: BLE001
        problems.append(f'scout intents: the check itself failed: {str(e)[:100]}')


def check_direction_retrieval(problems):
    """each phrase of the user's in the direction dictionary brings back its own row (editor/brain.py): the client's
    words reach the translation, or the dictionary is decoration (lesson 81)"""
    try:
        from editor import brain
        rows = re.findall(r'^\|\s*(".+?")\s*(?:\([^)]*\))?[^|]*\|', _read('docs/direction.md'), re.M)
        for cell in rows:
            phrase = re.findall(r'"([^"]+)"', cell)[0]
            if not any(d['kind'] == 'direction' and phrase in d['show'] for _, d in brain.find(phrase, floor=0.5)):
                problems.append(f'direction: the user\'s own words "{phrase}" do not bring back their dictionary row (docs/direction.md) from the brief')
    except Exception as e:                                             # noqa: BLE001
        problems.append(f'direction: the retrieval check itself failed: {str(e)[:100]}')


def check_loop_data(problems):
    """the learning loop's own data: findings have their fields; `ready` asks Colab for any project in picture work"""
    f = os.path.join(REPO, 'improve', 'findings.jsonl')
    if os.path.exists(f):
        for i, l in enumerate(open(f, encoding='utf-8')):
            if l.strip():
                r = json.loads(l)
                miss = [k for k in ('id', 'date', 'cls', 'where', 'what', 'fix', 'guard', 'status') if k not in r]
                if miss:
                    problems.append(f'findings: improve/findings.jsonl line {i + 1} lacks {miss}')
    try:
        from editor import ready
        for pj in glob.glob(os.path.join(REPO, 'projects', '*', 'project.json')):
            p = os.path.basename(os.path.dirname(pj)); stage = ((json.load(open(pj, encoding='utf-8')).get('status') or {}).get('stage') or '').lower()
            need, _ = ready.needs(p)
            if re.search(r'picture|score|sound|mix|desk round|video', stage) and not stage.startswith('done') and 'colab' not in need:
                problems.append(f'ready: {p} is in picture work ("{stage[:40]}") but `ready` would not ask for Colab (editor/ready.py → needs)')
    except Exception as e:                                  # noqa: BLE001
        problems.append(f'ready: could not check what `ready` needs ({str(e)[:60]})')


def check_library(problems):
    """catalog entries point at code that exists; every source that needs a key is one the doctor knows"""
    cat = os.path.join(REPO, 'library', 'catalog.json')
    for e in json.load(open(cat, encoding='utf-8')) if os.path.exists(cat) else []:
        if e.get('status') == 'retired':
            continue
        cmds = cli_commands()                              # `python -m editor <cmd>` and `python -m editor.<module>` in `where`
        for c in re.findall(r'python3? -m editor ([a-z][a-z-]+)', e.get('where') or ''):
            if c not in cmds:
                problems.append(f"library: {e['id']} points at `python -m editor {c}`, which is not an editor command (retire the entry, or fix it)")
        for m in re.findall(r'python3? -m (?:editor|score|pacer)\.([a-z_]+)', e.get('where') or ''):
            if not any(os.path.exists(os.path.join(REPO, d, m + '.py')) for d in ('editor', 'score', 'pacer')):
                problems.append(f"library: {e['id']} points at `python -m ... .{m}`, which has no module")
        for tok in re.findall(r'(?:^|[\s,;(])((?:editor|colab|score|pacer|motion|bridge)/[\w./-]+\.(?:py|tsx|ts|json))', e.get('where') or ''):
            if not os.path.exists(os.path.join(REPO, tok)):
                problems.append(f"library: {e['id']} points at {tok}, which does not exist")
    src = os.path.join(REPO, 'library', 'sources.json')
    if os.path.exists(src):
        doctor = open(os.path.join(REPO, 'editor', 'doctor.py'), encoding='utf-8').read()
        for x in json.load(open(src, encoding='utf-8')).get('sources', []):
            for k in re.findall(r'api_key:(\w+)', x.get('access') or ''):
                if f"'{k}'" not in doctor:
                    problems.append(f"sources: {x['id']} needs {k}, which the doctor does not list (editor/doctor.py → CREDS)")


def check_borrowed(problems):
    """what we borrowed (library/skills/) says where it came from, which version, under which licence, and is in the
    catalog; our changes to it say so in the file (library/README.md → borrowed skills)"""
    sys.path.insert(0, REPO)
    from editor.borrow import BORROWED, FREE, licence_of, skill_folders, validate_skill
    cat = json.load(open(os.path.join(REPO, 'library', 'catalog.json'), encoding='utf-8'))
    where = {e.get('where'): e for e in cat}
    for d in sorted(os.listdir(BORROWED)) if os.path.isdir(BORROWED) else []:
        folder, tag = os.path.join(BORROWED, d), f'borrowed: library/skills/{d}'
        if not os.path.isdir(folder):
            continue
        if not os.path.isfile(os.path.join(folder, 'PROVENANCE.json')):
            problems.append(f'{tag} has no PROVENANCE.json (source, version, licence): borrow it through '
                            '`python -m editor borrow fetch` and `adopt`'); continue
        prov = json.load(open(os.path.join(folder, 'PROVENANCE.json'), encoding='utf-8'))
        if not prov.get('source') or not re.fullmatch(r'[0-9a-f]{40}', prov.get('ref') or ''):
            problems.append(f'{tag}: PROVENANCE.json must name its source and pin one commit (ref)')
        ids, lic = licence_of(folder)
        if not lic:
            problems.append(f'{tag}: no licence file travels with the copy')
        elif not all(i in FREE for i in ids):
            problems.append(f"{tag}: licence {', '.join(ids)} does not allow a copy here: learn from it, remove the copy")
        e = where.get(f'library/skills/{d}/')
        if e is None:
            problems.append(f'{tag} has no entry in library/catalog.json (where: library/skills/{d}/)')
        elif e.get('status') == 'retired':
            problems.append(f'{tag} is retired in the catalog but its files are still here (python -m editor borrow retire)')
        for c in prov.get('changes', []):
            fp = os.path.join(folder, c.get('file') or '')
            if not c.get('file') or not os.path.isfile(fp):
                problems.append(f"{tag}: PROVENANCE.json → changes names {c.get('file')!r}, which is not in the copy")
            elif 'changed by the studio brain' not in open(fp, encoding='utf-8', errors='replace').read().lower():
                problems.append(f"{tag}: we changed {c['file']} and it does not say so (the line 'Changed by the studio "
                                "brain, <date>: <what>' in the file; Apache-2.0 asks for it)")
        for sk in skill_folders(folder):
            for err in validate_skill(sk, strict=False):
                problems.append(f'{tag}: {os.path.relpath(sk, folder)}/SKILL.md: {err} (some agents would not load it)')
    for e in cat:
        w = e.get('where') or ''
        if w.startswith('library/skills/') and e.get('status') != 'retired' and not os.path.isdir(os.path.join(REPO, w)):
            problems.append(f"borrowed: {e['id']} points at {w}, which is not there")


def check_coupled(problems):
    """files that must change together (docs/health.md → the ratchet): each pair that slipped once gets a check here"""
    agents = open(os.path.join(REPO, 'AGENTS.md'), encoding='utf-8').read()
    listed = set(re.findall(r'^\| `([a-z-]+)` \|', agents.split('## Skills', 1)[-1].split('\n## ', 1)[0], re.M))
    have = {d for d in os.listdir(os.path.join(REPO, '.claude', 'skills')) if os.path.exists(os.path.join(REPO, '.claude', 'skills', d, 'SKILL.md'))}
    for s in sorted(have - listed):
        problems.append(f'coupled: skill {s} is missing from the skills table in AGENTS.md')
    for s in sorted(listed - have):
        problems.append(f'coupled: AGENTS.md lists a skill {s} that does not exist')
    try:
        sys.path.insert(0, REPO)
        from editor.studio_layout import LAYOUT
        env = open(os.path.join(REPO, 'docs', 'environment.md'), encoding='utf-8').read()
        block = env.split('## Drive layout', 1)[-1].split('\n## ', 1)[0]
        for name, *_ in LAYOUT:
            if name not in block:
                problems.append(f"coupled: Studio item '{name}' (editor/studio_layout.py) is missing from docs/environment.md → Drive layout")
        for name, *rest in LAYOUT:                        # every promise the READ ME makes names what keeps it (lesson 52)
            keeper = rest[4] if len(rest) > 4 else ''
            f, _, must = keeper.partition('::')
            fp = os.path.join(REPO, f)
            if not keeper:
                problems.append(f"coupled: Studio item '{name}' (editor/studio_layout.py) does not name what keeps its promise (kept_by)")
            elif not os.path.isfile(fp) or (must and must not in open(fp, encoding='utf-8').read()):
                problems.append(f"coupled: Studio item '{name}': its promise is kept by {keeper}, which is gone: the READ ME "
                                f"would promise what nothing does (lesson 52)")
    except Exception as e:                                # noqa: BLE001
        problems.append(f'coupled: could not read the Studio layout ({str(e)[:60]})')


# --- shape: growing without spaghetti (docs/health.md → the shape rules) ------------------------------------------------
# Ceilings on what agents must read (lines above History). They only go down: lowering one is a deep review's win;
# raising one is a deep review's decision with its reason in the audit log, never a way to make a check pass.
BUDGET = [('AGENTS.md', 230), ('CLAUDE.md', 15), ('docs/user-profile.md', 90), ('channels/*/bible.md', 70),
          ('projects/*/README.md', 40), ('.claude/skills/*/SKILL.md', 60), ('docs/workflow.md', 115),
          ('docs/picture.md', 60), ('docs/picture-craft.md', 100), ('GUIDE.md', 350), ('docs/environment.md', 400),
          ('handbook/*.md', 90)]
ANY_DOC = 300                                               # any other doc that is not a record of the past
RULE_BYTES = 24000                                          # Antigravity truncates AGENTS.md and GEMINI.md beyond this
INTERNAL_SKILLS = {'learn-from-feedback', 'session-export'}  # run by the agent itself, never asked for by the user
CODE_DIRS = ('editor', 'pacer', 'score', 'colab', 'bridge')


def _read(f):
    return open(os.path.join(REPO, f), encoding='utf-8').read()


def _budget_of(f):
    for pat, n in BUDGET:
        if fnmatch.fnmatch(f, pat):
            return n
    return ANY_DOC


def _all_docs(files):
    return [f for f in files if f.endswith('.md')                    # borrowed skills keep their maker's shape
            and not f.startswith(('projects/', 'references/', 'looks/', 'practice/', 'library/skills/'))
            or re.match(r'projects/[^/]+/README\.md$', f) or f in ('references/README.md', 'looks/README.md', 'practice/README.md')]


def check_budget(problems, files):
    for f in _all_docs(files):
        if f in HISTORY or not os.path.exists(os.path.join(REPO, f)):
            continue
        n = required(_read(f)).count('\n'); cap = _budget_of(f)
        if n > cap:
            problems.append(f'shape: {f} has {n} lines to read (ceiling {cap}): move detail to the doc it belongs to, put '
                            'records under a "## History" heading, or distil (ceilings only go down)')
    size = os.path.getsize(os.path.join(REPO, 'AGENTS.md')) if os.path.exists(os.path.join(REPO, 'AGENTS.md')) else 0
    if size > RULE_BYTES:                          # Antigravity cuts a rule file at this size: the end never reaches it
        problems.append(f'shape: AGENTS.md is {size} bytes; Antigravity reads only the first {RULE_BYTES} of a rule file '
                        '(its built-in agy-customizations guide, docs/rules.md), so the end would be lost: distil it')


def check_orphans(problems, files):
    """every folder, doc and module is on the map or used: nothing lives where no agent will find it"""
    agents = _read('AGENTS.md')
    for d in sorted({f.split('/')[0] for f in files if '/' in f and not f.startswith('.')}):
        if f'`{d}/' not in agents:
            problems.append(f'shape: the folder {d}/ is not on the AGENTS.md map')
    for f in files:
        if '/' not in f and not f.startswith('.') and f not in ('AGENTS.md', 'README.md') and f not in agents:
            problems.append(f'shape: the file {f} is not named in AGENTS.md')
        if f.startswith('docs/') and f.endswith('.md') and f not in agents and (
                os.path.dirname(f) == 'docs' or os.path.dirname(f) + '/' not in agents):
            problems.append(f'shape: {f} is not on the AGENTS.md map (an agent would never find it)')
    corpus = {f: _read(f) for f in files if f.endswith(EXT) and os.path.isfile(os.path.join(REPO, f))
              and os.path.getsize(os.path.join(REPO, f)) < 3_000_000}
    for f in files:
        top, _, name = f.partition('/')
        if top not in CODE_DIRS or not f.endswith('.py') or '/' in name or name in ('__init__.py', '__main__.py'):
            continue
        mod = name[:-3]
        keys = [f, f'{top}.{mod}']
        local = [rf'from \.{mod}\b', rf'from \. import [^\n]*\b{mod}\b', rf'^\s*import {mod}\b', rf'from {mod} import']
        used = any(k in t for g, t in corpus.items() if g != f for k in keys) or \
            any(re.search(r, t, re.M) for g, t in corpus.items() if g != f and g.startswith(top + '/') for r in local)
        if not used:
            problems.append(f'shape: {f} is used by nothing and named nowhere (retire it, or put it on the map)')
    for f in files:
        if f.startswith('motion/src/') and f.endswith('.tsx'):
            stem = os.path.splitext(os.path.basename(f))[0]
            if not any(f"from './{stem}'" in t for g, t in corpus.items() if g.startswith('motion/src/') and g != f):
                problems.append(f'shape: {f} is imported by nothing (the Remotion root no longer uses it)')


def _sentences(text):
    t = re.sub(r'`[^`]*`', ' ', text)                     # code and paths are pointers, not prose
    t = re.sub(r'"[^"\n]{0,400}"|“[^”]{0,400}”', ' ', t)   # the user's words are quoted on purpose, as evidence
    t = re.sub(r'[*#|>_]', ' ', t); t = re.sub(r'\s+', ' ', t)
    for x in re.split(r'(?<=[.!?;:])\s|\s-\s|\s→\s|\s\d+\.\s', t):
        w = re.findall(r"[\w'’-]+", x.lower())
        if len(w) >= 14:
            yield ' '.join(w)


def check_duplicates(problems, files):
    """the same passage in two docs drifts apart: keep one home, link from the other (rule 9)"""
    seen = {}
    for f in _all_docs(files):
        if f in HISTORY or f == 'GUIDE.md' or f.startswith('handbook/') or not os.path.exists(os.path.join(REPO, f)):
            continue                                         # the guide and the handbook retell in plain words, on purpose
        for sen in set(_sentences(required(_read(f)))):
            seen.setdefault(sen, set()).add(f)
    for sen, where in sorted(seen.items()):
        if len(where) > 1:
            problems.append(f'shape: the same passage is in {" and ".join(sorted(where))} ("{sen[:70]}…"): keep it in one, point to it from the other')


def _norm(t):
    t = t.replace('**', '')
    t = re.sub(r'\*[^*\n]+\*', ' ', t)                     # italics are placeholders (*name*, *Night alert*)
    t = t.replace('…', ' ').replace('...', ' ').lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^\w/ ]+', ' ', t)).strip()


def check_guide(problems):
    """everything the user is meant to say, use or ask about is in their guide (GUIDE.md)"""
    gpath = os.path.join(REPO, 'GUIDE.md')
    if not os.path.exists(gpath):
        return problems.append('guide: GUIDE.md is missing')
    guide = open(gpath, encoding='utf-8').read(); g = ' ' + re.sub(r'\s+', ' ', _norm(guide)) + ' '
    sections = set(re.findall(r'^## (\d+)\.', guide, re.M))
    for d in sorted(os.listdir(os.path.join(REPO, '.claude', 'skills'))):
        f = os.path.join(REPO, '.claude', 'skills', d, 'SKILL.md')
        if d in INTERNAL_SKILLS or not os.path.exists(f):
            continue
        desc = re.search(r'^description:(.*)$', open(f, encoding='utf-8').read(), re.M)
        phrases = [x for x in re.findall(r'"([^"]{3,60})"', desc.group(1) if desc else '')]
        if not any(f' {_norm(x)} ' in g for x in phrases):
            problems.append(f'guide: the user has no way to ask for skill {d}: none of its phrases ({", ".join(phrases[:4])}) is in GUIDE.md')
    for doc in glob.glob(os.path.join(REPO, '*', 'README.md')) + glob.glob(os.path.join(REPO, 'docs', '*.md')):
        block = open(doc, encoding='utf-8').read().split('\n## Phrases', 1)
        if len(block) < 2:
            continue
        for ph in re.findall(r'^- \*\*(.+?)\*\*', block[1].split('\n## ', 1)[0], re.M):
            if f' {_norm(ph)} ' not in g:
                problems.append(f'guide: the phrase "{ph}" ({rel(doc)}) is not in GUIDE.md → phrases')
    try:
        from editor.studio_layout import LAYOUT
        for name, _, owner, *_ in LAYOUT:
            if owner == 'you' and name.lower() not in guide.lower():
                problems.append(f"guide: '{name}' is the user's own place in Drive but GUIDE.md never mentions it")
    except Exception:                                        # noqa: BLE001 (check_coupled reports a broken layout)
        pass
    prof = os.path.join(REPO, 'docs', 'user-profile.md')
    if os.path.exists(prof):
        for item in re.split(r'\n(?=- |#)', open(prof, encoding='utf-8').read()):
            m = re.search(r'\*\*([^*]+)\*\* \(asked (20\d\d-\d\d-\d\d)\)', item)
            if not m:
                continue
            refs = re.findall(r'GUIDE §(\d+)(?:, §(\d+))?', item)
            nums = {n for pair in refs for n in pair if n}
            if not nums:
                problems.append(f'guide: the user asked about "{m.group(1)}" ({m.group(2)}), and the profile does not say where '
                                'GUIDE.md answers it (add "GUIDE §N", and the answer to that section)')
            for n in sorted(nums - sections):
                problems.append(f'guide: "{m.group(1)}" points to GUIDE §{n}, which does not exist')
    if os.path.exists(prof):                                 # "(asked: GUIDE §8, "Speed")": the heading must be in that section
        for n, head in re.findall(r'\(asked: GUIDE §(\d+), "([^"]+)"\)', open(prof, encoding='utf-8').read()):
            sec = re.search(rf'^## {n}\.(.*?)(?=^## \d+\.|\Z)', guide, re.M | re.S)
            if not sec or _norm(head) not in _norm(sec.group(1)):
                problems.append(f'guide: the profile says GUIDE §{n} answers "{head}", and that section does not say it')
    # the other way round: every phrase the guide hands the user is one an agent's docs say what to do with (lesson 50)
    agent = ''
    for d in DOCS:
        r = d if not os.path.isabs(d) else rel(d)
        if r in HISTORY or r in ('GUIDE.md', 'docs/user-profile.md') or not os.path.exists(os.path.join(REPO, r)):
            continue
        t = _read(r)
        agent += ' ' + _norm(t if r.startswith('.claude/skills/') else required(t)) + ' '
    agent = re.sub(r'\s+', ' ', agent)
    table = guide.split('## 11.', 1)[-1].split('\n## ', 1)[0]
    for row in re.findall(r'^\| (\*\*.+?) \|', table, re.M):
        for ph in re.findall(r'\*\*(.+?)\*\*', row):
            key = _norm(re.sub(r'\([^)]*\)|—.*$', ' ', ph))
            if key and f' {key} ' not in agent:
                problems.append(f'guide: the phrase "{ph}" (GUIDE §11) is in no agent doc or skill: say there what an agent does with it')


def shape(files=None):
    """the numbers a deep review logs: is the brain growing in the right places?"""
    files = files or tracked()
    agents_read = ['AGENTS.md', 'CLAUDE.md', 'docs/user-profile.md', 'docs/workflow.md']
    biggest = lambda pat: max((required(_read(f)).count('\n') for f in files if fnmatch.fnmatch(f, pat)), default=0)
    start = sum(required(_read(f)).count('\n') for f in agents_read if f in files) + biggest('channels/*/bible.md') + biggest('projects/*/README.md')
    cat = json.load(open(os.path.join(REPO, 'library', 'catalog.json'), encoding='utf-8'))
    st = {}
    for e in cat:
        st[e.get('status')] = st.get(e.get('status'), 0) + 1
    mods = [f for f in files if f.split('/')[0] in CODE_DIRS and f.endswith('.py') and not f.endswith(('__init__.py', '__main__.py'))]
    return dict(session_start_reading=start, docs=len(_all_docs(files)), history_docs=len(HISTORY), modules=len(mods),
                skills=len(glob.glob(os.path.join(REPO, '.claude', 'skills', '*', 'SKILL.md'))), library=st,
                borrowed=len(glob.glob(os.path.join(REPO, 'library', 'skills', '*', 'PROVENANCE.json'))),
                code_lines=sum(_read(f).count('\n') for f in mods))


def run(quick=False, fix=False):
    problems = []; files = tracked()
    check_paths(problems); check_commands(problems); check_docstrings(problems, files); check_json(problems, files); check_skills(problems, fix)
    check_stale(problems, quick); check_privacy(problems, files); check_code(problems, files); check_one_asker(problems, files)
    check_render_loops(problems, files); check_brain(problems, quick); check_lessons(problems); check_handbook(problems); check_outside_facts(problems); check_tells(problems); check_stale_checkout(problems); check_project_order(problems); check_reference_studies(problems); check_scout_intents(problems); check_direction_retrieval(problems); check_loop_data(problems); check_library(problems)
    check_borrowed(problems); check_coupled(problems)
    check_budget(problems, files); check_orphans(problems, files); check_duplicates(problems, files); check_guide(problems)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor selftest')
    ap.add_argument('--quick', action='store_true'); ap.add_argument('--fix', action='store_true')
    ap.add_argument('--shape', action='store_true')
    a = ap.parse_args(argv)
    if a.shape:
        return print(json.dumps(shape(), indent=1)) or 0
    probs = run(a.quick, a.fix)
    for p in probs:
        print('  ✗', p)
    print(f"selftest: {'all clear' if not probs else str(len(probs)) + ' problem(s)'} "
          f"({'quick' if a.quick else 'full'}; docs/health.md says what each one means)")
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())
