"""The type layer of a plates build (labels, credits, counters, the alert card), with Remotion drawing only what moves
(docs/speed.md; backlog picture.type-static-layers). A text animates only in its first 0.6 s (it rises and fades in:
motion/src/plates.tsx → Text); then it holds and fades out, which is the same picture at a lower opacity. So Remotion
draws each text once at rest (a sprite), and every held or fading frame is made here from the sprites with Remotion's
own fade curve (Easing.bezier(0.22, 1, 0.36, 1)). Counters and alert cards move all the time: Remotion draws those
frames whole, as it draws every frame where a text is rising. Both renders use every core (Remotion's default is half
the cores, at most 8).

    from editor import typelayer
    typelayer.render(props, ov_dir, W, pub_dir, chromium)    # <ov_dir>/frame-NNNNNN.webp for the frames that carry type

Before (2026-12-02): Remotion drew all 2,043 frames of a minute on half the cores, ~4 min of a ~6 min build.
"""
import json, math, os, re, shutil, subprocess, tempfile, time
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import cv2

REPO = Path(__file__).resolve().parents[1]
MOTION = REPO / 'motion'
INTRO_S, FADE_IN_S, FADE_OUT_S, EARLY_S = 0.6, 0.45, 0.4, 0.01   # plates.tsx → Text (rise, fade in, fade out, show)


def bezier(x1, y1, x2, y2):
    """the easing of a CSS/Remotion cubic-bezier: u (time 0..1) → progress, solved to 1e-9"""
    def coord(t, a, b):
        return 3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t) + t ** 3

    def slope(t, a, b):
        return 3 * a * (1 - t) ** 2 + 6 * (b - a) * t * (1 - t) + 3 * (1 - b) * t * t

    def ease(u):
        if u <= 0:
            return 0.0
        if u >= 1:
            return 1.0
        lo, hi, t = 0.0, 1.0, u
        for _ in range(60):
            x = coord(t, x1, x2) - u
            if abs(x) < 1e-12:
                break
            if x > 0:
                hi = t
            else:
                lo = t
            d = slope(t, x1, x2)
            t = t - x / d if d > 1e-6 and lo < t - x / d < hi else (lo + hi) / 2
        return coord(t, y1, y2)
    return ease


EASE = bezier(0.22, 1, 0.36, 1)


def ramp(t, a, b):
    return EASE(min(1.0, max(0.0, (t - a) / (b - a))))


def text_alpha(l, t):
    """a text's opacity at t once it has risen (Text in plates.tsx), 0 when it is not drawn"""
    if t < l['at'] - EARLY_S:
        return 0.0
    return ramp(t, l['at'], l['at'] + FADE_IN_S) * ((1 - ramp(t, l['out'], l['out'] + FADE_OUT_S)) if l.get('out') else 1.0)


def plan(props):
    """which frames Remotion draws whole (something moves) and which are made here from the sprites"""
    fps = props['fps']; N = int(round(props['duration'] * fps)); moving = set()

    def span(a, b):
        moving.update(range(max(0, math.floor(a * fps)), min(N, math.ceil(b * fps) + 1)))
    for l in props.get('texts', []):
        span(l['at'] - EARLY_S, l['at'] + INTRO_S - 1e-9)
    for c in props.get('counters', []):
        span(c['from'] - EARLY_S, (c['out'] + FADE_OUT_S) if c.get('out') else props['duration'])
    for a in props.get('alerts', []):
        span(a['at'] - EARLY_S, a['out'] + 0.6)
    moving = {k for k in moving if k / fps >= 0}
    still = []
    for k in range(N):
        if k in moving:
            continue
        t = k / fps; on = [(i, text_alpha(l, t)) for i, l in enumerate(props.get('texts', []))
                           if t >= l['at'] + INTRO_S - 1e-9]
        on = [(i, a) for i, a in on if a > 0]
        if on:
            still.append((k, on))
    return sorted(moving), still, N


