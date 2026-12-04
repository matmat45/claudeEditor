"""Colab GPUs for the heavy steps, through Google's official Colab CLI (`colab`, google-colab-cli, Apache-2.0).

The user (2026-12-01): "utilize what we have to the fullest, for a fast workflow, l4 might be ideal ... make sure when you
finish a job ... to shut it down, because it consumes compute units when idle ... you can run up to 3 instances at once
... a certain gpu might not be available, but you need to keep trying if waiting for it is worth it more than taking the
lesser available one."

Rules built in:
- Every machine is stopped when its job ends, also when the job fails (`with gpu(...)`); `sweep` stops what this chat left running (never another chat's).
  Build machines (policies draft and render) stay warm for WARM_S (5 min) after a job so the next build in a fix-and-
  rebuild loop reuses them (the user agreed 2026-12-02: "yes"; a T4 warm window costs about 0.1 units). Two guards stop
  them: a detached reaper here (`reap`), and a watchdog on the machine itself that releases it (runtime.unassign) when
  its lease is older than WARM_S + 60 s, so a vanished container can never leave a machine burning units.
- At most 3 machines at once (Colab's limit); a new request waits for a free slot.
- Asking for a machine (`Ask`, 2026-12-03): the kinds a job can use are asked **side by side, again and again**, each
  request a single try, until one comes or the job no longer needs it. A build meanwhile starts the same work on this
  machine's CPU (editor/plates.py), so waiting never costs time: a GPU that comes in time wins, otherwise the CPU does.
  A request is never killed half-way (a killed request can still bring a machine that nobody knows about); a machine
  that arrives after the race is decided is stopped at once. `strays()` counts machines with no name here.
- Sign-in: on a server or container `colab` keeps its token in a file keyring (file_keyring()); Claude cloud sessions
  keep a copy on the user's Studio (`save-token` once, `load-token` at session start: the doctor does it). A persistent
  machine (the Studio, the user's computer with Antigravity) signs in once and keeps it.
- Drive on a Colab machine: `run_job(..., drive=True)` (colab/drive_io.py), no sign-in link.

    python -m editor.colab_gpu usage | sessions | sweep | warm | strays | probe [--gpu L4] | save-token | load-token
"""
import argparse, contextlib, fcntl, json, os, shutil, subprocess, sys, tarfile, threading, time, uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MAX_SESSIONS = 3
# policy: (the kinds asked side by side, first come is used; minutes to keep asking). Measured 2026-12-01 on the 15 s
# Ma-Indar test at 540p: a T4 did the finish in 11.5 s, an L4 in 8.9 s (2.33 units/h), so for builds either is right and
# the first that comes wins; an A100 adds nothing to a build and costs several times an L4, so builds never ask for one.
# Open-source models (depth, relighting, video models) want memory and speed: an L4 (24 GB) first; 'big-model' adds an
# A100. When Colab cannot fill a request it answers 503 after about 30 s (CLI log, 2026-12-02); T4 and L4 usually come
# back within minutes (the user, 2026-12-03: "usually its just temporary unavailable, especially for T4 and L4").
POLICIES = {
    'draft': (('T4', 'L4'), 20),
    'render': (('T4', 'L4'), 30),
    'model': (('L4', 'T4'), 20),
    'big-model': (('L4', 'A100'), 20),
    'farm': (('CPUHI',), 30),       # editor/farm.py: CPU work; asked until the farm's work is all handed out
}
PAUSE_S = 5                     # after a refused request, before the next one for the same kind
ACQ_DIR = Path.home() / '.cache' / 'claude-colab' / 'asking'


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


def mine(name):
    """a machine this checkout asked for (its asker's tag has a note here): two chats on one Colab account must never
    stop each other's machines (the user works on several projects at once, 2026-12-04)"""
    try:
        tags = {f.name.split('.')[0] for f in ACQ_DIR.iterdir()}
    except OSError:
        tags = set()
    try:
        with _warm() as w:
            tags |= set(w)
    except Exception:
        pass
    return any(name == t or name.startswith(t + '-') for t in tags)


