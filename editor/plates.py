"""Build a picture test from a plates spec: footage plates cut and finished in code, type on top (Remotion "Plates"),
a final finish pass over everything, and the sound (voice + each plate's real sound, J/L offsets).

    python -m editor.plates projects/<p>/picture/<spec>.json [--draft] [--gpu] [--only-plates] [--skip-plates]

--draft   960x540 (the default for iteration; the user: "you should not render 1080p for preview"); 1080p only once the
          direction is liked. Pixel amounts (grain, weave, parallax) scale with the width, so the look carries over.
--gpu     plates, type and final finish on a Colab GPU in one pass (colab/render_job.py via editor/colab_gpu.py);
          the machine is asked for from the build's first second (lesson 57), then kept warm 5 min for the next build and stopped
          (editor/colab_gpu.py: reaper here + watchdog on the machine). Sound is mixed here meanwhile. No Colab: CPU.

The full spec format (camera push/track, speed, fades, tone keyframes, alerts, sfx, score, ducking): docs/picture.md.

Spec (times in the test's own seconds; `t0` = where the test starts on the voice timeline):
  {"t0": 37.6, "duration": 15.0, "fps": 25, "voice": ".cache/voice/voice_v9.wav",
   "plates": [{"id": "cctv", "src": ".cache/clips/x.mp4", "start": 0, "end": 4.13, "from": 4.0,
               "crop": {"scale": 1.12, "x": 0.5, "y": 1.0},          # cover-fit zoom and anchor (0..1)
               "finish": {"preset": "cctv", "set": {...}},           # editor/finish.py
               "sound": {"gain_db": -12, "lead": 0.0, "tail": 0.3}},  # the plate's own audio, J/L in seconds
              {"id": "talat", "photo": "...jpg", "depth": "...png", "parallax": {...}, "start": 4.13, "end": 7.97}],
   "texts": [...], "counters": [...],                                # motion/src/plates.tsx
   "final": {"preset": "graphic", "set": {...}},
   "room": [{"start": 4.13, "end": 7.97, "gain_db": -42}],          # quiet air (pink noise, low-passed) in code
   "sounds": [{"src": ".cache/clips/x.mp4", "from": 12.0, "start": 3.0, "end": 9.0, "gain_db": -16}]}  # footage drawn
                                                                     # inside a made plate (a clip window): its sound
Outputs in projects/<p>/.cache/<spec name>[_draft]/.
"""
import argparse, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path
import numpy as np
import cv2
from . import finish as F
from . import parallax as PX
from . import sfx as SFX

REPO = Path(__file__).resolve().parents[1]
MOTION = REPO / 'motion'


def sh(cmd, **k):
    subprocess.run(cmd, check=True, **k)


def plate_video(pl, pdir, out, fps, W=1920, H=1080):
    """cut, cover-fit with zoom/anchor, finish every frame in code"""
    src = str(pdir / pl['src']); dur = pl['end'] - pl['start'] + pl.get('handle', 0.2)
    c = pl.get('crop', {}); z = c.get('scale', 1.0); ax, ay = c.get('x', 0.5), c.get('y', 0.5)
    vf = (f"scale=w='max({W}/iw,{H}/ih)*{z}*iw':h=-2,"
          f"crop={W}:{H}:x='(iw-{W})*{ax}':y='(ih-{H})*{ay}',fps={fps},format=rgb24")
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(pl.get('from', 0)), '-t', str(dur), '-i', src, '-vf', vf,
                           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    fin = pl.get('finish', {}); P = F.params_from(fin.get('preset', 'photo'), None, fin.get('set'))
    i = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        wr.stdin.write(F.finish(fr, P, t=i / fps, frame=i, seed=fin.get('seed', 7)).tobytes()); i += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    return i


