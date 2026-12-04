"""Environment doctor and project status: what is ready, what is missing, how to provide it, where work stopped.

  python -m editor doctor [--online]   tools, python packages, models, credentials (never printed), what each stage can do
  python -m editor status              every project: channel, stage, next step, desks

Credentials come from the environment or a local `.env` file at the repo root (git-ignored, KEY=value lines). In a
Claude cloud session an API key can instead be stored as a network secret for its host (the proxy injects it); the
`--online` probe sees that case too. Docs: docs/environment.md.
"""
import glob, importlib, importlib.util, json, os, re, shutil, subprocess, urllib.request
from . import REPO

CREDS = [  # (env var, what it unlocks, how to get it, online probe url or None)
    ('PEXELS_API_KEY', 'stock video + photos (Pexels API, free)', 'https://www.pexels.com/api/ → "Your API key"',
     'https://api.pexels.com/v1/search?query=test&per_page=1'),
    ('PIXABAY_API_KEY', 'stock video, photos, music, SFX (Pixabay API, free)', 'https://pixabay.com/api/docs/ (key shown when signed in)', None),
    ('FREESOUND_API_KEY', 'CC-licensed sound effects and ambiences (Freesound API)', 'https://freesound.org/apiv2/apply', None),
    ('ELEVENLABS_API_KEY', 'optional: generated music / SFX (paid plans allow sync to video)', 'https://elevenlabs.io → profile → API keys', None),
]
PY = ['numpy', 'scipy', 'soundfile', 'librosa', 'pyloudnorm', 'parselmouth', 'uroman', 'torch', 'torchaudio', 'PIL', 'cv2', 'pedalboard', 'transformers']


def load_env():
    """KEY=value lines from <repo>/.env into os.environ (existing variables win). Returns the keys loaded."""
    p = os.path.join(REPO, '.env'); keys = []
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1); k = k.strip()
                if k and k not in os.environ:
                    os.environ[k] = v.strip().strip('"').strip("'"); keys.append(k)
    return keys


