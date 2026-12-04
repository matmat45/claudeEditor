"""Stock tells: what a cut shows when nobody chose it (docs/direction.md → stock tells).

    python -m editor tells <video> [--project p] [--from s --to s] [--json out.json]

The user's notes, round after round: "it just have this fading transitions", "nothing happening here, its boring",
"when zooming, the map gets blurry", "some flickers", "a bad unexpected frantic cut". Each is something a machine can
measure on small frames (192 px, 12 fps: a whole film in seconds, no frame-by-frame passes: lesson 59). A tell is a
flag for a craft decision, never a fault: it says where a default is probably showing and which move replaces it
(`library/catalog.json`, ids `craft.*`). `qc` prints them before every desk round. Thresholds are provisional: set on
synthetic clips and on the Ma-Indar research footage, to be tuned on a real round (backlog `craft.tells-real-footage`).
Footage keeps its own edits: a broadcaster's dissolve inside a clip is reported, because cutting that clip in inherits it.

- dissolve   two different pictures blend over 0.3-1.5 s (a preset crossfade, or a fade through black)
- static     nothing moves for 4 s or more (no camera, no layer, nothing arriving)
- mechanical a move of a flat picture (a map, a still, a graphic) at constant speed, or starting or stopping at full
             speed: no ease. A cameraman's pan through a scene (depth, shake) is not judged: it is not ours to ease
- soft zoom  a zoom-in whose sharpest edges lose a third or more by the end (a low-resolution source at the end scale)
- flicker    a region of the picture alternating bright and dark frame by frame
- frantic    five or more cuts within four seconds
- metronome  eight or more shots in a row of about the same length (one rhythm, no contrast between runs and holds)
- flash      one shot under half a second between two joins (an in-point that catches the source's own cut: round 17's
             reporter for 0.4 s before the souk at 1:09, the user's "bad unexpected frantic cut" of round 16)
"""
import argparse, json, os, subprocess, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
W, FPS = 192, 12
PLANAR = 0.50          # a move whose flow misfits one flat transform by more than this is a camera moving through a scene

REPLACE = {
    'dissolve': 'a match on shape or position (craft.match-cut-shape), a push through the picture (craft.push-through), '
                'a reveal through the story\'s own shape (craft.mask-reveal), or the camera carrying the cut',
    'static': 'a motivated drift or travel with depth (craft.parallax-travel), a reveal that carries the idea, or a second '
              'layer arriving on the word (craft.hold-with-life)',
    'mechanical': 'ease the move: slow in, peak, slow out (craft.eased-motion), with motion blur if it is fast (craft.motion-blur)',
    'soft zoom': 'draw the zoom from a higher-resolution or vector source at its end scale; do not scale up a small raster',
    'flicker': 'hold each state steady and change it on a beat, not frame by frame',
    'frantic': 'let one shot breathe, or make the burst a montage with a reason and a long hold after it',
    'metronome': 'contrast: let a run of short shots build into a long hold where the story lands, and cut on the voice\'s '
                 'beats rather than a steady clock (docs/direction.md → instead of)',
    'flash': 'move the in-point or out-point clear of the source\'s own cut (a cut inside the clip), or make the flash a '
             'deliberate beat with its sound',
}
FLASH_S = 0.5          # a shot shorter than this between two joins reads as a mistake, unless it is part of a montage


