"""Film finish in code: grain, halation, bloom, light leak, gate weave, chromatic aberration, flicker, vignette, tone.

The user (r3, 2026-12-01): effects that code can do are done in code, controllable — no generated or stock overlays.
Every effect is procedural and deterministic (seeded by `seed` + frame number), every parameter can be a number or a
keyframe list `[[t_seconds, value], ...]` (linear), so a shot's finish is data in the cut JSON like everything else.

    python -m editor.finish IN.png OUT.png [--preset archive] [--t 2.0] [--set grain.amount=0.06 ...]
    python -m editor.finish IN.mp4 OUT.mp4 [--preset cctv] [--fps 25]          # frames through ffmpeg pipes

Order (as light travels): tone → leak (in front of the lens) → halation/bloom (in the emulsion) → CA (lens) →
vignette → weave (gate) → flicker → grain (on top, per frame).
"""
import argparse, json, math, subprocess, sys
import numpy as np
import cv2

PRESETS = {
    # archive TV / old footage: visible weave, warm halation, real grain, slight CA
    'archive': {'tone': {'lift': 0.025, 'contrast': 1.06, 'sat': 0.9, 'warm': 0.02},
                'halation': {'amount': 0.32, 'threshold': 0.62, 'radius': 0.022, 'tint': [1.0, 0.36, 0.14]},
                'bloom': {'amount': 0.10, 'threshold': 0.75, 'radius': 0.010},
                'ca': {'amount': 0.0012},
                'vignette': {'amount': 0.42, 'inner': 0.45, 'outer': 1.15},
                'weave': {'amp': 0.9, 'jitter': 0.25, 'freq': 0.7},
                'flicker': {'amp': 0.012},
                'grain': {'amount': 0.055, 'size': 1.4, 'chroma': 0.25}},
    # security camera: cold, crushed, no film weave (digital), heavier digital-ish grain
    'cctv': {'tone': {'lift': 0.03, 'contrast': 1.12, 'sat': 0.55, 'warm': -0.03},
             'halation': {'amount': 0.18, 'threshold': 0.7, 'radius': 0.018, 'tint': [0.9, 0.75, 0.55]},
             'bloom': {'amount': 0.08, 'threshold': 0.8, 'radius': 0.01},
             'ca': {'amount': 0.0008},
             'vignette': {'amount': 0.5, 'inner': 0.4, 'outer': 1.1},
             'flicker': {'amp': 0.02},
             'grain': {'amount': 0.06, 'size': 1.1, 'chroma': 0.15}},
    # still photograph: clean, gentle grain and glow, no weave
    'photo': {'tone': {'lift': 0.015, 'contrast': 1.04, 'sat': 0.92, 'warm': 0.015},
              'halation': {'amount': 0.16, 'threshold': 0.72, 'radius': 0.02, 'tint': [1.0, 0.45, 0.2]},
              'bloom': {'amount': 0.06, 'threshold': 0.8, 'radius': 0.012},
              'vignette': {'amount': 0.35, 'inner': 0.5, 'outer': 1.2},
              'grain': {'amount': 0.035, 'size': 1.2, 'chroma': 0.2}},
    # the clean finish (video r16, the user: grain "makes the video look low res ... my eyes feel a fatigue"; pros choose
    # their effects deliberately): no grain, no glow; local contrast and a light sharpen so the footage pops; a soft edge
    'clean': {'tone': {'lift': 0.0, 'contrast': 1.05, 'sat': 1.0, 'warm': 0.0},
              'clarity': {'amount': 0.22, 'radius': 0.012}, 'sharpen': {'amount': 0.35, 'radius': 0.8},
              'vignette': {'amount': 0.16, 'inner': 0.6, 'outer': 1.35}},
    # graphics / type on a matte: only what keeps a flat matte alive
    'graphic': {'vignette': {'amount': 0.3, 'inner': 0.55, 'outer': 1.25},
                'grain': {'amount': 0.03, 'size': 1.2, 'chroma': 0.1},
                'halation': {'amount': 0.12, 'threshold': 0.7, 'radius': 0.015, 'tint': [1.0, 0.5, 0.2]}},
}


