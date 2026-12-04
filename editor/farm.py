"""The render farm: a long frame-by-frame render spread over Colab CPU machines and this one, so a round never waits on
this machine's 4 cores. The user (2026-12-04), after round 17: "its seems you default to chose the slowest routes, you
have access to more powerful machines like colab's instances ... yet you leaving me painfully waiting each time".

    python -m editor.farm ENGINE SCENE [SCENE ...] [--env K=V ...] [--machines 3] [--local 4] [--w 960] [--chunk 20]
    e.g. python -m editor.farm projects/ma-indar/picture/r15_world.py s4 s5 --env WORLD_BEATS=r18_beats WORLD_FINISH=none

ENGINE is a frame engine with the farm contract (projects/ma-indar/picture/r15_world.py):
    farm_plan(scenes, Wd, chunk_s) → {'chunks': [{'id', 'frames', 'out', 'needs', 'args'}],
        'joins': {final: {'frames', 'parts'}}, 'common': [repo paths], 'system_files': [paths], 'fetch': [shell], 'env': {}}
    python ENGINE <chunk args> [--procs N]   renders one chunk to its 'out'
How, as measured on 2026-12-04 (round 17's world, 2,664 frames: 200 s on the farm, 335 s here alone, ~600 s before
the profile of lesson 70):
- Machines: Colab CPU high-RAM (8 cores), asked through the brain's one asker (`colab_gpu.Ask`, policy 'farm'): again
  and again, side by side for each slot, until one comes or the work is all handed out. A refusal is temporary (the
  user, 2026-12-03); it is never read as an outage (lesson 71). Colab allows 3 machines at once; idle build machines
  kept warm give up their slots. This machine works from the first second, on the chunks whose footage it has.
- Shipping from a cloud session runs at ~2.5 MB/s and Colab refuses one upload over ~80 MB, so a machine gets only:
  the repo's tracked files and the plan's `common` files (tars of at most 25 MB); the image libraries at this machine's
  versions (pip: chunks from different machines must match, or the joins would show); public data fetched by the
  machine itself (`fetch`: the Natural Earth raster in ~20 s); and per chunk, the footage frames it reads.
- Chunks are handed out as machines free up: the farm takes those needing the least shipping, this machine those with
  the most footage. A chunk that fails on a farm machine is done here. Segments are joined without re-encoding, and
  each final is checked for its frame count.
- Every machine is stopped at the end, also on failure; the asker's watchdog on each releases it if this process
  vanishes. Machines with no name here are never touched (they may be the user's: `colab_gpu.strays`).
"""
import argparse, importlib.util, json, os, shlex, subprocess, sys, tarfile, tempfile, threading, time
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


def load_engine(path, env):
    os.environ.update(env)
    p = (REPO / path).resolve(); sys.path.insert(0, str(p.parent))
    spec = importlib.util.spec_from_file_location('farm_engine', p); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def tracked():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=REPO, capture_output=True, check=True).stdout.decode().split('\0')
    return [f for f in out if f and (REPO / f).is_file()]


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

    def setup(self, common, plan, pin):
        """a machine from the asker (its watchdog already runs): the files, the same libraries, the public data"""
        t = time.time()
        self.put(common)
        setup = '\n'.join(['set -e', f'cd {REMOTE}', 'if [ -d _system ]; then cp -r _system/. / && rm -rf _system; fi',
                           '(pip uninstall -q -y opencv-python opencv-contrib-python opencv-python-headless >/dev/null 2>&1; '
                           f'pip install -q {" ".join(pin)}) > /content/pip.log 2>&1 &', 'PIP=$!', *plan['fetch'],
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
        need = [d for d in ch['needs'] if d not in self.sent]
        if need:
            self.put(tars(need, f'{tmp}/{self.name}_{ch["id"]}', gz=False)); self.sent |= set(need)
        envs = ' '.join(f'{k}={shlex.quote(v)}' for k, v in env.items())
        ok, out = self.sh(f'cd {REMOTE} && {envs} python3 ' + ' '.join(shlex.quote(a) for a in ch['args']))
        if not ok:
            raise RuntimeError(out[-1500:])
        dst = REPO / ch['out']; dst.parent.mkdir(parents=True, exist_ok=True); dst.unlink(missing_ok=True)
        rc, out = self.cli('download', '-s', self.name, f'{REMOTE}/{ch["out"]}', str(dst), timeout=900)
        if rc or not dst.exists() or dst.stat().st_size == 0:
            raise RuntimeError('download: ' + out[-400:])


class Work:
    """the chunks left; the farm takes those needing the least shipping, this machine those with the most footage"""
    def __init__(self, chunks):
        self.left, self.here_only, self.out, self.lock = list(chunks), [], 0, threading.Lock()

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
                (self.here_only if ch in self.here_only else self.left).remove(ch); self.out += 1
            return ch

    def done(self, back=None):
        with self.lock:
            self.out -= 1
            if back:
                self.here_only.append(back)


def _tries(ask):
    st = ask._state()
    return {'tries': sum(st.get('tries', {}).values()), 'after_s': st.get('ready_after', round(time.time() - ask.t0, 1))}


def join(plan, chunks):
    by = {c['id']: c for c in chunks}
    for final, j in plan['joins'].items():
        parts = [REPO / by[i]['out'] for i in j['parts']]
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
            f.write(''.join(f"file '{p}'\n" for p in parts)); lst = f.name
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', str(REPO / final)], check=True)
        n = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries',
                                'stream=nb_read_packets', '-of', 'csv=p=0', str(REPO / final)], capture_output=True, text=True).stdout.strip())
        if n != j['frames']:
            raise RuntimeError(f'{final}: {n} frames, expected {j["frames"]}')
        print(f'{final}: {n} frames', flush=True)


