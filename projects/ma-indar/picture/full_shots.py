"""Ma-Indar, the whole video: the made shots of scenes 2b-10 (plan_full_video.md, step 3).

    python projects/ma-indar/picture/full_shots.py [explainer calendar ...] [--w 960]
    writes projects/ma-indar/.cache/full/<shot>.mp4; the plates specs (picture/full_*.json) use them as plates.

One map language (bible, round 6): the atlas palette of the opening minute. City scale has no relief detail in Natural
Earth, so the city maps are drawn from OpenStreetMap (ODbL, credit "© OPENSTREETMAP CONTRIBUTORS") in the atlas tones:
pale land, slate sea, a cream coast, streets as fine warm lines. Times are the voice timeline's (s).

- explainer (179.5-229.6), scene 4, the one designed explainer. Brief: the feeling is a satisfying reveal; the one idea is
  "one by one" against "all at once". Casablanca at night-free atlas tones; every phone a small light along its streets.
  SMS: from one switch, a light goes to one phone at a time; the rest wait, pulsing; the queue slows until it chokes.
  Cell broadcast: towers across the city (illustrative positions: OSM maps only a handful), rings like a radio; a zone
  traced by light ("حي ولا عمالة"); the towers inside fire together and every phone inside lights at once. No text but
  the credit (no counters, no slide text: round 4).
- calendar (117.8-130.6), scene 2b: the dates as places on one light line across the atlas Morocco: the plan (26 June,
  Casablanca), the tests (16 and 23 July), then MINURSO (late October) and the Polisario (10 November) far to the right.
  Only dates as type (what the picture cannot say).
"""
import json, math, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import stills_r8 as S  # noqa: E402
from editor import finish  # noqa: E402

FPS = 25; OUT = S.C / 'full'; OUT.mkdir(parents=True, exist_ok=True)
PLATE = {'grain': {'amount': 0}, 'vignette': {'amount': 0}}
WARM = np.array([1.0, 0.86, 0.62], np.float32); AMBER = np.array([1.0, 0.74, 0.40], np.float32)
LAND = np.array([0.80, 0.79, 0.72], np.float32); SEA = np.array([0.150, 0.195, 0.225], np.float32)
COAST = np.array([0.85, 0.80, 0.70], np.float32); ROAD = np.array([0.42, 0.36, 0.29], np.float32)
SHOTS = {'explainer': (174.83, 229.6), 'calendar': (117.8, 130.6),
         'settings': (339.2, 350.8),
         'zone_ksar': (408.9, 418.4), 'zone_larache': (432.2, 438.4), 'zone_tata': (461.8, 466.8), 'zone_safi': (477.3, 483.8)}
# scene 7: the explainer's zone drawn again over each real place (it pays off scene 4). (lon, lat), the view's radius
# (globe px at 1920 wide), the zone's size in degrees, the place's name
ZONES = {'zone_ksar': ((-5.905, 35.005), 130000, (0.08, 0.055), 'القصر الكبير'),
         'zone_larache': ((-5.45, 35.12), 110000, (0.12, 0.08), 'بوهاشم · العرائش'),
         'zone_tata': ((-7.98, 29.74), 120000, (0.09, 0.06), 'طاطا'),
         'zone_safi': ((-9.20, 32.30), 200000, (0.035, 0.025), 'آسفي · المدينة القديمة')}


def clip01(x):
    return min(1.0, max(0.0, x))


def ease(u):
    u = clip01(u); return u * u * (3 - 2 * u)


def lerp(a, b, e):
    return a + (b - a) * e


# ---- the city map (OpenStreetMap in atlas tones) ---------------------------------------------------------------------
BB = (-7.75, 33.47, -7.45, 33.66)          # lon0, lat0, lon1, lat1 of casa.json's streets
LAT0 = 33.57; KPX = 160.0                  # canvas pixels per km
KX = 111.32 * math.cos(math.radians(LAT0)); KY = 110.57
CW = int((BB[2] - BB[0]) * KX * KPX); CH = int((BB[3] - BB[1]) * KY * KPX)


def to_canvas(lon, lat):
    return (np.asarray(lon) - BB[0]) * KX * KPX, (BB[3] - np.asarray(lat)) * KY * KPX


_CITY = {}