# ---------------------------------------------------------------------------------------------------------- frames
def _gray(video, t0=None, t1=None, w=W, fps=FPS):
    """(frames uint8 [n, h, w], t_start): small gray frames at `fps`, from t0 to t1 (seconds)"""
    from editor import media
    info = media.probe(video); h = max(2, int(round(w * info['h'] / info['w'] / 2)) * 2)
    cmd = ['ffmpeg', '-v', 'error']
    if t0:
        cmd += ['-ss', f'{t0:.3f}']
    cmd += ['-i', video]
    if t1 is not None:
        cmd += ['-t', f'{t1 - (t0 or 0):.3f}']
    cmd += ['-vf', f'fps={fps},scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w), (t0 or 0.0)


def _steps(f):
    """mean absolute change from each frame to the next"""
    return np.abs(f[1:].astype(np.int16) - f[:-1].astype(np.int16)).mean(axis=(1, 2)).astype(np.float32)


def _runs(mask, min_len=1, gap=0):
    """(first, last) index pairs of consecutive True values, bridging gaps of up to `gap` frames"""
    out, i, n = [], 0, len(mask)
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and (mask[j + 1] or (gap and mask[j + 1:j + 2 + gap].any())):
            j += 1
        while j > i and not mask[j]:
            j -= 1
        if j - i + 1 >= min_len:
            out.append((i, j))
        i = j + 1
    return out


# ---------------------------------------------------------------------------------------------------------- cuts and dissolves
def hard_cuts(d):
    """frame indices i where the picture jumps between frame i and i+1"""
    med = np.array([np.median(np.r_[d[max(0, i - 6):i], d[i + 1:i + 7]]) if len(d) > 1 else 0 for i in range(len(d))])
    return [i for i in range(len(d)) if d[i] >= max(14.0, 5 * med[i])]


def dissolves(f, d, cuts):
    """(i, j) frame spans where the picture is a blend of its first and last frame (monotonic, residual small)"""
    found = []
    cutset = set(cuts)
    cum = np.r_[0, np.cumsum(d)]
    for k in (4, 8, 12, 18):
        if len(f) <= k:
            continue
        chord = np.abs(f[k:].astype(np.int16) - f[:-k].astype(np.int16)).mean(axis=(1, 2))
        for i in np.nonzero(chord >= 18)[0]:
            path = cum[i + k] - cum[i]
            ratio = path / max(chord[i], 1e-3)
            if not 0.85 <= ratio <= 1.3 or d[i:i + k].max() > 0.55 * chord[i] or cutset & set(range(i, i + k)):
                continue
            a, b = f[i].astype(np.float32), f[i + k].astype(np.float32)
            ab = b - a; den = float((ab * ab).sum()) or 1.0
            alpha = np.array([np.clip(float(((f[j].astype(np.float32) - a) * ab).sum()) / den, 0, 1) for j in range(i + 1, i + k)])
            res = np.array([np.abs(f[j].astype(np.float32) - (a + al * ab)).mean() for j, al in zip(range(i + 1, i + k), alpha)])
            if np.median(res) <= 0.2 * chord[i] and np.corrcoef(alpha, np.arange(len(alpha)))[0, 1] >= 0.9 \
                    and ((alpha > 0.1) & (alpha < 0.9)).sum() >= 2:
                mid = float(f[i + k // 2].astype(np.float32).mean())
                found.append((int(i), int(i + k), mid < 0.6 * min(float(a.mean()), float(b.mean()))))
    found.sort(); merged = []
    for s in found:                                                       # one tell per blend: merge overlapping windows
        if merged and s[0] <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], s[1]), merged[-1][2] or s[2])
        else:
            merged.append(s)
    tight = []
    for i, j, dip in merged:                                              # the blend itself, not the holds the windows took in
        a, b = f[i].astype(np.float32), f[j].astype(np.float32); ab = b - a; den = float((ab * ab).sum()) or 1.0
        al = np.array([np.clip(float(((f[x].astype(np.float32) - a) * ab).sum()) / den, 0, 1) for x in range(i, j + 1)])
        inside = np.nonzero((al > 0.03) & (al < 0.97))[0]
        tight.append((i + max(0, int(inside[0]) - 1), i + min(j - i, int(inside[-1]) + 1), dip) if len(inside) else (i, j, dip))
    return tight


# ---------------------------------------------------------------------------------------------------------- motion
def _global_motion(f):
    """per frame pair: (tx, ty, zoom rate per frame, misfit) of the dominant motion, in pixels of the small frame. `misfit` is
    how far the flow is from one flat transform (0 = a flat picture moving as one, the editor's own move; large = depth,
    parallax and shake, a cameraman's move through a scene: not ours to ease)"""
    import cv2
    h, w = f.shape[1:]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); rx, ry = xx - w / 2, yy - h / 2; r2 = rx * rx + ry * ry
    out = np.zeros((len(f) - 1, 4), np.float32)
    for i in range(len(f) - 1):
        fl = cv2.calcOpticalFlowFarneback(f[i], f[i + 1], None, 0.5, 3, 15, 3, 5, 1.1, 0)
        tx, ty = float(np.median(fl[..., 0])), float(np.median(fl[..., 1]))
        a = float((((fl[..., 0] - tx) * rx + (fl[..., 1] - ty) * ry)).sum() / max(r2.sum(), 1.0))
        res = np.hypot(fl[..., 0] - tx - a * rx, fl[..., 1] - ty - a * ry); mag = np.hypot(fl[..., 0], fl[..., 1])
        out[i] = (tx, ty, a, float(np.sqrt((res ** 2).mean()) / (np.sqrt((mag ** 2).mean()) + 0.05)))
    return out


