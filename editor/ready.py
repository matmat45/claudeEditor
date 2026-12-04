"""Is this machine ready for the project's next step? The first command of every working chat.

    python -m editor ready [<project>]                  # checks; starts the missing sign-ins and prints their links
    python -m editor ready <project> --code drive=<code>   # the code the user pasted for Google Drive
    python -m editor ready <project> --code colab=<code>   # ... for Google Colab
    python -m editor ready <project> --code lightning=<code>   # ... for Lightning (the Studio, Claude cloud only)
    python -m editor ready <project> --studio              # waits for the Studio, checks its bridge and Antigravity

Why (2026-12-03, lesson 57): a new Claude cloud chat starts on a fresh machine without the Google sign-ins. One chat
waited to ask until a build needed them, then built a round from a compressed desk copy instead, and later lost 11
minutes to sign-ins in the middle of the work. The user: "you should always make sure everything is ready for me".
So the agent runs this first and gives the user every link it prints in its first reply, before reading notes or
building anything; the work it can do meanwhile (reading notes, planning) goes on while the user signs in.

What the next step needs comes from `projects/<p>/project.json → status.stage`: the picture, sound and mix stages need
Google Drive (the original footage, photos, voice) and Colab (the GPU builds); the voice stage needs Drive. With Drive
in, the project's working files are fetched in the background (`python -m editor kit <p>`) when any is missing.
In a Claude cloud chat the user's Lightning Studio is part of being ready (the user, 2026-12-03: blocked downloads,
Antigravity's models, score renders): Lightning's own sign-in is asked with the others, and a stopped Studio is started
in the background (about 3 min), so it is up when a step needs it; `--studio` then checks its bridge and the Antigravity
CLI on it (whose sign-in only the user can do, in a Studio terminal: `~/.local/bin/agy`, once).
On a persistent machine (Antigravity on the user's computer or the Studio) sign-ins last; on Windows, where this
cannot hold a sign-in open, it prints the command to run instead.
Exit code 0: ready; 1: something the user must do; 2: something this machine must still finish (the kit).
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
RUN = Path.home() / '.cache' / 'claude-ready'


def _project(p):
    if p:
        return p
    best = None                                          # the project touched last
    for f in (REPO / 'projects').glob('*/project.json'):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if f.parent.name == 'desk-test':
            continue
        u = (d.get('status') or {}).get('updated', '')
        if best is None or u > best[0]:
            best = (u, f.parent.name)
    return best[1] if best else None


def needs(p):
    """what the project's next step needs. Anything that is not plainly voice work needs Drive AND Colab (and, in a Claude
    cloud chat, the Studio): the stage text of a project in picture work begins "desk round 17", not "picture", and a
    word-list of first words let `ready` skip Colab and the Studio for it (found by the 2026-12-04 cold read)."""
    stage = ((json.load(open(REPO / 'projects' / p / 'project.json')).get('status') or {}).get('stage', '') if p else '')
    low = stage.strip().lower()
    word = re.split(r'[:\s]', low + ' ')[0]
    if low.startswith('done'):
        return [], 'done'
    if word in ('voice', 'intake', 'transcript', 'pacing', 'inventory') and not re.search(r'picture|score|sound|mix|desk round|video', low):
        return ['drive'], word
    return ['drive', 'colab'], word or 'unknown'


def drive_ok():
    try:
        from pacer import drive
        tok = drive.token()
        import urllib.request
        req = urllib.request.Request('https://www.googleapis.com/drive/v3/about?fields=kind',
                                     headers={'Authorization': 'Bearer ' + tok})
        return urllib.request.urlopen(req, timeout=30).status == 200
    except Exception:
        return False


def colab_ok():
    try:
        from editor import colab_gpu as CG
        return CG.installed() and CG.signed_in()
    except Exception:
        return False


# ---- a sign-in started here and finished later with the user's code (a fifo holds the waiting process's input) ----
SIGNIN = {
    'drive': ['gcloud', 'auth', 'login', '--enable-gdrive-access', '--no-launch-browser'],
    'colab': ['colab', 'usage'],
    'lightning': ['lightning', 'login', '--no-browser', '--no-keychain'],
}
BY_HAND = {   # where a sign-in cannot be held open here (Windows): what to run in a terminal on this machine
    'drive': 'gcloud auth login --enable-gdrive-access', 'colab': 'colab usage', 'lightning': 'lightning login'}


def _paths(svc):
    return RUN / f'{svc}.fifo', RUN / f'{svc}.log', RUN / f'{svc}.pid'


def _alive(svc):
    try:
        os.kill(int(_paths(svc)[2].read_text()), 0); return True
    except Exception:
        return False


def start(svc):
    """start the sign-in in the background (once) and return its link"""
    if os.name == 'nt':                                  # no fifo or bash on Windows: the command is run by hand
        return None
    RUN.mkdir(parents=True, exist_ok=True)
    fifo, log, pid = _paths(svc)
    if not _alive(svc):
        if fifo.exists():
            fifo.unlink()
        os.mkfifo(fifo)
        env = dict(os.environ)
        if svc == 'colab':
            from editor import colab_gpu as CG
            env = CG.env()
        # the shell keeps the fifo open for writing (fd 3), so the waiting command never reads an early end of input
        cmd = 'exec 3<>"$FIFO"; ' + ' '.join(SIGNIN[svc]) + ' < "$FIFO" > "$LOG" 2>&1'
        env.update(FIFO=str(fifo), LOG=str(log))
        pr = subprocess.Popen(['bash', '-c', cmd], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, start_new_session=True)
        pid.write_text(str(pr.pid))
    for _ in range(40):                                  # the link appears within a few seconds
        m = re.search(r'https://(?:accounts\.google\.com|platform\.lightning\.ai)/\S+', log.read_text() if log.exists() else '')
        if m:
            return m.group(0)
        time.sleep(0.5)
    return None


def finish(svc, code):
    fifo, log, _ = _paths(svc)
    if not _alive(svc):
        raise SystemExit(f'no {svc} sign-in is waiting: run `python -m editor ready` again for a new link')
    with open(fifo, 'w') as f:
        f.write(code.strip() + '\n')
    for _ in range(60):
        time.sleep(1)
        if not _alive(svc):
            break
    ok = {'drive': drive_ok, 'colab': colab_ok, 'lightning': lambda: studio_state() is not None}[svc]()
    if ok and svc == 'colab':
        try:                                             # keep a copy on the Studio for the next chats, when it is up
            from editor import colab_gpu as CG
            if studio_up():
                CG.save_token()
        except Exception:
            pass
    print(f'{svc}:', 'signed in' if ok else 'NOT signed in: ' + (log.read_text()[-300:] if log.exists() else ''))
    return ok


def studio_state():
    """the Studio's state through Lightning ('Running', 'Stopped', ...), or None without a Lightning sign-in here"""
    try:
        from editor import studio
        return str(studio.status())
    except Exception:
        return None


