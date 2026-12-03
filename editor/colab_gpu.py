"""Colab GPUs for the heavy steps, through Google's official Colab CLI (`colab`, google-colab-cli, Apache-2.0).

The user (2026-12-01): "utilize what we have to the fullest, for a fast workflow, l4 might be ideal ... make sure when you
finish a job ... to shut it down, because it consumes compute units when idle ... you can run up to 3 instances at once
... a certain gpu might not be available, but you need to keep trying if waiting for it is worth it more than taking the
lesser available one."

Rules built in:
- Every machine is stopped when its job ends, also when the job fails (`with gpu(...)`); `sweep` stops strays.
  Build machines (policies draft and render) stay warm for WARM_S (5 min) after a job so the next build in a fix-and-
  rebuild loop reuses them (the user agreed 2026-12-02: "yes"; a T4 warm window costs about 0.1 units). Two guards stop
  them: a detached reaper here (`reap`), and a watchdog on the machine itself that releases it (runtime.unassign) when
  its lease is older than WARM_S + 60 s, so a vanished container can never leave a machine burning units.
- At most 3 machines at once (Colab's limit); a new request waits for a free slot.
- GPU choice per job: a preference list and how long the first choice is worth waiting for (POLICIES), then the next.
- Sign-in: on a server or container `colab` keeps its token in a file keyring (file_keyring()); Claude cloud sessions
  keep a copy on the user's Studio (`save-token` once, `load-token` at session start: the doctor does it). A persistent
  machine (the Studio, the user's computer with Antigravity) signs in once and keeps it.
- Drive on a Colab machine: `run_job(..., drive=True)` (colab/drive_io.py), no sign-in link.

    python -m editor.colab_gpu usage | sessions | sweep | warm | probe [--gpu L4] | save-token | load-token
"""
import argparse, contextlib, fcntl, json, os, shutil, subprocess, sys, tarfile, time, uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MAX_SESSIONS = 3
# (gpu, minutes worth waiting for it before trying the next). Measured 2026-12-01 on the 15 s Ma-Indar test at 540p:
# L4 ready in 44 s, GPU work 8.9 s, 2.33 units/h; T4 ready in 4 s, GPU work 11.5 s; one L4 request hung 3 min and
# came back "Service Unavailable". The finish is light work: a T4 is as good, so drafts and finishes don't wait for an L4.
# Open-source models (depth, relighting, video models) need memory and speed: there an L4 is worth waiting for.
POLICIES = {
    'draft': [('T4', 3), ('L4', 2), ('A100', 1)],
    'render': [('T4', 3), ('L4', 3), ('A100', 2)],
    'model': [('L4', 10), ('A100', 5), ('T4', 5)],
}


WARM_S = int(os.environ.get('CLAUDE_COLAB_WARM_S', 300))   # idle seconds a build machine waits for the next build
WARM_POLICIES = ('draft', 'render')  # model jobs (L4/A100, dearer) stop at once
WARM_FILE = Path.home() / '.cache' / 'claude-colab' / 'warm.json'
# runs inside the machine's kernel (threads persist between `colab exec` calls; tested 2026-12-02: the machine released
# itself, usage fell to 0.00/h). A job marks /content/.busy while it runs and touches /content/.lease when it ends.
WATCHDOG = '''
import os, threading, time
def _claude_watchdog(grace):
    from google.colab import runtime
    while True:
        time.sleep(20)
        try:                         # a job marked busy is left alone, unless it has hung for 45 min
            if time.time() - os.path.getmtime('/content/.busy') < 2700:
                continue
        except OSError:
            pass
        try:
            last = os.path.getmtime('/content/.lease')
        except OSError:
            last = _CLAUDE_WD_START
        if time.time() - last > grace:
            print('watchdog: idle, releasing the machine', flush=True); runtime.unassign(); return
if not globals().get('_CLAUDE_WD'):
    _CLAUDE_WD_START = time.time(); open('/content/.lease', 'w').write('start')
    _CLAUDE_WD = threading.Thread(target=_claude_watchdog, args=(%d,), daemon=True); _CLAUDE_WD.start()
else:
    open('/content/.lease', 'w').write('touch')
print('WATCHDOG_OK', flush=True)
''' % (WARM_S + 60)