def farm(engine, scenes, env=None, machines=3, local=4, Wd=960, chunk_s=20):
    t0 = time.time(); env = dict(env or {}); E = load_engine(engine, env)
    plan = E.farm_plan(scenes, Wd, chunk_s); chunks = plan['chunks']; env.update(plan.get('env', {}))
    frames = sum(c['frames'] for c in chunks); print(f'{len(chunks)} chunks, {frames} frames; planned in {time.time() - t0:.0f} s', flush=True)
    tmp = tempfile.mkdtemp(prefix='farm_')
    common = tars(tracked() + plan['common'], f'{tmp}/common', plan.get('system_files', ()))
    work = Work(chunks); log = {'here': {'chunks': 0, 'frames': 0}}; lock = threading.Lock(); errors = []
    asks, ms, slots = [], [], {}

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
            m.setup(common, plan, pins()); print(f'[{time.time() - t0:4.0f} s] {m.name}: {m.cores} cores, ready in {m.setup_s} s', flush=True)
        except Exception as e:
            m.error = f'setup: {e}'; print(m.name, 'not used:', str(e)[-300:], flush=True); return
        while True:
            ch = work.take(m)
            if ch is None:
                return
            try:
                t = time.time(); m.run(ch, env, tmp); m.chunks += 1; m.frames += ch['frames']; work.done()
                print(f'[{time.time() - t0:4.0f} s] {m.name}: {ch["id"]} in {time.time() - t:.0f} s', flush=True)
            except Exception as e:
                print(f'{m.name}: {ch["id"]} failed, done here instead: {str(e)[-300:]}', flush=True); work.done(back=ch)

    def here_worker():
        while True:
            ch = work.take()
            if ch is None:
                if work.out == 0 and not work.left and not work.here_only:
                    return
                time.sleep(2); continue
            t = time.time()
            r = subprocess.run([sys.executable, *ch['args'], '--procs', str(local)], cwd=REPO, env={**os.environ, **env},
                               capture_output=True, text=True)
            if r.returncode:
                with lock:
                    errors.append(f'{ch["id"]}: {r.stderr[-800:]}')
                work.done(); continue
            log['here']['chunks'] += 1; log['here']['frames'] += ch['frames']; work.done()
            print(f'[{time.time() - t0:4.0f} s] here: {ch["id"]} in {time.time() - t:.0f} s', flush=True)

    import signal

    def _stop(*_):
        for a in asks:
            a.cancel()
        for m in ms:
            G.stop(m.name)
        os._exit(1)
    signal.signal(signal.SIGTERM, _stop); signal.signal(signal.SIGINT, _stop)
    ths = [threading.Thread(target=farm_worker, args=(i + 1,), daemon=True) for i in range(max(0, min(machines, G.MAX_SESSIONS)))]
    if local:
        ths.append(threading.Thread(target=here_worker, daemon=True))
    try:
        [t.start() for t in ths]; [t.join() for t in ths]
        if not local:                                   # nobody here took work: what the farm left or gave back is done now
            for ch in work.here_only + work.left:
                print('here (the farm left it):', ch['id'], flush=True)
                subprocess.run([sys.executable, *ch['args']], cwd=REPO, env={**os.environ, **env}, check=True)
        if errors:
            raise RuntimeError('chunks failed here: ' + ' | '.join(errors))
        join(plan, chunks)
    finally:
        for a in asks:
            a.cancel()                                  # a machine that comes after this is stopped by its asker
        names = G.sessions()
        for m in ms:
            if m.name in names:
                G.stop(m.name)
    secs = round(time.time() - t0, 1)
    detail = {'frames': frames, 'chunks': len(chunks), 'slots': slots, 'machines': {m.name: {'cores': getattr(m, 'cores', 0),
              'setup_s': m.setup_s, 'chunks': m.chunks, 'frames': m.frames, 'error': m.error} for m in ms}, 'here': log['here'],
              'frames_per_s': round(frames / secs, 1)}
    print(json.dumps(detail), flush=True)
    try:
        from .improve import log as ledger_log
        ledger_log('picture.farm', os.environ.get('FARM_PROJECT', ''), f'{Path(engine).name} {" ".join(scenes)}: {frames} frames', secs, detail)
    except Exception as e:
        print('ledger:', e)
    return detail


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('engine'); ap.add_argument('scenes', nargs='+')
    ap.add_argument('--env', nargs='*', default=[]); ap.add_argument('--machines', type=int, default=3)
    ap.add_argument('--local', type=int, default=4); ap.add_argument('--w', type=int, default=960); ap.add_argument('--chunk', type=int, default=20)
    a = ap.parse_args()
    farm(a.engine, a.scenes, dict(kv.split('=', 1) for kv in a.env), a.machines, a.local, a.w, a.chunk)


if __name__ == '__main__':
    main()