def segment(pl, pdir, out, fps, n, W, H, crf=12):
    """cut and cover-fit a video plate to exactly n frames at W x H (no finish): the GPU does the rest"""
    c = pl.get('crop', {}); z = c.get('scale', 1.0); ax, ay = c.get('x', 0.5), c.get('y', 0.5)
    sp = pl.get('speed', 1.0)                    # < 1: slow motion (frames are repeated/blended by fps)
    vf = (f"setpts=PTS/{sp},scale=w='max({W}/iw,{H}/ih)*{z}*iw':h=-2,"
          f"crop={W}:{H}:x='(iw-{W})*{ax}':y='(ih-{H})*{ay}',fps={fps}")
    sh(['ffmpeg', '-v', 'error', '-y', '-ss', str(pl.get('from', 0)), '-t', str(n / fps * sp + 0.5), '-i', str(pdir / pl['src']), '-vf', vf,
        '-frames:v', str(n), '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf), '-pix_fmt', 'yuv420p', str(out)])


def plate_photo(pl, pdir, out, fps, W=1920, H=1080):
    px = pl.get('parallax', {}); fin = pl.get('finish', {})
    return PX.render(str(pdir / pl['photo']), str(pdir / pl['depth']), str(out), dur=pl['end'] - pl['start'] + pl.get('handle', 0.2), fps=fps, W=W, H=H,
                     zoom=px.get('zoom', [1.03, 1.10]), shift=px.get('shift', [-8, 2]), focus=px.get('focus', 0.5), dof=px.get('dof', 7),
                     center=px.get('center', [0.5, 0.6]), zc=px.get('zc', [0.5, 0.5]), preset=fin.get('preset', 'photo'), finish_over=fin.get('set'))


def wind(dur, sr=48000, seed=9):
    """mountain wind in code: band-limited noise with slow gusts, stereo decorrelated"""
    r = np.random.default_rng(seed); out = []
    t = np.arange(int(dur * sr)) / sr
    for ch in range(2):
        n = r.standard_normal(len(t)).astype(np.float32)
        b = np.cumsum(n); b -= np.convolve(b, np.ones(2400) / 2400, mode='same')   # remove rumble below ~20 Hz
        hp = n - np.convolve(n, np.ones(6) / 6, mode='same')                       # a little air on top
        g = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + r.uniform(0, 6)) * np.sin(2 * np.pi * 0.047 * t + r.uniform(0, 6))
        x = (b / (np.abs(b).max() + 1e-9) + 0.04 * hp) * g
        out.append(x)
    x = np.stack(out, 1); x /= np.abs(x).max() + 1e-9
    env = np.clip(t / 0.8, 0, 1) * np.clip((dur - t) / 0.6, 0, 1)
    return x * env[:, None]


def alert_tone(dur, sr=48000, seed=0):
    """the public-warning attention signal in code: 853 Hz + 960 Hz together (as cell-broadcast alerts use), pulsed,
    soft attack, a little room; meant to sit low under the voice"""
    t = np.arange(int(dur * sr)) / sr
    x = 0.5 * np.sin(2 * np.pi * 853 * t) + 0.5 * np.sin(2 * np.pi * 960 * t)
    pulse = (np.sin(2 * np.pi * 2.0 * t - np.pi / 2) * 0.5 + 0.5) ** 0.6           # two pulses a second
    env = np.clip(t / 0.03, 0, 1) * np.clip((dur - t) / 0.35, 0, 1)
    x = x * pulse * env
    k = np.zeros(int(0.09 * sr)); k[0] = 1; k[-1] = 0.25                          # a short early reflection
    x = np.convolve(x, k)[:len(t)]
    x /= np.abs(x).max() + 1e-9
    return np.stack([x, np.roll(x, 11)], 1)


def room_tone(dur, sr=48000, seed=5):
    """quiet air in code: pink-ish noise, low-passed, slow swell"""
    r = np.random.default_rng(seed); n = r.standard_normal(int(dur * sr)).astype(np.float32)
    b = np.cumsum(n); b -= np.convolve(b, np.ones(4800) / 4800, mode='same')          # brown-ish, DC removed
    b /= np.abs(b).max() + 1e-9
    k = np.exp(-np.arange(2000) / 400.0); b = np.convolve(b, k / k.sum(), mode='same')  # soften the top
    env = np.clip(np.arange(len(b)) / (0.6 * sr), 0, 1) * np.clip((len(b) - np.arange(len(b))) / (0.6 * sr), 0, 1)
    return np.stack([b * env, np.roll(b, 37) * env], 1)


def _files(x):
    """every project file a spec names (strings under .cache/)"""
    if isinstance(x, dict):
        return [f for v in x.values() for f in _files(v)]
    if isinstance(x, list):
        return [f for v in x for f in _files(v)]
    return [x] if isinstance(x, str) and x.startswith('.cache/') and '.' in x.rsplit('/', 1)[-1] else []


SOUND_KEYS = {'about', 'voice', 'score', 'music', 'room', 'sfx', 'lufs', 'end_fade', 'duck', 'music_duck'}


def reused_picture(spec, pdir, other, draft):
    """the finished picture of an earlier build whose spec differs only in sound (a new score, a remix): nothing to
    rebuild on a GPU (round 10: two scores under the r9a picture). Refuses when any picture key differs."""
    op = Path(other); op = op if op.is_absolute() else pdir / 'picture' / op
    o = json.load(open(op)); diff = sorted(k for k in set(spec) | set(o) if k not in SOUND_KEYS and spec.get(k) != o.get(k))
    if diff:
        raise SystemExit(f'--reuse-picture {op.name}: the picture differs ({diff}); build it')
    d = pdir / '.cache' / (op.stem + ('_draft' if draft else ''))
    for f in (d / 'job' / 'out' / 'finished.mp4', d / 'finished.mp4'):
        if f.exists():
            return f, op.stem
    raise SystemExit(f'--reuse-picture: no finished picture in {d}; build {op.name} first')


# what makes the picture before the final finish: a change here makes every kept picture-before-the-finish obsolete
PICTURE_CODE = ['colab/render_job.py', 'editor/gpu_finish.py', 'editor/finish.py', 'editor/parallax.py', 'editor/typelayer.py',
                'editor/plates.py', 'motion/src/plates.tsx']


def picture_key(spec, pdir, W, H):
    """everything the picture before the final finish depends on: the spec without its finish and sound, the size, the
    files it reads (size and time) and the code that draws it"""
    import hashlib
    pic = {k: v for k, v in spec.items() if k not in SOUND_KEYS | {'final', 'gpu_policy'}}
    stats = [(f, (pdir / f).stat().st_size, int((pdir / f).stat().st_mtime)) for f in sorted(set(_files(pic))) if (pdir / f).exists()]
    code = hashlib.sha1(b''.join(open(REPO / f, 'rb').read() for f in PICTURE_CODE if (REPO / f).exists())).hexdigest()
    return hashlib.sha1(json.dumps([pic, W, H, stats, code], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def prefinal_path(spec, pdir, W, H):
    return pdir / '.cache' / 'prefinal' / f'{picture_key(spec, pdir, W, H)}_{W}x{H}.mp4'


def _finish_range(args):
    src, dst, P, fps, k0, k1, seed = args
    W, H = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                    '-of', 'csv=p=0:s=x', src], capture_output=True, text=True, check=True).stdout.strip().split('x'))
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{k0 / fps:.6f}', '-i', src, '-frames:v', str(k1 - k0), '-f', 'rawvideo',
                           '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
    k = k0
    while k < k1:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        wr.stdin.write(F.finish(np.frombuffer(b, np.uint8).reshape(H, W, 3), P, t=k / fps, frame=k, seed=seed).tobytes()); k += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    return k - k0