def remotion(props, out_dir, W, pub, chromium, frames):
    """one Remotion render of the composition with these props into PNGs, on every core; {frame index: path}"""
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(props, f, ensure_ascii=False); pj = f.name
    conc = max(1, min(os.cpu_count() or 1, frames))
    subprocess.run(['npx', 'remotion', 'render', 'src/index.ts', 'Plates', str(out_dir), '--sequence', '--image-format', 'png',
                    '--scale', str(W / 1920), '--props', pj, '--public-dir', str(pub), '--browser-executable', chromium,
                    '--concurrency', str(conc), '--log', 'warn'], check=True, cwd=MOTION)
    os.unlink(pj)
    return {int(re.findall(r'(\d+)\.png$', p.name)[0]): p for p in out_dir.glob('*.png')}


def _premul(path):
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim < 3 or a.shape[2] < 4:
        return None
    a = a.astype(np.float32) / 255; a[..., :3] *= a[..., 3:]
    return a


_SPRITES = {}


def _load(paths):
    _SPRITES.clear(); _SPRITES.update({int(i): _premul(p) for i, p in paths.items()})


def _write(path, pm):
    """premultiplied BGRA float → straight BGRA uint8, lossless WebP (alpha kept); False when nothing is drawn"""
    al = pm[..., 3:]
    if not (al > 0.5 / 255).any():
        return False
    rgb = np.where(al > 0, pm[..., :3] / np.maximum(al, 1e-6), 0)
    out = (np.clip(np.concatenate([rgb, al], 2), 0, 1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(str(path), out, [cv2.IMWRITE_WEBP_QUALITY, 101])
    return True


def _still(job):
    k, on, ov = job; pm = None
    for i, a in on:                                  # in the page's order: a later text lies over an earlier one
        s = _SPRITES[i]
        if s is None:
            continue
        pm = s * a if pm is None else s * a + pm * (1 - s[..., 3:] * a)
    return pm is not None and _write(Path(ov) / f'frame-{k:06d}.webp', pm)


def _moving(job):
    k, png, ov = job
    a = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim < 3 or a.shape[2] < 4 or not a[..., 3].any():
        return False
    cv2.imwrite(str(Path(ov) / f'frame-{k:06d}.webp'), a, [cv2.IMWRITE_WEBP_QUALITY, 101])
    return True


def render(props, ov, W, pub, chromium):
    """the overlay frames that carry type, as frame-NNNNNN.webp in `ov`; returns what was drawn where"""
    t0 = time.time(); ov = Path(ov); moving, still, N = plan(props); tmp = Path(tempfile.mkdtemp(prefix='type_'))
    try:
        texts = props.get('texts', []); T = {'frames': N, 'drawn_by_remotion': len(moving) + len(texts), 'made_here': len(still)}
        sp = remotion({**props, 'sprite': True}, tmp / 'sprites', W, pub, chromium, len(texts)) if texts else {}
        mv = remotion({**props, 'frames': moving}, tmp / 'moving', W, pub, chromium, len(moving)) if moving else {}
        T['remotion_s'] = round(time.time() - t0, 1)
        paths = {i: str(sp[i]) for i in range(len(texts)) if i in sp}; _load(paths)
        import sys                                   # forked workers share the sprites; elsewhere each loads them
        ctx = get_context('fork') if sys.platform.startswith('linux') else get_context('spawn')
        with ctx.Pool(os.cpu_count(), initializer=None if ctx.get_start_method() == 'fork' else _load, initargs=() if
                      ctx.get_start_method() == 'fork' else (paths,)) as pool:
            groups = {}                              # a hold is the same picture frame after frame: made once, linked
            for k, on in still:
                groups.setdefault(tuple((i, round(a, 5)) for i, a in on), []).append(k)
            firsts = [(ks[0], [(i, a) for i, a in key], str(ov)) for key, ks in groups.items()]
            made = dict(zip([f[0] for f in firsts], pool.map(_still, firsts, chunksize=4)))
            kept = 0
            for key, ks in groups.items():
                if made[ks[0]]:
                    src = ov / f'frame-{ks[0]:06d}.webp'
                    for k in ks[1:]:
                        os.link(src, ov / f'frame-{k:06d}.webp')
                    kept += len(ks)
            T['made_once'] = len(groups)
            kept += sum(pool.map(_moving, [(moving[f], str(p), str(ov)) for f, p in sorted(mv.items())], chunksize=16))
        T['kept'] = kept; T['seconds'] = round(time.time() - t0, 1)
        return T
    finally:
        shutil.rmtree(tmp, ignore_errors=True); _SPRITES.clear()