def val(v, t):
    """number, or keyframes [[t, v], ...] (linear, held outside), or a list of numbers (a vector)"""
    if isinstance(v, list) and v and isinstance(v[0], list):
        ts = [k[0] for k in v]
        if t <= ts[0]:
            return v[0][1]
        if t >= ts[-1]:
            return v[-1][1]
        for (t0, a), (t1, b) in zip(v, v[1:]):
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0)
                if isinstance(a, list):
                    return [x + (y - x) * f for x, y in zip(a, b)]
                return a + (b - a) * f
    return v


def smooth_noise(t, seed, freq):
    """deterministic smooth 1-D noise in [-1, 1]: sum of three sines with seeded phases"""
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 2 * math.pi, 3); fr = freq * np.array([1.0, 1.73, 2.91])
    return float(np.sum(np.sin(2 * math.pi * fr * t + ph) * np.array([0.6, 0.3, 0.1])))


def blur(img, sigma):
    """large gaussian via a downscaled pass (halation radii are 1-3% of the frame)"""
    h, w = img.shape[:2]
    k = max(1, int(sigma / 6))
    small = cv2.resize(img, (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sigma / k)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def tone(x, p, t):
    lift = val(p.get('lift', 0), t); con = val(p.get('contrast', 1), t)
    sat = val(p.get('sat', 1), t); warm = val(p.get('warm', 0), t)
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    x = lum[..., None] + (x - lum[..., None]) * sat
    x = (x - 0.5) * con + 0.5
    x = x * (1 - lift) + lift
    x = x * np.array([1 + warm, 1, 1 - warm], np.float32)
    return x * val(p.get('gain', 1), t)          # gain < 1 darkens a plate under type


def leak(x, p, t, seed):
    """a soft warm glow entering from one edge, drifting; added like light (screen)"""
    amt = val(p.get('amount', 0), t)
    if amt <= 0:
        return x
    h, w = x.shape[:2]
    side = p.get('side', 'right'); col = np.array(val(p.get('color', [1.0, 0.55, 0.22]), t), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w if side == 'left' else 1 - xx / w if side == 'right' else yy / h if side == 'top' else 1 - yy / h
    v = yy / h if side in ('left', 'right') else xx / w
    field = np.zeros((h, w), np.float32)
    for i in range(3):
        c = 0.5 + 0.35 * smooth_noise(t, seed + 11 * i, 0.08 + 0.03 * i)
        rad = 0.22 + 0.1 * i
        field += np.exp(-(((u + 0.08) / (rad * 0.9)) ** 2 + ((v - c) / (rad * 1.8)) ** 2)) * (0.6 / (i + 1))
    field = np.clip(field, 0, 1) * amt
    glow = field[..., None] * col
    return 1 - (1 - x) * (1 - np.clip(glow, 0, 1))


def glow(x, p, t, tint=None):
    amt = val(p.get('amount', 0), t)
    if amt <= 0:
        return x
    th = val(p.get('threshold', 0.7), t); rad = val(p.get('radius', 0.02), t)
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    m = np.clip((lum - th) / max(1e-3, 1 - th), 0, 1) ** 1.5
    hi = x * m[..., None]
    b = blur(hi, rad * x.shape[1])
    if tint is not None:
        b = b.mean(-1, keepdims=True) * np.array(tint, np.float32)
    return x + amt * b


def warp(x, dx, dy, scale=1.0):
    h, w = x.shape[:2]
    M = np.array([[scale, 0, (1 - scale) * w / 2 + dx], [0, scale, (1 - scale) * h / 2 + dy]], np.float32)
    return cv2.warpAffine(x, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def ca(x, p, t):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    r = warp(x[..., 0], 0, 0, 1 + a); b = warp(x[..., 2], 0, 0, 1 - a)
    return np.stack([r, x[..., 1], b], -1)


def vignette(x, p, t):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    h, w = x.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2) * 1.414
    i0, i1 = val(p.get('inner', 0.5), t), val(p.get('outer', 1.2), t)
    f = np.clip((r - i0) / (i1 - i0), 0, 1); f = f * f * (3 - 2 * f)
    return x * (1 - a * f)[..., None]


def grain(x, p, t, seed, frame):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    h, w = x.shape[:2]; size = val(p.get('size', 1.3), t) * w / 1920; chroma = val(p.get('chroma', 0.2), t)
    r = np.random.default_rng(seed * 100003 + frame)
    gh, gw = int(h / size), int(w / size)
    n = r.standard_normal((gh, gw, 3)).astype(np.float32)
    n = n[..., :1] * (1 - chroma) + n * chroma
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    if n.ndim == 2:
        n = n[..., None]
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    weight = (0.35 + 2.6 * lum * (1 - lum))[..., None]   # strongest in the mids, like film
    return x + a * weight * n


def finish(img, params, t=0.0, frame=0, seed=7):
    """img: HxWx3 uint8 (sRGB) -> uint8"""
    x = img.astype(np.float32) / 255.0
    P = params
    if 'tone' in P: x = tone(x, P['tone'], t)
    if 'clarity' in P:      # local contrast: the detail at mid scale, not the edges (unsharp with a wide radius)
        c = P['clarity']; r = max(1.0, val(c.get('radius', 0.012), t) * x.shape[1])
        x = x + val(c.get('amount', 0), t) * (x - cv2.GaussianBlur(x, (0, 0), r))
    if 'sharpen' in P:      # a light edge sharpen (pixels at 1920 wide)
        c = P['sharpen']; r = max(0.4, val(c.get('radius', 0.8), t) * x.shape[1] / 1920)
        x = x + val(c.get('amount', 0), t) * (x - cv2.GaussianBlur(x, (0, 0), r))
    if 'leak' in P: x = leak(x, P['leak'], t, seed)
    if 'halation' in P: x = glow(x, P['halation'], t, tint=val(P['halation'].get('tint', [1, .4, .2]), t))
    if 'bloom' in P: x = glow(x, P['bloom'], t)
    if 'ca' in P: x = ca(x, P['ca'], t)
    if 'vignette' in P: x = vignette(x, P['vignette'], t)
    if 'weave' in P:
        wv = P['weave']; amp = val(wv.get('amp', 0), t); jit = val(wv.get('jitter', 0), t); fq = val(wv.get('freq', 0.7), t)
        r = np.random.default_rng(seed * 7919 + frame)
        dx = amp * smooth_noise(t, seed + 1, fq) + r.normal(0, jit); dy = 0.5 * amp * smooth_noise(t, seed + 2, fq * 0.8) + r.normal(0, jit * 0.6)
        s = x.shape[1] / 1920                  # pixel amounts are for a 1920-wide frame
        x = warp(x, dx * s, dy * s, 1.006)
    if 'flicker' in P:
        x = x * (1 + val(P['flicker'].get('amp', 0), t) * smooth_noise(t * 9, seed + 3, 1.3))
    if 'grain' in P: x = grain(x, P['grain'], t, seed, frame)
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def merge(base, over):
    out = json.loads(json.dumps(base))
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


def params_from(preset, sets, extra=None):
    P = merge(PRESETS.get(preset, {}), extra)
    for s in sets or []:
        key, v = s.split('=', 1); a, b = key.split('.')
        P.setdefault(a, {})[b] = json.loads(v)
    return P


def video(src, dst, P, fps=None, seed=7, crf=16):
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                                    '-of', 'json', src], capture_output=True, text=True, check=True).stdout)['streams'][0]
    w, h = pr['width'], pr['height']; n, d = pr['r_frame_rate'].split('/'); fps = fps or float(n) / float(d)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                           '-i', src, '-map', '0:v', '-map', '1:a?', '-c:a', 'copy', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium',
                           '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = rd.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        wr.stdin.write(finish(fr, P, t=i / fps, frame=i, seed=seed).tobytes()); i += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    return i


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--preset', default='photo'); ap.add_argument('--t', type=float, default=0)
    ap.add_argument('--frame', type=int, default=0); ap.add_argument('--seed', type=int, default=7); ap.add_argument('--fps', type=float)
    ap.add_argument('--set', action='append'); ap.add_argument('--params', help='JSON file with overrides')
    a = ap.parse_args()
    P = params_from(a.preset, a.set, json.load(open(a.params)) if a.params else None)
    if a.src.lower().endswith(('.mp4', '.mov', '.webm', '.mkv')):
        print(video(a.src, a.dst, P, a.fps, a.seed), 'frames')
    else:
        im = cv2.cvtColor(cv2.imread(a.src), cv2.COLOR_BGR2RGB)
        cv2.imwrite(a.dst, cv2.cvtColor(finish(im, P, a.t, a.frame, a.seed), cv2.COLOR_RGB2BGR))
        print(a.dst)
