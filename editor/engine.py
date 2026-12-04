"""Frame engines: the one machinery for any picture drawn frame by frame in code (a project's world or animation, a
practice drill, a study of a reference), so every new engine is fast from its first render, whatever it draws
(lessons 70-72; the guide: docs/speed.md). A project writes only what is unique to it, how a frame looks; this module
measures it, refuses what would make the user wait, picks the fastest route and renders only what changed.

    python -m editor.engine ENGINE profile [SCENE ...] [--at T ...]   ms a frame, hot spots, suspects, each route's time
    python -m editor.engine ENGINE still T [T ...]                    frames to look at (OUT/stills)
    python -m editor.engine ENGINE sweep SCENE [--every 2]            one contact sheet of a scene, before any render
    python -m editor.engine ENGINE render SCENE [SCENE ...]           the fastest route, changed chunks only
                [--here | --farm] [--over-budget "why"] [--machines 3] [--w 960]
    python -m editor.engine ENGINE range SCENE K0 K1 OUT [--procs N]  one chunk (what farm machines run)

The engine (a .py file anywhere in the repo) provides FPS, OUT (a Path for renders, stills and chunks), scenes()
-> {name: (t0, t1)} and frame(T, W) -> an H x W x 3 uint8 array, the same for the same T on any machine. Optional:
    warm(T, W)          load what every frame shares (rasters, fonts, outlines) once, before the workers fork
    needs(t0, t1, W)    make the media frames in [t0, t1) read (extracted once, here); return their repo paths: a farm
                        machine is sent exactly these
    inputs(t0, t1)      everything frames in [t0, t1) depend on besides code, JSON-able (their elements, camera keys,
                        media stats): a chunk renders again only when this or the code changed; without it, any change
                        renders everything again
    data_modules()      module names that are data covered by inputs() (left out of the code's fingerprint)
    env_vars()          the environment variables the engine reads (sent to every machine, part of the fingerprint)
    common(), system_files(), fetch()   what a farm machine needs: repo paths (every file a frame reads, derived ones
                        too: depth maps, caches), system files, shell lines that fetch public data on the machine itself
    final(scene)        the joined video's path (default OUT/<scene>.mp4); size(W) -> (W, H) (default 16:9)
Import everything a frame uses at the top of the engine: the fingerprint sees the modules loaded after one frame.
"""
import argparse, cProfile, hashlib, importlib.util, json, math, multiprocessing as mp, os, pstats, subprocess, sys, tempfile, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BUDGET_S, BUDGET_X = 120, 1.5     # a draft render: at most 2 min + 1.5 x its picture's duration (the user, 2026-12-04:
                                  # "I don't want to wait an hour or so for few preview minuets, that's insane")
CHUNK_S = 10                      # seconds a chunk; boundaries never move, so an unchanged chunk is found again
FARM = {'machines': 3, 'cores': 8, 'setup_s': 70}   # Colab CPU high-RAM through colab_gpu.Ask (measured 2026-12-04)
HERE_MAX_S = 120                  # a job this machine does in 2 min stays here; longer ones go to the farm
SUSPECT_CALLS, SUSPECT_SHARE = 1000, 0.30          # calls of our own code a frame, or one call's share of the time
ENCODE = ['-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p']
MACHINERY = {'editor.engine', 'editor.farm', 'editor.colab_gpu', 'editor.improve', 'editor.bridge', 'editor.studio'}
_E = None                         # the engine, in a worker


def load(path):
    p = Path(path) if os.path.isabs(path) else (REPO / path)
    p = p.resolve(); name = 'engine_' + p.stem
    if name in sys.modules:
        return sys.modules[name]
    for d in (str(REPO), str(p.parent)):
        if d not in sys.path:
            sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(name, p); E = importlib.util.module_from_spec(spec)
    sys.modules[name] = E; spec.loader.exec_module(E); E.__engine_path__ = str(p.relative_to(REPO))
    return E


def hook(E, name, *a, default=None):
    f = getattr(E, name, None)
    return f(*a) if callable(f) else default