def file_keyring():
    """containers and servers have no desktop keyring: `colab` then keeps its token in a file (keyrings.alt). A desktop
    (macOS, or Linux with a session bus, e.g. the user's own machine running Antigravity) uses its own keyring."""
    if 'PYTHON_KEYRING_BACKEND' in os.environ:
        return os.environ['PYTHON_KEYRING_BACKEND'].endswith('PlaintextKeyring')
    return sys.platform.startswith('linux') and not os.environ.get('DBUS_SESSION_BUS_ADDRESS')


def env():
    e = dict(os.environ)
    e['PATH'] = str(Path.home() / '.local/bin') + os.pathsep + e.get('PATH', '')
    if file_keyring():
        e.setdefault('PYTHON_KEYRING_BACKEND', 'keyrings.alt.file.PlaintextKeyring')
    return e


def signed_in():
    try:
        return 'balance' in colab('usage', check=False, quiet=True, timeout=60).lower()
    except Exception:
        return False


# ---- the sign-in kept on the user's Studio, for Claude cloud sessions (each starts on a fresh machine) ----
# A persistent machine (the Studio itself, the user's computer with Antigravity) just signs in once and keeps it.
KEYRING = Path.home() / '.local/share/python_keyring/keyring_pass.cfg'
STUDIO_COPY = '~/.config/claude-colab/keyring_pass.cfg'


def save_token():
    """copy this machine's Colab sign-in to the Studio (through the user's Drive; the transfer copy is deleted)"""
    from . import bridge
    from pacer import drive
    if not KEYRING.exists():
        raise SystemExit('no file-keyring sign-in here to save')
    F = bridge.folders(); m = drive.upload(str(KEYRING), F['transfer'], name='colab_signin.cfg')
    try:
        r = bridge.run(f'python3 "$BRIDGE" get {m["id"]} {STUDIO_COPY} && chmod 600 {STUDIO_COPY} && echo SAVED', timeout=120)
    finally:
        drive.delete(m['id'])
    if 'SAVED' not in (r.get('out') or ''):
        raise RuntimeError(r)
    print('Colab sign-in saved on the Studio')


def load_token():
    """fetch the Colab sign-in from the Studio into this machine's file keyring (a new cloud session)"""
    from . import bridge
    from pacer import drive
    r = bridge.run(f'test -f {STUDIO_COPY} && python3 "$BRIDGE" put {STUDIO_COPY}', timeout=120)
    if r.get('rc') != 0:
        raise RuntimeError('no Colab sign-in on the Studio: ' + str(r.get('out'))[-300:])
    meta = json.loads(r['out'].strip().splitlines()[-1])
    KEYRING.parent.mkdir(parents=True, exist_ok=True)
    try:
        drive.download(meta['id'], str(KEYRING)); os.chmod(KEYRING, 0o600)
    finally:
        drive.delete(meta['id'])
    print('Colab sign-in loaded from the Studio:', 'ok' if signed_in() else 'NOT VALID (sign in again)')


def colab(*args, check=True, timeout=None, quiet=False):
    r = subprocess.run(['colab', *args], capture_output=True, text=True, env=env(), timeout=timeout, stdin=subprocess.DEVNULL)
    out = (r.stdout or '') + (r.stderr or '')
    if not quiet:
        sys.stdout.write(''.join(l + '\n' for l in out.splitlines() if l.strip() and 'Enter the authorization code' not in l))
    if check and r.returncode != 0:
        raise RuntimeError(f'colab {args[0]} failed ({r.returncode}): {out[-800:]}')
    return out


def installed():
    return shutil.which('colab', path=env()['PATH']) is not None


def sessions():
    """names of our live sessions on the server"""
    out = colab('sessions', check=False, quiet=True)
    names = []
    for l in out.splitlines():
        l = l.strip()
        if l.startswith('[') and ']' in l and 'No active' not in l and 'colab]' not in l[:7]:
            names.append(l[1:l.index(']')])
    return names


def stop(name):
    for k in range(3):
        try:
            colab('stop', '-s', name, timeout=120)
            return True
        except Exception as e:
            print('stop retry', k, e); time.sleep(5)
    return False


def sweep():
    for n in sessions():
        print('stopping', n); stop(n)
    with _warm() as w:
        w.clear()


