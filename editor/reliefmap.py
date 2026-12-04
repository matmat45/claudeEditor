"""Relief map plates: real terrain on a globe (orthographic), one country lifted and lit, optional signal rings.

Made for Ma-Indar round 8 after the night maps were "too dark and not clear" (video round 5). One map language per
video (bible): every map of a video is built here with the same style, so a later map only adds to the first.

    python -m editor.reliefmap RASTER.tif COUNTRIES.geojson OUT.png --style atlas --center 8 14 --radius 1400 \
        [--focus MAR] [--rings 0.55] [--size 1920 1080] [--ss 2]
    build(..., out=None) returns the frame (float RGB) for moving shots (projects/ma-indar/picture/r8_shots.py).

Rasters (public domain, Natural Earth 10m, naciscdn.org/naturalearth/10m/raster/):
  atlas   HYP_HR_SR_OB_DR.tif   cross-blended hypsometric tints with shaded relief (a printed atlas)
  natural NE1_HR_LC_SR_W_DR.tif natural colours from land cover, with shaded relief (satellite-like)
Borders: Natural Earth admin 0, the point-of-view edition chosen per channel (`python -m editor kit`).

Geometry: orthographic projection centred on (lon0, lat0); `radius` is the globe's radius in output pixels, so the
camera's pull-back is a change of radius (and of centre), and every frame stays a true view of the Earth.
"""
import argparse, json, math, os
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
_RASTERS = {}

# the look of each style: land grade, ocean, lines. Tuned on stills, judged by the user (blind A/B, round 8).
STYLES = {
    'atlas': {'sat': 0.62, 'warm': 0.035, 'gamma': 0.92, 'gain': 1.04,
              'ocean': [(0.150, 0.195, 0.225), (0.215, 0.265, 0.290)], 'coast': (0.85, 0.80, 0.70),
              'border': (0.20, 0.17, 0.13), 'step_back': 0.76, 'world': 0.42, 'light': (1.0, 0.86, 0.62)},
    'natural': {'sat': 0.85, 'warm': 0.02, 'gamma': 1.12, 'gain': 0.92,
                'ocean': [(0.035, 0.065, 0.090), (0.070, 0.110, 0.140)], 'coast': (0.75, 0.80, 0.82),
                'border': (0.92, 0.90, 0.85), 'step_back': 0.72, 'world': 0.40, 'light': (1.0, 0.84, 0.58)},
}


def raster(path):
    """the raster as an array; kept beside it as .npy and memory-mapped, so every process of a render opens it at once
    instead of decoding 700 MB (2.7 s a process, measured 2026-12-04): the same pixels"""
    if path not in _RASTERS:
        npy = Path(path).with_suffix('.npy')
        if npy.exists() and npy.stat().st_mtime >= Path(path).stat().st_mtime:
            _RASTERS[path] = np.load(npy, mmap_mode='r')
        else:
            a = np.asarray(Image.open(path).convert('RGB')); _RASTERS[path] = a
            try:
                tmp = npy.with_name(f'{npy.stem}.{os.getpid()}.tmp.npy'); np.save(tmp, a); os.replace(tmp, npy)
            except OSError:
                pass
    return _RASTERS[path]


def inverse(W, H, lon0, lat0, R, cx=None, cy=None):
    """Per output pixel: lon, lat (degrees) and a mask of the globe's disc."""
    cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    x, y = np.meshgrid(np.arange(W, dtype=np.float64) + 0.5, np.arange(H, dtype=np.float64) + 0.5)
    X = (x - cx) / R; Y = -(y - cy) / R
    rho = np.sqrt(X * X + Y * Y); disc = rho <= 1
    c = np.arcsin(np.clip(rho, 0, 1)); p0 = math.radians(lat0)
    rs = np.where(rho == 0, 1, rho)
    lat = np.arcsin(np.clip(np.cos(c) * math.sin(p0) + Y * np.sin(c) * math.cos(p0) / rs, -1, 1))
    lon = math.radians(lon0) + np.arctan2(X * np.sin(c), rs * math.cos(p0) * np.cos(c) - Y * math.sin(p0) * np.sin(c))
    return np.degrees(lon), np.degrees(lat), disc, rho