def size(E, W):
    return hook(E, 'size', W) or (W, W * 9 // 16)


def project_of(E):
    parts = Path(E.__engine_path__).parts
    return parts[1] if parts[0] == 'projects' else parts[0]


# ---- what a render is made of: chunks, their fingerprints, what is already there ----------------------------------
def chunks(E, names, W):
    fps = E.FPS; step = max(1, int(round(getattr(E, 'CHUNK_S', CHUNK_S) * fps))); sc = E.scenes(); out = []
    for n in names:
        t0, t1 = sc[n]; k0, k1 = int(round(t0 * fps)), int(round(t1 * fps))
        for a in range(k0, k1, step):
            out.append({'scene': n, 'k0': a, 'k1': min(k1, a + step), 'frames': min(k1, a + step) - a})
    return out


def code_fp(E):
    """the source of every repo module loaded (after warm-up and a frame), the machinery and data modules left out"""
    data = set(hook(E, 'data_modules', default=[]) or []) if callable(getattr(E, 'inputs', None)) else set()
    files = set()
    for k, m in list(sys.modules.items()):
        f = getattr(m, '__file__', None)
        if f and k not in MACHINERY and k.split('.')[-1] not in data and os.path.realpath(f).startswith(str(REPO) + os.sep):
            files.add(os.path.realpath(f))
    h = hashlib.sha1()
    for f in sorted(files):
        h.update(os.path.relpath(f, REPO).encode()); h.update(open(f, 'rb').read())
    return h.hexdigest()


def fingerprint(E, ch, W, cfp):
    inp = hook(E, 'inputs', ch['k0'] / E.FPS, ch['k1'] / E.FPS)
    env = {k: os.environ.get(k) for k in (hook(E, 'env_vars', default=[]) or [])}
    blob = json.dumps({'code': cfp, 'inputs': inp, 'W': W, 'env': env, 'encode': ENCODE, 'at': [ch['scene'], ch['k0'], ch['k1']]},
                      sort_keys=True, default=str)
    return hashlib.sha1(blob.encode()).hexdigest()[:12]


def chunk_path(E, ch):
    return Path(E.OUT) / 'chunks' / f"{ch['scene']}_{ch['k0']:06d}_{ch['k1']:06d}_{ch['key']}.mp4"


# ---- measuring: ms a frame, where the time goes, what the routes would take ----------------------------------------
def measure(E, W, Ts):
    times = []
    for T in Ts:
        t = time.perf_counter(); E.frame(T, W); times.append(time.perf_counter() - t)
    n = min(3, len(Ts)); pr = cProfile.Profile(); pr.enable()
    for T in Ts[:n]:
        E.frame(T, W)
    pr.disable()
    st = pstats.Stats(pr).stats; tot = sum(v[2] for v in st.values()) or 1e-9; rows = []
    for (f, line, fn), (cc, nc, tt, ct, _) in st.items():
        ours = f.startswith(str(REPO))
        rows.append({'where': f'{os.path.relpath(f, REPO) if ours else os.path.basename(f)}:{line} {fn}', 'calls': round(nc / n),
                     'ms': round(tt / n * 1000, 1), 'share': round(tt / tot, 2), 'ours': ours})
    rows.sort(key=lambda r: -r['ms'])
    sus = [r for r in rows if (r['ours'] and r['calls'] >= SUSPECT_CALLS) or r['share'] >= SUSPECT_SHARE]
    return {'ms': round(1000 * sum(times) / len(times), 1), 'ms_max': round(1000 * max(times), 1), 'hot': rows[:10], 'suspects': sus[:6]}


def routes(frames, ms, here_cores, n_chunks=1, start_s=4.0):
    """seconds here and on the farm: the frames' work spread over the cores, plus each chunk's start (a process loading
    what frames share), plus the farm's machines being set up (~70 s, measured 2026-12-04)"""
    work = frames * ms / 1000; cores = FARM['machines'] * FARM['cores'] + here_cores; workers = FARM['machines'] + 1
    here = work / (here_cores * 0.9) + n_chunks * start_s + 5
    farm = FARM['setup_s'] + work / (cores * 0.85) + math.ceil(n_chunks / workers) * start_s + 10
    return round(here), round(farm)


def report(m, frames, fps, here, farm, budget):
    print(f"a frame: {m['ms']:.0f} ms (max {m['ms_max']:.0f}); {frames} frames ({frames / fps:.0f} s of picture)")
    print(f"here ({os.cpu_count()} cores): ~{here / 60:.1f} min · farm: ~{farm / 60:.1f} min · budget: {budget / 60:.1f} min")
    print('where the time goes (a frame):')
    for r in m['hot'][:8]:
        print(f"   {r['ms']:7.1f} ms  {r['share']:4.0%}  {r['calls']:6d} calls  {r['where']}")
    for r in m['suspects']:
        print(f"   ! suspect: {r['where']} ({r['calls']} calls, {r['share']:.0%} of a frame): per-frame waste? (docs/speed.md)")


def samples(E, todo, k=12):
    ks = [c['k0'] + i for c in todo for i in range(c['frames'])]
    return [ks[int(i * (len(ks) - 1) / max(1, k - 1))] / E.FPS for i in range(min(k, len(ks)))] if ks else []


# ---- rendering ------------------------------------------------------------------------------------------------------
def _job(args):
    T, W = args
    return _E.frame(T, W).tobytes()


def _init(path, env):
    """a worker started fresh (Windows, macOS): it loads the engine itself"""
    global _E
    os.environ.update(env); _E = load(path)


def pool(E, procs):
    """workers for frames: forked where that is safe (Linux: they share what warm() loaded), started fresh elsewhere
    (Windows has no fork; macOS frameworks break with it), so the engine runs on any agent's machine"""
    if sys.platform.startswith('linux'):
        return mp.get_context('fork').Pool(procs)
    return mp.get_context('spawn').Pool(procs, initializer=_init, initargs=(E.__engine_path__, dict(os.environ)))


def render_range(E, scene, k0, k1, out, W, procs=None):
    """frames [k0, k1) to an mp4, on every core of this machine (the farm runs this on each machine)"""
    global _E
    _E = E; fps = E.FPS; Wd, Hd = size(E, W); out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    hook(E, 'needs', k0 / fps, k1 / fps, W); hook(E, 'warm', k0 / fps, W)    # shared before the fork
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(fps),
                           '-i', '-', *ENCODE, str(out)], stdin=subprocess.PIPE)
    with pool(E, procs or os.cpu_count()) as workers:
        for b in workers.imap(_job, [(k / fps, W) for k in range(k0, k1)], chunksize=25):
            wr.stdin.write(b)
    wr.stdin.close(); wr.wait()
    if wr.returncode:
        raise RuntimeError(f'encoding {out} failed')
    print(scene, k1 - k0, 'frames →', out, flush=True)