def studio_up():
    return 'Running' in (studio_state() or '')


def studio_wake():
    """start a stopped Studio in the background: up in about 3 min, when a step needs it (its own bridge starts with it)"""
    RUN.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([sys.executable, '-c', 'import sys; sys.path.insert(0, "."); from editor import studio; '
                      'studio.ensure(wait_bridge=False); print("started")'], cwd=str(REPO), stdout=open(RUN / 'studio.log', 'w'),
                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)


def studio_check():
    """wait for the Studio and its bridge (needs Drive), then ask the Antigravity CLI on it whether it is signed in"""
    from editor import studio, bridge
    studio.ensure(wait_bridge=True, timeout=600)
    r = bridge.run('~/.local/bin/agy models >/dev/null 2>&1 && echo AGY_OK || echo AGY_NO', timeout=240)
    agy = 'AGY_OK' in (r.get('out') or '')
    print('  ok   Studio and its bridge')
    print('  ok   Antigravity on the Studio' if agy else
          '  MISS Antigravity on the Studio: ask the user to open the Studio in the browser, a terminal there, and run '
          '~/.local/bin/agy once (its sign-in waits only 60 s, too short to pass through chat)')
    try:                                                 # the Studio's disk costs money while idle (editor/storage.py)
        from editor import storage
        if storage.auto_allowed():                       # the user's standing permission: the brain manages it
            storage.auto()
        else:
            res = storage.scan('studio')
            if res:
                auto = [r for r in res['rules'] if r['cls'] == 'auto']
                print(f"  ok   Studio disk: {res['used_gb']} GB used; {storage._mb(sum(r['ready_mb'] for r in auto))} rebuildable and old "
                      f"enough to go, {storage._mb(sum(r['mb'] for r in auto))} rebuildable in all (python -m editor storage --clean)")
    except Exception as e:                               # noqa: BLE001
        print('  (Studio disk not read:', str(e)[:60] + ')')
    return agy


