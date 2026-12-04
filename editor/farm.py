"""The render farm: the chunks of a frame render spread over Colab CPU machines and this one, so a round never waits on
this machine's cores. editor/engine.py decides what to render and calls run(); this module only distributes. The user
(2026-12-04): "its seems you default to chose the slowest routes, you have access to more powerful machines like
colab's instances ... yet you leaving me painfully waiting each time".

    python -m editor.farm ENGINE SCENE [SCENE ...]      the same as python -m editor.engine ENGINE render SCENE ...

How, as measured on 2026-12-04 (round 17's world, 2,664 frames: 200 s on the farm, 335 s here alone, ~600 s before
the profile of lesson 70):
- Machines: Colab CPU high-RAM (8 cores), asked through the brain's one asker (`colab_gpu.Ask`, policy 'farm'): again
  and again, side by side for each slot, until one comes or the work is all handed out. A refusal is temporary (the
  user, 2026-12-03); it is never read as an outage (lesson 71). Colab allows 3 machines at once; idle build machines
  kept warm give up their slots. This machine works from the first second, on the chunks whose footage it has.
- Shipping from a cloud session runs at ~2.5 MB/s and Colab refuses one upload over ~80 MB, so a machine gets only:
  the repo's tracked files and the engine's `common` files (tars of at most 25 MB); the image libraries at this
  machine's versions (pip: chunks from different machines must match, or the joins would show); public data fetched
  by the machine itself (`fetch`: the Natural Earth raster in ~20 s); and per chunk, the footage frames it reads.
- Chunks are handed out as machines free up: the farm takes those needing the least shipping, this machine those with
  the most footage. A chunk that fails on a farm machine is done here.
- Every machine is stopped at the end, also on failure; the asker's watchdog on each releases it if this process
  vanishes. Machines with no name here are never touched (they may be the user's: `colab_gpu.strays`).
"""
import json, os, shlex, subprocess, sys, tarfile, tempfile, threading, time
from pathlib import Path
from . import colab_gpu as G

REPO = Path(__file__).resolve().parents[1]
REMOTE = '/content/farm/repo'
PART_MB = 25


def pins():
    """this machine's image libraries, as pip can fetch them (a local post-release build is pinned at its release)"""
    from importlib.metadata import version
    import PIL
    return [f'numpy=={version("numpy")}', f'opencv-python-headless=={version("opencv-python-headless")}', f'pillow=={PIL.__version__}']


def libs():
    import numpy, cv2, PIL
    return [numpy.__version__, cv2.__version__, PIL.__version__]


def tracked():
    """the repo's files as they are now, new files not yet committed included (ignored caches left out)"""
    out = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=REPO, capture_output=True,
                         check=True).stdout.decode().split('\0')
    return sorted({f for f in out if f and (REPO / f).is_file()})


def tars(paths, base, system_files=(), gz=True):
    """the paths (files or folders, repo-relative) in tars of at most PART_MB each; system files under _system/"""
    items = []
    for p in paths:
        q = REPO / p
        for f in ([q] if q.is_file() else sorted(x for x in q.rglob('*') if x.is_file())):
            items.append((f, str(f.relative_to(REPO))))
    items += [(Path(f), '_system' + f) for f in system_files if os.path.exists(f)]
    out, cur, size = [], None, 0
    for f, arc in items:
        sz = f.stat().st_size
        if cur is None or size + sz > PART_MB * 1e6:
            if cur:
                cur.close()
            out.append(f'{base}_{len(out)}.tar' + ('.gz' if gz else ''))
            cur = tarfile.open(out[-1], 'w:gz', compresslevel=3) if gz else tarfile.open(out[-1], 'w'); size = 0
        cur.add(f, arcname=arc); size += sz
    if cur:
        cur.close()
    return out