def join(E, names, plan, W):
    for n in names:
        parts = [chunk_path(E, c) for c in plan if c['scene'] == n]; final = Path(hook(E, 'final', n) or Path(E.OUT) / f'{n}.mp4')
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
            f.write(''.join(f"file '{p}'\n" for p in parts)); lst = f.name
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', str(final)], check=True)
        got = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries',
                                  'stream=nb_read_packets', '-of', 'csv=p=0', str(final)], capture_output=True, text=True).stdout.strip())
        want = sum(c['frames'] for c in plan if c['scene'] == n)
        if got != want:
            raise RuntimeError(f'{final}: {got} frames, expected {want}')
        print(f'{final}: {got} frames', flush=True)
        for c in plan:                                   # older versions of these chunks are no longer needed
            if c['scene'] == n:
                for old in chunk_path(E, c).parent.glob(f"{n}_{c['k0']:06d}_{c['k1']:06d}_*.mp4"):
                    if old != chunk_path(E, c):
                        old.unlink()


def render(E, names, W=960, here_only=False, reason=None, machines=3, force_farm=False):
    """the fastest route for the scenes: only chunks whose fingerprint changed, measured and checked against the budget
    first; here when it is short, else the farm (editor/farm.py); then joined and logged"""
    t0 = time.time(); plan = chunks(E, names, W); fps = E.FPS
    hook(E, 'warm', plan[0]['k0'] / fps, W); E.frame(plan[0]['k0'] / fps, W)          # what frames load, before the fingerprint
    cfp = code_fp(E)
    for c in plan:
        c['key'] = fingerprint(E, c, W, cfp)
    todo = [c for c in plan if not chunk_path(E, c).exists()]
    frames = sum(c['frames'] for c in todo); total = sum(c['frames'] for c in plan)
    print(f'{len(plan)} chunks, {total} frames; {len(plan) - len(todo)} unchanged, {frames} frames to render', flush=True)
    detail = {'frames': total, 'rendered': frames, 'unchanged_chunks': len(plan) - len(todo), 'route': 'nothing to render'}
    if todo:
        m = measure(E, W, samples(E, todo)); here, farm = routes(frames, m['ms'], os.cpu_count(), len(todo))
        budget = BUDGET_S + BUDGET_X * frames / fps; report(m, frames, fps, here, farm, budget)
        route = 'farm' if force_farm else 'here' if (here_only or here <= HERE_MAX_S) else 'farm'
        best = here if route == 'here' else farm
        detail.update(ms=m['ms'], suspects=[r['where'] for r in m['suspects']], projected_s=best, budget_s=round(budget), route=route)
        if best > budget and not reason:
            raise SystemExit(f"over budget: ~{best / 60:.1f} min for {frames / fps:.0f} s of picture (budget {budget / 60:.1f} min).\n"
                             "Fix the hot spots above first (docs/speed.md), or pass --over-budget \"why\" (it goes to the ledger).")
        if reason:
            detail['over_budget_reason'] = reason
        print(f'route: {route}', flush=True)
        for c in todo:
            c['needs'] = hook(E, 'needs', c['k0'] / fps, c['k1'] / fps, W, default=[]) or []
            c['out'] = str(chunk_path(E, c).relative_to(REPO)); c['id'] = Path(c['out']).stem
            c['args'] = ['-m', 'editor.engine', E.__engine_path__, 'range', c['scene'], str(c['k0']), str(c['k1']), c['out'], '--w', str(W)]
        from . import farm as F
        env = {k: os.environ[k] for k in (hook(E, 'env_vars', default=[]) or []) if k in os.environ}
        ship = {'common': hook(E, 'common', default=[]) or [], 'system_files': hook(E, 'system_files', default=[]) or [],
                'fetch': hook(E, 'fetch', default=[]) or []}
        detail['run'] = F.run(todo, ship, env, machines=0 if route == 'here' else machines, local=os.cpu_count())
    join(E, names, plan, W)
    secs = round(time.time() - t0, 1); detail['ratio_to_picture'] = round(secs / max(1e-9, total / fps), 2)
    print(f'done in {secs / 60:.1f} min ({detail["ratio_to_picture"]}x the picture)', flush=True)
    from .improve import log
    log('picture.engine', project_of(E), f'{Path(E.__engine_path__).name} {" ".join(names)}: {frames}/{total} frames', secs, detail)
    return detail


