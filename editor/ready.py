"""Is this machine ready for the project's next step? The first command of every working chat.

    python -m editor ready [<project>]                  # checks; starts the missing sign-ins and prints their links
    python -m editor ready <project> --code drive=<code>   # the code the user pasted for Google Drive
    python -m editor ready <project> --code colab=<code>   # ... for Google Colab

Why (2026-12-03, lesson 57): a new Claude cloud chat starts on a fresh machine without the Google sign-ins. One chat
waited to ask until a build needed them, then built a round from a compressed desk copy instead, and later lost 11
minutes to sign-ins in the middle of the work. The user: "you should always make sure everything is ready for me".
So the agent runs this first and gives the user every link it prints in its first reply, before reading notes or
building anything; the work it can do meanwhile (reading notes, planning) goes on while the user signs in.

What the next step needs comes from `projects/<p>/project.json → status.stage`: the picture, sound and mix stages need
Google Drive (the original footage, photos, voice) and Colab (the GPU builds); the voice stage needs Drive. With Drive
in, the project's working files are fetched in the background (`python -m editor kit <p>`) when any is missing.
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
    stage = ((json.load(open(REPO / 'projects' / p / 'project.json')).get('status') or {}).get('stage', '') if p else '')
    word = re.split(r'[:\s]', stage.strip().lower() + ' ')[0]
    if word in ('picture', 'sound', 'mix', 'score', 'final', 'delivery'):
        return ['drive', 'colab'], word
    return ['drive'], word or 'unknown'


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
}


def _paths(svc):
    return RUN / f'{svc}.fifo', RUN / f'{svc}.log', RUN / f'{svc}.pid'


def _alive(svc):
    try:
        os.kill(int(_paths(svc)[2].read_text()), 0); return True
    except Exception:
        return False


def start(svc):
    """start the sign-in in the background (once) and return its link"""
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
        m = re.search(r'https://accounts\.google\.com/\S+', log.read_text() if log.exists() else '')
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
    ok = drive_ok() if svc == 'drive' else colab_ok()
    if ok and svc == 'colab':
        try:                                             # keep a copy on the Studio for the next chats, when it is up
            from editor import colab_gpu as CG
            if studio_up():
                CG.save_token()
        except Exception:
            pass
    print(f'{svc}:', 'signed in' if ok else 'NOT signed in: ' + (log.read_text()[-300:] if log.exists() else ''))
    return ok


def studio_up():
    """the user's Studio running now (never woken here: waking takes minutes and costs credits)"""
    try:
        from editor import studio
        return 'Running' in studio.status()
    except Exception:
        return False


def kit_missing(p):
    """the project's working files that are not on this machine (fonts, maps, assets, the latest spec's files)"""
    pdir = REPO / 'projects' / p
    specs = sorted((pdir / 'picture').glob('minute_*.json'), key=lambda f: f.stat().st_mtime) if (pdir / 'picture').exists() else []
    if not specs:
        return []
    from editor.plates import _files
    return [f for f in sorted(set(_files(json.load(open(specs[-1]))))) if not (pdir / f).exists()]


def main(argv=None):
    ap = argparse.ArgumentParser(description='is this machine ready for the next step?')
    ap.add_argument('project', nargs='?'); ap.add_argument('--code', action='append', default=[],
                                                          help='drive=<code> or colab=<code>, as the user pasted it')
    a = ap.parse_args(argv)
    for c in a.code:
        svc, _, code = c.partition('=')
        if svc not in SIGNIN or not code:
            raise SystemExit('--code drive=<code> or --code colab=<code>')
        finish(svc, code)
    from editor import doctor
    where = doctor.machine(); p = _project(a.project); need, stage = needs(p)
    print(f'== ready? project {p or "(none)"}, stage {stage}, machine {where}: needs ' + ' + '.join(need))
    have = {'drive': drive_ok(), 'colab': colab_ok() if 'colab' in need else True}
    if not have['colab'] and have['drive'] and where == 'claude-cloud' and studio_up():
        try:                                             # the Studio keeps the Colab sign-in for cloud chats
            from editor import colab_gpu as CG
            CG.load_token(); have['colab'] = colab_ok()
        except Exception as e:
            print('  (the Studio had no usable Colab sign-in:', str(e)[:80] + ')')
    links = {}
    for svc in need:
        if have[svc]:
            print(f'  ok   {svc}')
            continue
        link = start(svc) if shutil.which(SIGNIN[svc][0]) or svc == 'colab' else None
        links[svc] = link
        print(f'  MISS {svc}: ' + (link or 'could not start its sign-in (bash setup.sh installs the tool)'))
    status = 0
    if links:
        status = 1
        print('\nGive the user every link above in ONE message, before reading notes or building anything:')
        print('  "Two quick sign-ins so this round is built from your Drive originals on Colab: open each link, approve,'
              ' and paste the code it shows here."' if len(links) > 1 else
              '  "One quick sign-in: open the link, approve, and paste the code it shows here."')
        print('Then: python -m editor ready ' + (p or '') + ' ' + ' '.join(f'--code {s}=<code>' for s in links))
        print('Until then: read the notes and plan; never build or publish a round without them (lesson 56).')
    elif p and 'colab' in need:
        miss = kit_missing(p)
        if miss:
            status = 2
            log = RUN / f'kit_{p}.log'; RUN.mkdir(parents=True, exist_ok=True)
            subprocess.Popen([sys.executable, '-m', 'editor', 'kit', p], cwd=str(REPO), stdout=open(log, 'w'),
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            print(f'  ...  {len(miss)} working file(s) missing here (e.g. {miss[0]}): fetching them from Drive now '
                  f'(python -m editor kit {p}; log {log})')
        else:
            print('  ok   the project\'s working files')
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