def moves(f, cuts):
    """camera moves of a second or more: (i, j, kind, detail) for those with no ease at an end or constant speed"""
    if len(f) < 14:
        return [], np.zeros((0, 3))
    m = _global_motion(f)
    speed = np.hypot(m[:, 0], m[:, 1]) + np.abs(m[:, 2]) * 60                      # one number: pixels per frame
    moving = (speed > 0.35) | (np.abs(m[:, 2]) > 0.0015)
    for c in cuts:
        moving[max(0, c - 1):c + 2] = False
    out = []
    for i, j in _runs(moving, min_len=FPS, gap=1):
        if float(np.median(m[i:j + 1, 3])) > PLANAR:                       # depth and shake: a camera's move, not a graphic's
            continue
        travel = float(np.hypot(m[i:j + 1, 0], m[i:j + 1, 1]).sum() / f.shape[2] + np.abs(m[i:j + 1, 2]).sum())
        if travel < 0.06:                                               # a drift of a few percent is not a move anyone judges
            continue
        s = np.convolve(speed[i:j + 1], np.ones(5) / 5, mode='same'); n = len(s); e = max(2, int(n * 0.15))
        mid = float(np.median(s[int(n * 0.3):int(n * 0.7) + 1]))
        if mid <= 0:
            continue
        cv = float(np.std(s[int(n * 0.3):int(n * 0.7) + 1]) / mid)
        start, end = float(np.mean(s[2:e + 2]) / mid), float(np.mean(s[-e - 2:-2]) / mid)
        if start >= 0.75 and end >= 0.75 and cv <= 0.3:
            out.append((i, j, 'mechanical', f'constant speed from start to stop, no ease ({travel * 100:.0f} % of the frame travelled)'))
        elif start >= 0.85 and end < 0.75 and cv <= 0.4:
            out.append((i, j, 'mechanical', 'starts at full speed (no ease in)'))
        elif end >= 0.85 and start < 0.75 and cv <= 0.4:
            out.append((i, j, 'mechanical', 'stops at full speed (no ease out)'))
    return out, m


def statics(f, cuts, t0, min_s=4.0):
    """(i, j) spans of min_s seconds or more where nothing moves: no camera drift, nothing arriving"""
    import cv2
    k = int(min_s * FPS)
    if len(f) < k + 1:
        return []
    ok = np.zeros(len(f) - k, bool)
    for i in range(0, len(f) - k, FPS // 2):
        a, b = f[i], f[i + k]
        if min(a.mean(), b.mean()) < 10:
            continue
        flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 21, 3, 5, 1.1, 0)
        win = f[i:i + k + 1:6].astype(np.int16)
        local = np.percentile(np.abs(win[1:] - win[:-1]), 99.5)
        ok[i:i + FPS // 2] = bool(np.abs(flow).mean() < 0.6 and local < 14)
    return [(i, j + k) for i, j in _runs(ok, min_len=1) if not any(i <= c <= j + k for c in cuts)]


def soft_zooms(video, f, m, t0, cuts):
    """zoom-ins of a second or more whose sharpest edges lose a third by the end: (i, j, ratio)"""
    import cv2
    zoom = m[:, 2] if len(m) else np.zeros(0)
    ins = zoom > 0.002
    for c in cuts:
        ins[max(0, c - 1):c + 2] = False
    out = []
    for i, j in _runs(ins, min_len=FPS, gap=1):
        if float(np.median(m[i:j + 1, 3])) > PLANAR:
            continue
        scale = float(np.exp(np.sum(zoom[i:j + 1])))
        if scale < 1.15:
            continue
        g = []
        for t in (t0 + i / FPS, t0 + (j + 1) / FPS - 0.5 / FPS):                       # the last frame of the move, not past it
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-vf',
                                  'scale=480:-2,format=gray', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
            im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE) if raw else None
            if im is None:
                break
            gx, gy = cv2.Sobel(im, cv2.CV_32F, 1, 0), cv2.Sobel(im, cv2.CV_32F, 0, 1)
            g.append(float(np.percentile(np.hypot(gx, gy), 99)))
        if len(g) == 2 and g[0] > 1:
            out.append((i, j, g[1] / g[0], scale))
    return out


