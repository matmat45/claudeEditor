"""Colab GPUs for the heavy steps, through Google's official Colab CLI (`colab`, google-colab-cli, Apache-2.0).

The user (2026-12-01): "utilize what we have to the fullest, for a fast workflow, l4 might be ideal ... make sure when you
finish a job ... to shut it down, because it consumes compute units when idle ... you can run up to 3 instances at once
... a certain gpu might not be available, but you need to keep trying if waiting for it is worth it more than taking the
lesser available one."

Rules built in:
- Every machine is stopped when its job ends, also when the job fails (`with gpu(...)`); `sweep` stops strays.
- At most 3 machines at once (Colab's limit); a new request waits for a free slot.
- GPU choice per job: a preference list and how long the first choice is worth waiting for (POLICIES), then the next.
- Sign-in: on a server or container `colab` keeps its token in a file keyring (file_keyring()); Claude cloud sessions
  keep a copy on the user's Studio (`save-token` once, `load-token` at session start: the doctor does it). A persistent
  machine (the Studio, the user's computer with Antigravity) signs in once and keeps it.
- Drive on a Colab machine: `run_job(..., drive=True)` (colab/drive_io.py), no sign-in link.

    python -m editor.colab_gpu usage | sessions | sweep | probe [--gpu L4] | save-token | load-token
"""
import argparse, contextlib, json, os, shutil, subprocess, sys, tarfile, time, uuid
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


def acquire(name, policy='draft'):
    """take the first GPU in the policy, waiting up to its minutes, then the next; returns the GPU name"""
    plan = POLICIES[policy] if isinstance(policy, str) else policy
    for gpu, minutes in plan:
        deadline = time.time() + minutes * 60; tries = 0
        while True:
            while len(sessions()) >= MAX_SESSIONS:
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
def gpu(policy='draft', name=None):
    """with gpu('draft') as (name, kind): ...  — the machine is always stopped afterwards"""
    name = name or 'job-' + uuid.uuid4().hex[:6]
    kind = None
    try:
        kind = acquire(name, policy)
        yield name, kind
    finally:
        if kind is not None or name in sessions():
            print('stopping', name, '(stopped)' if stop(name) else '(STOP FAILED: run python -m editor.colab_gpu sweep)')


BIG_MB = 30   # larger packages go through the user's Drive: Colab's upload refused 81 MB (HTTP 500, 2026-12-02)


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
            if p.is_file() and 'out' not in p.relative_to(jobdir).parts:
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
    code = (f"import os, subprocess, tarfile\nos.makedirs('{remote}', exist_ok=True)\n"
            f"tarfile.open('/content/job.tar').extractall('{remote}', filter='data')\n"
            f"p = subprocess.Popen(['python', '-u', '{remote}/{script}', '{remote}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n"
            f"for l in p.stdout: print(l, end='', flush=True)\n"
            f"p.wait(); print('EXIT', p.returncode)\n"
            f"subprocess.run(['tar', '-cf', '/content/out.tar', '-C', '{remote}', 'out'])\n")
    cf = jobdir.parent / (jobdir.name + '_exec.py'); cf.write_text(code)
    out = colab('exec', '-s', name, '-f', str(cf), '--timeout', '900', timeout=timeout_s)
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
    ap.add_argument('cmd', choices=['usage', 'sessions', 'sweep', 'probe', 'save-token', 'load-token'])
    ap.add_argument('--gpu', default='L4')
    a = ap.parse_args()
    if a.cmd == 'usage':
        colab('usage')
    elif a.cmd == 'sessions':
        print(sessions())
    elif a.cmd == 'sweep':
        sweep()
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