def latest_specs(pdir):
    """the picture specs of the newest round (r17_s1.json ... r17_s10.json), else the newest minute_*.json"""
    d = pdir / 'picture'
    if not d.exists():
        return []
    rounds = {}
    for f in d.glob('r*_*.json'):
        m = re.match(r'r(\d+)_', f.name)
        if m:
            rounds.setdefault(int(m.group(1)), []).append(f)
    if rounds:
        return sorted(rounds[max(rounds)])
    mins = sorted(d.glob('minute_*.json'), key=lambda f: f.stat().st_mtime)
    return mins[-1:]


def kit_missing(p):
    """the project's working files that are not on this machine (fonts, maps, assets, the newest round's files)"""
    pdir = REPO / 'projects' / p
    specs = latest_specs(pdir)
    if not specs:
        return []
    from editor.plates import _files
    out = set()
    for sp in specs:
        try:
            out |= set(_files(json.load(open(sp))))
        except Exception:                                  # a spec in another format (an engine's own): not a plates spec
            continue
    return [f for f in sorted(out) if not (pdir / f).exists()]


def kit_can_make(p, f):
    """does the kit fetch or make this file? (fonts, borders, relief, textures, the assets listed in picture/assets.json)"""
    if f.startswith(('.cache/fonts/', '.cache/geo/', '.cache/relief/', '.cache/tex/', '.cache/voice/')):
        return True
    try:
        a = json.load(open(REPO / 'projects' / p / 'picture' / 'assets.json'))
        files = {it.get('file') for it in (a.get('assets', []) if isinstance(a, dict) else a) if isinstance(it, dict)}
    except Exception:
        return True
    return f in files or f.replace('.cache/', '', 1) in files


def stamp(code, project=None):
    """what the brain's hooks read: has `ready` run on this machine, and did it finish (None while it runs)?"""
    try:
        RUN.mkdir(parents=True, exist_ok=True)
        (RUN / 'last.json').write_text(json.dumps({'time': time.time(), 'code': code, 'project': project}))
    except OSError:
        pass


def main(argv=None):
    stamp(None)                                          # the hooks stop asking for it once it has run (editor/brain.py)
    code = _main(argv)
    stamp(code)
    return code


