"""Moves: the editor's motion vocabulary in code, for any engine (docs/direction.md → execution).

Round 17 answered "make the transitions immersive" with flat pictures fading and scaling over a top-down map: the
engines had one ease (smoothstep), no camera with depth, no motion blur and no light (lesson 83). These are the parts a
pro move is made of. An engine composes them in its frame(T, W), stays the same for the same T, and is rendered by
`editor/engine.py` (profile, budget, farm, changed chunks); nothing here renders a video by itself.

    from editor import moves as M
    M.ease('cinematic')(u)                     eases by name (EASES), or M.bezier(x1, y1, x2, y2) as in CSS
    M.tween(T, t0, t1, a, b, 'in_out_cubic')   a number or a tuple between two times, eased, held outside them
    M.glide(T, t0, t1, points, 'cinematic')    one eased move through several points (no stop at each point)
    cam = M.Camera(cx, cy, scale, pitch=50, yaw=0, fov=38)   a camera over a ground plate (a map raster, a photo)
    img, depth = cam.render(plate, W, H, haze=..., sky=...)   perspective, sky above the horizon, haze with distance
    M.depth_of_field(img, depth, focus, amount)  blur growing with the distance from the focus
    cam.project(x, y, z=0) -> (u, v, distance)   where a point of the plate (or above it) lands, to draw pins, beams, type
    M.motion_blur(fn, T, fps, samples=8)         any frame function averaged over the shutter
    M.push_through(a, b, u, pa, pb)              into a point of A, out of B's matching point: zoom blur, a bloom at the join
    M.whip(a, b, u, angle=0, frames=10)          a whip pan: A leaves and B arrives along one direction, blurred by speed
    M.zoom_blur, M.directional_blur, M.glow(img, mask), M.light_sweep(img, u)
    python -m editor moves check                 the self-check (also run by selftest): eases, camera, blurs

Pictures are float32 RGB in [0, 1] (H x W x 3) in and out; `to_u8` at the end of a frame.
"""
import math, sys
import numpy as np
import cv2


# ---------------------------------------------------------------- eases

def clamp(u, lo=0.0, hi=1.0):
    return lo if u < lo else hi if u > hi else u


def bezier(x1, y1, x2, y2):
    """CSS cubic-bezier: progress u in [0, 1] -> eased value (y1, y2 outside [0, 1] overshoot)"""
    def x_at(t):
        return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3

    def f(u):
        u = clamp(float(u))
        if u <= 0.0 or u >= 1.0:
            return u
        lo, hi, t = 0.0, 1.0, u
        for _ in range(48):                                   # x(t) rises with t for 0 <= x1, x2 <= 1: bisection is exact enough
            t = (lo + hi) / 2
            if x_at(t) < u:
                lo = t
            else:
                hi = t
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3
    return f


EASES = {
    'linear': clamp,
    'smooth': lambda u: clamp(u) ** 2 * (3 - 2 * clamp(u)),     # smoothstep: what the engines had, mild at both ends
    'in_out_sine': bezier(0.37, 0, 0.63, 1),
    'in_out_cubic': bezier(0.65, 0, 0.35, 1),
    'in_out_quint': bezier(0.83, 0, 0.17, 1),                   # whips and push-throughs: slow, then a rush, then slow
    'out_cubic': bezier(0.33, 1, 0.68, 1),
    'out_expo': bezier(0.16, 1, 0.3, 1),                        # arrivals that land and settle
    'in_cubic': bezier(0.32, 0, 0.67, 0),
    'in_expo': bezier(0.7, 0, 0.84, 0),                         # departures that gather speed
    'cinematic': bezier(0.5, 0.0, 0.12, 1.0),                   # a crane: a patient start, a quick middle, a long settling tail
    'overshoot': bezier(0.34, 1.56, 0.64, 1),                   # a light arriving past its mark and settling back
    'anticipate': bezier(0.36, 0, 0.66, -0.56),
}


def ease(e):
    return EASES[e] if isinstance(e, str) else e


def tween(T, t0, t1, a, b, e='cinematic'):
    u = ease(e)((T - t0) / (t1 - t0)) if t1 > t0 else (1.0 if T >= t1 else 0.0)
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u