def sweep(everything=False):
    """stop the machines this chat started and left running; another chat's (or the user's) are left alone"""
    for n in sessions():
        if everything or mine(n):
            print('stopping', n); stop(n)
        else:
            print('leaving', n, '(not started here: another chat or the user may be using it; `sweep --all` stops it too)')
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


def _plan(policy):
    """(kinds, minutes) for a policy name or an explicit ((kinds...), minutes); 'CPU' is a plain runtime (I/O jobs),
    'CPUHI' a high-RAM one (8 cores: the render farm, editor/farm.py)"""
    kinds, minutes = POLICIES[policy] if isinstance(policy, str) else policy
    return ((kinds,) if isinstance(kinds, str) else tuple(kinds)), minutes


def claim(policy):
    """a warm machine that fits the policy, taken off the warm list; None if there is none alive"""
    kinds = list(_plan(policy)[0])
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


# ---- asking for a machine: the kinds side by side, again and again, and no stray machines ----
class Cancelled(Exception):
    """the job no longer needs this machine (the CPU finished first)"""


def _asking(tag):
    return ACQ_DIR / f'{tag}.json', ACQ_DIR / f'{tag}.cancel', ACQ_DIR / f'{tag}.taken'


def _try_new(name, kind):
    """one assignment request, the CLI's own retries off: a refusal comes back in about 30 s. True when assigned."""
    e = env(); e['COLAB_CLI_ASSIGN_RETRIES'] = '0'
    acc = {'CPU': [], 'CPUHI': ['--high-mem']}.get(kind, ['--gpu', kind])   # 'CPU': a plain runtime; 'CPUHI': 8 cores (farm)
    try:
        r = subprocess.run(['colab', 'new', '-s', name, *acc], capture_output=True, text=True, env=e, timeout=900,
                           stdin=subprocess.DEVNULL)
        return r.returncode == 0, (r.stdout or '') + (r.stderr or '')
    except subprocess.TimeoutExpired:                  # never seen; strays() and the doctor would show its machine
        return False, 'request still open after 15 min'


def acquirer(tag, kinds, minutes):
    """the detached asker behind Ask (`python -m editor.colab_gpu acquire`): one request per kind at a time, side by
    side, until a machine comes, the job cancels, or `minutes` pass. State in ACQ_DIR/<tag>.json. A machine that comes
    after the race is decided is stopped at once; the winner waits for the job to take it (or is stopped if the job
    cancels first). Requests are never killed half-way, so no machine can come that nobody knows about."""
    ACQ_DIR.mkdir(parents=True, exist_ok=True)
    state, cancel, taken = _asking(tag)
    S = {'state': 'asking', 'kinds': list(kinds), 'tries': {k: 0 for k in kinds}, 'since': time.time(), 'pid': os.getpid()}
    lock = threading.Lock()

    def save():
        tmp = state.with_suffix('.tmp'); tmp.write_text(json.dumps(S)); tmp.replace(state)

    def over():                                        # under the lock
        if S['state'] == 'asking' and cancel.exists():
            S['state'] = 'cancelled'; save()
        elif S['state'] == 'asking' and time.time() - S['since'] > minutes * 60:
            S['state'] = 'gave_up'; save()
        return S['state'] != 'asking'

    def worker(kind):
        n = 0
        while True:
            with lock:
                if over():
                    return
            if len(sessions()) >= MAX_SESSIONS:
                if WARM_FILE.exists() and json.loads(WARM_FILE.read_text() or '{}'):
                    stop_warm()                         # idle warm machines give their slot to real work
                time.sleep(15); continue
            n += 1; name = f'{tag}-{kind.lower()}{n}'
            with lock:
                S['tries'][kind] += 1; save()
            t0 = time.time(); ok, out = _try_new(name, kind)
            ok = ok or name in sessions()               # assigned despite an error
            print(time.strftime('%H:%M:%S'), kind, 'try', n, 'assigned' if ok else 'refused', f'({time.time() - t0:.0f} s)',
                  '' if ok else out.strip().splitlines()[-1][:160] if out.strip() else '', flush=True)
            if ok:
                with lock:
                    won = not over()
                    if won:
                        S['state'] = 'leasing'; save()
                if won and lease(name):                 # its watchdog runs before anyone may use it
                    with lock:
                        S.update(state='ready', name=name, kind=kind, ready_after=round(time.time() - S['since'], 1)); save()
                    return
                stop(name)                              # the race was decided meanwhile, or the machine went away
                if not won:
                    return
                with lock:
                    S['state'] = 'asking'; save()       # lease failed: keep asking
                continue
            if 'rejected accelerator' in out:           # not entitled to this kind: stop asking for it
                return
            time.sleep(30 if 'precondition' in out.lower() else PAUSE_S)

    threads = [threading.Thread(target=worker, args=(k,)) for k in kinds]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    with lock:
        if S['state'] == 'asking':
            S['state'] = 'gave_up'; save()
    if S['state'] == 'ready':                           # wait for the job to take it, or stop it if the job cancelled
        t_end = time.time() + 1800                      # after that the machine's own watchdog guards it
        while time.time() < t_end and not taken.exists():
            if cancel.exists():
                print('cancelled before use: stopping', S['name'], flush=True); stop(S['name'])
                S['state'] = 'cancelled'; save(); break
            time.sleep(2)
    print(time.strftime('%H:%M:%S'), 'done:', S['state'], S.get('name', ''), flush=True)