def finish_only(spec, pf, out, fps, N, T):
    """the picture is the same as an earlier build's but for its final finish: only the finish runs again, on every
    core here (the clean finish: ~30 s a minute of picture on 4 cores, against a whole rebuild; backlog
    picture.finish-only-pass, round 17's grain removal rebuilt seven scenes for 35 min)"""
    from multiprocessing import get_context
    t0 = time.time(); fin = spec.get('final', {'preset': 'graphic'}); P = F.params_from(fin.get('preset', 'graphic'), None, fin.get('set'))
    n = max(1, min(os.cpu_count() or 1, N // 50)); cuts = [round(i * N / n) for i in range(n + 1)]
    segs = [str(out / f'finish_{i:02d}.mp4') for i in range(n)]
    ctx = get_context('fork') if sys.platform.startswith('linux') else get_context('spawn')
    with ctx.Pool(n) as pool:
        done = pool.map(_finish_range, [(str(pf), segs[i], P, fps, cuts[i], cuts[i + 1], 3) for i in range(n)])
    if sum(done) != N:
        raise RuntimeError(f'finish only: {sum(done)} of {N} frames')
    lst = out / 'finish_parts.txt'; lst.write_text(''.join(f"file '{p}'\n" for p in segs))
    finished = out / 'finished.mp4'
    sh(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(finished)])
    for p in segs:
        os.unlink(p)
    T['gpu'] = f'finish only: the picture before the finish was kept ({pf.name}); the new finish ran here on {n} cores'
    T['finish_only_s'] = round(time.time() - t0, 1)
    return finished


def keep_prefinal(finished, pf):
    """after a build: keep the picture before its finish, under the key of what made it"""
    src = Path(finished).parent / 'prefinal.mp4'
    if src.exists():
        pf.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), pf)


def build(spec_path, only_plates=False, skip_plates=False, draft=False, gpu=False, reuse=None):
    sp = Path(spec_path).resolve(); spec = json.load(open(sp))
    pdir = sp.parent.parent                       # projects/<p>
    missing = sorted(set(m for m in _files(spec) if not (pdir / m).exists()))
    if missing:                                   # say what is missing before any machine starts (lesson 56)
        raise SystemExit(f'missing for this build: {missing}\n→ python -m editor kit {pdir.name} (it downloads the assets '
                         'from Drive, remakes depth maps, and runs the scripts that make our own shots: assets.json '
                         '`made_by`); a file nobody lists there: add it to picture/assets.json first')
    W, H = (960, 540) if draft else (1920, 1080)
    name = sp.stem + ('_draft' if draft else ''); out = pdir / '.cache' / name; out.mkdir(parents=True, exist_ok=True)
    fps = spec.get('fps', 25); dur = spec['duration']; T = {}; t_start = time.time()
    pf = prefinal_path(spec, pdir, W, H)
    if reuse:
        finished, src = reused_picture(spec, pdir, reuse, draft); T['gpu'] = f'picture reused from {src} (same picture spec); sound mixed on this machine'
    elif pf.exists() and not (only_plates or skip_plates):
        finished = finish_only(spec, pf, out, fps, int(round(dur * fps)), T)
    elif gpu:
        finished = build_gpu(spec, pdir, out, W, H, fps, dur, T, draft=draft); keep_prefinal(finished, pf)
    else:
        finished = build_cpu(spec, pdir, out, name, W, H, fps, dur, only_plates, skip_plates)
        if finished is None:
            return
    t0 = time.time()
    final = mix_and_mux(spec, pdir, out, name, dur, finished)
    T['sound_and_mux'] = round(time.time() - t0, 1); T['total'] = round(time.time() - t_start, 1)
    json.dump(T, open(out / 'timing.json', 'w'), indent=1); print('timing', T)
    stamp(final, sp, W, H, draft, T)
    from .improve import log                      # the ledger: are we getting faster? (docs/improve.md)
    log('picture.build', pdir.name, f"{name}, {dur:g} s ({T.get('gpu', 'cpu')})", T['total'],
        {k: v for k, v in T.items() if k != 'remote' and isinstance(v, (int, float, str))})
    print(final)
    return final