def glide(T, t0, t1, points, e='cinematic'):
    """one move through several points (tuples), eased once over [t0, t1]: a Catmull-Rom path, so the camera passes each
    point without stopping (eased keys one after another stop at every key: the robot move)"""
    P = [np.asarray(p, float) for p in points]
    if len(P) == 1:
        return tuple(P[0])
    s = ease(e)((T - t0) / (t1 - t0)) * (len(P) - 1) if t1 > t0 else 0.0
    i = min(int(s), len(P) - 2); f = s - i
    p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
    q = 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)
    return tuple(q)


# ---------------------------------------------------------------- a camera with depth over a ground plate

class Camera:
    """A pinhole camera looking at a flat plate (the ground: a map raster, a photo laid down). It looks at (cx, cy) in
    plate pixels; `scale` is plate pixels per screen pixel at that point; pitch 0 looks straight down, 50 to 70 is the
    oblique view of a drone or a plane; yaw turns the view (degrees); fov is the horizontal field of view.
    Heights (z) are in plate pixels above the ground, for pins, beams and type standing in the place."""

    def __init__(self, cx, cy, scale, pitch=0.0, yaw=0.0, fov=38.0):
        self.cx, self.cy, self.scale, self.pitch, self.yaw, self.fov = float(cx), float(cy), float(scale), float(pitch), float(yaw), float(fov)

    def basis(self, W):
        F = (W / 2) / math.tan(math.radians(self.fov) / 2)
        D = F * self.scale
        p, r = math.radians(self.pitch), math.radians(self.yaw)
        Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1.0]])
        right = Rz @ np.array([1.0, 0, 0])
        fwd = Rz @ np.array([0.0, -math.sin(p), -math.cos(p)])
        down = Rz @ np.array([0.0, math.cos(p), -math.sin(p)])
        C = np.array([self.cx, self.cy, 0.0]) - D * fwd
        return F, D, right, fwd, down, C

    def project(self, x, y, z=0.0, W=960, H=None):
        """screen (u, v) and the distance along the view (plate pixels) of a point; distance <= 0: behind the camera"""
        H = H or W * 9 // 16
        F, D, right, fwd, down, C = self.basis(W)
        v = np.array([x, y, z], float) - C
        zc = float(v @ fwd)
        if zc <= 1e-6:
            return None, None, zc
        return W / 2 + F * float(v @ right) / zc, H / 2 + F * float(v @ down) / zc, zc

    def size_at(self, distance, W=960):
        """screen pixels per plate pixel at a distance (for the size of a pin or a label standing there)"""
        F = (W / 2) / math.tan(math.radians(self.fov) / 2)
        return F / max(distance, 1e-6)

    def rays(self, W, H):
        """per screen pixel: the plate point it sees (X, Y) and its distance; sky where the ray never meets the ground"""
        F, D, right, fwd, down, C = self.basis(W)
        u = (np.arange(W, dtype=np.float32) - W / 2 + 0.5) / F
        v = (np.arange(H, dtype=np.float32) - H / 2 + 0.5) / F
        uu, vv = np.meshgrid(u, v)
        dx = fwd[0] + uu * right[0] + vv * down[0]
        dy = fwd[1] + uu * right[1] + vv * down[1]
        dz = fwd[2] + uu * right[2] + vv * down[2]
        ground = dz < -1e-6
        t = np.where(ground, -C[2] / np.where(ground, dz, -1.0), np.inf).astype(np.float32)   # distance along the view axis
        X = (C[0] + t * dx).astype(np.float32); Y = (C[1] + t * dy).astype(np.float32)
        X[~ground] = -1; Y[~ground] = -1
        return X, Y, t, D

    def render(self, plate, W, H, haze=(0.62, 0.66, 0.70), haze_k=0.55, sky=(0.10, 0.12, 0.15), edge=0.22,
               pyramid=None):
        """the plate seen by the camera: sharp where it is near, mip-mapped where it is far (no shimmer at the horizon),
        hazed with distance, the plate's own edge dissolved into the haze (never a straight line at the end of the
        world), and a sky that is the haze at the horizon and `sky` at the top of the frame.
        Returns (picture float32 RGB, distance in units of the target's)"""
        X, Y, t, D = self.rays(W, H)
        pyr = pyramid or Pyramid(plate)
        PH, PW = plate.shape[:2]
        fx = np.abs(np.gradient(X, axis=1)) + np.abs(np.gradient(Y, axis=1))
        fy = np.abs(np.gradient(X, axis=0)) + np.abs(np.gradient(Y, axis=0))
        foot = np.maximum(fx, fy)
        foot[~np.isfinite(t)] = 1.0
        lvl = np.clip(np.log2(np.maximum(foot, 1e-3)), 0, len(pyr.levels) - 1).astype(np.float32)
        img = pyr.sample(X, Y, lvl)
        depth = t / D
        hz = np.asarray(haze if haze is not None else (0.5, 0.5, 0.5), np.float32)
        h = 1 - np.exp(-haze_k * np.clip(depth - 1.0, 0, None)) if haze is not None else np.zeros_like(depth)   # beyond the subject
        if edge:                                                       # within `edge` of the plate's border: into the haze
            m = np.clip(np.minimum(np.minimum(X, PW - 1 - X), np.minimum(Y, PH - 1 - Y)) / (edge * max(PW, PH)), 0, 1)
            h = np.maximum(h, 1 - m * m * (3 - 2 * m))                 # smoothstep: no line where the fade begins
        h = np.where(np.isfinite(depth), h, 1.0)[..., None]
        img = img * (1 - h) + hz * h
        sky_px = ~np.isfinite(depth)
        if sky_px.any() and sky is not None:                           # from the haze at the horizon up to `sky`
            rows = np.where(sky_px.any(axis=1))[0]
            hor = max(int(rows.max()), 1)
            g = np.clip(1 - np.arange(H, dtype=np.float32) / hor, 0, 1)[:, None, None] ** 0.8
            img = np.where(sky_px[..., None], hz * (1 - g) + np.asarray(sky, np.float32) * g, img)
        return img.astype(np.float32), depth