class Ask:
    """Ask Colab for a machine for one job without blocking it.

        ask = Ask('draft'); ... ask.got() -> (name, kind) or None; ask.over() -> True when none will come;
        ask.take() once the job uses it; ask.cancel() when the job no longer needs one; ask.line() for progress.

    A warm machine from the last build is used at once (claim). Otherwise a detached asker (acquirer) runs, so a
    build that ends or fails never leaves a request or a machine behind."""

    def __init__(self, policy='draft'):
        self.policy = policy; self.kinds, self.minutes = _plan(policy)
        self.tag = 'job-' + uuid.uuid4().hex[:6]; self.t0 = time.time(); self.proc = None
        self.mine = claim(policy) if (isinstance(policy, str) and policy in WARM_POLICIES) else None
        if not self.mine:
            ACQ_DIR.mkdir(parents=True, exist_ok=True)
            for f in ACQ_DIR.iterdir():                       # the askers' notes of earlier days
                if time.time() - f.stat().st_mtime > 2 * 86400:
                    f.unlink(missing_ok=True)
            self.proc = subprocess.Popen(
                [sys.executable, '-m', 'editor.colab_gpu', 'acquire', '--tag', self.tag, '--kinds', ','.join(self.kinds),
                 '--minutes', str(self.minutes)], cwd=str(REPO), stdin=subprocess.DEVNULL,
                stdout=open(ACQ_DIR / f'{self.tag}.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True)

    def _state(self):
        try:
            return json.loads(_asking(self.tag)[0].read_text())
        except Exception:
            return {'state': 'asking'}

    def got(self):
        if not self.mine:
            s = self._state()
            if s.get('state') == 'ready':
                self.mine = (s['name'], s['kind'])
        return self.mine

    def over(self):
        if self.got():
            return False
        if self._state().get('state') in ('gave_up', 'cancelled'):
            return True
        return self.proc is not None and self.proc.poll() is not None and not self.got()   # the asker died

    def take(self):
        self.taken = True
        if self.proc:
            _asking(self.tag)[2].touch()

    def cancel(self):
        if self.proc:
            _asking(self.tag)[1].touch()
        elif self.mine and not getattr(self, 'taken', False):   # a warm machine the job never used: back to warm
            release(self.mine[0], self.mine[1], self.policy); self.taken = True

    def line(self):
        if self.mine:
            return f'{self.mine[1]} machine {self.mine[0]}'
        s = self._state(); el = int(time.time() - self.t0)
        tries = ', '.join(f"{k} {s.get('tries', {}).get(k, 0)}" for k in self.kinds)
        if s.get('state') in ('gave_up', 'cancelled'):
            return f"Colab gave no machine ({s['state'].replace('_', ' ')}; requests: {tries})"
        return f"asking Colab for {' or '.join(self.kinds)} for {el // 60} min {el % 60:02d} s (requests: {tries})"

    def wait(self):
        """block until a machine comes (returns it) or none will (raises)"""
        last = 0
        while not self.got():
            if self.over():
                raise RuntimeError(f'no Colab machine ({self.line()}; {self._state().get("state")})')
            if time.time() - last > 60:
                print(self.line(), flush=True); last = time.time()
            time.sleep(2)
        self.take()
        return self.mine


def strays():
    """machines on the account that `colab sessions` does not name: the user's own notebook in a browser, or one this
    driver lost. Shown by the doctor; never stopped blindly (it may be the user's)."""
    import re
    try:
        m = re.search(r'Active assignments:\s*(\d+)', colab('usage', check=False, quiet=True, timeout=60))
        return max(0, int(m.group(1)) - len(sessions())) if m else 0
    except Exception:
        return 0


@contextlib.contextmanager
def gpu(policy='draft', name=None, warm=None):
    """with gpu('draft') as (name, kind): ...  — blocks until a machine comes (see Ask); afterwards the machine is
    stopped, or (build policies) kept warm for WARM_S and then stopped; a warm machine is reused by the next build"""
    warm = (isinstance(policy, str) and policy in WARM_POLICIES) if warm is None else warm
    ask = Ask(policy)
    name, kind = None, None
    try:
        name, kind = ask.wait()
        print(f'{kind} {name} ready after {time.time() - ask.t0:.0f} s', flush=True)
        yield name, kind
    finally:
        ask.cancel()
        if name and warm and name in sessions():
            release(name, kind, policy)
        elif name:
            print('stopping', name, '(stopped)' if stop(name) else '(STOP FAILED: run python -m editor.colab_gpu sweep)')


BIG_MB = 30   # larger packages go through the user's Drive: Colab's upload refused 81 MB (HTTP 500, 2026-12-02)


STALL_S = int(os.environ.get('CLAUDE_COLAB_STALL_S', 300))   # a running job prints PLATES/FINAL lines every few
                                                               # seconds; 5 min of silence is a stuck machine


def _exec_started(name, cf, timeout_s, mark, check_after=60, tries=2, cancel=None):
    """`colab exec` of a job script, sent again when the job never began (2026-12-03: an exec hung 20 min with the
    package uploaded and nothing unpacked). The script's first line writes /content/claude/started_<mark>; after
    `check_after` s the machine's file list (`colab ls`, which does not wait for the kernel) is read for that file.
    Two earlier versions were wrong, found by testing: the first took /content/.lease as a sign of life, but the
    watchdog writes that file as soon as a machine is taken, so it never fired; the second asked with another exec, which
    waits behind a running job, so a long job would have looked unstarted and been sent twice. `cancel` (an Event)
    stops waiting when the job is no longer needed."""
    def begun():
        try:
            return f'started_{mark}' in colab('ls', '-s', name, 'content/claude', check=False, quiet=True, timeout=60)
        except Exception:
            return False
    for attempt in range(tries):
        p = subprocess.Popen(['colab', 'exec', '-s', name, '-f', str(cf), '--timeout', str(int(timeout_s))],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env(), stdin=subprocess.DEVNULL)
        t0 = time.time(); started = False; lines = []; last = [time.time()]

        def read():                               # the job's lines arrive as they are printed (tested 2026-12-04)
            for l in p.stdout:
                lines.append(l); last[0] = time.time()
        rd = threading.Thread(target=read, daemon=True); rd.start()
        while p.poll() is None:
            time.sleep(2)
            if cancel is not None and cancel.is_set():
                p.kill(); raise Cancelled(name)
            if started and time.time() - last[0] > STALL_S:   # a job that went silent: stopped, so the build can move on
                p.kill(); tail = (lines[-1].strip() if lines else 'nothing')[:120]
                raise RuntimeError(f'the job on {name} went silent for {STALL_S} s (last line: {tail})')
            if not started and time.time() - t0 > check_after:
                started = begun()
                if started:
                    print(f'job running on {name}', flush=True)
                else:
                    if p.poll() is not None:            # it ended meanwhile: its own output says how
                        break
                    print(f'job did not start on {name} after {check_after} s (try {attempt + 1}): sending it again', flush=True)
                    p.kill(); p.wait(); break
            if time.time() - t0 > timeout_s:
                p.kill(); raise RuntimeError(f'remote job still running after {timeout_s} s')
        if p.returncode is not None and p.returncode >= 0:
            rd.join(timeout=10); out = ''.join(lines)
            sys.stdout.write(''.join(l + '\n' for l in out.splitlines() if l.strip()))
            return out
    raise RuntimeError(f'the job never started on {name} ({tries} tries)')


def run_job(name, jobdir, script, remote='/content/job', timeout_s=1800, drive=False, cancel=None):
    """pack jobdir, upload, run `script` (a path inside the pack) on the GPU, fetch jobdir/out back; returns seconds per phase.
    drive=True: the job can read and write the user's Drive (colab/drive_io.py) with a short-lived token from here.
    cancel (a threading.Event): raises Cancelled at the next step once set (a build whose CPU run finished first)."""
    jobdir = Path(jobdir); T = {}; mark = uuid.uuid4().hex[:8]

    def check():
        if cancel is not None and cancel.is_set():
            raise Cancelled(name)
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
    check()
    code = (f"import os, shutil, subprocess, tarfile\nos.makedirs('/content/claude', exist_ok=True)\n"
            f"open('/content/claude/started_{mark}', 'w').write('job')\n"
            f"open('/content/.busy', 'w').write('job')\n"
            f"shutil.rmtree('{remote}', ignore_errors=True)\nos.makedirs('{remote}', exist_ok=True)\n"   # a warm machine keeps the last job's files
            f"tarfile.open('/content/job.tar').extractall('{remote}', filter='data')\n"
            f"p = subprocess.Popen(['python', '-u', '{remote}/{script}', '{remote}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n"
            f"for l in p.stdout: print(l, end='', flush=True)\n"
            f"p.wait(); print('EXIT', p.returncode)\n"
            f"subprocess.run(['tar', '-cf', '/content/out.tar', '-C', '{remote}', 'out'])\n"
            f"os.remove('/content/.busy'); open('/content/.lease', 'w').write('job done')\n")
    cf = jobdir.parent / (jobdir.name + '_exec.py'); cf.write_text(code)
    out = _exec_started(name, cf, timeout_s, mark, cancel=cancel)
    T['remote'] = time.time() - t0
    if 'EXIT 0' not in out:
        raise RuntimeError('remote job failed:\n' + out[-3000:])
    check(); t0 = time.time()
    colab('download', '-s', name, '/content/out.tar', str(jobdir / 'out.tar'), timeout=timeout_s)
    with tarfile.open(jobdir / 'out.tar') as tf:
        tf.extractall(jobdir)
    T['download'] = time.time() - t0
    return {k: round(v, 1) if isinstance(v, float) else v for k, v in T.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['usage', 'sessions', 'sweep', 'probe', 'save-token', 'load-token', 'reap', 'warm',
                                    'acquire', 'strays'])
    ap.add_argument('--gpu', default='L4'); ap.add_argument('--name'); ap.add_argument('--released', type=float)
    ap.add_argument('--tag'); ap.add_argument('--kinds', default='T4,L4'); ap.add_argument('--minutes', type=float, default=20)
    ap.add_argument('--all', action='store_true', help='sweep: also machines this chat did not start')
    a = ap.parse_args()
    if a.cmd == 'usage':
        colab('usage')
    elif a.cmd == 'acquire':                 # the detached asker behind Ask (started by a build, not by hand)
        acquirer(a.tag, a.kinds.split(','), a.minutes)
    elif a.cmd == 'strays':
        print(strays())
    elif a.cmd == 'sessions':
        print(sessions())
    elif a.cmd == 'sweep':
        sweep(a.all)
    elif a.cmd == 'reap':
        reap(a.name, a.released)
    elif a.cmd == 'warm':
        print(json.loads(WARM_FILE.read_text()) if WARM_FILE.exists() else {})
    elif a.cmd == 'save-token':
        save_token()
    elif a.cmd == 'load-token':
        load_token()
    elif a.cmd == 'probe':
        with gpu(((a.gpu,), 5)) as (n, k):
            p = REPO / '.cache_probe.py'; p.write_text("import subprocess;print(subprocess.run(['nvidia-smi','-L'],capture_output=True,text=True).stdout)")
            colab('exec', '-s', n, '-f', str(p)); p.unlink()


if __name__ == '__main__':
    main()