def stamp(final, sp, W, H, draft, T):
    """the build stamp beside the video (<video>.build.json): what the desk shows the user about how a round was made.
    `editor round` refuses a video without one (or with one that no longer matches the file) unless the round says how
    it was made: a desk copy or another compressed render is never a source (lesson 56)."""
    json.dump({'builder': 'editor.plates', 'spec': os.path.relpath(sp, REPO), 'built': time.strftime('%Y-%m-%d %H:%M'),
               'size': f'{W}x{H}', 'draft': bool(draft), 'ran_on': str(T.get('gpu', 'this machine (CPU path)')),
               'from': 'the original footage, photos and voice named in the spec', 'seconds': T.get('total'),
               'bytes': os.path.getsize(final), 'gpu_run': T.get('gpu_run'), 'gpu_err': T.get('gpu_err'),
               'gpu_failures': T.get('gpu_failures')},
              open(str(final) + '.build.json', 'w'), indent=1)


def overlay_props(spec, fps, dur, overlay):
    return {'fps': fps, 'width': 1920, 'height': 1080, 'duration': dur, 'plates': [], 'texts': spec.get('texts', []),
            'counters': spec.get('counters', []), 'alerts': spec.get('alerts', []), 'overlay': overlay,
            'fonts': spec.get('fonts', [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900']])}


def build_gpu(spec, pdir, out, W, H, fps, dur, T, draft=True):
    """the job (plates finished, type laid over, final finish, encode) on a Colab GPU, raced by this machine's CPU.
    A machine is asked for from the first second (colab_gpu.Ask: T4 and L4 side by side, again and again); once the
    package is ready the same job starts here on the CPU (drafts at once, full size after CPU_AFTER_S); a GPU that comes
    in time runs it too, and the first finished result is used (race). Round 8 (2026-12-03) asked each GPU kind once,
    gave up after 6.6 min and only then started the CPU; the user: "usually its just temporary unavailable"."""
    from . import colab_gpu as CG
    N = int(round(dur * fps))
    ask = CG.Ask(spec.get('gpu_policy', 'draft'))          # asking starts now, while the package is made
    try:
        job = out / 'job'
        if job.exists():
            shutil.rmtree(job)
        (job / 'editor').mkdir(parents=True)
        for f in ['finish.py', 'parallax.py', 'gpu_finish.py']:
            shutil.copy(REPO / 'editor' / f, job / 'editor' / f)
        (job / 'editor' / '__init__.py').write_text('')
        shutil.copy(REPO / 'colab' / 'render_job.py', job / 'render_job.py')
        plates = []; t1 = time.time()
        for pl in spec['plates']:
            f0, f1 = int(round(pl['start'] * fps)), int(round(pl['end'] * fps)); fin = pl.get('finish', {})
            P = F.params_from(fin.get('preset', 'photo'), None, fin.get('set'))
            e = {'id': pl['id'], 'f0': f0, 'f1': f1, 'finish': P, 'seed': fin.get('seed', 7),
                 'push': pl.get('push'), 'push_center': pl.get('push_center'), 'push_track': pl.get('push_track'), 'fade_in': pl.get('fade_in', 0), 'fade_out': pl.get('fade_out', 0)}
            if 'photo' in pl:
                shutil.copy(pdir / pl['photo'], job / f"{pl['id']}_photo{Path(pl['photo']).suffix}")
                d = cv2.imread(str(pdir / pl['depth']), cv2.IMREAD_UNCHANGED)
                k = min(1.0, 1.6 * W / d.shape[1])     # depth only needs about the frame's size
                cv2.imwrite(str(job / f"{pl['id']}_depth.png"), cv2.resize(d, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else d)
                e.update(kind='photo', photo=f"{pl['id']}_photo{Path(pl['photo']).suffix}", depth=f"{pl['id']}_depth.png",
                         parallax=pl.get('parallax', {}), seed=fin.get('seed', 11),
                         frames_total=int(round((pl['end'] - pl['start'] + pl.get('handle', 0.2)) * fps)))
            else:
                segment(pl, pdir, job / f"{pl['id']}.mp4", fps, f1 - f0, W, H, crf=12 if W >= 1920 else 17)
                e.update(kind='video', file=f"{pl['id']}.mp4")
            plates.append(e)
        T['segments'] = round(time.time() - t1, 1); t1 = time.time()
        print('segments done;', ask.line(), flush=True)
        props = json.dumps(overlay_props(spec, fps, dur, True), ensure_ascii=False, sort_keys=True)
        # the type layer is kept by its content, shared by every spec of the project: three versions of a minute that
        # differ in one plate render their text once, not three times (round 9: 3 x ~200 s for identical type)
        import hashlib
        tl = pdir / '.cache' / 'type_layers' / f"{hashlib.sha1(props.encode()).hexdigest()[:16]}_{W}x{H}"
        tl.mkdir(parents=True, exist_ok=True)
        pj = tl / 'overlay_props.json'; ov = tl / 'overlay'
        same = pj.exists() and pj.read_text() == props and (ov / 'done').exists()
        if not same:
            render_overlay(pj, props, ov, pdir, out, W, T)
        else:
            T['type_layer'] = 'reused'
        (job / 'overlay').mkdir()
        for f in ov.glob('*.webp'):
            os.link(f, job / 'overlay' / f.name)
        T['type_frames'] = len(list((job / 'overlay').glob('*.webp')))
        fin = spec.get('final', {'preset': 'graphic'})
        enc = ['-c:v', 'h264_nvenc', '-preset', 'p5', '-tune', 'hq', '-rc', 'vbr', '-cq', '17' if W >= 1920 else '23', '-b:v', '0']
        json.dump({'width': W, 'height': H, 'fps': fps, 'frames': N, 'plates': plates, 'final_seed': 3, 'encoder': enc,
                   'final': F.params_from(fin.get('preset', 'graphic'), None, fin.get('set'))}, open(job / 'job.json', 'w'))
        return race(job, ask, T, spec.get('gpu_policy', 'draft'), cpu_after=0 if draft else CPU_AFTER_S)
    finally:
        ask.cancel()                                       # no-op once a machine was taken


CPU_AFTER_S = 600    # full-size builds: the CPU joins the race after 10 min without a GPU (it takes about 25 min there)


def _progress(log):
    """the last progress line of a render_job run (PLATES k/n or FINAL i/N), for the heartbeat"""
    try:
        lines = [l for l in Path(log).read_text().splitlines() if l.startswith(('PLATES', 'FINAL'))]
        return lines[-1] if lines else 'starting'
    except OSError:
        return 'starting'


def race(job, ask, T, policy, cpu_after=0):
    """run the packed job here on the CPU and on a Colab GPU once one comes; the first finished.mp4 wins, the other
    run is stopped. Prints a heartbeat every 30 s, so a stall shows in a minute, not after twenty (lesson 56)."""
    from . import colab_gpu as CG
    t0 = time.time(); cpu = None; th = None; machine = None; res = {}; cancel = threading.Event()
    cpu_out = job.parent / 'cpu_out'; cpu_log = job.parent / 'cpu_run.log'; beat = 0; winner = None

    def start_cpu(why):
        nonlocal cpu
        if cpu_out.exists():
            shutil.rmtree(cpu_out)
        print(f'[{time.time() - t0:5.0f} s] this machine starts the job on its CPU ({why})', flush=True)
        cpu = subprocess.Popen([sys.executable, '-u', str(job / 'render_job.py'), str(job), '--cpu', '--out', str(cpu_out)],
                               stdout=open(cpu_log, 'w'), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        T['cpu_started_at'] = round(time.time() - t0, 1)

    def run_gpu(name):
        try:
            res['T'] = CG.run_job(name, job, 'render_job.py', cancel=cancel); res['gpu'] = 'ok'
        except CG.Cancelled:
            res['gpu'] = 'cancelled'
        except Exception as e:                  # noqa: BLE001
            res['gpu'] = 'failed'; res['err'] = str(e)[-600:]

    try:
        while winner is None:
            now = time.time() - t0
            if cpu is None and now >= cpu_after and (cpu_after == 0 or th is None):   # full size: only without a GPU run
                start_cpu('racing the GPU' if ask.got() else 'no GPU yet; Colab is still being asked')
            if th is None and ask.got():
                prog = _progress(cpu_log) if cpu else ''
                late = prog.startswith('FINAL') and int(prog.split()[1].split('/')[0]) > 0.75 * int(prog.split()[1].split('/')[1])
                machine = ask.got(); ask.take()
                if late:                        # the CPU is nearly done: the GPU would not beat it
                    print(f'[{now:5.0f} s] {machine[1]} came, but the CPU is nearly done ({prog}): not used', flush=True)
                    res['gpu'] = 'not needed'; th = False
                else:
                    print(f'[{now:5.0f} s] {machine[1]} {machine[0]} ready: the job goes up to it', flush=True)
                    T['gpu_ready_after'] = round(now, 1)
                    th = threading.Thread(target=run_gpu, args=(machine[0],), daemon=True); th.start()
            if th and not th.is_alive() and res.get('gpu') == 'ok':
                winner = 'gpu'; break
            if th and not th.is_alive() and res.get('gpu') == 'failed':
                print(f'[{now:5.0f} s] the GPU run on {machine[0]} failed: {res["err"][-300:]}', flush=True)
                T.setdefault('gpu_failures', []).append(f'{machine[1]}: {res["err"].strip().splitlines()[-1][:160] if res["err"].strip() else "?"}')
                if cpu is None:
                    start_cpu('the GPU run failed')
                CG.stop(machine[0]); machine = None             # a machine whose run failed or went silent is not reused
                prog = _progress(cpu_log) if cpu else ''
                half = prog.startswith('FINAL') and int(prog.split()[1].split('/')[0]) > 0.5 * int(prog.split()[1].split('/')[1])
                if len(T['gpu_failures']) <= 1 and not half:   # once: another machine, while the CPU carries on
                    print(f'[{now:5.0f} s] asking Colab for another machine', flush=True)
                    ask.cancel(); ask = CG.Ask(policy); th = None; res.clear()
                else:
                    th = False; res['gpu'] = 'gave up after a failed run'
            if cpu is not None and cpu.poll() is not None:
                if cpu.returncode == 0:
                    winner = 'cpu'; break
                if 'cpu_failed' not in res:
                    res['cpu_failed'] = 1; print('the CPU run failed:\n' + cpu_log.read_text()[-1500:], flush=True)
                if (th is None and ask.over()) or (th is not None and th is not False and not th.is_alive()) or th is False:
                    raise RuntimeError('both runs failed (see above)')
            if cpu is None and th is None and ask.over():
                start_cpu('Colab gave no machine')
            if time.time() - beat >= 30:
                beat = time.time()
                g = (f'{machine[1]} running the job' if th else ask.line()) if th is not False else 'GPU not used'
                print(f'[{now:5.0f} s] CPU: {_progress(cpu_log) if cpu else "waiting"} | GPU: {g}', flush=True)
            time.sleep(2)
    finally:
        if winner != 'gpu':
            cancel.set()
        if winner == 'gpu' and cpu is not None and cpu.poll() is None:
            cpu.kill(); cpu.wait()
        ask.cancel()
        if machine:
            busy = th and th.is_alive()
            idle = winner == 'gpu' or th is False       # it won, or came too late to be used: either way it is free
            if idle and isinstance(policy, str) and policy in CG.WARM_POLICIES and machine[0] in CG.sessions():
                CG.release(machine[0], machine[1], policy)          # the next build in a few minutes reuses it
            else:
                print('stopping', machine[0], '(its run was still going)' if busy else '', flush=True); CG.stop(machine[0])
    T['race'] = winner; T['raced_for'] = round(time.time() - t0, 1)
    T['gpu_run'] = res.get('gpu', 'never started')             # what the GPU side did, even when the CPU won (lesson 71:
    if res.get('err'):                                         # round 17's scene 7 lost its T4 run and nothing said why)
        T['gpu_err'] = res['err'][-300:]
    elif winner == 'cpu' and th:
        T['gpu_run'] = 'still running when the CPU finished'
    if winner == 'gpu':
        T['gpu'] = machine[1]; T.update({'job_' + k: v for k, v in res['T'].items()})
        T['remote'] = json.load(open(job / 'out' / 'timing.json'))
        return job / 'out' / 'finished.mp4'
    tried = ask._state().get('tries', {})
    T['gpu'] = 'none: this machine\'s CPU (' + ('finished first' if machine else 'Colab gave no machine; asked ' +
                                                   ', '.join(f'{k} {v} time' + ('s' if v != 1 else '') for k, v in tried.items())) + ')'
    T['job_local'] = round(time.time() - t0 - T.get('cpu_started_at', 0), 1)
    T['remote'] = json.load(open(cpu_out / 'timing.json'))
    return cpu_out / 'finished.mp4'


def render_overlay(pj, props, ov, pdir, out, W, T):
    """the type layer alone, transparent, frames without type left out, lossless WebP: Remotion draws only what moves
    and each text once at rest, the held and fading frames are made from those (editor/typelayer.py; minute r9a:
    ~4 min → 26 s, the same frames within 2.5/255)"""
    t1 = time.time()
    if ov.exists():
        shutil.rmtree(ov)
    ov.mkdir(parents=True); pj.write_text(props)
    from .media import chromium
    from . import typelayer
    pub = out / 'pub'                       # the type layer needs only the fonts: a tiny public dir renders faster
    pub.mkdir(exist_ok=True)
    if not (pub / 'fonts').exists():
        os.symlink(pdir / '.cache' / 'fonts', pub / 'fonts')
    R = typelayer.render(json.loads(props), ov, W, pub, chromium())
    (ov / 'done').write_text(str(R['kept'])); T['type_layer'] = round(time.time() - t1, 1)
    T['type_drawn_by_remotion'] = R['drawn_by_remotion']; T['type_made_once'] = R.get('made_once', 0)


def build_cpu(spec, pdir, out, name, W, H, fps, dur, only_plates, skip_plates):
    # 1. plates
    plates = []
    for pl in spec['plates']:
        f = out / f"plate_{pl['id']}.mp4"
        if not skip_plates or not f.exists():
            (plate_photo if 'photo' in pl else plate_video)(pl, pdir, f, fps, W=W, H=H)
            print('plate', pl['id'])
        plates.append({'src': f'{name}/plate_{pl["id"]}.mp4', 'start': pl['start'], 'end': pl['end'], 'from': 0})
    if only_plates:
        return
    # 2. type on top (Remotion), public dir = .cache
    props = {'fps': fps, 'width': 1920, 'height': 1080, 'duration': dur, 'plates': plates, 'texts': spec.get('texts', []),
             'counters': spec.get('counters', []), 'fonts': spec.get('fonts', [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900']])}
    pj = out / 'props.json'; json.dump(props, open(pj, 'w'), ensure_ascii=False)
    comp = out / 'comp.mp4'
    from .media import chromium
    sh(['npx', 'remotion', 'render', 'src/index.ts', 'Plates', str(comp), '--props', str(pj), '--public-dir', str(pdir / '.cache'),
        '--browser-executable', chromium(), '--codec', 'h264', '--crf', '12', '--scale', str(W / 1920),
        '--concurrency', str(os.cpu_count()), '--log', 'warn'], cwd=MOTION)     # every core (Remotion's default: half)
    # 3. final finish over everything (type included)
    fin = spec.get('final', {'preset': 'graphic'})
    finished = out / 'finished.mp4'
    F.video(str(comp), str(finished), F.params_from(fin.get('preset', 'graphic'), None, fin.get('set')), fps=fps, seed=3)
    return finished


def mix_and_mux(spec, pdir, out, name, dur, finished):
    # 4. sound: voice + plate sound (J/L) + room tone in code
    t0 = spec['t0']; sr = 48000
    mix = out / 'mix.wav'
    inputs = ['-ss', str(t0), '-t', str(dur), '-i', str(pdir / spec['voice'])]
    filt = ['[0:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.0[v]']; labels = ['[v]']; k = 1
    for pl in spec['plates']:
        s = pl.get('sound')
        if not s or s.get('mute') or ('src' not in pl and 'audio' not in s) or (pl.get('speed', 1) != 1 and 'audio' not in s):
            continue
        lead, tail = s.get('lead', 0), s.get('tail', 0.3)
        length = pl['end'] - pl['start'] + lead + tail
        if 'audio' in s:     # a cleaned stem (e.g. Demucs voices without the channel's music), from `audio_from` seconds
            inputs += ['-ss', str(max(0, s.get('audio_from', 0) - lead)), '-t', str(length), '-i', str(pdir / s['audio'])]
        else:
            inputs += ['-ss', str(max(0, pl.get('from', 0) - lead)), '-t', str(length), '-i', str(pdir / pl['src'])]
        delay = int(max(0, pl['start'] - lead) * 1000)
        filt.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:d={max(0.05, lead)},"
                    f"afade=t=out:st={max(0, length - tail - 0.05)}:d={tail + 0.05},volume={s.get('gain_db', -14)}dB,adelay={delay}|{delay}[a{k}]")
        labels.append(f'[a{k}]'); k += 1
    for snd in spec.get('sounds', []):      # sound of footage drawn inside a made plate (a clip window over the map)
        lead, tail = snd.get('lead', 0.2), snd.get('tail', 0.4); length = snd['end'] - snd['start'] + lead + tail
        inputs += ['-ss', str(max(0, snd.get('from', 0) - lead)), '-t', str(length), '-i', str(pdir / snd['src'])]
        delay = int(max(0, snd['start'] - lead) * 1000)
        filt.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:d={max(0.05, lead)},"
                    f"afade=t=out:st={max(0, length - tail - 0.05)}:d={tail + 0.05},volume={snd.get('gain_db', -16)}dB,adelay={delay}|{delay}[a{k}]")
        labels.append(f'[a{k}]'); k += 1
    for j, rm in enumerate(spec.get('room', [])):
        import soundfile as sf
        gen = wind if rm.get('kind') == 'wind' else room_tone
        f = out / f'room_{j}.wav'; sf.write(str(f), gen(rm['end'] - rm['start'], sr, 5 + j), sr)
        inputs += ['-i', str(f)]; delay = int(rm['start'] * 1000)
        filt.append(f"[{k}:a]lowpass=f={rm.get('lowpass', 3500)},volume={rm.get('gain_db', -40)}dB,adelay={delay}|{delay}[a{k}]"); labels.append(f'[a{k}]'); k += 1
    for j, fx in enumerate(spec.get('sfx', [])):          # sound made in code at a moment of the picture
        import soundfile as sf
        f = out / f'sfx_{j}.wav'
        if fx['kind'] in SFX.KINDS:        # a move's designed sound (editor/sfx.py), placed by its peak: `at` is the cut
            sf.write(str(f), SFX.make(sr=sr, **fx), sr); start = fx['at'] - SFX.peak_of(**fx)
        else:
            sf.write(str(f), {'alert': alert_tone}[fx['kind']](fx['dur'], sr), sr); start = fx['start']
        inputs += ['-i', str(f)]; delay = int(max(0.0, start) * 1000)
        filt.append(f"[{k}:a]volume={fx.get('gain_db', -24)}dB,adelay={delay}|{delay}[a{k}]"); labels.append(f'[a{k}]'); k += 1
    # music: CC-licensed score cut to the picture (start offset in the track, fades), on its own bus with a gentler duck
    mlabels = []
    music = list(spec.get('music', []))
    if spec.get('score'):              # a score composed in code for this picture (score/): one file, the length of the picture
        sc = spec['score']
        music.append({'src': str(pdir / sc['file']), 'from': 0, 'start': 0, 'end': dur, 'fade_in': 0.01, 'fade_out': 0.05,
                      'gain_db': sc.get('gain_db', 0)})
    for j, mu in enumerate(music):
        length = mu['end'] - mu['start']
        inputs += ['-ss', str(mu.get('from', 0)), '-t', str(length + 0.05), '-i', os.path.expanduser(mu['src'])]
        delay = int(mu['start'] * 1000); fi, fo2 = mu.get('fade_in', 1.0), mu.get('fade_out', 1.0)
        filt.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:d={fi},afade=t=out:st={max(0, length - fo2)}:d={fo2},"
                    + (f"lowpass=f={mu['lowpass']}," if mu.get('lowpass') else '') + f"volume={mu.get('gain_db', -22)}dB,adelay={delay}|{delay}[m{k}]")
        mlabels.append(f'[m{k}]'); k += 1
    # the voice leads: every other sound sits on one bus that ducks under it (sidechain), so clip sound, beds and
    # effects never mask a word (Hydrogen QA r5: the CCTV rumble masked "حتى جا زلزال الحوز")
    du = spec.get('duck', {'threshold': 0.03, 'ratio': 5, 'attack': 15, 'release': 350, 'makeup': 1})
    fo = spec.get('end_fade', 0.5)
    md = spec.get('music_duck', {'threshold': 0.05, 'ratio': 2.5, 'attack': 40, 'release': 600})
    if len(labels) > 1 or mlabels:
        n_keys = (1 if len(labels) > 1 else 0) + (1 if mlabels else 0)
        filt.append(f"[v]asplit={n_keys + 1}[vm]" + ''.join(f'[vk{i}]' for i in range(n_keys)))
        outs = ['[vm]']; ki = 0
        if len(labels) > 1:
            filt.append(''.join(labels[1:]) + f"amix=inputs={len(labels) - 1}:normalize=0:duration=longest,apad[bus]")
            filt.append(f"[bus][vk{ki}]sidechaincompress=threshold={du['threshold']}:ratio={du['ratio']}:attack={du['attack']}:release={du['release']}:makeup={du['makeup']}[busd]")
            outs.append('[busd]'); ki += 1
        if mlabels:
            filt.append(''.join(mlabels) + (f"amix=inputs={len(mlabels)}:normalize=0:duration=longest," if len(mlabels) > 1 else 'anull,') + "apad[mus]")
            filt.append(f"[mus][vk{ki}]sidechaincompress=threshold={md['threshold']}:ratio={md['ratio']}:attack={md['attack']}:release={md['release']}[musd]")
            outs.append('[musd]')
        filt.append(''.join(outs) + f"amix=inputs={len(outs)}:normalize=0:duration=first,afade=t=out:st={max(0, dur - fo)}:d={fo},alimiter=limit=0.95[m]")
    else:
        filt.append(f"[v]afade=t=out:st={max(0, dur - fo)}:d={fo},alimiter=limit=0.95[m]")
    raw = out / 'mix_raw.wav'
    sh(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(filt), '-map', '[m]', '-t', str(dur), str(raw)])
    # loudness: YouTube plays at about -14 LUFS; a preview goes to -15 with -1.5 dBTP headroom
    sh(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', f"loudnorm=I={spec.get('lufs', -15)}:TP=-1.5:LRA=11", '-ar', '48000', str(mix)])
    final = out / f'{name}.mp4'
    sh(['ffmpeg', '-v', 'error', '-y', '-i', str(finished), '-i', str(mix), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac',
        '-b:a', '256k', '-shortest', str(final)])
    return final


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec'); ap.add_argument('--only-plates', action='store_true'); ap.add_argument('--skip-plates', action='store_true')
    ap.add_argument('--draft', action='store_true', help='960x540 (iteration)'); ap.add_argument('--gpu', action='store_true', help='on a Colab GPU')
    ap.add_argument('--reuse-picture', metavar='SPEC', help='a spec that differs only in sound: its finished picture is reused, the sound mixed anew')
    a = ap.parse_args()
    build(a.spec, a.only_plates, a.skip_plates, a.draft, a.gpu, a.reuse_picture)
