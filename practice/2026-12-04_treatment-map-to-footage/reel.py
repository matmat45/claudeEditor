"""Treatment reel: Ma-Indar 1:00-1:14 (the twelve platforms) two new ways, beside round 17 (brief.md; craft.treatment-reel).

    python -m editor.engine practice/2026-12-04_treatment-map-to-footage/reel.py sweep good|best
    python -m editor.engine practice/2026-12-04_treatment-map-to-footage/reel.py render good best --here

good (B): the cut hidden in a push-through into the map at Ksar El Kebir; a top-down camera glides south on a cinematic
          ease with motion blur while the twelve lights ignite; a push-through lands in Safi's souk.
best (C): a whip upward out of the tents into an aerial view (the map in perspective, haze, depth of field); the camera
          flies south along the coast as the platforms rise as pillars of light; over Safi it pitches down and dives, and
          the dive becomes a push-through into the souk.
Both: the souk is two real shots (the wide street, then the broken pottery: a cut on motion), never one shot slowed
down; in-points clear of the source's own cuts (round 17's reporter flash). Everything is drawn with editor/moves.py.
"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from editor import moves as M, reliefmap  # noqa: E402

FPS = 25
DUR = 13.45                     # round 17's 60.3-73.75
OFF = 20.0                      # the second version lives at OFF on the engine's one timeline
OUT = REPO / 'practice' / '.cache' / 'treatment-map-to-footage'
OUT.mkdir(parents=True, exist_ok=True)
P = REPO / 'projects' / 'ma-indar' / '.cache'
TENTS = (P / 'clips' / '06_c_ksar_el_kebir_2m_2zgSFNfB_sU.mp4', 21.30, 5.2)     # its shot runs 20.92-26.58
SOUK_W = (P / 'clips' / '05_c_safi_floods_snrt_18vaUneWHbc.mp4', 294.98, 2.30)  # the wide street: 294.75-297.33
SOUK_D = (P / 'clips' / '05_c_safi_floods_snrt_18vaUneWHbc.mp4', 297.48, 1.90)  # the broken pottery: 297.33-299.42
CROP_TENTS = (1.30, (0.35, 0.35))        # clears the 2M logo (top right) and its caption band (bottom)
CROP_SOUK = (1.20, (0.30, 0.70))         # clears the SNRT logo (top right)
PLATE_C, PLATE_R, PLATE_PX = (-8.0, 29.5), 8400.0, 3600
PLATFORMS = [(-5.80, 35.77), (-1.91, 34.68), (-6.72, 34.05), (-5.00, 34.03), (-7.59, 33.57), (-6.36, 32.34), (-4.43, 31.93),
             (-8.01, 31.63), (-9.60, 30.43), (-10.06, 28.99), (-13.20, 27.15), (-15.96, 23.68)]   # r17_beats.PLATFORMS
WARM = np.array([1.0, 0.80, 0.52], np.float32)
_S = {}


def scenes():
    return {'good': (0.0, DUR), 'best': (OFF, OFF + DUR)}


def _plate_xy(lon, lat):
    x, y, _ = reliefmap.forward(np.array([lon]), np.array([lat]), PLATE_PX, PLATE_PX, PLATE_C[0], PLATE_C[1], PLATE_R)
    return float(x[0]), float(y[0])


def _decode(src, t0, dur, W):
    """a footage stretch, decoded once at 1.5x the output width (the crop and the push scale down, never up)"""
    w = int(W * 1.5) // 2 * 2; h = w * 9 // 16 // 2 * 2
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-t', f'{dur:.3f}', '-i', str(src),
                          '-vf', f'scale={w}:{h}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'],
                         capture_output=True, check=True).stdout
    fps = float(eval(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate',
                                     '-of', 'csv=p=0', str(src)], capture_output=True, text=True).stdout.strip()))
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3), t0, fps


def warm(T, W):
    if 'plate' in _S:
        return
    f = OUT / 'plate.npy'
    if not f.exists():
        a = reliefmap.build(str(P / 'relief' / 'HYP_HR_SR_OB_DR.tif'), str(P / 'geo' / 'ne_10m_admin_0_countries_mar.geojson'), None,
                            'atlas', center=PLATE_C, radius=PLATE_R, size=(PLATE_PX, PLATE_PX), ss=1)
        np.save(f, a.astype(np.float16))
    _S['plate'] = np.load(f).astype(np.float32)
    _S['pyr'] = M.Pyramid(_S['plate'])
    _S['tents'], _S['souk_w'], _S['souk_d'] = (_decode(*c, W) for c in (TENTS, SOUK_W, SOUK_D))
    _S['pl'] = sorted((_plate_xy(lo, la) + (la,) for lo, la in PLATFORMS), key=lambda p: -p[2])   # north to south


def inputs(t0, t1):
    return dict(v=3, tents=str(TENTS), souk=[str(SOUK_W), str(SOUK_D)], crops=[CROP_TENTS, CROP_SOUK], plate=[PLATE_C, PLATE_R, PLATE_PX])


def common():
    return []


# ---------------------------------------------------------------- footage
def foot(clip, t, scale, anchor, W, H):
    arr, t0, fps = clip
    src = arr[min(len(arr) - 1, max(0, int(round((t - t0) * fps))))]
    Hs, Ws = src.shape[:2]; vw, vh = Ws / scale, Hs / scale
    x0, y0 = (Ws - vw) * anchor[0], (Hs - vh) * anchor[1]
    Mx = np.float32([[W / vw, 0, -x0 * W / vw], [0, H / vh, -y0 * H / vh]])
    return cv2.warpAffine(src, Mx, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255


def tents(t, W, H):
    """the tents, a slow push that keeps moving into the transition (the camera never stops before a cut)"""
    s = CROP_TENTS[0] * (1 + 0.07 * M.ease('in_cubic')(min(t, 5.0) / 5.0))
    return foot(_S['tents'], TENTS[1] + t, s, CROP_TENTS[1], W, H)


def souk(t, S0, W, H):
    """two real shots: the wide street, then a cut on motion to the broken pottery"""
    cut = S0 + SOUK_W[2] - 0.05
    if t < cut:
        s = CROP_SOUK[0] * (1.06 - 0.06 * M.ease('out_cubic')((t - S0) / SOUK_W[2]))     # a breath out as we land
        return foot(_S['souk_w'], SOUK_W[1] + max(0.0, t - S0), s, CROP_SOUK[1], W, H)
    s = CROP_SOUK[0] * (1.0 + 0.04 * M.ease('in_out_sine')((t - cut) / SOUK_D[2]))
    return foot(_S['souk_d'], SOUK_D[1] + (t - cut), s, CROP_SOUK[1], W, H)


# ---------------------------------------------------------------- the map and its lights
def map_view(cam, W, H, haze=True):
    img, depth = cam.render(_S['plate'], W, H, pyramid=_S['pyr'], haze=(0.70, 0.68, 0.62) if haze else None, haze_k=0.6,
                            sky=(0.16, 0.17, 0.19))
    return img, depth


def lights_flat(img, cam, t, W, H, t_on=5.45, step=0.19):
    """B: each platform ignites north to south: a warm core with an overshoot, a ring that opens and fades, a glow"""
    core = np.zeros((H, W), np.float32); ring = np.zeros((H, W), np.float32)
    for k, (x, y, _) in enumerate(_S['pl']):
        a = (t - (t_on + k * step)) / 0.35
        if a <= 0:
            continue
        u, v, d = cam.project(x, y, 0, W, H)
        if u is None or not (-40 < u < W + 40 and -40 < v < H + 40):
            continue
        g = M.ease('overshoot')(min(a, 1.0))
        cv2.circle(core, (int(u * 4), int(v * 4)), int(4 * 4.5), float(min(1.3, 1.1 * g)), -1, cv2.LINE_AA, shift=2)
        r = (t - (t_on + k * step)) / 1.1
        if r < 1:
            cv2.circle(ring, (int(u * 4), int(v * 4)), int(4 * (7 + 34 * M.ease('out_expo')(r))), float(0.85 * (1 - r) ** 1.5), 3, cv2.LINE_AA, shift=2)
    m = (core + ring)[..., None] * WARM
    return M.glow(M.glow(img + m, m, radius=6, strength=0.8), core[..., None] * WARM, radius=24, strength=0.9)


def pillars(img, cam, t, W, H, t_on=5.10, step=0.24):
    """C: the platforms rise as pillars of light standing in the place, with a pool of light on the ground"""
    beam = np.zeros((H, W), np.float32); pool = np.zeros((H, W), np.float32)
    for k, (x, y, _) in enumerate(_S['pl']):
        a = (t - (t_on + k * step)) / 0.6
        if a <= 0:
            continue
        g = M.ease('out_expo')(min(a, 1.0))
        b0 = cam.project(x, y, 0, W, H); b1 = cam.project(x, y, 260 * g, W, H)
        if b0[0] is None or b1[0] is None or not (-60 < b0[0] < W + 60 and -200 < b0[1] < H + 60):
            continue
        sz = cam.size_at(b0[2], W)
        wdt = max(2, int(round(3.0 * min(2.5, 0.6 + sz))))
        n = 12                                                         # a beam that fades towards its top
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            p0 = (b0[0] + (b1[0] - b0[0]) * f0, b0[1] + (b1[1] - b0[1]) * f0); p1 = (b0[0] + (b1[0] - b0[0]) * f1, b0[1] + (b1[1] - b0[1]) * f1)
            cv2.line(beam, (int(p0[0] * 4), int(p0[1] * 4)), (int(p1[0] * 4), int(p1[1] * 4)), float(min(1.0, 1.15 * g) * (1 - f0) ** 1.3),
                     wdt, cv2.LINE_AA, shift=2)
        r = 4 * 14 * min(3.0, 0.5 + sz)
        cv2.ellipse(pool, (int(b0[0] * 4), int(b0[1] * 4)), (int(r), int(r * 0.38)), 0, 0, 360, float(0.9 * g), -1, cv2.LINE_AA, shift=2)
    m = (beam + 0.7 * cv2.GaussianBlur(pool, (0, 0), 3))[..., None] * WARM
    return M.glow(M.glow(img + m, m, radius=5, strength=0.9), m, radius=22, strength=0.8)


# ---------------------------------------------------------------- B: good
B_PATH = [(-5.95, 35.0, 1.20), (-7.0, 32.6, 2.5), (-9.24, 32.30, 1.45)]   # Ksar → the whole north and centre → Safi


def cam_b(t):
    x0, y0 = _plate_xy(*B_PATH[0][:2]); x1, y1 = _plate_xy(*B_PATH[1][:2]); x2, y2 = _plate_xy(*B_PATH[2][:2])
    cx, cy, sc = M.glide(min(max(t, 5.0), 9.2), 5.0, 9.2, [(x0, y0, B_PATH[0][2]), (x1, y1, B_PATH[1][2]), (x2, y2, B_PATH[2][2])], 'cinematic')
    return M.Camera(cx, cy, sc, pitch=0)


def map_b(t, W, H):
    def one(tt):
        cam = cam_b(tt); img, _ = map_view(cam, W, H, haze=False)
        return lights_flat(img, cam, tt, W, H)
    return M.motion_blur(one, t, FPS, samples=5)


def frame_b(t, W, H):
    if t < 4.30:
        return tents(t, W, H)
    if t < 5.00:                                                   # into the map at Ksar El Kebir
        u = (t - 4.30) / 0.70
        cam = cam_b(5.0); pk = cam.project(*_plate_xy(-5.905, 35.005), 0, W, H)[:2]
        return M.push_through(tents(t, W, H), map_b(5.0 + (t - 4.30) * 0.25, W, H), u, pa=(W * 0.52, H * 0.50), pb=pk, zoom=3.2)
    if t < 8.95:
        return map_b(t, W, H)
    if t < 9.70:                                                   # into Safi's souk
        u = (t - 8.95) / 0.75
        cam = cam_b(t); ps = cam.project(*_plate_xy(-9.237, 32.30), 0, W, H)[:2]
        return M.push_through(map_b(t, W, H), souk(t, 9.325, W, H), u, pa=ps, pb=(W * 0.5, H * 0.55), zoom=3.4)
    return souk(t, 9.325, W, H)


# ---------------------------------------------------------------- C: best
def cam_c(t):
    """aerial: over Ksar El Kebir looking south along the coast, flying to Safi, then a dive"""
    pts = [_plate_xy(-5.70, 35.45), _plate_xy(-6.90, 33.95), _plate_xy(-8.10, 33.05), _plate_xy(-9.237, 32.30)]
    if t < 8.80:                                                  # it keeps flying: a gentle start out of the whip, no stop
        u = (max(t, 4.55) - 4.55) / 4.25
        cx, cy = M.glide(max(t, 4.55), 4.55, 8.80, pts, 'in_out_sine')
        return M.Camera(cx, cy, 1.35 - 0.22 * M.ease('in_out_sine')(u), pitch=69 - 7 * M.ease('in_out_sine')(u),
                        yaw=192 + 22 * M.ease('in_out_sine')(u), fov=42)
    d = min((t - 8.80) / 0.75, 1.0)                               # the dive: pitch down, accelerate in
    cx, cy = pts[-1]
    return M.Camera(cx, cy, 1.13 * (0.40 / 1.13) ** M.ease('in_expo')(d), pitch=62 * (1 - M.ease('in_cubic')(d)), yaw=214, fov=42)


def map_c(t, W, H, samples=5):
    def one(tt):
        cam = cam_c(tt); img, depth = map_view(cam, W, H)
        img = M.depth_of_field(img, depth, focus=1.0, amount=2.2)
        return pillars(img, cam, tt, W, H)
    return M.motion_blur(one, t, FPS, samples=samples)


def frame_c(t, W, H):
    if t < 4.30:
        return tents(t, W, H)
    if t < 4.75:                                                   # a whip upward: the camera lifts out of the tents
        return M.whip(tents(t, W, H), map_c(4.75, W, H), (t - 4.30) / 0.45, angle=90, frames=11)
    if t < 9.40:
        return map_c(t, W, H, samples=8 if t > 8.6 else 5)
    if t < 9.85:                                                   # the dive becomes a push-through into the souk
        return M.push_through(map_c(t, W, H, samples=8), souk(t, 9.625, W, H), (t - 9.40) / 0.45, zoom=2.6)
    return souk(t, 9.625, W, H)


def frame(T, W=960):
    H = W * 9 // 16
    warm(T, W)
    img = frame_c(T - OFF, W, H) if T >= OFF - 1e-6 else frame_b(T, W, H)
    return M.to_u8(img)


def final(scene):
    return OUT / f'{scene}.mp4'