class Machine:
    def __init__(self, name):
        self.name, self.sent, self.chunks, self.frames, self.setup_s, self.error = name, set(), 0, 0, None, None
        self.phase = ('asked', time.time())          # what it is doing and since when: a stall names its step

    def cli(self, *a, inp=None, timeout=1800):
        r = subprocess.run(['colab', *a], input=inp, capture_output=True, text=True, env=G.env(), timeout=timeout,
                           stdin=None if inp is not None else subprocess.DEVNULL)
        return r.returncode, (r.stdout or '') + (r.stderr or '')

    def sh(self, script, timeout=1800):
        """a bash script on the machine, marked busy for the watchdog while it runs; (ok, output)"""
        code = ('import subprocess, os\nopen("/content/.busy", "w").write("1")\n'
                f'r = subprocess.run(["bash", "-c", {script!r}], capture_output=True, text=True)\n'
                'os.remove("/content/.busy"); open("/content/.lease", "w").write("touch")\n'
                'print(r.stdout[-3000:]); print(r.stderr[-3000:]); print("FARM_RC", r.returncode)\n')
        for k in range(2):                       # a dropped connection is tried once more (every script here can rerun)
            rc, out = self.cli('exec', '-s', self.name, '--timeout', str(timeout), inp=code, timeout=timeout + 60)
            if rc == 0 or 'Connection was lost' not in out:
                break
        return rc == 0 and 'FARM_RC 0' in out, out

    def put(self, files):
        for f in files:
            rc, out = self.cli('upload', '-s', self.name, f, f'/content/{Path(f).name}', timeout=900)
            if rc:
                raise RuntimeError(f'upload {Path(f).name}: {out[-400:]}')
        ok, out = self.sh(f'mkdir -p {REMOTE} && cd {REMOTE} && ' + ' && '.join(f'tar xf /content/{Path(f).name}' for f in files)
                          + ' && rm -f ' + ' '.join(f'/content/{Path(f).name}' for f in files))
        if not ok:
            raise RuntimeError('unpack: ' + out[-600:])

    def setup(self, common, ship, pin):
        """a machine from the asker (its watchdog already runs): the files, the same libraries, the public data"""
        t = time.time()
        self.put(common)
        setup = '\n'.join(['set -e', f'cd {REMOTE}', 'if [ -d _system ]; then cp -r _system/. / && rm -rf _system; fi',
                           '(pip uninstall -q -y opencv-python opencv-contrib-python opencv-python-headless >/dev/null 2>&1; '
                           f'pip install -q {" ".join(pin)}) > /content/pip.log 2>&1 &', 'PIP=$!', *ship['fetch'],
                           'wait $PIP || (cat /content/pip.log; exit 1)',
                           'python3 -c "import numpy, cv2, PIL; print(\'LIBS\', numpy.__version__, cv2.__version__, PIL.__version__)"',
                           'echo CORES $(nproc)'])
        ok, out = self.sh(setup, timeout=1200)
        if not ok:
            raise RuntimeError('setup: ' + out[-1200:])
        want = libs(); got = next((l.split()[1:] for l in out.splitlines() if l.startswith('LIBS')), [])
        if got != want:
            raise RuntimeError(f'libraries differ: {got} != {want}')
        self.cores = int(next(l.split()[1] for l in out.splitlines() if l.startswith('CORES')))
        self.setup_s = round(time.time() - t, 1)

    def run(self, ch, env, tmp):
        """render the chunk on this machine; returns the local path of its result (a temporary file)"""
        need = [d for d in ch['needs'] if d not in self.sent]
        if need:
            self.phase = (f'sending {ch["id"]} its footage', time.time())
            self.put(tars(need, f'{tmp}/{self.name}_{ch["id"]}', gz=False)); self.sent |= set(need)
        envs = ' '.join(f'{k}={shlex.quote(v)}' for k, v in env.items()); self.phase = (f'rendering {ch["id"]}', time.time())
        ok, out = self.sh(f'cd {REMOTE} && {envs} python3 ' + ' '.join(shlex.quote(a) for a in ch['args']))
        if not ok:
            raise RuntimeError(out[-1500:])
        dst = REPO / (ch['out'] + f'.{self.name}.tmp.mp4'); dst.parent.mkdir(parents=True, exist_ok=True)
        self.phase = (f'downloading {ch["id"]}', time.time())
        rc, out = self.cli('download', '-s', self.name, f'{REMOTE}/{ch["out"]}', str(dst), timeout=900)
        if rc or not dst.exists() or dst.stat().st_size == 0:
            raise RuntimeError('download: ' + out[-400:])
        return dst