class Pyramid:
    """the plate at halving sizes, built once and reused for every frame of a shot"""

    def __init__(self, plate, levels=8):
        a = plate.astype(np.float32) if plate.dtype != np.float32 else plate
        if a.max() > 1.5:
            a = a / 255.0
        self.levels = [a]
        while len(self.levels) < levels and min(self.levels[-1].shape[:2]) > 16:
            self.levels.append(cv2.pyrDown(self.levels[-1]))

    def _at(self, k, X, Y):
        s = 1.0 / (2 ** k)
        return cv2.remap(self.levels[k], X * s, Y * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))

    def sample(self, X, Y, lvl):
        lo = np.floor(lvl).astype(np.int32); fr = (lvl - lo)[..., None]
        out = np.zeros(X.shape + (3,), np.float32)
        for k in np.unique(lo):
            m = lo == k
            if not m.any():
                continue
            a = self._at(int(k), X, Y)
            b = self._at(min(int(k) + 1, len(self.levels) - 1), X, Y)
            mix = a * (1 - fr) + b * fr
            out[m] = mix[m]
        return out


def depth_of_field(img, depth, focus=1.0, amount=6.0, levels=3):
    """blur that grows with |1/depth - 1/focus| (a lens), in a few Gaussian steps blended by the circle of confusion"""
    d = np.where(np.isfinite(depth), depth, 1e6)
    coc = np.clip(np.abs(1.0 / np.maximum(d, 1e-3) - 1.0 / focus) * amount, 0, levels).astype(np.float32)
    out = img.copy(); prev = img
    for k in range(1, levels + 1):
        blur = cv2.GaussianBlur(img, (0, 0), 1.2 * k)
        w = np.clip(coc - (k - 1), 0, 1)[..., None]
        out = out * (1 - w) + blur * w
        prev = blur
    return out


# ---------------------------------------------------------------- blur, light, transitions

def motion_blur(fn, T, fps, samples=8, shutter=0.5):
    """the frame at T averaged over the shutter (half a frame by default, as a film camera): fn(t) -> float32 picture"""
    acc = None
    for i in range(max(1, samples)):
        t = T + ((i + 0.5) / max(1, samples) - 0.5) * shutter / fps
        f = fn(t).astype(np.float32)
        acc = f if acc is None else acc + f
    return acc / max(1, samples)


def zoom_blur(img, centre, amount, steps=10):
    """radial blur towards a point: copies scaled from 1 to 1 + amount, averaged (a push at speed)"""
    if amount <= 1e-4:
        return img
    H, W = img.shape[:2]; cx, cy = centre; acc = np.zeros_like(img, np.float32)
    for k in range(steps):
        s = 1 + amount * k / max(1, steps - 1)
        M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / steps