def flickers(video, t0, t1):
    """(t, t2, block) spans where a region of the picture alternates bright and dark every frame"""
    from editor import media
    info = media.probe(video)
    f, _ = _gray(video, t0, t1, w=96, fps=int(round(info['fps'])))
    if len(f) < 12:
        return []
    h, w = f.shape[1:]; gh, gw = 4, 6
    blocks = f[:, :h // gh * gh, :w // gw * gw].reshape(len(f), gh, h // gh, gw, w // gw).mean(axis=(2, 4))      # [n, gh, gw]
    dl = np.diff(blocks, axis=0); out = []
    cutframes = np.abs(dl).mean(axis=(1, 2)) > 10
    for by in range(gh):
        for bx in range(gw):
            s = dl[:, by, bx]
            alt = (s[1:] * s[:-1] < 0) & (np.abs(s[1:]) >= 3) & (np.abs(s[:-1]) >= 3) & ~cutframes[1:] & ~cutframes[:-1]
            for i, j in _runs(alt, min_len=5):
                out.append((t0 + i / info['fps'], t0 + (j + 2) / info['fps'], (by, bx)))
    out.sort(); merged = []
    for s in out:
        if merged and s[0] <= merged[-1][1] + 0.3:
            merged[-1] = (merged[-1][0], max(merged[-1][1], s[1]), merged[-1][2])
        else:
            merged.append(s)
    return merged


# ---------------------------------------------------------------------------------------------------------- the scan
def scan(video, t0=None, t1=None, flicker=True):
    """every tell in [t0, t1] of a video: [{kind, t0, t1, msg, try}], in time order"""
    from editor import media
    info = media.probe(video); end = info['duration'] if t1 is None else min(t1, info['duration'])
    f, base = _gray(video, t0, end)
    if len(f) < 8:
        return []
    d = _steps(f); cuts = hard_cuts(d); tl = []
    T = lambda i: base + i / FPS
    add = lambda kind, a, b, msg: tl.append(dict(kind=kind, t0=round(a, 2), t1=round(b, 2), msg=msg, **{'try': REPLACE[kind]}))
    for i, j, dip in dissolves(f, d, cuts):
        if (T(i) < 1.5 and not t0) or (T(j) > info['duration'] - 1.5 and t1 is None):
            continue                                                                  # a fade at either end of a film is expected
        add('dissolve', T(i), T(j), ('a dip through black' if dip else 'one picture blending into another') + f' over {(j - i) / FPS:.1f} s')
    for i, j in statics(f, cuts, base):
        if t1 is None:                                                                # the last 1.5 s of a film is an end card
            j = min(j, int((info['duration'] - 1.5 - base) * FPS))
        if (j - i) / FPS >= 4.0:
            add('static', T(i), T(j), f'nothing moves for {(j - i) / FPS:.1f} s')
    mv, m = moves(f, cuts)
    for i, j, kind, detail in mv:
        add('mechanical', T(i), T(j + 1), f'camera move: {detail}')
    for i, j, ratio, scale in soft_zooms(video, f, m, base, cuts):
        if ratio < 0.67:
            add('soft zoom', T(i), T(j + 1), f'zoom-in x{scale:.2f}: the sharpest edges keep {ratio * 100:.0f} % of their strength')
    if flicker:
        for a, b, (by, bx) in flickers(video, base, end):
            add('flicker', a, b, f'a region alternates bright and dark frame by frame (block row {by}, column {bx})')
    ct = [T(c) for c in cuts]
    for k in range(len(ct)):
        run = [c for c in ct if ct[k] <= c <= ct[k] + 4.0]
        if len(run) >= 5 and not any(x['kind'] == 'frantic' and x['t0'] <= ct[k] <= x['t1'] for x in tl):
            add('frantic', run[0], run[-1], f'{len(run)} cuts in {run[-1] - run[0]:.1f} s')
    joins = []                                                        # where a shot ends and the next starts; one cut seen on two
    for a, b in sorted([(c, c) for c in ct] + [(x['t0'], x['t1']) for x in tl if x['kind'] == 'dissolve']):   # frames is one join
        if joins and a - joins[-1][1] < 2.5 / FPS:
            joins[-1] = (joins[-1][0], max(joins[-1][1], b))
        else:
            joins.append((a, b))
    hist = np.stack([np.histogram(x, bins=32, range=(0, 256))[0] for x in f]).astype(np.float32)
    hist /= np.maximum(hist.sum(1, keepdims=True), 1)
    arriving = np.zeros(len(f), bool)                                 # the picture's content still changing (not a camera move:
    arriving[1:-1] = 0.5 * np.abs(hist[2:] - hist[:-2]).sum(1) > 0.18  # a pan keeps its histogram, a new picture growing does not)
    for c in cuts:
        w = arriving[max(0, c - 6):c]
        if len(w) >= 5 and w.sum() >= 4 and not any(x['kind'] in ('frantic', 'dissolve', 'flash') and x['t0'] - 0.1 <= T(c) <= x['t1'] + 0.3 for x in tl):
            add('flash', T(max(0, c - 6)), T(c), 'cut away before the picture settled: it was still arriving (a shot opening out of '
                'a window or a blend, cut 0.5 s in)')
    shots = [(b0 - a1, a1, b0) for (a0, a1), (b0, b1) in zip(joins, joins[1:])]          # (length, start, end) between joins
    k = 0
    while k + 8 <= len(shots):
        run = [x for x in shots[k:k + 8]]
        L = np.array([x[0] for x in run])
        if 1.2 <= L.mean() <= 6.0 and L.std() / L.mean() < 0.22:
            j = k + 8                                                 # extend the run while the rhythm holds
            while j < len(shots) and abs(shots[j][0] - L.mean()) < 0.3 * L.mean():
                j += 1
            add('metronome', run[0][1], shots[j - 1][2], f'{j - k} shots in a row of {L.mean():.1f} ± {L.std():.1f} s: one rhythm, no contrast')
            k = j
        else:
            k += 1
    for (a0, a1), (b0, b1) in zip(joins, joins[1:]):
        gap = b0 - a1
        if 2.5 / FPS <= gap < FLASH_S and not any(x['kind'] in ('frantic', 'flash') and x['t0'] - 0.1 <= a1 <= x['t1'] + 0.3 for x in tl):
            add('flash', a1, b0, f'a {gap:.2f} s shot between two joins: the in-point or out-point probably catches the source\'s own cut')
    return sorted(tl, key=lambda x: x['t0'])


def report(tells, limit=12):
    ts = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
    for x in tells[:limit]:
        print(f"  tell {ts(x['t0'])}-{ts(x['t1'])} {x['kind']}: {x['msg']}\n       try: {x['try']}")
    if len(tells) > limit:
        print(f'  … and {len(tells) - limit} more (python -m editor tells <video>)')


# ---------------------------------------------------------------------------------------------------------- self-check
def _master(seed, w, h):
    """a texture with detail at every scale, so a crop of it stays sharp"""
    import cv2
    rng = np.random.default_rng(seed); u = lambda: rng.random((h, w)).astype(np.float32)
    k = w / 640
    img = sum(cv2.GaussianBlur(u(), (0, 0), s * k) * a for s, a in ((1.0, 1.0), (2.5, 1.0), (7, 1.3), (18, 1.6)))
    img = (img - img.min()) / (img.max() - img.min())
    edges = (cv2.GaussianBlur(u(), (0, 0), 9 * k) > 0.5).astype(np.float32)
    return (np.clip(0.65 * img + 0.35 * edges, 0, 1) * 255).astype(np.uint8)


def _write(path, frames, fps=12):
    h, w = frames[0].shape
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for fr in frames:
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()


def _view(master, scale, cx=0.5, cy=0.5, w=256, h=144):
    import cv2
    H, Wd = master.shape
    cw, ch = Wd / scale, H / scale
    x0, y0 = (Wd - cw) * cx, (H - ch) * cy
    M = np.array([[w / cw, 0, -x0 * w / cw], [0, h / ch, -y0 * h / ch]], np.float32)
    return cv2.warpAffine(master, M, (w, h), flags=cv2.INTER_AREA if scale > 1.0 else cv2.INTER_LINEAR)


def selfcheck():
    """plant each tell in a small synthetic clip: it must be found, and a clean eased push must show none. Returns problems."""
    import tempfile
    big = [_master(s, 1280, 720) for s in (1, 2, 3, 4)]
    low = _master(9, 256, 144)
    smooth = lambda u: u * u * u * (u * (u * 6 - 15) + 10)
    n = 60; clips = {}
    hold = lambda m, k: [m if m.ndim == 2 and m.shape == (144, 256) else _view(m, 1.0)] * k
    clips['dissolve'] = hold(big[0], 36) + [(_view(big[0], 1.0) * (1 - a) + _view(big[1], 1.0) * a).astype(np.uint8)
                                            for a in np.linspace(0, 1, 10)[1:-1]] + hold(big[1], 36)
    clips['frantic'] = [_view(big[(c // 4) % 4], 1.0) for c in range(8 * 4)]
    push = lambda a, b, k: [_view(big[2], a + (b - a) * smooth(u)) for u in np.linspace(0, 1, k)]
    clips['static'] = push(1.0, 1.08, 24) + hold(_view(big[2], 1.08), 72) + push(1.08, 1.0, 24)
    clips['mechanical'] = [_view(big[0], 1.0 + 0.5 * u) for u in np.linspace(0, 1, n)]
    clips['soft zoom'] = [_view(low, 1.0 + 1.0 * smooth(u)) for u in np.linspace(0, 1, n)]
    clips['flicker'] = [np.clip(_view(big[3], 1.0).astype(np.int16) + (4 if k % 2 else -4), 0, 255).astype(np.uint8) for k in range(36)]
    clips['flash'] = hold(big[0], 36) + hold(big[1], 5) + hold(big[2], 36)
    clips['metronome'] = [_view(big[(k // 34) % 4], 1.0 + 0.02 * ((k // 34) % 2)) for k in range(34 * 11)]   # 11 shots of 2.8 s
    clips['clean'] = [_view(big[0], 1.0 + 0.22 * smooth(u)) for u in np.linspace(0, 1, n)]
    clean_sharp = [_view(big[0], 1.0 + 1.0 * smooth(u)) for u in np.linspace(0, 1, n)]
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, frames in list(clips.items()) + [('clean zoom', clean_sharp)]:
            p = os.path.join(tmp, name.replace(' ', '_') + '.mp4'); _write(p, frames)
            kinds = {x['kind'] for x in scan(p)}
            if name in ('clean', 'clean zoom'):
                if kinds - {'dissolve'} and kinds:
                    problems.append(f'tells: a clean eased move was flagged ({", ".join(sorted(kinds))})')
            elif name not in kinds:
                problems.append(f'tells: the planted "{name}" was not found (found: {", ".join(sorted(kinds)) or "nothing"})')
            elif name != 'dissolve' and 'dissolve' in kinds and name != 'frantic':
                problems.append(f'tells: the "{name}" clip was also flagged as a dissolve')
            if name in ('frantic', 'dissolve') and 'flash' in kinds:
                problems.append(f'tells: the "{name}" clip was also flagged as a flash (a montage or a blend is not a stray shot)')
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor tells', description='stock tells: where a default is probably showing')
    ap.add_argument('video', nargs='?'); ap.add_argument('--project'); ap.add_argument('--json')
    ap.add_argument('--from', dest='t0', type=float); ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--selfcheck', action='store_true', help='plant each tell in a synthetic clip and prove it is found')
    a = ap.parse_args(argv)
    if a.selfcheck:
        probs = selfcheck()
        for p in probs:
            print('  ✗', p)
        print('tells: ' + ('every planted tell found, and a clean move shows none' if not probs else f'{len(probs)} problem(s)'))
        return 1 if probs else 0
    video = a.video if os.path.isabs(a.video) or not a.project else os.path.join(REPO, 'projects', a.project, a.video)
    tells = scan(video, a.t0, a.t1)
    print(f'{os.path.basename(video)}: {len(tells)} tell(s)' + ('' if tells else ' (nothing that looks like a default)'))
    report(tells, limit=200)
    if a.json:
        json.dump(tells, open(a.json, 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