def forward(lon, lat, W, H, lon0, lat0, R, cx=None, cy=None):
    cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    l, p = np.radians(lon), np.radians(lat); l0, p0 = math.radians(lon0), math.radians(lat0)
    x = cx + R * np.cos(p) * np.sin(l - l0)
    y = cy - R * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l - l0))
    vis = math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l - l0) > 0
    return x, y, vis


_GEO = {}


def polygons(geo, test):
    out = []
    if geo not in _GEO:
        _GEO[geo] = json.load(open(geo))['features']     # parsed once per process (frames call this many times)
    for f in _GEO[geo]:
        if not test(f['properties']):
            continue
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        out += [np.array(poly[0], np.float64) for poly in polys]
    return out


def is_code(code):
    return lambda p: code in (p.get('ADM0_A3'), p.get('ISO_A3'), p.get('SOV_A3'), p.get('ADM0_A3_MA'))


def ring_set(geo, key, test):
    """the rings of the features passing `test` as one array of points and their offsets, plus each ring's bounding cap
    on the sphere (centre, angular radius), made once per process. Each frame used to turn ~8,600 rings into arrays and
    project them one by one, four times: half a frame's time (2026-12-04)."""
    k = (geo, key)
    if k not in _RINGS:
        rs = [r for r in polygons(geo, test) if len(r)]
        pts = np.concatenate(rs) if rs else np.zeros((0, 2))
        n = np.array([len(r) for r in rs], np.int64); off = np.concatenate([[0], np.cumsum(n)]).astype(np.int64)
        l, p = np.radians(pts[:, 0]), np.radians(pts[:, 1])
        u = np.stack([np.cos(p) * np.cos(l), np.cos(p) * np.sin(l), np.sin(p)], 1)
        cen = np.add.reduceat(u, off[:-1]) if len(n) else np.zeros((0, 3))
        cen /= np.maximum(np.linalg.norm(cen, axis=1, keepdims=True), 1e-12)
        cap = np.maximum.reduceat(np.arccos(np.clip((u * np.repeat(cen, n, 0)).sum(1), -1, 1)), off[:-1]) if len(n) else np.zeros(0)
        _RINGS[k] = (pts, off, n, cen, cap + 1e-6)
    return _RINGS[k]


_RINGS = {}


def draw(rs, W, H, view, fill=None, line=None, width=1.0, ss=4):
    """Antialiased fill / line masks of lon-lat rings (`ring_set()`), drawn with sub-pixel precision via cv2's shift.
    Rings wholly behind the globe, or wholly in front and outside the frame, are never projected (their bounding caps
    say so); the rest are projected in one call, and rings with no visible point or outside the frame are skipped. The
    masks are the same, pixel for pixel, as drawing every ring (tested 2026-12-04)."""
    m_fill = np.zeros((H, W), np.uint8); m_line = np.zeros((H, W), np.uint8)
    pts, off, n, cen, cap = rs
    if len(pts):
        lon0, lat0, R = view[0], view[1], view[2]
        cx = W / 2 if len(view) < 4 or view[3] is None else view[3]; cy = H / 2 if len(view) < 5 or view[4] is None else view[4]
        l0, p0 = math.radians(lon0), math.radians(lat0)
        c = np.array([math.cos(p0) * math.cos(l0), math.cos(p0) * math.sin(l0), math.sin(p0)])
        ang = np.arccos(np.clip(cen @ c, -1, 1)); pad = width + 4
        rho = (max(math.hypot(x - cx, y - cy) for x in (0, W) for y in (0, H)) + pad) / R
        view_r = math.asin(rho) if rho < 1 else math.pi / 2
        front = ang + cap <= math.pi / 2                                # wholly in front: a true, unfolded projection
        sel = (ang - cap <= math.pi / 2) & (~front | (ang - cap <= view_r))
        if sel.any():
            mask = np.repeat(sel, n); P0 = pts[mask]; o = np.concatenate([[0], np.cumsum(n[sel])])
            x, y, vis = forward(P0[:, 0], P0[:, 1], W, H, *view)
            starts = o[:-1]
            keep = (np.logical_or.reduceat(vis, starts) & (np.minimum.reduceat(x, starts) < W + pad)
                    & (np.maximum.reduceat(x, starts) > -pad) & (np.minimum.reduceat(y, starts) < H + pad)
                    & (np.maximum.reduceat(y, starts) > -pad))
            P = np.round(np.stack([x, y], 1) * (1 << ss)).astype(np.int32)
            for i in np.flatnonzero(keep):
                ring = P[o[i]:o[i + 1]]
                if fill is not None:
                    cv2.fillPoly(m_fill, [ring], 255, cv2.LINE_AA, shift=ss)
                if line is not None:
                    cv2.polylines(m_line, [ring], True, 255, max(1, int(round(width))), cv2.LINE_AA, shift=ss)
    return m_fill.astype(np.float32) / 255, m_line.astype(np.float32) / 255