def directional_blur(img, length, angle=0.0):
    """blur along one direction, `length` pixels (a whip, a fast pan)"""
    n = int(round(abs(length)))
    if n < 2:
        return img
    k = np.zeros((n, n), np.float32); k[n // 2, :] = 1.0 / n
    R = cv2.getRotationMatrix2D((n / 2 - 0.5, n / 2 - 0.5), angle, 1.0)
    k = cv2.warpAffine(k, R, (n, n)); k /= max(k.sum(), 1e-6)
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT)


def scale_about(img, s, centre, out=None):
    H, W = img.shape[:2]; cx, cy = centre
    ox, oy = (out or (W / 2, H / 2))
    M = np.float32([[s, 0, ox - s * cx], [0, s, oy - s * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def push_through(a, b, u, pa=None, pb=None, zoom=3.0, bloom=0.18, blur=0.55):
    """a cut hidden in a push: the camera rushes into point pa of A, and arrives out of point pb of B, settling.
    u in [0, 1]; the join is at 0.5, under a bloom of light. a, b: float32 pictures of the same size."""
    H, W = a.shape[:2]
    pa = pa or (W / 2, H / 2); pb = pb or (W / 2, H / 2)
    eo, ei = EASES['out_expo'], EASES['in_cubic']
    if u < 0.5:
        k = ei(u / 0.5); s = zoom ** k
        img = scale_about(a, s, pa, out=tween(k, 0, 1, (pa[0], pa[1]), (W / 2, H / 2), 'in_out_sine'))
        speed = math.log(zoom) * (ei(min(1, (u + 0.02) / 0.5)) - ei(max(0, (u - 0.02) / 0.5))) / 0.04
        img = zoom_blur(img, (W / 2, H / 2), blur * speed * 0.08)
    else:
        k = eo((u - 0.5) / 0.5); s = zoom ** (1 - k)
        img = scale_about(b, s, pb, out=tween(k, 0, 1, (W / 2, H / 2), (pb[0], pb[1]), 'in_out_sine'))
        speed = math.log(zoom) * (eo(min(1, (u - 0.5 + 0.02) / 0.5)) - eo(max(0, (u - 0.5 - 0.02) / 0.5))) / 0.04
        img = zoom_blur(img, (W / 2, H / 2), blur * speed * 0.08)
    flash = bloom * math.exp(-((u - 0.5) / 0.07) ** 2)                 # a lift of light that hides the join, never a white-out
    if flash > 1e-3:
        img = glow(img, img, radius=W / 40, strength=flash * 0.9)
        img = img + flash * 0.25
    return np.clip(img, 0, 1)


def whip(a, b, u, angle=0.0, frames=10, e='in_out_quint', shutter=0.5):
    """a whip pan: A leaves and B arrives along one direction (degrees, 0 = to the left), blurred by its own speed.
    frames: the whip's length in frames (the blur is the distance travelled in half a frame)"""
    H, W = a.shape[:2]; f = ease(e)
    span = math.hypot(W * math.cos(math.radians(angle)), H * math.sin(math.radians(angle)))
    dx, dy = -math.cos(math.radians(angle)), math.sin(math.radians(angle))
    off = f(u) * span
    speed = (f(min(1, u + 0.5 / frames)) - f(max(0, u - 0.5 / frames))) * span * shutter
    Ma = np.float32([[1, 0, dx * off], [0, 1, dy * off]]); Mb = np.float32([[1, 0, dx * (off - span)], [0, 1, dy * (off - span)]])
    img = cv2.warpAffine(a, Ma, (W, H), borderMode=cv2.BORDER_CONSTANT) + cv2.warpAffine(b, Mb, (W, H), borderMode=cv2.BORDER_CONSTANT)
    return directional_blur(img, speed, angle)


def glow(img, mask, radius=12.0, strength=1.0):
    """light that blooms: the mask (a picture or a single channel) blurred wide and added"""
    m = mask if mask.ndim == 3 else np.repeat(mask[..., None], 3, axis=2)
    g = cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(0.5, radius))
    return img + g * strength


def light_sweep(img, u, angle=20.0, width=0.18, strength=0.25, colour=(1.0, 0.92, 0.78)):
    """a sheen passing over a surface as u goes 0 -> 1 (a card catching the light, a map lit by a passing sun)"""
    H, W = img.shape[:2]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]; y = np.linspace(0, 1, H, dtype=np.float32)[:, None] * (H / W)
    d = x * math.cos(math.radians(angle)) + y * math.sin(math.radians(angle))
    band = np.exp(-((d - (-0.3 + 1.6 * u)) / width) ** 2)[..., None]
    return img + band * strength * np.asarray(colour, np.float32)


def to_u8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- the self-check

def check():
    """problems, or []: the eases do what their names say, the camera sees what it looks at, blurs spread motion"""
    P = []
    for name, f in EASES.items():
        if abs(f(0)) > 1e-6 or abs(f(1) - 1) > 1e-6:
            P.append(f'moves: ease {name} does not run from 0 to 1')
        if name not in ('overshoot', 'anticipate'):
            vals = [f(i / 50) for i in range(51)]
            if any(b < a - 1e-6 for a, b in zip(vals, vals[1:])):
                P.append(f'moves: ease {name} goes backwards')
    c = EASES['cinematic']
    if not (c(0.15) < 0.12 and c(0.8) > 0.93):
        P.append('moves: the cinematic ease lost its patient start or its long tail')
    if abs(bezier(0, 0, 1, 1)(0.3) - 0.3) > 1e-3:
        P.append('moves: bezier(0, 0, 1, 1) is not the identity')
    W, H = 320, 180
    plate = np.zeros((1200, 1200, 3), np.float32)
    plate[::40, :] = 1.0; plate[:, ::40] = 1.0                              # a grid laid on the ground
    cam = Camera(600, 600, 2.0, pitch=0)
    u, v, _ = cam.project(600, 600, W=W, H=H)
    if abs(u - W / 2) > 0.5 or abs(v - H / 2) > 0.5:
        P.append('moves: the camera does not look at its centre')
    u2, _, _ = cam.project(700, 600, W=W, H=H)
    if abs((u2 - u) - 100 / 2.0) > 0.5:
        P.append('moves: at pitch 0 the camera\'s scale is wrong (100 plate px should be 50 screen px at scale 2)')
    obl = Camera(600, 900, 2.0, pitch=72)
    img, depth = obl.render(plate, W, H)
    if not np.isfinite(img).all():
        P.append('moves: the camera rendered NaNs')
    if not (depth[-1, W // 2] < depth[H // 2, W // 2] < depth[2, W // 2] or not np.isfinite(depth[2, W // 2])):
        P.append('moves: an oblique camera does not see farther towards the top of the frame')
    _, high = Camera(600, 900, 2.0, pitch=84).render(plate, W, H)       # the lens sees 11 degrees above its axis at 16:9
    if np.isfinite(high[0]).all() or not np.isfinite(high[-1]).all():
        P.append('moves: tilted past the horizon (pitch 84), the camera should show sky at the top and ground at the bottom')
    a = np.zeros((H, W, 3), np.float32); b = np.ones((H, W, 3), np.float32)
    if np.abs(push_through(a, b, 0.0) - a).max() > 0.02 or np.abs(push_through(a, b, 1.0) - b).max() > 0.02:
        P.append('moves: push_through does not start on A and end on B')
    if np.abs(whip(a, b, 0.0) - a).max() > 0.02 or np.abs(whip(a, b, 1.0) - b).max() > 0.02:
        P.append('moves: whip does not start on A and end on B')

    def dot(t):
        f = np.zeros((H, W, 3), np.float32); x = int(40 + 200 * t)
        f[80:90, x:x + 10] = 1.0
        return f
    sharp, blurred = dot(0.5), motion_blur(dot, 0.5, fps=1, samples=8, shutter=0.5)
    if (blurred[..., 0] > 0.01).sum() <= (sharp[..., 0] > 0.01).sum() * 1.5:
        P.append('moves: motion_blur does not spread a moving dot along its path')
    return P


def main(argv=None):
    a = list(sys.argv[2:] if argv is None else argv)
    if a and a[0] == 'check':
        probs = check()
        for p in probs:
            print('✗', p)
        print('moves: ' + ('ok' if not probs else f'{len(probs)} problem(s)'))
        return 1 if probs else 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