class Work:
    """the chunks: the farm takes those needing the least shipping, this machine those with the most footage, and when
    this machine has nothing left it takes over a chunk a farm machine has held too long (the first result counts)"""
    def __init__(self, chunks):
        self.left, self.here_only, self.lock, self.failed = list(chunks), [], threading.Lock(), []
        self.inflight, self.done_ids, self.durations, self.dup, self.total = {}, set(), [], set(), len(chunks)

    def handed_out(self):
        """nothing left that a farm machine could take: stop asking for machines"""
        with self.lock:
            return not self.left

    def take(self, m=None):
        with self.lock:
            if m is None:
                pool = self.here_only or self.left
                ch = max(pool, key=lambda c: (len(c['needs']), -self.left.index(c) if c in self.left else 0)) if pool else None
            else:
                ch = min(self.left, key=lambda c: (len([d for d in c['needs'] if d not in m.sent]), self.left.index(c))) if self.left else None
            if ch:
                (self.here_only if ch in self.here_only else self.left).remove(ch)
                self.inflight[ch['id']] = (ch, time.time(), 'here' if m is None else m.name)
            return ch

    def straggler(self):
        """a chunk a farm machine has had for longer than 2.5 x a usual chunk (at least 90 s): rendered here too"""
        with self.lock:
            d = sorted(self.durations); limit = max(90.0, 2.5 * d[len(d) // 2]) if d else 150.0
            for cid, (ch, t, who) in sorted(self.inflight.items(), key=lambda kv: kv[1][1]):
                if who != 'here' and cid not in self.dup and time.time() - t > limit:
                    self.dup.add(cid); return ch
            return None

    def finish(self, ch, tmp, t0):
        """a result is in: it becomes the chunk's file unless another machine's already did (the first counts)"""
        with self.lock:
            if ch['id'] in self.done_ids:
                Path(tmp).unlink(missing_ok=True); return False
            os.replace(tmp, REPO / ch['out']); self.done_ids.add(ch['id']); self.inflight.pop(ch['id'], None)
            self.durations.append(time.time() - t0); return True

    def give_back(self, ch):
        """failed on a farm machine: this machine does it"""
        with self.lock:
            self.inflight.pop(ch['id'], None)
            if ch['id'] not in self.done_ids and ch['id'] not in self.dup:
                self.here_only.append(ch); self.failed.append(ch['id'])

    def is_done(self, ch=None):
        with self.lock:
            return ch['id'] in self.done_ids if ch else len(self.done_ids) == self.total


def _tries(ask):
    st = ask._state()
    return {'tries': sum(st.get('tries', {}).values()), 'after_s': st.get('ready_after', round(time.time() - ask.t0, 1))}


def run(chunks, ship, env, machines=3, local=None):
    """render the chunks ({'id', 'frames', 'out', 'needs', 'args'}) here and on up to `machines` Colab machines;
    returns what each did. `ship`: {'common': repo paths, 'system_files': paths, 'fetch': shell lines}."""
    t0 = time.time(); local = local or os.cpu_count(); env = dict(env or {}); tmp = tempfile.mkdtemp(prefix='farm_')
    common = tars(tracked() + ship.get('common', []), f'{tmp}/common', ship.get('system_files', ())) if machines else []
    work = Work(chunks); log = {'here': {'chunks': 0, 'frames': 0}}; lock = threading.Lock(); errors = []
    asks, ms, slots, here = [], [], {}, []

    def farm_worker(i):
        ask = G.Ask('farm'); asks.append(ask); last = 0     # again and again until a machine comes (colab_gpu.Ask)
        while not ask.got():
            if work.handed_out():
                ask.cancel(); slots[i] = {'machine': None, 'why': 'the work was handed out first', **_tries(ask)}; return
            if ask.over():
                slots[i] = {'machine': None, 'why': ask.line(), **_tries(ask)}; print(f'slot {i}: {ask.line()}', flush=True); return
            if time.time() - last > 60:
                last = time.time(); print(f'[{time.time() - t0:4.0f} s] slot {i}: {ask.line()}', flush=True)
            time.sleep(3)
        ask.take(); m = Machine(ask.got()[0]); ms.append(m); slots[i] = {'machine': m.name, **_tries(ask)}
        print(f'[{time.time() - t0:4.0f} s] {m.name} came ({slots[i]}); setting it up', flush=True)
        try:
            m.setup(common, ship, pins()); print(f'[{time.time() - t0:4.0f} s] {m.name}: {m.cores} cores, ready in {m.setup_s} s', flush=True)
        except Exception as e:
            m.error = f'setup: {e}'; print(m.name, 'not used:', str(e)[-300:], flush=True); return
        while True:
            ch = work.take(m)
            if ch is None:
                return
            try:
                t = time.time(); res = m.run(ch, env, tmp); m.phase = ('idle', time.time())
                if work.finish(ch, res, t):
                    m.chunks += 1; m.frames += ch['frames']
                    print(f'[{time.time() - t0:4.0f} s] {m.name}: {ch["id"]} in {time.time() - t:.0f} s', flush=True)
            except Exception as e:
                m.phase = ('idle', time.time())
                if work.is_done(ch):                    # this machine took it over meanwhile
                    continue
                where = [l.strip() for l in str(e).splitlines() if f'{REMOTE}/' in l][-1:]
                print(f'{m.name}: {ch["id"]} failed, done here instead: {" ".join(where)} {str(e).strip().splitlines()[-1][:200]}',
                      flush=True); work.give_back(ch)

    def here_worker():
        while not work.is_done():
            ch = work.take() or work.straggler()
            if ch is None:
                time.sleep(2); continue
            t = time.time(); res = REPO / (ch['out'] + '.here.tmp.mp4'); res.parent.mkdir(parents=True, exist_ok=True)
            args = [str(res.relative_to(REPO)) if a == ch['out'] else a for a in ch['args']]
            p = subprocess.Popen([sys.executable, *args, '--procs', str(local)], cwd=REPO, env={**os.environ, **env},
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
            here.append(p); err = p.communicate()[1]
            if p.returncode:
                if not work.is_done(ch):
                    with lock:
                        errors.append(f'{ch["id"]}: {err[-800:]}')
                    return
                continue
            if work.finish(ch, res, t):
                log['here']['chunks'] += 1; log['here']['frames'] += ch['frames']
                print(f'[{time.time() - t0:4.0f} s] here: {ch["id"]} in {time.time() - t:.0f} s'
                      + (' (taken over from a slow farm machine)' if ch['id'] in work.dup else ''), flush=True)

    import signal

    def _stop(*_):
        for p in here:                                  # this machine's chunk and its workers
            try:
                os.killpg(p.pid, 9) if hasattr(os, 'killpg') else p.kill()
            except OSError:
                pass
        for a in asks:
            a.cancel()
        for m in ms:
            G.stop(m.name)
        os._exit(1)
    signal.signal(signal.SIGTERM, _stop); signal.signal(signal.SIGINT, _stop)
    ths = [threading.Thread(target=farm_worker, args=(i + 1,), daemon=True) for i in range(max(0, min(machines, G.MAX_SESSIONS)))]
    ths.append(threading.Thread(target=here_worker, daemon=True))
    try:
        [t.start() for t in ths]
        while not work.is_done() and not errors and ths[-1].is_alive():   # never waits on a hung farm machine
            time.sleep(1)
        if errors or not work.is_done():
            raise RuntimeError('chunks failed here: ' + ' | '.join(errors or ['this machine stopped early']))
    finally:
        for a in asks:
            a.cancel()                                  # a machine that comes after this is stopped by its asker
        names = G.sessions() if ms else []
        for m in ms:
            if m.name in names:
                G.stop(m.name)
    stalled = {m.name: f'{m.phase[0]} for {time.time() - m.phase[1]:.0f} s' for m in ms
               if m.phase[0].startswith(('sending', 'rendering', 'downloading')) and time.time() - m.phase[1] > 60}
    for n, what in stalled.items():
        print(f'! {n} was still {what} when the work was done (taken over here)', flush=True)
    if work.failed:
        print(f'! {len(work.failed)} chunk(s) failed on the farm and were done here: a file the engine did not ship? '
              f'({", ".join(work.failed[:3])})', flush=True)
    return {'seconds': round(time.time() - t0, 1), 'slots': slots, 'failed_on_farm': work.failed, 'stalled': stalled,
            'taken_over': sorted(work.dup), 'machines': {m.name: {'cores': getattr(m, 'cores', 0),
            'setup_s': m.setup_s, 'chunks': m.chunks, 'frames': m.frames, 'error': m.error} for m in ms}, 'here': log['here']}


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    from . import engine
    engine.main([sys.argv[1], 'render', *sys.argv[2:]])


if __name__ == '__main__':
    main()
