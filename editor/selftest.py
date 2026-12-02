"""Repo health: catch rot before it misleads the next agent (docs/health.md).

    python -m editor selftest [--quick] [--fix]

Finds what a fresh agent (Claude, Antigravity, anyone) would trip on:
- **Paths**: a path named in the docs or skills that does not exist.
- **Commands**: an `editor`, `score` or `pacer` command named in the docs that the code does not have.
- **Data**: a JSON file that does not parse; a backlog item missing its fields.
- **Skills**: a skill without its name or description; the `.agents/skills` link broken (a Windows checkout turns it
  into a text file) or drifted from `.claude/skills`.
- **Staleness**: the `AGENTS.md` current state older than a project's checkpoint; a channel bible not touched since
  that channel's round notes were saved (this is how the bible fell two rounds behind in December 2026).
- **Privacy**: tokens, keys, emails or the signed-in account's email in tracked files; media in git.
- **Code**: every tracked Python file compiles.
`--quick` skips the slower checks (the full staleness history). `--fix` repairs what is safe to repair: the skills link.
The doctor runs the quick version on every session start.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = (['AGENTS.md', 'README.md', 'CLAUDE.md', 'GUIDE.md'] + sorted(glob.glob(os.path.join(REPO, 'docs', '**', '*.md'), recursive=True))
        + sorted(glob.glob(os.path.join(REPO, '.claude', 'skills', '*', 'SKILL.md'))) + sorted(glob.glob(os.path.join(REPO, '*', 'README.md')))
        + sorted(glob.glob(os.path.join(REPO, 'channels', '*', '*.md'))))
EXT = ('.md', '.py', '.json', '.jsonl', '.tsx', '.ts', '.html', '.sh', '.js', '.txt')
SKIP_PREFIX = ('Studio/', 'YouTube Research/', 'output/', 'versions/', 'inbox/', 'http', '~', '/', '-', '.cache', 'gs://',
               'channels/<', 'music/BRIEF')
PATTERN = re.compile(r'[<>{}*$…|]|\.\.\.|\b[rv][KN]\b|_[rv]?[KN]\b|[rv][KN]\.|roundK|_vN|vN\b|\bN\b|yyyy')
SECRET = re.compile(r'ya29\.[0-9A-Za-z_-]{20}|AIza[0-9A-Za-z_-]{30}|sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY'
                    r'|"refresh_token"\s*:\s*"1//|xox[bpa]-[0-9A-Za-z-]{10,}|ghp_[0-9A-Za-z]{30,}')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@(?:gmail|googlemail|outlook|hotmail|yahoo|icloud|proton(?:mail)?)\.[a-z]{2,}', re.I)
MEDIA = re.compile(r'\.(mp4|mov|mkv|webm|wav|mp3|flac|m4a|aif+|png|jpe?g|webp|gif|tif+|exr|npy|tar|zip|7z)$', re.I)


def tracked():
    try:
        out = subprocess.run(['git', '-C', REPO, 'ls-files'], capture_output=True, text=True, check=True).stdout
        return [l for l in out.splitlines() if l]
    except Exception:
        return []


def rel(p):
    return os.path.relpath(p, REPO)


HISTORY = {'docs/lessons.md', 'docs/sound/score-attempts-2026.md', 'docs/voice/session-package.md'}   # records of the past or of a format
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
        text = open(doc, encoding='utf-8').read(); bases = _bases(doc)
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
            if not any(os.path.exists(os.path.join(b, t).rstrip('/')) or glob.glob(os.path.join(b, t)) for b in bases):
                problems.append(f'path: `{t}` named in {rel(doc)} does not exist')


def cli_commands():
    src = open(os.path.join(REPO, 'editor', '__main__.py'), encoding='utf-8').read()
    m = re.search(r"choices=\[([^\]]*)\]", src)
    cmds = set(re.findall(r"'([a-z-]+)'", m.group(1))) if m else set()
    return cmds | {'desk', 'practice', 'selftest', 'checklist'}


def check_commands(problems):
    cmds = cli_commands()
    pacer_src = ''
    for f in glob.glob(os.path.join(REPO, 'pacer', '__main__.py')) + glob.glob(os.path.join(REPO, 'pacer', 'cli.py')):
        pacer_src += open(f, encoding='utf-8').read()
    for doc in DOCS:
        doc = doc if os.path.isabs(doc) else os.path.join(REPO, doc)
        if not os.path.exists(doc) or rel(doc) in HISTORY:
            continue
        text = open(doc, encoding='utf-8').read()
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
        for d in {i for i in ids if ids.count(i) > 1}:
            problems.append(f'backlog: id {d} is used twice')


def check_skills(problems, fix=False):
    src = os.path.join(REPO, '.claude', 'skills'); link = os.path.join(REPO, '.agents', 'skills')
    names = sorted(os.listdir(src)) if os.path.isdir(src) else []
    for n in names:
        f = os.path.join(src, n, 'SKILL.md')
        if not os.path.exists(f):
            problems.append(f'skill: {n} has no SKILL.md'); continue
        head = open(f, encoding='utf-8').read().split('---')
        if len(head) < 3 or 'name:' not in head[1] or 'description:' not in head[1]:
            problems.append(f'skill: {n}/SKILL.md lacks its name/description header'); continue
        m = re.search(r'^name:\s*(\S+)', head[1], re.M)
        if m and m.group(1) != n:                     # agents call a skill by its name: it must match the folder
            problems.append(f'skill: {n}/SKILL.md is named {m.group(1)!r} (must be {n!r})')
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
    agents = open(os.path.join(REPO, 'AGENTS.md'), encoding='utf-8').read()
    m = re.search(r'## Current state \((20\d\d-\d\d-\d\d)\)', agents)
    cur = m.group(1) if m else ''
    for pj in glob.glob(os.path.join(REPO, 'projects', '*', 'project.json')):
        meta = json.load(open(pj, encoding='utf-8')); up = _date((meta.get('status') or {}).get('updated'))
        if up and cur and up > cur:
            problems.append(f"stale: AGENTS.md current state ({cur}) is older than {rel(os.path.dirname(pj))}'s checkpoint ({up})")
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


def check_library(problems):
    """catalog entries point at code that exists; every source that needs a key is one the doctor knows"""
    cat = os.path.join(REPO, 'library', 'catalog.json')
    for e in json.load(open(cat, encoding='utf-8')) if os.path.exists(cat) else []:
        if e.get('status') == 'retired':
            continue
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
    except Exception as e:                                # noqa: BLE001
        problems.append(f'coupled: could not read the Studio layout ({str(e)[:60]})')


def run(quick=False, fix=False):
    problems = []; files = tracked()
    check_paths(problems); check_commands(problems); check_json(problems, files); check_skills(problems, fix)
    check_stale(problems, quick); check_privacy(problems, files); check_code(problems, files); check_library(problems)
    check_coupled(problems)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor selftest')
    ap.add_argument('--quick', action='store_true'); ap.add_argument('--fix', action='store_true')
    a = ap.parse_args(argv)
    probs = run(a.quick, a.fix)
    for p in probs:
        print('  ✗', p)
    print(f"selftest: {'all clear' if not probs else str(len(probs)) + ' problem(s)'} "
          f"({'quick' if a.quick else 'full'}; docs/health.md says what each one means)")
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())