def _holes(mask, R):
    """label the gaps in a land mask (connected non-land areas)"""
    n, lab, stats, _ = cv2.connectedComponentsWithStats((mask < 0.5).astype(np.uint8), connectivity=4)
    _holes.stats = stats
    return lab


def _lab_small(lab, R):
    """which gaps are slivers to fill: small in real (geographic) size, never touching the frame's edge. Judged on screen
    size, a lake or a strip of sea at the edge flipped between land and water from one frame to the next while the camera
    moved (the flicker of video round 16)."""
    st = _holes.stats; H, W = lab.shape
    geo_px = 7.4e-6 * R * R              # about 300 km² on the globe, in output pixels² near the view's centre
    out = []
    for i in range(1, len(st)):
        x, y, w, h, area = st[i]
        if area < geo_px and x > 0 and y > 0 and x + w < W and y + h < H:
            out.append(i)
    return np.array(out, int)


def grade(a, st):
    lum = (a @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    a = lum + (a - lum) * st['sat']
    a = a + np.array([st['warm'], st['warm'] * 0.3, -st['warm']], np.float32)
    return np.clip(a * st['gain'], 0, 1) ** st['gamma']


def build(src, geo, out, style='atlas', center=(8.0, 14.0), radius=1400.0, size=(1920, 1080), focus='MAR',
          rings=None, ring_origin=(-6.84, 34.02), ss=2, offset=(0.0, 0.0), continent='Africa'):
    st = STYLES[style]; W0, H0 = size; W, H = W0 * ss, H0 * ss; R = radius * ss
    cx, cy = W / 2 + offset[0] * ss, H / 2 + offset[1] * ss
    view = (center[0], center[1], R, cx, cy)
    lon, lat, disc, rho = inverse(W, H, *view)
    img = raster(src); h, w = img.shape[:2]
    mx = ((lon + 180) % 360 / 360 * w).astype(np.float32); my = ((90 - lat) / 180 * h).astype(np.float32)
    a = cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
    land_all, _ = draw(ring_set(geo, 'all', lambda p: True), W, H, view, fill=True)
    land_all[np.isin(_lab := _holes(land_all, R), _lab_small(_lab, R))] = 1.0   # slivers between polygons (stable)
    land_all = cv2.GaussianBlur(land_all, (0, 0), 0.6 * ss)
    cont, _ = draw(ring_set(geo, ('continent', continent), lambda p: p.get('CONTINENT') == continent), W, H, view, fill=True) if continent else (land_all, None)
    if continent:
        lab = _holes(cont, R); cont[np.isin(lab, _lab_small(lab, R))] = 1.0   # the same slivers inside the continent
    cont = cv2.GaussianBlur(cont, (0, 0), 0.6 * ss)
    a = grade(a, st)
    # ocean: our own deep tone (the raster's flat blue reads as a textbook), lighter towards the coast
    o0, o1 = (np.array(c, np.float32) for c in st['ocean'])
    near = cv2.GaussianBlur(land_all, (0, 0), 0.018 * W)
    ocean = o0 + (o1 - o0) * np.clip(near * 2.2, 0, 1)[..., None]
    a = a * land_all[..., None] + ocean * (1 - land_all[..., None])
    # every country but the focus steps back; the focus is lit and lifted (a soft cast shadow, a warm edge)
    f_polys = ring_set(geo, ('focus', focus), is_code(focus)) if focus else None
    if f_polys is not None and len(f_polys[0]):
        foc, edge = draw(f_polys, W, H, view, fill=True, line=True, width=1.6 * ss)
        foc = cv2.GaussianBlur(foc, (0, 0), 0.5 * ss)
        sh = cv2.GaussianBlur(np.roll(np.roll(foc, int(0.004 * W), 1), int(0.006 * W), 0), (0, 0), 0.006 * W)
        level = st['world'] + (st['step_back'] - st['world']) * np.maximum(cont, 1 - land_all)   # the sea keeps its tone
        level = level + (1 - level) * foc
        a = a * level[..., None]
        a = a * (1 - 0.45 * np.clip(sh - foc, 0, 1)[..., None])
        light = np.array(st['light'], np.float32)
        a = a * (1 - foc[..., None]) + np.clip(a * 1.03 + 0.025 * light, 0, 1) * foc[..., None]
        halo = cv2.GaussianBlur(edge, (0, 0), 0.004 * W)
        a = a + np.clip(halo * 1.4, 0, 1)[..., None] * light * 0.22 + edge[..., None] * light * 0.75
    # country borders: hairlines, quiet
    _, bl = draw(ring_set(geo, ('borders', focus), lambda p: not focus or not is_code(focus)(p)), W, H, view, line=True, width=0.8 * ss)
    a = a * (1 - 0.14 * bl[..., None]) + bl[..., None] * np.array(st['border'], np.float32) * 0.10
    # signal rings: small circles on the sphere around the origin (true distances), fading with distance
    if rings is not None:
        p0, l0 = np.radians(ring_origin[1]), np.radians(ring_origin[0]); P, L = np.radians(lat), np.radians(lon)
        d = np.degrees(np.arccos(np.clip(np.sin(p0) * np.sin(P) + np.cos(p0) * np.cos(P) * np.cos(L - l0), -1, 1)))
        light = np.array(st['light'], np.float32); s = np.zeros_like(d)
        for k in range(3):
            r = (rings - k * 0.18) * 75.0                      # degrees of arc; 75° reaches the Cape from Rabat
            if r <= 0:
                continue
            wdt = 0.18 + 0.006 * r
            s += np.exp(-((d - r) / wdt) ** 2) * (1 - r / 80) ** 2 * (0.8 - 0.3 * k)
        s = s.astype(np.float32) * (0.12 + 0.18 * (1 - land_all) + 0.70 * cont)   # the signal reads over Africa
        a = a + np.clip(s, 0, 1)[..., None] * light * 0.8
    # the globe's limb: a thin atmosphere, then space
    if (~disc).any():
        limb = np.clip((rho - 0.985) / 0.015, 0, 1).astype(np.float32)
        atmo = np.exp(-np.clip(rho - 1, 0, None) * 40).astype(np.float32) * (rho > 1)
        sky = np.array((0.025, 0.03, 0.035), np.float32)
        a = np.where(disc[..., None], a * (1 - 0.35 * limb[..., None]), sky + atmo[..., None] * np.array((0.25, 0.32, 0.38), np.float32) * 0.6)
    a = cv2.resize(np.clip(a, 0, 1).astype(np.float32), (W0, H0), interpolation=cv2.INTER_AREA)
    if out is None:                                  # frames: the float RGB image, for a caller that composes on it
        return a
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), cv2.cvtColor((a * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))
    return {'size': [W0, H0], 'center': list(center), 'radius': radius, 'style': style}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('geo'); ap.add_argument('out')
    ap.add_argument('--style', default='atlas', choices=list(STYLES)); ap.add_argument('--center', nargs=2, type=float, default=[8, 14])
    ap.add_argument('--radius', type=float, default=1400); ap.add_argument('--size', nargs=2, type=int, default=[1920, 1080])
    ap.add_argument('--focus', default='MAR'); ap.add_argument('--rings', type=float); ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--continent', default='Africa')
    a = ap.parse_args()
    print(build(a.src, a.geo, a.out, a.style, tuple(a.center), a.radius, tuple(a.size), a.focus or None, a.rings, ss=a.ss,
                continent=a.continent or None))