# ---- the warm window: build machines wait WARM_S for the next build, then stop ----
@contextlib.contextmanager
def _warm():
    """the warm machines {name: {kind, policy, released}}, locked while changed"""
    WARM_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(WARM_FILE.with_suffix('.lock'), 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        w = json.loads(WARM_FILE.read_text()) if WARM_FILE.exists() else {}
        yield w
        WARM_FILE.write_text(json.dumps(w))


def lease(name):
    """start the machine's watchdog (first call) or renew its lease; False if the machine is gone"""
    f = REPO / f'.cache_wd_{name}.py'; f.write_text(WATCHDOG)
    try:
        return 'WATCHDOG_OK' in colab('exec', '-s', name, '-f', str(f), '--timeout', '60', timeout=120, check=False, quiet=True)
    except Exception:
        return False
    finally:
        f.unlink(missing_ok=True)


def claim(policy):
    """a warm machine that fits the policy, taken off the warm list; None if there is none alive"""
    kinds = [g for g, _ in (POLICIES[policy] if isinstance(policy, str) else policy)]
    with _warm() as w:
        live = set(sessions()) if w else set()
        for n in [n for n in w if n not in live]:
            w.pop(n)                                      # released by its watchdog or stopped elsewhere
        pick = sorted((kinds.index(v['kind']), n) for n, v in w.items() if v['kind'] in kinds)
        if not pick:
            return None
        name = pick[0][1]; kind = w.pop(name)['kind']
    if lease(name):
        print(f'reusing warm {kind} {name}')
        return name, kind
    stop(name)
    return None


def release(name, kind, policy):
    """keep the machine warm for WARM_S, with a detached reaper that stops it unless a build claims it first"""
    t = time.time()
    with _warm() as w:
        w[name] = dict(kind=kind, policy=policy if isinstance(policy, str) else 'custom', released=t)
    log = WARM_FILE.parent / 'reaper.log'
    subprocess.Popen([sys.executable, '-m', 'editor.colab_gpu', 'reap', '--name', name, '--released', str(t)],
                     cwd=str(REPO), stdin=subprocess.DEVNULL, stdout=open(log, 'a'), stderr=subprocess.STDOUT,
                     start_new_session=True)
    print(f'{kind} {name} kept warm for {WARM_S // 60} min (then stopped)')


def reap(name, released):
    time.sleep(max(0.0, released + WARM_S - time.time()))
    with _warm() as w:
        mine = name in w and abs(w[name]['released'] - released) < 1e-3
        if mine:
            w.pop(name)
    if mine:
        print(time.strftime('%H:%M:%S'), 'warm window over: stopping', name, 'ok' if stop(name) else 'FAILED', flush=True)


def stop_warm():
    with _warm() as w:
        names = list(w); w.clear()
    for n in names:
        print('stopping warm', n); stop(n)


def acquire(name, policy='draft'):
    """take the first GPU in the policy, waiting up to its minutes, then the next; returns the GPU name"""
    plan = POLICIES[policy] if isinstance(policy, str) else policy
    for gpu, minutes in plan:
        deadline = time.time() + minutes * 60; tries = 0
        while True:
            while len(sessions()) >= MAX_SESSIONS:
                if WARM_FILE.exists() and json.loads(WARM_FILE.read_text() or '{}'):
                    stop_warm(); continue                  # idle warm machines give their slot to real work
                print('3 Colab machines busy; waiting for a slot'); time.sleep(30)
            tries += 1
            try:
                t0 = time.time(); acc = [] if gpu == 'CPU' else ['--gpu', gpu]    # 'CPU': a plain runtime (I/O jobs)
                colab('new', '-s', name, *acc, timeout=max(90, deadline - time.time()))
                print(f'{gpu} ready in {time.time() - t0:.0f} s (try {tries})')
                return gpu
            except Exception as e:
                if name in sessions():           # created despite the error
                    return gpu
                print(f'{gpu} not available (try {tries}): {str(e)[-200:]}')
                if time.time() > deadline:
                    break
                time.sleep(30)
    raise RuntimeError('no GPU available under policy ' + str(plan))


@contextlib.contextmanager
def gpu(policy='draft', name=None, warm=None):
    """with gpu('draft') as (name, kind): ...  — afterwards the machine is stopped, or (build policies) kept warm for
    WARM_S and then stopped; a warm machine is reused by the next build"""
    warm = (policy in WARM_POLICIES) if warm is None else warm
    got = claim(policy) if warm else None
    name, kind = got if got else (name or 'job-' + uuid.uuid4().hex[:6], None)
    try:
        if not got:
            kind = acquire(name, policy)
            if not lease(name):
                print('watchdog not started on', name, '(the machine is still stopped after the job)')
                warm = False
        yield name, kind
    finally:
        if kind is not None and warm and name in sessions():
            release(name, kind, policy)
        elif kind is not None or name in sessions():
            print('stopping', name, '(stopped)' if stop(name) else '(STOP FAILED: run python -m editor.colab_gpu sweep)')


BIG_MB = 30   # larger packages go through the user's Drive: Colab's upload refused 81 MB (HTTP 500, 2026-12-02)


def _exec_started(name, cf, timeout_s, check_after=120, tries=2):
    """`colab exec` of a job script, restarted when the job never began: on 2026-12-03 an exec hung 20 min with the
    tar uploaded and nothing unpacked (the machine idle, no output). After `check_after` s a second exec asks the
    machine whether the job wrote /content/.busy; if not, the stalled exec is stopped and sent again."""
    probe = cf.parent / (cf.stem + '_probe.py')
    probe.write_text("import os\nprint('STARTED' if os.path.exists('/content/.busy') or os.path.exists('/content/.lease') else 'IDLE')\n")
    for attempt in range(tries):
        p = subprocess.Popen(['colab', 'exec', '-s', name, '-f', str(cf), '--timeout', '900'], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, env=env(), stdin=subprocess.DEVNULL)
        t0 = time.time(); started = False
        while p.poll() is None:
            time.sleep(5)
            if not started and time.time() - t0 > check_after:
                started = 'STARTED' in colab('exec', '-s', name, '-f', str(probe), '--timeout', '60', timeout=120, check=False, quiet=True)
                if not started:
                    print(f'job did not start on {name} after {check_after} s (try {attempt + 1}): sending it again'); p.kill(); break
            if time.time() - t0 > timeout_s:
                p.kill(); raise RuntimeError(f'remote job still running after {timeout_s} s')
        if p.returncode is not None and p.returncode >= 0 or started:
            out = p.communicate()[0] or ''
            sys.stdout.write(''.join(l + '\n' for l in out.splitlines() if l.strip()))
            return out
    raise RuntimeError(f'the job never started on {name} ({tries} tries)')


def run_job(name, jobdir, script, remote='/content/job', timeout_s=1800, drive=False):
    """pack jobdir, upload, run `script` (a path inside the pack) on the GPU, fetch jobdir/out back; returns seconds per phase.
    drive=True: the job can read and write the user's Drive (colab/drive_io.py) with a short-lived token from here."""
    jobdir = Path(jobdir); T = {}
    if drive:
        shutil.copy(REPO / 'colab' / 'drive_io.py', jobdir / 'drive_io.py')
        from pacer import drive as D
        tf_ = jobdir.parent / (jobdir.name + '_dt')
        tf_.write_text(D.token())
        try:
            colab('upload', '-s', name, str(tf_), '/content/.drive_token', timeout=120, quiet=True)
        finally:
            tf_.unlink()
    tar = jobdir.with_suffix('.tar'); t0 = time.time()
    with tarfile.open(tar, 'w') as tf:
        for p in sorted(jobdir.rglob('*')):
            rel = p.relative_to(jobdir)              # never the last job's results (out/, out.tar) back up again
            if p.is_file() and 'out' not in rel.parts and rel.name != 'out.tar':
                tf.add(p, arcname=str(p.relative_to(jobdir)))
    T['pack'] = time.time() - t0; t0 = time.time()
    mb = tar.stat().st_size / 1e6; via_drive = None
    if mb > BIG_MB:                      # Drive -> Colab is fast (48 MB/s measured); the transfer copy is deleted after
        from pacer import drive as D
        from . import bridge
        tok = jobdir.parent / (jobdir.name + '_dt'); tok.write_text(D.token())
        try:
            colab('upload', '-s', name, str(tok), '/content/.drive_token', timeout=120, quiet=True)
        finally:
            tok.unlink()
        via_drive = D.upload(str(tar), bridge.folders()['transfer'], name=f'colab_job_{name}.tar')['id']
        fetch = jobdir.parent / (jobdir.name + '_fetch.py')
        fetch.write_text("import urllib.request\nt = open('/content/.drive_token').read().strip()\nprint('fetching', flush=True)\n"
                         f"r = urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/drive/v3/files/{via_drive}?alt=media', headers={{'Authorization': 'Bearer ' + t}}), timeout=60)\n"
                         "f = open('/content/job.tar', 'wb')\nwhile True:\n    b = r.read(8 << 20)\n    if not b: break\n    f.write(b)\nf.close(); print('FETCHED', flush=True)\n")
        o = ''
        try:
            for attempt in range(3):     # one stalled `colab exec` was seen (2026-12-02): retry rather than wait
                try:
                    o = colab('exec', '-s', name, '-f', str(fetch), '--timeout', '90', timeout=180, quiet=True)
                    if 'FETCHED' in o:
                        break
                except Exception as e:
                    o = str(e); print('fetch retry', attempt + 1, o[-200:])
        finally:
            D.delete(via_drive)
        if 'FETCHED' not in o:
            raise RuntimeError('fetch through Drive failed: ' + o[-500:])
    else:
        colab('upload', '-s', name, str(tar), '/content/job.tar', timeout=timeout_s)
    T['upload_mb'] = round(mb, 1); T['upload'] = time.time() - t0; T['via_drive'] = bool(via_drive); t0 = time.time()
    code = (f"import os, shutil, subprocess, tarfile\nopen('/content/.busy', 'w').write('job')\n"
            f"shutil.rmtree('{remote}', ignore_errors=True)\nos.makedirs('{remote}', exist_ok=True)\n"   # a warm machine keeps the last job's files
            f"tarfile.open('/content/job.tar').extractall('{remote}', filter='data')\n"
            f"p = subprocess.Popen(['python', '-u', '{remote}/{script}', '{remote}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n"
            f"for l in p.stdout: print(l, end='', flush=True)\n"
            f"p.wait(); print('EXIT', p.returncode)\n"
            f"subprocess.run(['tar', '-cf', '/content/out.tar', '-C', '{remote}', 'out'])\n"
            f"os.remove('/content/.busy'); open('/content/.lease', 'w').write('job done')\n")
    cf = jobdir.parent / (jobdir.name + '_exec.py'); cf.write_text(code)
    out = _exec_started(name, cf, timeout_s)
    T['remote'] = time.time() - t0
    if 'EXIT 0' not in out:
        raise RuntimeError('remote job failed:\n' + out[-3000:])
    t0 = time.time()
    colab('download', '-s', name, '/content/out.tar', str(jobdir / 'out.tar'), timeout=timeout_s)
    with tarfile.open(jobdir / 'out.tar') as tf:
        tf.extractall(jobdir)
    T['download'] = time.time() - t0
    return {k: round(v, 1) if isinstance(v, float) else v for k, v in T.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['usage', 'sessions', 'sweep', 'probe', 'save-token', 'load-token', 'reap', 'warm'])
    ap.add_argument('--gpu', default='L4'); ap.add_argument('--name'); ap.add_argument('--released', type=float)
    a = ap.parse_args()
    if a.cmd == 'usage':
        colab('usage')
    elif a.cmd == 'sessions':
        print(sessions())
    elif a.cmd == 'sweep':
        sweep()
    elif a.cmd == 'reap':
        reap(a.name, a.released)
    elif a.cmd == 'warm':
        print(json.loads(WARM_FILE.read_text()) if WARM_FILE.exists() else {})
    elif a.cmd == 'save-token':
        save_token()
    elif a.cmd == 'load-token':
        load_token()
    elif a.cmd == 'probe':
        with gpu([(a.gpu, 1)]) as (n, k):
            p = REPO / '.cache_probe.py'; p.write_text("import subprocess;print(subprocess.run(['nvidia-smi','-L'],capture_output=True,text=True).stdout)")
            colab('exec', '-s', n, '-f', str(p)); p.unlink()


if __name__ == '__main__':
    main()