def _main(argv=None):
    ap = argparse.ArgumentParser(description='is this machine ready for the next step?')
    ap.add_argument('project', nargs='?'); ap.add_argument('--code', action='append', default=[],
                                                          help='drive=, colab= or lightning=<code>, as the user pasted it')
    ap.add_argument('--studio', action='store_true', help='wait for the Studio; check its bridge and Antigravity')
    ap.add_argument('--brain', action='store_true', help='work on the brain itself (a deep review, a fix), not on a project: Drive only, no claim, no kit')
    ap.add_argument('--take-over', action='store_true', help='hold the project although another agent\'s claim looks live (the user said so)')
    a = ap.parse_args(argv)
    for c in a.code:
        svc, _, code = c.partition('=')
        if svc not in SIGNIN or not code:
            raise SystemExit('--code drive=<code>, colab=<code> or lightning=<code>')
        finish(svc, code)
    if a.studio:
        return 0 if studio_check() else 1
    from editor import doctor
    where = doctor.machine(); p = None if a.brain else _project(a.project); need, stage = needs(p)
    if a.brain:
        need, stage = ['drive'], 'the brain itself'      # a deep review or a fix: no project, so no claim and no kit
    if where == 'claude-cloud' and 'colab' in need:      # picture, sound, mix: the Studio too (Claude cloud only)
        need = need + ['lightning']
    print(f'== ready? project {p or "(none)"}, stage {stage}, machine {where}: needs ' + ' + '.join(need))
    have = {'drive': drive_ok(), 'colab': colab_ok() if 'colab' in need else True,
            'lightning': studio_state() is not None if 'lightning' in need else True}
    if not have['colab'] and have['drive'] and where == 'claude-cloud' and studio_up():
        try:                                             # the Studio keeps the Colab sign-in for cloud chats
            from editor import colab_gpu as CG
            CG.load_token(); have['colab'] = colab_ok()
        except Exception as e:
            print('  (the Studio had no usable Colab sign-in:', str(e)[:80] + ')')
    if have['drive'] and p:                              # one agent per project (editor/claims.py): ready takes the claim
        from editor import claims
        try:
            if not a.project and not a.take_over:
                p2 = claims.pick(p)
                if p2 != p:
                    print(f'  note: {p} is held by another agent right now; continuing with {p2}')
                    return _main([p2])
            ok, others = claims.take(p, force=a.take_over)
            if not ok:
                print('  !!   ' + claims.message(p, others))
                return 3
            print(f'  ok   holding {p} (claim in its Drive folder; other agents are told)')
        except Exception as e:                           # noqa: BLE001
            print(f'  (claims unknown: {str(e)[:70]})')
    links = {}
    for svc in need:
        if have[svc]:
            print(f'  ok   {svc}')
            continue
        link = start(svc) if shutil.which(SIGNIN[svc][0]) or svc == 'colab' else None
        links[svc] = link
        print(f'  MISS {svc}: ' + (link or (f'run in a terminal here: {BY_HAND[svc]}' if os.name == 'nt' else
                                            'could not start its sign-in (bash setup.sh installs the tool)')))
    status = 0
    if links:
        status = 1
        print('\nGive the user every link above in ONE message, before reading notes or building anything:')
        print(f'  "{len(links)} quick sign-ins so this round is built from your Drive originals on Colab'
              + (' (and your Studio is ready)' if 'lightning' in links else '') + ': open each link, approve, and paste'
              ' the code it shows here."' if len(links) > 1 else
              '  "One quick sign-in: open the link, approve, and paste the code it shows here."')
        print('Then: python -m editor ready ' + (p or '') + ' ' + ' '.join(f'--code {s}=<code>' for s in links))
        print('Until then: read the notes and plan; never build or publish a round without them (lesson 56).')
    if have.get('lightning') and 'lightning' in need:
        st = studio_state() or ''
        if 'Running' in st:
            print('  ok   Studio running (python -m editor ready --studio checks its Antigravity sign-in)')
            try:
                from editor import storage
                storage.auto()                           # standing permission: tidy the Studio while it is awake
            except Exception:                            # noqa: BLE001
                pass
        else:
            studio_wake()
            print(f'  ...  Studio {st.lower() or "not running"}: starting it in the background (about 3 min); '
                  '`python -m editor ready --studio` checks it and its Antigravity sign-in once Drive is in')
    if not links and p and 'colab' in need:
        miss = kit_missing(p)
        fetch = [f for f in miss if kit_can_make(p, f)]
        made = [f for f in miss if f not in fetch]
        if fetch:
            status = 2
            log = RUN / f'kit_{p}.log'; RUN.mkdir(parents=True, exist_ok=True)
            subprocess.Popen([sys.executable, '-m', 'editor', 'kit', p], cwd=str(REPO), stdout=open(log, 'w'),
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            print(f'  ...  {len(fetch)} working file(s) missing here (e.g. {fetch[0]}): fetching them from Drive now '
                  f'(python -m editor kit {p}; log {log})')
        else:
            print('  ok   the project\'s working files (the kit has nothing to fetch)')
        if made:
            print(f'  note {len(made)} file(s) the newest round names are made by earlier steps and exist only where they '
                  f'were made (e.g. {made[0]}): rebuild them with the round\'s own engine; the kit cannot fetch them')
    if status == 0:
        try:
            from editor import colab_gpu as CG
            n = CG.strays() if 'colab' in need else 0
            if n:
                print(f'  note {n} Colab machine(s) running without a name here: the user\'s own notebook, or one a '
                      'crashed build left; the doctor says how to check')
        except Exception:
            pass
        print('READY')
    return status


if __name__ == '__main__':
    sys.exit(main())