# ---- looking ----------------------------------------------------------------------------------------------------------
def still(E, Ts, W):
    d = Path(E.OUT) / 'stills'; d.mkdir(parents=True, exist_ok=True); from PIL import Image
    hook(E, 'warm', Ts[0], W)
    for T in Ts:
        Image.fromarray(E.frame(T, W)).save(d / f'still_{T:.2f}.png'); print(d / f'still_{T:.2f}.png')


def sweep(E, scene, every, W):
    """a frame every `every` seconds of a scene on one sheet: what a render would show, in seconds, not minutes"""
    global _E
    from PIL import Image, ImageDraw
    _E = E; t0, t1 = E.scenes()[scene]; Ts = [t0 + every / 2 + i * every for i in range(max(1, int((t1 - t0) / every)))]
    hook(E, 'warm', Ts[0], W); Wd, Hd = size(E, W)
    with pool(E, os.cpu_count()) as workers:
        fr = workers.map(_job, [(T, W) for T in Ts])
    tw, cols = 320, 4; th = tw * Hd // Wd; rows = math.ceil(len(Ts) / cols)
    sheet = Image.new('RGB', (cols * tw, rows * (th + 18)), (16, 16, 16)); dr = ImageDraw.Draw(sheet)
    import numpy as np
    for i, (T, b) in enumerate(zip(Ts, fr)):
        im = Image.fromarray(np.frombuffer(b, np.uint8).reshape(Hd, Wd, 3)).resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * (th + 18); sheet.paste(im, (x, y)); dr.text((x + 4, y + th + 3), f'{T:.1f} s', fill=(230, 230, 230))
    out = Path(E.OUT) / 'stills' / f'sweep_{scene}.png'; out.parent.mkdir(parents=True, exist_ok=True); sheet.save(out); print(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('engine'); ap.add_argument('cmd', choices=['profile', 'still', 'sweep', 'render', 'range'])
    ap.add_argument('args', nargs='*'); ap.add_argument('--w', type=int, default=960); ap.add_argument('--procs', type=int)
    ap.add_argument('--here', action='store_true'); ap.add_argument('--farm', action='store_true')
    ap.add_argument('--over-budget'); ap.add_argument('--machines', type=int, default=3)
    ap.add_argument('--every', type=float, default=2.0); ap.add_argument('--at', type=float, nargs='*')
    a = ap.parse_args(argv); E = load(a.engine)
    if a.cmd == 'range':
        render_range(E, a.args[0], int(a.args[1]), int(a.args[2]), REPO / a.args[3], a.w, a.procs)
    elif a.cmd == 'still':
        still(E, [float(x) for x in a.args], a.w)
    elif a.cmd == 'sweep':
        sweep(E, a.args[0], a.every, a.w)
    elif a.cmd == 'render':
        render(E, a.args, a.w, a.here, a.over_budget, a.machines, a.farm)
    else:
        names = a.args or list(E.scenes()); plan = chunks(E, names, a.w)
        Ts = a.at or samples(E, plan); hook(E, 'warm', Ts[0], a.w); E.frame(Ts[0], a.w)
        frames = sum(c['frames'] for c in plan); m = measure(E, a.w, Ts); here, farm = routes(frames, m['ms'], os.cpu_count(), len(plan))
        report(m, frames, E.FPS, here, farm, BUDGET_S + BUDGET_X * frames / E.FPS)


if __name__ == '__main__':
    main()