def _run(cmd, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except Exception as e:  # missing binary, timeout
        return False, str(e)


def repo_visibility():
    """('public' | 'private' | 'internal', 'owner/name') of this repo on GitHub, read from GitHub; None where `gh` is missing,
    signed out or offline. No page states it (F-0032: the handbook said private and the repo was public): this does."""
    if not shutil.which('gh'):
        return None
    ok, url = _run(['git', '-C', REPO, 'remote', 'get-url', 'origin'])
    m = re.search(r'[:/]([^/:]+)/([^/]+?)(?:\.git)?/?$', url.strip()) if ok else None
    if not m:
        return None
    ok, out = _run(['gh', 'api', f'repos/{m[1]}/{m[2]}', '--jq', '.visibility'])
    return (out.strip(), f'{m[1]}/{m[2]}') if ok and out.strip() in ('public', 'private', 'internal') else None


def _public_ok():
    """the user said the repo may stay public (studio.json → github.public_ok), with the date they said it"""
    try:
        return (json.load(open(os.path.join(REPO, 'studio.json'), encoding='utf-8')).get('github') or {}).get('public_ok')
    except Exception:
        return None


def repo_line():
    """(ok, name, note) for the doctor's line about who can read the repo (it holds the user's scripts and notes;
    docs/health.md → repository settings), or None where GitHub cannot be asked"""
    v = repo_visibility()
    if not v:
        return None
    fine = v[0] != 'public' or bool(_public_ok())
    return (fine, f'GitHub repo {v[1]} is {v[0]}' + (' (your choice)' if v[0] == 'public' and fine else ''),
            '' if fine else 'anyone can read your scripts and notes: github.com → the repo → Settings → Change visibility → private, '
                            'or tell the assistant it may stay public (studio.json → github.public_ok: the date you said so)')


def _probe(url, key):
    req = urllib.request.Request(url, headers={'Authorization': key or 'proxy-injected', 'User-Agent': 'studio-doctor'})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


def _size(path):
    tot = 0
    for d, _, fs in os.walk(path):
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return tot


def cache(project=None, clean=False):
    """Report local working files per project; with clean, delete a project's .cache (regenerable: Drive downloads,
    previews, desk builds, marks). renders/ is never touched here: delete a render only after its Drive upload is listed."""
    for pd in sorted(glob.glob(os.path.join(REPO, 'projects', '*'))):
        name = os.path.basename(pd)
        if project and name != project:
            continue
        c, r = _size(os.path.join(pd, '.cache')), _size(os.path.join(pd, 'renders'))
        print(f'{name:20s} cache {c / 1e9:6.2f} GB   renders {r / 1e9:6.2f} GB')
        if clean and project == name and os.path.isdir(os.path.join(pd, '.cache')):
            shutil.rmtree(os.path.join(pd, '.cache')); print(f'  removed {name}/.cache ({c / 1e9:.2f} GB)')
    print(f'free: {shutil.disk_usage(REPO).free / 1e9:.0f} GB')


def machine():
    """where this runs: 'claude-cloud' (a fresh Claude Code container, the Studio bridge exists for it),
    'lightning-studio' (the user's Studio) or 'persistent' (the user's computer or any lasting machine)"""
    if os.environ.get('CCR_AGENT_PROXY_ENABLED') or os.path.isdir('/root/.ccr'):
        return 'claude-cloud'
    if any(k.startswith('LIGHTNING_CLOUD') for k in os.environ) or os.path.isdir('/teamspace/studios'):
        return 'lightning-studio'
    return 'persistent'


def is_claude():
    """Claude Code has the Artifact tools (claude.ai desks); other agents use the local desk"""
    return bool(os.environ.get('CLAUDECODE') or any(k.startswith('CLAUDE_CODE_') for k in os.environ))


def doctor(online=False):
    load_env(); have = {}
    line = lambda ok, name, note='': print(f"  {'ok  ' if ok else 'MISS'} {name}" + (f"  — {note}" if note else ''))
    where = machine(); claude = is_claude()
    print(f"== machine: {where}; agent: {'Claude Code' if claude else 'not Claude (Antigravity or another agent)'}"
          f"  (docs/environment.md → which machine am I on)")
    if where == 'claude-cloud':
        print('   fresh container: the Studio bridge, the Studio\'s Antigravity and the Colab sign-in copy apply here')
    else:
        print('   persistent machine: no bridge; sign in once per service; run everything here')
    print('== tools')
    for t, why in [('ffmpeg', 'every stage'), ('ffprobe', 'every stage'), ('git', 'the brain lives in git'),
                   ('node', 'picture stage (Remotion), desk checks'), ('gcloud', 'Google Drive access')]:
        have[t] = shutil.which(t) is not None
        line(have[t], t, '' if have[t] else why)
    ok, _ = _run(['node', '-e', "require('playwright')"]) if have['node'] else (False, '')
    have['playwright'] = ok; line(ok, 'playwright (node)', '' if ok else 'screenshots of pages and desk checks: npm i -g playwright')
    print('== python packages')
    miss = []
    for m in PY:
        try:
            importlib.import_module(m)
        except Exception:
            miss.append(m)
    have['py'] = not miss; line(not miss, 'voice + picture packages', 'missing: ' + ', '.join(miss) + ' → bash setup.sh' if miss else '')
    if where == 'claude-cloud':                          # the Studio is reached through Lightning's SDK from here
        ok = importlib.util.find_spec('lightning_sdk') is not None
        line(ok, 'lightning-sdk (the Studio)', '' if ok else 'bash setup.sh (pip install lightning-sdk)')
    print('== models and repo')
    mms = glob.glob(os.path.expanduser('~/.cache/torch/hub/checkpoints/*'))
    line(bool(mms), 'MMS aligner model', '' if mms else 'downloads by itself on the first `pacer align` (1.2 GB)')
    sk = os.path.isdir(os.path.join(REPO, '.agents', 'skills'))
    line(sk, '.agents/skills → .claude/skills', '' if sk else 'run bash setup.sh (other agents find the skills there)')
    for pj in sorted(glob.glob(os.path.join(REPO, 'projects', '*', 'picture'))):   # the picture kit per project (editor/kit.py)
        p = os.path.basename(os.path.dirname(pj)); c = os.path.join(os.path.dirname(pj), '.cache')
        kit = all(os.path.exists(os.path.join(c, f)) for f in ('fonts/Alexandria[wght].ttf', 'relief/HYP_HR_SR_OB_DR.tif',
                                                               'relief/NE1_HR_LC_SR_W_DR.tif'))
        line(kit, f'picture kit for {p} (fonts, borders, relief maps)', '' if kit else
             f'python -m editor kit {p} (public downloads, ~1 GB; Drive assets need the sign-in)')
    print('== disk (Drive is the store; this machine only holds the working set)')
    free = shutil.disk_usage(REPO).free / 1e9
    caches = sum(_size(d) for d in glob.glob(os.path.join(REPO, 'projects', '*', '.cache'))) / 1e9
    line(free > 20, f'{free:.0f} GB free, project caches {caches:.1f} GB',
         '' if free > 20 else 'low: `python -m editor cache --clean <p>` for finished steps (docs/environment.md → storage)')
    print('== credentials (values never shown)')
    drive = False
    if have['gcloud']:
        env = {k: v for k, v in os.environ.items() if k != 'CLOUDSDK_AUTH_ACCESS_TOKEN'}  # cloud placeholder quirk
        drive, _ = _run(['gcloud', 'auth', 'print-access-token'], env)
    have['drive'] = drive
    line(drive, 'Google Drive (gcloud sign-in)', '' if drive else 'sign in once per machine: docs/environment.md → Google Drive')
    if drive:
        try:                                # the Studio folder against its generated READ ME (editor/studio_layout.py)
            from . import studio_layout as SL
            extra, missing = SL.check()
            line(not extra and not missing, 'Studio folder matches its READ ME',
                 '' if not extra and not missing else f"not described: {extra or '—'}; missing: {missing or '—'} → add to editor/studio_layout.py, then python -m editor.studio_layout write")
        except Exception as e:              # noqa: BLE001
            line(False, 'Studio folder vs READ ME', str(e)[:100])
    try:                                    # the user's own OAuth client: their own Drive quota (pacer/drive_auth.py)
        import sys as _s; _s.path.insert(0, REPO)
        from pacer import drive_auth
        own = os.path.exists(drive_auth.TOKEN)
        line(own, 'Drive on your own client (own quota)', '' if own else 'not yet: docs/environment.md → Google Drive → own client')
    except Exception:                       # noqa: BLE001
        pass
    # Colab GPUs (google-colab-cli): signed in when `colab usage` answers; also stop machines left running (they cost units idle)
    try:
        from . import colab_gpu as CG
        if CG.installed():
            ok, out = _run(['colab', 'usage'], CG.env())
            if not (ok and 'balance' in out.lower()) and where == 'claude-cloud' and CG.file_keyring() and not CG.KEYRING.exists():
                try:                                   # a new Claude cloud container: the sign-in is kept on the Studio
                    CG.load_token(); ok, out = _run(['colab', 'usage'], CG.env())
                except Exception as e:
                    print('  (no Colab sign-in restored from the Studio:', str(e)[:100] + ')')
            have['colab'] = ok and 'balance' in out.lower()
            bal = next((l.strip() for l in out.splitlines() if 'balance' in l.lower()), '')
            live = CG.sessions() if have['colab'] else []
            mine = [n for n in live if CG.mine(n)]; other = [n for n in live if n not in mine]
            run_note = (f'; RUNNING from this chat: {mine} → python -m editor.colab_gpu sweep' if mine else '') + \
                       (f'; running, started elsewhere (another chat or the user; leave them): {other}' if other else '')
            line(have['colab'], 'Colab GPUs (colab CLI)', (bal + run_note) if have['colab']
                 else 'sign in: python -m editor ready (it gives the link; docs/environment.md → Colab)')
            n = CG.strays() if have['colab'] else 0
            if n:                                  # never stopped blindly: it may be the user's own notebook
                line(False, f'{n} Colab machine(s) running with no name here', "the user's own notebook, or one a crashed "
                     'build lost: ask the user to check colab.research.google.com → Runtime → Manage sessions')
        else:
            have['colab'] = False; line(False, 'Colab GPUs (colab CLI)', 'bash setup.sh installs it')
    except Exception as e:
        have['colab'] = False; line(False, 'Colab GPUs (colab CLI)', str(e)[:120])
    for k, what, how, url in CREDS:
        v = os.environ.get(k); st = None
        if online and url:
            st = _probe(url, v)
        ok = bool(v) or st == 200
        have[k] = ok
        note = what if ok else f'{what}. Get it: {how}; put {k}=... in .env (or a network secret for its host in a cloud session)'
        if st is not None:
            note += f' [online probe: HTTP {st}]'
        line(ok, k, note)
    print('== services (tools that run in the background)')
    try:                                    # the inbox scout (docs/environment.md → the inbox scout)
        from . import scout as SC
        if where == 'claude-cloud':
            st = SC.check_studio(); line(st == 'current', 'inbox scout on the Studio: ' + st)
        else:
            up = SC.running()
            line(up, 'inbox scout', 'running on port 8770' if up else
                 ('python -m editor.scout install (it then starts with the Studio)' if where == 'lightning-studio'
                  else 'start it when wanted: python -m editor.scout serve --host 127.0.0.1 --no-key, then open http://localhost:8770'))
    except Exception as e:                  # noqa: BLE001
        line(False, 'inbox scout', str(e)[:100])
    print('== what this machine can do now')
    stages = [
        ('voice stage (re-pace, clean, treat, check)', have['ffmpeg'] and have['py']),
        ('  … fetch takes / deliver to Drive', have['drive']),
        ('picture stage: code-made graphics, maps, type (Remotion)', have['ffmpeg'] and have['node']),
        ('  … stock footage and photos', have['PEXELS_API_KEY'] or have['PIXABAY_API_KEY']),
        ('  … public-domain / CC archives (Wikimedia, Internet Archive, NASA, LoC)', True),
        ('sound: CC sound effects', have['FREESOUND_API_KEY'] or have['PIXABAY_API_KEY']),
        ('GPU renders and open models on Colab (editor/colab_gpu.py)', have['colab']),
        ('review desks: ' + ('claude.ai artifacts' if claude else 'local, python -m editor desk serve <p> (docs/desks.md)'), True),
    ]
    if where == 'claude-cloud':
        stages.append(('score renders: on the Studio (libraries there; docs/sound/scoring-in-code.md)', True))
    else:
        try:
            import io, contextlib
            from score import libs as SL
            with contextlib.redirect_stdout(io.StringIO()):
                ok = SL.check()
        except Exception:
            ok = False
        stages.append(('score renders here' + ('' if ok else ' — install the libraries once: python -m score.libs'), ok))
    for name, ok in stages:
        line(ok, name)
    try:                                    # the brain pushes itself into every message (editor/brain.py; lessons 57, 64, 70-72)
        from . import brain
        bp = brain.check(run=False)
        line(not bp, 'the brain loads itself (hooks: Claude Code, Antigravity)', '' if not bp else bp[0][:110])
    except Exception as e:                  # noqa: BLE001
        line(False, 'the brain loads itself', str(e)[:100])
    try:                                    # who can read the repo (F-0032, F-0033)
        rl = repo_line()
        if rl:
            line(*rl)
    except Exception:                       # noqa: BLE001  (a look at GitHub never breaks the doctor)
        pass
    try:                                    # repo health: stale docs, broken paths, skills link, privacy (docs/health.md)
        from . import selftest
        probs = selftest.run(quick=True)
        line(not probs, 'repo health (selftest --quick)', '' if not probs else f'{len(probs)} problem(s) → python -m editor selftest')
    except Exception as e:                  # noqa: BLE001
        line(False, 'repo health', str(e)[:100])
    print('\nNext: ask the user only for what the current task needs (docs/environment.md). Then `python -m editor status`.')


def deep_review_due(days_due=21, rounds_due=5):
    """days and review rounds since the last deep review (the last dated heading of docs/health.md → audit log)"""
    import datetime, re, subprocess
    txt = open(os.path.join(REPO, 'docs', 'health.md'), encoding='utf-8').read()
    log = txt.split('## Audit log', 1)[-1]
    dates = re.findall(r'^### (20\d\d-\d\d-\d\d)', log, re.M)
    if not dates:
        return 'deep review: none recorded yet → skill deep-review'
    last = max(dates); days = (datetime.date.today() - datetime.date.fromisoformat(last)).days
    rounds = 0
    try:
        out = subprocess.run(['git', '-C', REPO, 'log', '--diff-filter=A', '--name-only', '--format=%cs', f'--since={last}T23:59:59',
                              '--', 'projects/*/rounds/*notes_r*.json', 'projects/*/rounds/video/notes_r*.json'], capture_output=True, text=True).stdout
        rounds = len({l for l in out.splitlines() if l.endswith('.json')})
    except Exception:
        pass
    due = days >= days_due or rounds >= rounds_due
    return (f'deep review: last {last} ({days} days, {rounds} review round(s) since)'
            + ('  → due: open a fresh session at the highest reasoning level and ask for the deep review' if due else ''))


def status():
    rows = []
    for pj in sorted(glob.glob(os.path.join(REPO, 'projects', '*', 'project.json'))):
        m = json.load(open(pj, encoding='utf-8')); st = m.get('status', {})
        name = os.path.basename(os.path.dirname(pj))
        desks = {k: v.get('url') for k, v in (m.get('desks') or {}).items()}
        if not desks and m.get('review_desk', {}).get('url'):
            desks = {'desk': m['review_desk']['url']}
        rows.append((st.get('updated', ''), name, m, st, desks))
    from editor import claims
    for upd, name, m, st, desks in sorted(rows, key=lambda r: claims.rank(r[0], r[1]), reverse=True):
        title = m.get('title_latin') or m.get('title') or name
        print(f"■ {name}  ({title})  channel: {m.get('channel') or '—'}  updated: {upd or '—'}")
        print(f"   stage: {st.get('stage', '—')}")
        print(f"   next:  {st.get('next', '—')}")
        for k, u in desks.items():
            print(f"   {k}: {u}")
    try:                                    # the deep review rhythm (docs/health.md → deep reviews)
        print('■ ' + deep_review_due())
    except Exception:                       # noqa: BLE001
        pass
    try:                                    # practice drills (practice/README.md)
        from .practice import summary
        sm = summary()
        print(f"■ practice: {sm or 'no drills yet'}  →  python -m editor practice list" if sm else
              "■ practice: no drills yet (the user names a technique to learn: skill practice)")
    except Exception:                       # noqa: BLE001
        pass
    try:                                    # are we getting faster? (docs/improve.md → the scoreboard)
        from .improve import headline
        h = headline()
        if h:
            print('■ ' + h)
    except Exception:                       # noqa: BLE001
        pass
    try:                                    # the improvement loop (docs/improve.md): what is worth trying next
        from .improve import items, value, OPEN
        op = sorted([b for b in items() if b.get('status') in OPEN], key=lambda b: (b.get('status') != 'trying', -value(b)))
        if op:
            print(f"■ improve: {len(op)} open item(s); top: " + ', '.join(b['id'] for b in op[:3])
                  + "  →  python -m editor improve --for <task>")
    except Exception:                       # noqa: BLE001
        pass