def city():
    """the canvas (uint8 RGB), the phones (canvas xy), the towers, the zone polygon; cached in .cache/full/"""
    if _CITY:
        return _CITY
    cache = OUT / 'casa_canvas.png'; meta = OUT / 'casa_meta.npz'
    if cache.exists() and meta.exists():
        _CITY['img'] = np.asarray(Image.open(cache).convert('RGB')); z = np.load(meta)
        _CITY.update(phones=z['phones'], towers=z['towers'], zone=z['zone'])
        return _CITY
    d = json.load(open(S.C / 'osm/casa.json'))['elements']
    land = np.zeros((CH, CW), np.uint8)
    coast = [w for w in d if w['tags'].get('natural') == 'coastline']
    cl = np.zeros((CH, CW), np.uint8)
    for w in coast:
        x, y = to_canvas([g['lon'] for g in w['geometry']], [g['lat'] for g in w['geometry']])
        cv2.polylines(cl, [np.stack([x, y], 1).round().astype(np.int32)], False, 255, 3)
    sea = cl.copy(); ff = np.zeros((CH + 2, CW + 2), np.uint8)
    sx, sy = to_canvas(-7.72, 33.655); cv2.floodFill(sea, ff, (int(sx), int(sy)), 128)
    seam = (sea == 128).astype(np.float32)
    rng = np.random.default_rng(3)
    noise = cv2.resize(rng.normal(0, 1, (CH // 200 + 2, CW // 200 + 2)).astype(np.float32), (CW, CH), interpolation=cv2.INTER_CUBIC)
    a = LAND[None, None] * (1 + 0.025 * noise[..., None])
    # built-up land a touch warmer (OSM land use)
    try:
        lu = json.load(open(S.C / 'osm/casa2.json'))['elements']
        bm = np.zeros((CH, CW), np.uint8)
        for w in lu:
            if w['type'] == 'way' and 'geometry' in w:
                x, y = to_canvas([g['lon'] for g in w['geometry']], [g['lat'] for g in w['geometry']])
                cv2.fillPoly(bm, [np.stack([x, y], 1).round().astype(np.int32)], 255)
        b = cv2.GaussianBlur(bm.astype(np.float32) / 255, (0, 0), 6)[..., None]
        a = a * (1 - 0.06 * b) + np.array([0.83, 0.78, 0.68], np.float32) * 0.06 * b
    except FileNotFoundError:
        pass
    roads = np.zeros((CH, CW), np.float32)
    widths = {'motorway': 7, 'trunk': 6, 'primary': 5, 'secondary': 4, 'tertiary': 3}
    phones = []
    for w in d:
        hw = w['tags'].get('highway')
        if not hw:
            continue
        x, y = to_canvas([g['lon'] for g in w['geometry']], [g['lat'] for g in w['geometry']])
        pts = np.stack([x, y], 1)
        base = hw.replace('_link', '')
        wd = widths.get(base, 2); val = 1.0 if base in widths else 0.55
        cv2.polylines(roads, [(pts * 4).round().astype(np.int32)], False, val, wd, cv2.LINE_AA, shift=2)
        if base in ('residential', 'tertiary') and len(pts) > 1:
            phones.append(pts[rng.random(len(pts)) < 0.35])
    roads = np.clip(roads, 0, 1)[..., None]
    a = a * (1 - 0.55 * roads) + ROAD * 0.55 * roads
    a = a * (1 - seam[..., None]) + SEA * seam[..., None]
    c = cv2.GaussianBlur(cl.astype(np.float32) / 255, (0, 0), 1.2)[..., None]
    a = a * (1 - 0.9 * c) + COAST * 0.9 * c
    land = 1 - seam
    phones = np.concatenate(phones)
    phones = phones[land[np.clip(phones[:, 1].astype(int), 0, CH - 1), np.clip(phones[:, 0].astype(int), 0, CW - 1)] > 0.5]
    phones = phones[rng.permutation(len(phones))[:14000]] + rng.normal(0, 4, (min(14000, len(phones)), 2))
    # towers: a jittered grid on land (illustrative: OSM maps only a handful of Casablanca's masts)
    gx, gy = np.meshgrid(np.arange(160, CW, 1.25 * KPX), np.arange(160, CH, 1.1 * KPX))
    t = np.stack([gx.ravel(), gy.ravel()], 1); t[:, 0] += (np.arange(len(t)) // gx.shape[1] % 2) * 0.6 * KPX
    t += rng.normal(0, 0.22 * KPX, t.shape); t = t[(t[:, 0] > 0) & (t[:, 0] < CW) & (t[:, 1] > 0) & (t[:, 1] < CH)]
    t = t[land[t[:, 1].astype(int), t[:, 0].astype(int)] > 0.5]
    # only where the city is: near phones
    near = cv2.dilate((np.histogram2d(phones[:, 1], phones[:, 0], bins=(CH // 40, CW // 40), range=((0, CH), (0, CW)))[0] > 3)
                      .astype(np.uint8), np.ones((5, 5), np.uint8))
    t = t[near[(t[:, 1] / 40).astype(int).clip(0, near.shape[0] - 1), (t[:, 0] / 40).astype(int).clip(0, near.shape[1] - 1)] > 0]
    # the zone: a district outline, hand-shaped (Anfa / Maarif, about 4 x 3 km), clockwise from the north
    zl = [(-7.648, 33.598), (-7.628, 33.596), (-7.612, 33.590), (-7.606, 33.579), (-7.612, 33.569), (-7.628, 33.563),
          (-7.646, 33.565), (-7.657, 33.574), (-7.658, 33.588), (-7.648, 33.598)]
    zx, zy = to_canvas([p[0] for p in zl], [p[1] for p in zl]); zone = np.stack([zx, zy], 1)
    img = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(img).save(cache); np.savez(meta, phones=phones, towers=t, zone=zone)
    _CITY.update(img=img, phones=phones, towers=t, zone=zone)
    return _CITY


def smooth_poly(p, n=24):
    """a closed Catmull-Rom curve through the points (an outline drawn by hand, not a polygon)"""
    p = p[:-1]; k = len(p); out = []
    for i in range(k):
        p0, p1, p2, p3 = p[i - 1], p[i], p[(i + 1) % k], p[(i + 2) % k]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(out[0]); return np.array(out)


def camera(T):
    """centre (canvas px) and view width (km) over the shot"""
    zc = to_canvas(-7.632, 33.580)
    wide = (to_canvas(-7.600, 33.565), 21.0)
    if T < 206.6:
        u = ease((T - 179.5) / 27.0); c = wide[0]; return (c[0], c[1]), lerp(21.0, 18.5, u)
    u = ease((T - 206.6) / 4.6); v = ease((T - 224.6) / 5.0)
    cx = lerp(wide[0][0], zc[0], u); cy = lerp(wide[0][1], zc[1], u); km = lerp(18.5, 9.5, u)
    return (lerp(cx, wide[0][0], 0.5 * v), lerp(cy, wide[0][1], 0.5 * v)), lerp(km, 13.0, v)


def view(T, Wd, Hd):
    C = city(); (cx, cy), km = camera(T)
    w = km * KPX; h = w * Hd / Wd
    M = np.float32([[Wd / w, 0, -(cx - w / 2) * Wd / w], [0, Wd / w, -(cy - h / 2) * Wd / w]])
    base = cv2.warpAffine(C['img'], M, (Wd, Hd), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
    return base.astype(np.float32) / 255, M


def xf(M, pts):
    return pts @ M[:, :2].T + M[:, 2]


def lights(Wd, Hd, xy, amount, r, col=WARM):
    """soft points: a core plus two glows; amount per point"""
    m = np.zeros((Hd, Wd), np.float32)
    ok = (xy[:, 0] > -20) & (xy[:, 0] < Wd + 20) & (xy[:, 1] > -20) & (xy[:, 1] < Hd + 20) & (amount > 0.004)
    for (x, y), v in zip(xy[ok], amount[ok]):
        cv2.circle(m, (int(x * 4), int(y * 4)), int(r * 4), float(v), -1, cv2.LINE_AA, shift=2)
    g = m + cv2.GaussianBlur(m, (0, 0), 3 * r) * 1.6 + cv2.GaussianBlur(m, (0, 0), 10 * r) * 1.2
    return g[..., None] * col


def explainer(T, Wd, Hd):
    C = city(); s = Wd / 1920
    a, M = view(T, Wd, Hd)
    a = a * 0.66                       # the map steps back (as under the opening's alert) so the lights read; not night
    ph = xf(M, C['phones']); n = len(ph); rng = np.random.default_rng(5)
    order = rng.permutation(n); rank = np.empty(n); rank[order] = np.arange(n)
    # 0. "ليلة العيد ولا ليلة زلزال الحوز، كلشي كيعيط لعائلتو فدقة وحدة": the city's phones, calls crossing everywhere
    # 1. the phones appear ("61 مليون خط")
    appear = np.clip((T - 175.0 - rank / n * 2.4) / 0.5, 0, 1)
    base_amt = 0.075 * appear
    # 2. SMS: one switch, one phone at a time; the queue slows (183.5-195.2), the waiting ones pulse
    sw = xf(M, np.array([to_canvas(-7.615, 33.585)]))[0]
    lit = np.zeros(n, np.float32); travel = []
    if 183.0 < T < 196.6:
        # delivery times: the k-th message leaves at t_k, the gap grows (the network chokes)
        k = np.arange(60); tk = 183.5 + np.cumsum(0.22 * np.exp(k * 0.065))
        tk = tk[tk < 195.2]
        near = np.argsort(np.hypot(*(ph - sw).T))
        targets = near[(np.arange(len(tk)) * 97) % min(n, 6000)]
        for t0, j in zip(tk, targets):
            dt = T - t0
            if 0 <= dt < 0.45:                 # one message: a line of light from the network to one phone
                travel.append((ph[j], ease(dt / 0.3), 1 - ease((dt - 0.3) / 0.15)))
            if dt >= 0.3:                      # delivered: that phone stays lit (the count grows one by one)
                lit[j] = max(lit[j], 0.6 * math.exp(-(dt - 0.3) / 1.5) + 0.45)
        wait = 0.5 + 0.5 * np.sin(T * 3.0 + rank * 0.01)
        q = ease((T - 184.0) / 1.0) * (1 - ease((T - 195.6) / 0.8))
        base_amt = base_amt * (1 + 0.6 * q * wait)
        a = a * (1 - 0.12 * ease((T - 189.1) / 4.0) * (1 - ease((T - 195.6) / 0.8)))
    amt = np.maximum(base_amt, lit)
    # 3. cell broadcast: towers, rings, the zone, all at once
    tw = xf(M, C['towers']); nt = len(tw)
    zpath = xf(M, smooth_poly(C['zone']))
    inside = cv2.pointPolygonTest
    zi = np.array([inside(zpath.astype(np.float32), (float(x), float(y)), False) >= 0 for x, y in ph])
    ti = np.array([inside(zpath.astype(np.float32), (float(x), float(y)), False) >= 0 for x, y in tw])
    zone_on = ease((T - 207.4) / 0.4)
    if T > 207.1:
        a = a * (1 - 0.18 * zone_on * (1 - ease((T - 225.5) / 3.0)))       # outside steps back a little
    fire = T - 212.6                                                      # the towers inside fire together
    if T > 216.5:
        d = np.min(np.hypot(*(ph[:, None, :] - tw[ti][None, :, :]).transpose(2, 0, 1)), axis=1) if ti.any() else np.zeros(n)
        u = np.clip((T - 216.7 - d / (Wd * 0.35)) / 0.35, 0, 1)
        amt = np.where(zi, np.maximum(amt, 0.95 * u), amt)
    a = a + lights(Wd, Hd, ph, amt, 1.3 * s * 1.6, AMBER)
    if 175.6 < T < 180.4:                                   # calls: short arcs between random phones, everywhere at once
        cr = np.random.default_rng(11); fade = 1 - ease((T - 179.4) / 1.0)
        for k in range(150):
            t0 = 175.8 + cr.random() * 3.4; i, j = cr.integers(0, n, 2)
            u = (T - t0) / 0.7
            if 0 < u < 1 and np.hypot(*(ph[i] - ph[j])) < Wd * 0.35:
                mid = (ph[i] + ph[j]) / 2 + np.array([0, -0.15 * np.hypot(*(ph[i] - ph[j]))])
                seg = np.array([(1 - v) ** 2 * ph[i] + 2 * (1 - v) * v * mid + v * v * ph[j] for v in np.linspace(0, 1, 24)])
                a = a + S.light_stroke((Wd, Hd), seg, min(1, u * 1.6), max(1.5, 2 * s), head=False)[..., None] * WARM * 1.1 * (1 - 0.6 * u) * fade
    if 183.0 < T < 196.6:
        sv = ease((T - 183.0) / 0.6) * (1 - ease((T - 195.6) / 0.8))      # the network's switch, one point
        a = a + lights(Wd, Hd, sw[None], np.array([0.9 * sv]), 4.0 * s * 1.6)
    for tgt, prog, al in travel:
        seg = np.array([sw + (tgt - sw) * u for u in np.linspace(0, 1, 40)])
        a = a + S.light_stroke((Wd, Hd), seg, prog, max(1.5, 2 * s), head=prog < 1)[..., None] * WARM * 0.9 * al
    big = lit > 0.3
    if big.any():
        a = a + lights(Wd, Hd, ph[big], lit[big], 2.6 * s * 1.6)
    if T > 196.6:
        tamt = np.clip((T - 196.8 - np.arange(nt) / max(nt, 1) * 2.4) / 0.4, 0, 1) * 0.55
        if fire > 0:
            tamt = np.where(ti, tamt + 0.9 * np.exp(-fire / 1.2) + 0.3, tamt)
        # tower marks: a small cream triangle with a dark edge
        lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay); r = 7 * s
        for (x, y), v in zip(tw, tamt):
            if v > 0.01 and -10 < x < Wd + 10 and -10 < y < Hd + 10:
                dr.polygon([(x, y - r), (x + r * 0.8, y + r * 0.6), (x - r * 0.8, y + r * 0.6)],
                           fill=(250, 238, 214, int(255 * min(1, v * 1.6))), outline=(60, 48, 36, int(200 * min(1, v * 1.6))))
        la = np.asarray(lay).astype(np.float32) / 255
        a = a * (1 - la[..., 3:]) + la[..., :3] * la[..., 3:]
        # rings: radio from every tower (201.2-206.4), then only inside the zone (212.3-215.7)
        ring = np.zeros((Hd, Wd), np.float32)
        for start, end, sel, strength in [(201.2, 206.6, np.ones(nt, bool), 0.35), (212.3, 216.6, ti, 0.9)]:
            if start < T < end + 1.2:
                fade = 1 - ease((T - end) / 1.2)
                for ph0 in (0.0, 0.5):
                    u = ((T - start) / 1.0 + ph0) % 1.0
                    rad = (8 + u * 90) * s
                    for x, y in tw[sel]:
                        if -100 < x < Wd + 100 and -100 < y < Hd + 100:
                            cv2.circle(ring, (int(x * 4), int(y * 4)), int(rad * 4), strength * (1 - u) * fade, max(1, int(2 * s)), cv2.LINE_AA, shift=2)
        a = a + (ring + cv2.GaussianBlur(ring, (0, 0), 4 * s))[..., None] * WARM * 0.8
    if T > 207.1:
        p = ease((T - 207.2) / 2.6)
        st = S.light_stroke((Wd, Hd), zpath, p, max(2, 3 * s), head=p < 1)
        a = a + st[..., None] * WARM * 0.9 * (1 - 0.5 * ease((T - 226) / 3))
        fill = np.zeros((Hd, Wd), np.float32); cv2.fillPoly(fill, [np.round(zpath * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
        a = a + cv2.GaussianBlur(fill, (0, 0), 8 * s)[..., None] * WARM * 0.06 * ease((T - 209.5) / 1.5)
    # in and out
    a = a * ease((T - 174.83) / 0.5)
    return a


# ---- the calendar: the dates on one light line over the atlas Morocco ---------------------------------------------------
EVENTS = [(118.6, 0.10, '26 يونيو', 'كازا', 1), (120.2, 0.24, '16 و23 يوليوز', 'التجارب', -1),     # x on a true day scale
          (122.7, 0.83, 'آخر أكتوبر', 'المينورسو', 1), (124.2, 0.90, '10 نونبر', 'البوليساريو', -1)]  # 1: date above
_MAP = {}


def calendar(T, Wd, Hd):
    if 'm' not in _MAP:
        _MAP['m'] = S.morocco_map(radius=3900, center=(-8.5, 29.0))
    m = _MAP['m']; s = Wd / 1920
    z = lerp(1.0, 1.06, ease((T - 117.8) / 12.8))
    M = cv2.getRotationMatrix2D((960, 540), 0, z); a = cv2.warpAffine(m, M, (1920, 1080), borderMode=cv2.BORDER_REFLECT)
    a = cv2.GaussianBlur(a, (0, 0), 3.0) * 0.55
    a = cv2.resize(a, (Wd, Hd), interpolation=cv2.INTER_AREA)
    y = Hd * 0.56; x0, x1 = Wd * 0.10, Wd * 0.90
    line = np.array([[x0 + (x1 - x0) * u, y] for u in np.linspace(0, 1, 200)])
    p = ease((T - 118.0) / 7.0)
    a = a + S.light_stroke((Wd, Hd), line, p, max(1.5, 2 * s), head=p < 1)[..., None] * WARM * 0.7
    lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
    for t, u, date, what, side in EVENTS:
        v = ease((T - t) / 0.5) * (1 - ease((T - 129.8) / 0.6))
        if v <= 0:
            continue
        x = x0 + (x1 - x0) * u
        a = a + lights(Wd, Hd, np.array([[x, y]]), np.array([0.9 * v + 0.6 * math.exp(-max(0, T - t) * 4)]), 4 * s)
        dy = (-34, -84) if side > 0 else (64, 112)          # alternate above / below so neighbours never collide
        top = S.text_layer([((x, y + dy[0] * s), date, S.font(S.ALEX, int(40 * s), 700), (252, 248, 238, 255), 'ms'),
                            ((x, y + dy[1] * s), what, S.font(S.ALEX, int(28 * s), 500), (236, 230, 218, 255), 'ms')], (Wd, Hd))
        al = np.asarray(top).astype(np.float32); al[..., 3] *= v
        lay = Image.alpha_composite(lay, Image.fromarray(al.astype(np.uint8)))
    # the bracket: the gap between the tests and MINURSO, three or four months, lit last
    g = ease((T - 125.0) / 1.2) * (1 - ease((T - 129.8) / 0.6))
    if g > 0:
        seg = np.array([[x0 + (x1 - x0) * u, y - 20 * s] for u in np.linspace(0.27, 0.80, 100)])
        a = a + S.light_stroke((Wd, Hd), seg, g, max(1, 1.5 * s), head=False)[..., None] * WARM * 0.45
    la = np.asarray(lay).astype(np.float32) / 255
    a = a * (1 - la[..., 3:]) + la[..., :3] * la[..., 3:]
    return a


_ZB = {}


def zone_base(shot):
    if shot not in _ZB:
        (lon, lat), R, _, _ = ZONES[shot]
        from editor import reliefmap
        _ZB[shot] = reliefmap.build(str(S.RASTER['atlas']), str(S.GEO), None, 'atlas', center=(lon, lat), radius=R,
                                    size=(1920, 1080), ss=1)
    return _ZB[shot]


def zone_shot(shot, T, Wd, Hd):
    from editor import reliefmap
    (lon, lat), R, (dx, dy), name = ZONES[shot]; t0, t1 = SHOTS[shot]; s = Wd / 1920
    z = lerp(1.0, 1.08, ease((T - t0) / (t1 - t0)))
    M = cv2.getRotationMatrix2D((960, 540), 0, z)
    a = cv2.warpAffine(zone_base(shot), M, (1920, 1080), borderMode=cv2.BORDER_REFLECT) * 0.72
    a = cv2.resize(a, (Wd, Hd), interpolation=cv2.INTER_AREA)
    th = np.linspace(0, 2 * np.pi, 10, endpoint=False); rng = np.random.default_rng(hash(shot) % 1000)
    rr = 1 + 0.12 * rng.normal(size=10)
    lo = lon + dx * rr * np.cos(th); la = lat + dy * rr * np.sin(th)
    x, y, _ = reliefmap.forward(lo, la, 1920, 1080, lon, lat, R)
    pts = np.stack([x, y], 1); pts = (pts - 960 * np.array([1, 540 / 960])) * z + np.array([960, 540])
    pts = np.vstack([pts, pts[:1]]) * s
    path = smooth_poly(pts)
    p = ease((T - t0 - 0.3) / 1.8)
    a = a + S.light_stroke((Wd, Hd), path, p, max(2, 3 * s), head=p < 1)[..., None] * WARM * 0.9
    fill = np.zeros((Hd, Wd), np.float32); cv2.fillPoly(fill, [np.round(path * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
    pulse = ease((T - t0 - 2.1) / 0.4) * (0.55 + 0.45 * math.exp(-max(0, T - t0 - 2.1) * 1.5))
    a = a + cv2.GaussianBlur(fill, (0, 0), 10 * s)[..., None] * AMBER * 0.22 * pulse
    # rings out of the zone's centre: the one message
    c = path.mean(0); ring = np.zeros((Hd, Wd), np.float32)
    for k in range(3):
        u = (T - t0 - 2.1 - k * 0.5) / 1.6
        if 0 < u < 1:
            cv2.circle(ring, (int(c[0] * 4), int(c[1] * 4)), int((20 + u * 260) * s * 4), 0.8 * (1 - u), max(1, int(2 * s)), cv2.LINE_AA, shift=2)
    a = a + (ring + cv2.GaussianBlur(ring, (0, 0), 4 * s))[..., None] * WARM * 0.8
    v = ease((T - t0 - 0.8) / 0.5) * (1 - ease((T - t1 + 0.4) / 0.4))
    if v > 0:
        lay = S.text_layer([((c[0], path[:, 1].max() + 56 * s), name, S.font(S.ALEX, int(40 * s), 700), (252, 248, 238, 255), 'ms')], (Wd, Hd))
        al = np.asarray(lay).astype(np.float32) / 255; al[..., 3] *= v
        a = a * (1 - al[..., 3:]) + al[..., :3] * al[..., 3:]
    return a


# ---- the alert settings, recreated (scene 5): light alerts switch off, the extreme one is locked --------------------------
SET_ROWS = [('تهديدات قصوى', 'خطر كبير بزاف', True, True), ('تهديدات خطيرة', 'خطر كبير', True, False),
            ('تنبيهات خفيفة', 'خطر خفيف', True, False), ('رسائل التجربة', 'تجارب النظام', True, False)]


def toggle(d, x, y, on, s, locked=False, alpha=255):
    w, h = 64 * s, 34 * s
    col = (232, 170, 70, alpha) if on else (120, 116, 108, alpha)
    d.rounded_rectangle([x - w, y - h / 2, x, y + h / 2], radius=h / 2, fill=col)
    kx = x - h / 2 if on else x - w + h / 2
    d.ellipse([kx - h / 2 + 4 * s, y - h / 2 + 4 * s, kx + h / 2 - 4 * s, y + h / 2 - 4 * s], fill=(250, 246, 238, alpha))
    if locked:          # a small padlock left of the switch
        lx = x - w - 34 * s
        d.rounded_rectangle([lx - 9 * s, y - 2 * s, lx + 9 * s, y + 12 * s], radius=2 * s, fill=(236, 228, 214, alpha))
        d.arc([lx - 7 * s, y - 14 * s, lx + 7 * s, y + 4 * s], 180, 360, fill=(236, 228, 214, alpha), width=max(1, int(3 * s)))


def settings(T, Wd, Hd):
    C = city(); s = Wd / 1920
    M = np.float32([[Wd / (14 * KPX), 0, 0], [0, Wd / (14 * KPX), 0]])
    cx, cy = to_canvas(-7.62, 33.585); w = 14 * KPX
    M[0, 2] = -(cx - w / 2) * Wd / w; M[1, 2] = -(cy - w * Hd / Wd / 2) * Wd / w
    a = cv2.warpAffine(C['img'], M, (Wd, Hd), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
    a = cv2.GaussianBlur(a, (0, 0), 6 * s) * 0.42
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    v = ease((T - 339.4) / 0.6)
    pw, ph = 760 * s, 640 * s; x0, y0 = (Wd - pw) / 2, (Hd - ph) / 2 + 20 * s * (1 - v)
    lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); al = int(255 * v)
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=36 * s, fill=(24, 28, 32, int(235 * v)), outline=(90, 84, 74, al), width=max(1, int(2 * s)))
    d.text((x0 + pw - 48 * s, y0 + 64 * s), 'تنبيهات الطوارئ', font=S.font(S.ALEX, int(40 * s), 700), fill=(250, 246, 238, al), anchor='rm', direction='rtl')
    off = ease((T - 342.6) / 0.35)                       # the light alerts switched off on "تقدر تطفي الإنذارات الخفيفة"
    for i, (name, sub, on, locked) in enumerate(SET_ROWS):
        y = y0 + (170 + i * 118) * s
        hi = locked and T > 344.8
        d.text((x0 + pw - 48 * s, y - 14 * s), name, font=S.font(S.ALEX, int(32 * s), 600), fill=(250, 246, 238, al), anchor='rm', direction='rtl')
        d.text((x0 + pw - 48 * s, y + 24 * s), sub, font=S.font(S.ALEX, int(22 * s), 400), fill=(170, 164, 152, al), anchor='rm', direction='rtl')
        state = on if i < 2 else off < 0.5
        jig = 0
        if locked and T > 345.6:                         # a try to switch it off: it will not move
            jig = 6 * s * math.sin((T - 345.6) * 40) * math.exp(-(T - 345.6) * 3)
        toggle(d, x0 + 150 * s + jig, y, state, s, locked=locked, alpha=al)
        if hi:
            g = ease((T - 344.8) / 0.4)
            d.rounded_rectangle([x0 + 24 * s, y - 52 * s, x0 + pw - 24 * s, y + 52 * s], radius=18 * s,
                                outline=(240, 190, 100, int(200 * g * v)), width=max(1, int(2 * s)))
        if i < len(SET_ROWS) - 1:
            d.line([x0 + 40 * s, y + 59 * s, x0 + pw - 40 * s, y + 59 * s], fill=(60, 58, 54, al), width=1)
    img = Image.alpha_composite(img, lay)
    return np.asarray(img.convert('RGB')).astype(np.float32) / 255


# ---- rendering ---------------------------------------------------------------------------------------------------------
CREDIT = {'explainer': '© OPENSTREETMAP CONTRIBUTORS', 'calendar': 'NATURAL EARTH', 'settings': 'RECREATION'} | {k: 'NATURAL EARTH' for k in ZONES}


def render_frame(args):
    shot, T, Wd = args; Hd = Wd * 9 // 16
    a = zone_shot(shot, T, Wd, Hd) if shot in ZONES else {'explainer': explainer, 'calendar': calendar, 'settings': settings}[shot](T, Wd, Hd)
    img = finish.finish((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), finish.params_from('photo', [], PLATE),
                        t=T, frame=int(T * FPS), seed=8)
    t0, t1 = SHOTS[shot]
    img = S_credit(Image.fromarray(img), CREDIT[shot], ease((T - t0 - 0.6) / 0.4) * (1 - ease((T - t1 + 0.6) / 0.4)))
    return np.asarray(img).tobytes()


def S_credit(img, text, alpha):
    if alpha <= 0:
        return img
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); s = img.size[0] / 1920
    d.text((64 * s, img.size[1] - 70 * s), text, font=S.font(S.MONO, int(20 * s)), fill=(244, 240, 232, int(200 * alpha)))
    return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')


def still(shot, T, Wd=960, out=None):
    Hd = Wd * 9 // 16
    b = render_frame((shot, T, Wd)); im = Image.frombytes('RGB', (Wd, Hd), b)
    im.save(out or OUT / f'{shot}_{T:.1f}.png'); return im


def render(shot, Wd=960, procs=4):
    Hd = Wd * 9 // 16; t0, t1 = SHOTS[shot]
    ks = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)))); out = OUT / f'{shot}.mp4'
    if shot in ('explainer', 'settings'):
        city()
    elif shot in ZONES:
        zone_base(shot)
    else:                                  # built once here; the forked workers inherit it (never rewrite the file)
        _MAP['m'] = S.morocco_map(radius=3900, center=(-8.5, 29.0))
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', str(out)],
                          stdin=subprocess.PIPE)
    with Pool(procs) as pool:
        for b in pool.imap(render_frame, [(shot, k / FPS, Wd) for k in ks], chunksize=4):
            wr.stdin.write(b)
    wr.stdin.close(); wr.wait()
    print(shot, len(ks), 'frames →', out.relative_to(S.ROOT))
    return out


if __name__ == '__main__':
    argv = sys.argv[1:]; Wd = 960
    if '--w' in argv:
        i = argv.index('--w'); Wd = int(argv[i + 1]); del argv[i:i + 2]
    if argv and argv[0] == 'still':
        for t in argv[2:]:
            still(argv[1], float(t), Wd)
        sys.exit()
    for shot in (argv or list(SHOTS)):
        render(shot, Wd)
