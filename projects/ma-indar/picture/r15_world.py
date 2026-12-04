"""Ma-Indar round 15: the whole video as one animated world (lesson 66: "explain, don't compile").

    python projects/ma-indar/picture/r15_world.py still T [T ...] [--w 960]     # check frames
    python projects/ma-indar/picture/r15_world.py render s3 [s4 ...] [--w 960]  # .cache/r15/world_<scene>.mp4 on the farm
                                                                                  # (editor/farm.py); --here: this machine only

One visual spine: the atlas world of the opening minute. A camera travels it continuously (globe → Morocco → a town →
back); each idea is drawn into it as it is said (pins, rings, zones, arcs, a day line). A second stage, the phone, carries
everything about what people receive. Footage and documents open as windows from their place in the world, are held,
and fold back; their sound goes into the spec as `sounds`. Made shots that already work (the Casablanca explainer, the
calendar, the four disaster zones, the settings screen: full_shots.py) stay plates of their own; the world is not drawn
under them. The choreography (BEATS) is in r15_beats.py; this file is the machinery.
"""
import hashlib, math, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import stills_r8 as S  # noqa: E402
from editor import reliefmap, finish  # noqa: E402

FPS = 25; P = S.P; C = S.C; OUT = C / 'r15'; OUT.mkdir(parents=True, exist_ok=True)
PLATE = {'grain': {'amount': 0}, 'vignette': {'amount': 0}}
WARM = np.array([1.0, 0.86, 0.62], np.float32); AMBER = np.array([1.0, 0.74, 0.40], np.float32)
RED = np.array([1.0, 0.36, 0.25], np.float32)
CREAM = (250, 246, 238)


def clip01(x):
    return min(1.0, max(0.0, x))


def ease(u):
    u = clip01(u); return u * u * (3 - 2 * u)


def lerp(a, b, e):
    return a + (b - a) * e


def env(T, t0, t1, fin=0.5, fout=0.5):
    """0 → 1 → 0 over [t0, t1] with eased edges"""
    return ease((T - t0) / max(fin, 1e-3)) * (1 - ease((T - (t1 - fout)) / max(fout, 1e-3)))


# ---- camera on the globe -----------------------------------------------------------------------------------------------
def cam_at(T, keys):
    """keys: [(t, lon, lat, R)] (R: globe radius in px at 1920 wide). Eased moves; long flights rise (zoom out) mid-way."""
    if T <= keys[0][0]:
        return keys[0][1:]
    for (t0, a0, b0, r0), (t1, a1, b1, r1) in zip(keys, keys[1:]):
        if T <= t1:
            e = ease((T - t0) / max(t1 - t0, 1e-3))
            d = math.hypot(a1 - a0, b1 - b0); hop = min(3.0, d / 12.0) * clip01(min(r0, r1) / 2500) if d > 6 else 0.0
            R = math.exp(lerp(math.log(r0), math.log(r1), e)) / (1 + hop * math.sin(math.pi * e))
            return lerp(a0, a1, e), lerp(b0, b1, e), R
    return keys[-1][1:]


def proj(lons, lats, cam, Wd, Hd):
    lon0, lat0, R = cam
    x, y, vis = reliefmap.forward(np.atleast_1d(np.asarray(lons, float)), np.atleast_1d(np.asarray(lats, float)),
                                  Wd, Hd, lon0, lat0, R * Wd / 1920)
    return np.asarray(x, float), np.asarray(y, float), np.atleast_1d(vis)


_MAP = {}


def basemap(cam, Wd, Hd):
    """the relief under the camera; a held camera reuses the last one (a copy: callers compose on it)"""
    key = (round(cam[0], 9), round(cam[1], 9), round(cam[2], 6), Wd, Hd)
    if key not in _MAP:
        _MAP.clear(); _MAP[key] = _basemap(cam, Wd, Hd)
    return _MAP[key].copy()


def _basemap(cam, Wd, Hd):
    lon0, lat0, R = cam
    return reliefmap.build(str(S.RASTER['atlas']), str(S.GEO), None, 'atlas', center=(lon0, lat0), radius=R * Wd / 1920,
                           size=(Wd, Hd), ss=1)


# ---- drawing helpers ---------------------------------------------------------------------------------------------------
def glow(a, xs, ys, amts, r, col=WARM):
    Hd, Wd = a.shape[:2]; m = np.zeros((Hd, Wd), np.float32)
    for x, y, v in zip(xs, ys, amts):
        if v > 0.003 and -30 < x < Wd + 30 and -30 < y < Hd + 30:
            cv2.circle(m, (int(x * 4), int(y * 4)), max(1, int(r * 4)), float(v), -1, cv2.LINE_AA, shift=2)
    g = m + cv2.GaussianBlur(m, (0, 0), 3 * r) * 1.6 + cv2.GaussianBlur(m, (0, 0), 10 * r) * 1.1
    return a + g[..., None] * col


def rings(a, x, y, T, t0, t1, s, strength=0.8, col=WARM, size=160, period=1.1):
    Hd, Wd = a.shape[:2]; m = np.zeros((Hd, Wd), np.float32); f = env(T, t0, t1, 0.2, 0.8)
    for ph in (0.0, 0.5):
        u = ((T - t0) / period + ph) % 1.0
        if T - t0 < ph * period:
            continue
        cv2.circle(m, (int(x * 4), int(y * 4)), int((10 + u * size) * s * 4), strength * (1 - u) * f, max(1, int(2 * s)), cv2.LINE_AA, shift=2)
    return a + (m + cv2.GaussianBlur(m, (0, 0), 4 * s))[..., None] * col


def smooth_closed(p, n=20):
    p = np.asarray(p, float); k = len(p); out = []
    for i in range(k):
        p0, p1, p2, p3 = p[i - 1], p[i], p[(i + 1) % k], p[(i + 2) % k]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(out[0]); return np.array(out)


def stroke(a, pts, progress, width, col=WARM, amount=0.9, head=True):
    Hd, Wd = a.shape[:2]
    st = S.light_stroke((Wd, Hd), np.asarray(pts, float), clip01(progress), width, head=head and progress < 1)
    return a + st[..., None] * col * amount


def text(lay, xy, t, size, s, weight=700, fill=CREAM, anchor='ms', alpha=1.0, font=None):
    if alpha <= 0.01:
        return lay
    one = S.text_layer([((xy[0], xy[1]), t, S.font(font or S.ALEX, max(8, int(size * s)), weight), fill + (255,), anchor)], lay.size)
    arr = np.asarray(one).astype(np.float32); arr[..., 3] *= alpha
    return Image.alpha_composite(lay, Image.fromarray(arr.astype(np.uint8)))


def mono(lay, xy, t, size, s, alpha=1.0, fill=(244, 240, 232)):
    if alpha <= 0.01:
        return lay
    d = ImageDraw.Draw(lay); d.text(xy, t, font=S.font(S.MONO, max(8, int(size * s))), fill=fill + (int(210 * alpha),))
    return lay


def over_rgba(a, lay):
    la = np.asarray(lay).astype(np.float32) / 255
    return a * (1 - la[..., 3:]) + la[..., :3] * la[..., 3:]


def cover(img, w, h, scale=1.0, ax=0.5, ay=0.5):
    """cover-fit img (HxWx3 float) into w x h, zoomed by scale, anchored (the plates crop rule)"""
    ih, iw = img.shape[:2]; k = max(w / iw, h / ih) * scale
    nw, nh = max(w, int(round(iw * k))), max(h, int(round(ih * k)))
    r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    x0 = int((nw - w) * ax); y0 = int((nh - h) * ay)
    return r[y0:y0 + h, x0:x0 + w]


def window(a, content, rect, s, radius=22, alpha=1.0, border=True):
    """content (h x w float RGB) placed in rect (x, y, w, h px) with rounded corners, a soft shadow and a warm hairline"""
    Hd, Wd = a.shape[:2]; x, y, w, h = [int(round(v)) for v in rect]
    if w < 4 or h < 4 or alpha <= 0.01:
        return a
    m = np.zeros((Hd, Wd), np.float32); r = int(radius * s * min(1, w / (300 * s)))
    cv2.rectangle(m, (x + r, y), (x + w - r, y + h), 1, -1); cv2.rectangle(m, (x, y + r), (x + w, y + h - r), 1, -1)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
        cv2.circle(m, (cx, cy), r, 1, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(m, (0, 0), 26 * s)
    a = a * (1 - 0.55 * alpha * np.roll(sh, int(14 * s), 0)[..., None])
    if content.shape[0] != h or content.shape[1] != w:
        content = cv2.resize(content, (w, h), interpolation=cv2.INTER_LINEAR)
    full = np.zeros_like(a); xs0, ys0 = max(0, x), max(0, y); xs1, ys1 = min(Wd, x + w), min(Hd, y + h)
    if xs1 > xs0 and ys1 > ys0:
        full[ys0:ys1, xs0:xs1] = content[ys0 - y:ys1 - y, xs0 - x:xs1 - x]
    mm = (m * alpha)[..., None]
    a = a * (1 - mm) + full * mm
    if border:
        e = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) * 0.35 * alpha
        a = a + e[..., None] * WARM
    return a


# ---- footage frames (extracted once per segment) ------------------------------------------------------------------------
def frames_path(src, frm, dur, Wd):
    return OUT / 'frames' / hashlib.md5(f'{src}|{frm:.2f}|{dur:.2f}|{Wd}'.encode()).hexdigest()[:12]


def frames_dir(src, frm, dur, Wd):
    d = frames_path(src, frm, dur, Wd)
    if not (d / 'done').exists():
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(frm), '-t', str(dur + 0.5), '-i', str(P / src),
                        '-vf', f'fps={FPS},scale={Wd}:-2', '-q:v', '3', str(d / '%05d.jpg')], check=True)
        (d / 'done').write_text('ok')
    return d


def clip_frame(src, frm, dur, local, Wd):
    d = frames_dir(src, frm, dur, Wd); k = int(local * FPS) + 1
    files = sorted(d.glob('*.jpg')); f = files[min(len(files) - 1, max(0, k - 1))] if files else None
    if f is None:
        return np.zeros((Wd * 9 // 16, Wd, 3), np.float32)
    return cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255


_IMG = {}


def image(path):
    if path not in _IMG:
        _IMG[path] = np.asarray(Image.open(P / path).convert('RGB')).astype(np.float32) / 255
    return _IMG[path]


# ---- the phone stage ----------------------------------------------------------------------------------------------------
LEVEL = {1: (245, 179, 1), 2: (240, 120, 20), 3: (214, 48, 34)}
CARD_TEXT = {
    'ar': ('MA-INDAR', 'إنذار خطورة محتملة', ['تجربة تجربة تجربة', 'هذه رسالة اختبار تقني لنظام', 'جديد للإنذار.', 'لا داعي للقلق.'], 'rtl'),
    'fr': ('MA-INDAR', 'Alerte Danger Probable', ['Test, Test, Test.', "Il s'agit d'un message de test", "technique du nouveau système", "d'alerte."], 'ltr'),
    'en': ('MA-INDAR', 'Probable Danger Alert', ['Test, Test, Test.', 'This is a technical test message', 'from the new alert system.', 'No action is required.'], 'ltr'),
    'hawaii': ('Emergency Alert', 'BALLISTIC MISSILE THREAT', ['INBOUND TO HAWAII. SEEK', 'IMMEDIATE SHELTER. THIS', 'IS NOT A DRILL.'], 'ltr'),
}


def alert_card(w, lang='ar', level=1, k=1.0):
    """the alert as a phone shows it (our redraw of the official card, compact)"""
    title, kind, body, dirn = CARD_TEXT[lang]
    h = int(w * (0.78 if lang != 'hawaii' else 0.66))
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), int(w * 0.07), fill=(246, 244, 239, 248))
    u = w / 100; col = LEVEL[level] if lang != 'hawaii' else LEVEL[3]
    tri = [(9 * u, 15 * u), (16.5 * u, 3 * u), (24 * u, 15 * u)] if dirn == 'ltr' else [(76 * u, 15 * u), (83.5 * u, 3 * u), (91 * u, 15 * u)]
    d.polygon(tri, fill=col); cx = sum(p[0] for p in tri) / 3
    d.line((cx, 7 * u, cx, 11 * u), fill=(30, 26, 20), width=max(1, int(1.2 * u))); d.ellipse((cx - .7 * u, 12.3 * u, cx + .7 * u, 13.7 * u), fill=(30, 26, 20))
    fx = S.ALEX; fk = S.KUFI if dirn == 'rtl' else S.ALEX
    if dirn == 'rtl':
        d.text((70 * u, 4 * u), title, font=S.font(fx, int(6.5 * u), 800), fill=(23, 21, 15), anchor='ra')
        d.text((70 * u, 12 * u), kind, font=S.font(fk, int(5.2 * u), 600), fill=(178, 58, 18), anchor='ra', direction='rtl')
        y = 24 * u
        for l in body:
            d.text((92 * u, y), l, font=S.font(fk, int(4.6 * u), 400), fill=(30, 28, 24), anchor='ra', direction='rtl'); y += 7.4 * u
    else:
        d.text((30 * u, 4 * u), title, font=S.font(fx, int(6.5 * u), 800), fill=(23, 21, 15), anchor='la')
        d.text((30 * u, 12 * u), kind, font=S.font(fk, int(5.0 * u), 600), fill=(178, 58, 18) if lang != 'hawaii' else (23, 21, 15), anchor='la')
        y = 24 * u
        for l in body:
            d.text((8 * u, y), l, font=S.font(fk, int(4.6 * u), 400), fill=(30, 28, 24), anchor='la'); y += 7.4 * u
    return im


def screen_bg(w, h, kind='lock'):
    g = np.linspace([20, 32, 58], [8, 12, 24], h).astype(np.uint8)[:, None, :].repeat(w, 1)
    im = Image.fromarray(g).convert('RGBA')
    if kind == 'lock':
        d = ImageDraw.Draw(im)
        d.text((w / 2, h * 0.17), '22:27', font=S.font(S.ALEX, int(w * 0.22), 300), fill=(232, 236, 245, 235), anchor='mm')
    return im


def status_bar(d, w, s, airplane=False, bars=4, sim=True):
    y = int(w * 0.055); x = w - int(w * 0.1)
    for i in range(4):
        hh = (i + 1) * w * 0.012; col = (235, 235, 240, 235) if (i < bars and not airplane) else (110, 110, 120, 200)
        d.rectangle((x - (3 - i) * w * 0.022, y - hh, x - (3 - i) * w * 0.022 + w * 0.014, y), fill=col)
    if airplane:     # a small plane: a cross with swept wings
        ax, ay, r = w * 0.12, y - w * 0.02, w * 0.03
        d.line((ax - r, ay, ax + r, ay), fill=(240, 240, 245, 255), width=max(1, int(w * 0.008)))
        d.polygon([(ax, ay - r * 0.2), (ax - r * 0.2, ay + r * 0.9), (ax + r * 0.2, ay + r * 0.9)], fill=(240, 240, 245, 255))
        d.polygon([(ax - r * 0.1, ay - r * 0.1), (ax - r * 0.8, ay - r * 0.9), (ax - r * 0.5, ay - r * 0.9), (ax + r * 0.3, ay)], fill=(240, 240, 245, 255))
    if not sim:
        d.rounded_rectangle((w * 0.62, y - w * 0.045, w * 0.68, y), w * 0.008, outline=(230, 90, 70, 255), width=max(1, int(w * 0.006)))
        d.line((w * 0.61, y, w * 0.69, y - w * 0.045), fill=(230, 90, 70, 255), width=max(1, int(w * 0.006)))


def sms_screen(w, h, sender, msg, link=None, hl=0.0):
    im = Image.new('RGBA', (w, h), (12, 12, 14, 255)); d = ImageDraw.Draw(im)       # dark mode: no white slab on a dark frame
    d.rectangle((0, 0, w, h * 0.12), fill=(24, 24, 27, 255))
    d.text((w / 2, h * 0.085), sender, font=S.font(S.ALEX, int(w * 0.06), 700), fill=(236, 236, 240), anchor='mm')
    f = S.font(S.KUFI, int(w * 0.045), 400); lines = msg
    bh = int(len(lines) * w * 0.075 + w * 0.08 + (w * 0.08 if link else 0)); y0 = int(h * 0.2)
    if lines or link:
        d.rounded_rectangle((w * 0.05, y0, w * 0.9, y0 + bh), int(w * 0.05), fill=(52, 52, 56, 255))
    y = y0 + w * 0.05
    for l in lines:
        d.text((w * 0.85, y), l, font=f, fill=(236, 236, 240), anchor='ra', direction='rtl'); y += w * 0.075
    if link:
        d.text((w * 0.1, y + w * 0.01), link, font=S.font(S.MONO, int(w * 0.04)), fill=(10, 90, 220), anchor='la')
        if hl > 0:
            lw = d.textlength(link, font=S.font(S.MONO, int(w * 0.04)))
            d.rounded_rectangle((w * 0.08, y - w * 0.01, w * 0.12 + lw, y + w * 0.065), w * 0.02, outline=(225, 50, 40, int(255 * hl)), width=max(2, int(w * 0.01)))
    return im


def settings_screen(w, h, light_on=True, lock_glow=0.0, lang=False):
    im = Image.new('RGBA', (w, h), (22, 24, 28, 255)); d = ImageDraw.Draw(im)
    if lang:
        d.text((w * 0.9, h * 0.1), 'لغة الهاتف', font=S.font(S.ALEX, int(w * 0.065), 700), fill=CREAM, anchor='ra', direction='rtl')
        rows = [('العربية', 1.0), ('Français', 1.0), ('English', 1.0), ('الأمازيغية', 0.32)]
        for i, (n, al) in enumerate(rows):
            y = h * (0.22 + i * 0.1)
            d.text((w * 0.9, y), n, font=S.font(S.ALEX, int(w * 0.055), 500), fill=CREAM + (int(255 * al),), anchor='ra', direction='rtl' if i in (0, 3) else None)
            if i == 3:
                d.text((w * 0.1, y), 'غير متوفرة', font=S.font(S.ALEX, int(w * 0.04), 400), fill=(200, 120, 100, 230), anchor='la', direction='rtl')
            d.line((w * 0.08, y + h * 0.05, w * 0.92, y + h * 0.05), fill=(60, 58, 54, 255), width=1)
        return im
    d.text((w * 0.9, h * 0.1), 'تنبيهات الطوارئ', font=S.font(S.ALEX, int(w * 0.065), 700), fill=CREAM, anchor='ra', direction='rtl')
    rows = [('تهديدات قصوى', True, True), ('تهديدات خطيرة', True, False), ('تنبيهات خفيفة', light_on, False)]
    for i, (n, on, locked) in enumerate(rows):
        y = h * (0.24 + i * 0.12)
        d.text((w * 0.9, y), n, font=S.font(S.ALEX, int(w * 0.055), 500), fill=CREAM, anchor='rm', direction='rtl')
        tw, th = w * 0.16, w * 0.085; x1 = w * 0.08 + tw
        d.rounded_rectangle((w * 0.08, y - th / 2, x1, y + th / 2), th / 2, fill=(232, 170, 70) if on else (110, 106, 100))
        kx = x1 - th / 2 if on else w * 0.08 + th / 2
        d.ellipse((kx - th * 0.4, y - th * 0.4, kx + th * 0.4, y + th * 0.4), fill=CREAM)
        if locked and lock_glow > 0:
            d.rounded_rectangle((w * 0.04, y - h * 0.05, w * 0.96, y + h * 0.05), w * 0.03, outline=(240, 190, 100, int(220 * lock_glow)), width=max(1, int(w * 0.008)))
    return im


def feature_phone(w, h, sms=0.0):
    """an old keypad phone (drawn): body, small screen, keypad; `sms` shows the MA-INDAR text message"""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), int(w * 0.18), fill=(38, 40, 44, 255), outline=(90, 92, 96, 255), width=max(1, int(w * 0.012)))
    sx0, sy0, sx1, sy1 = w * 0.14, h * 0.1, w * 0.86, h * 0.42
    d.rounded_rectangle((sx0, sy0, sx1, sy1), int(w * 0.04), fill=(150, 170, 120, 255) if sms > 0 else (70, 84, 64, 255))
    if sms > 0:
        al = int(255 * sms)
        d.text((sx0 + w * 0.05, sy0 + h * 0.03), 'MA-INDAR', font=S.font(S.MONO, int(w * 0.09)), fill=(20, 30, 16, al))
        for i, l in enumerate(['Test Test Test', 'Message de test', 'MI/Interieur']):
            d.text((sx0 + w * 0.05, sy0 + h * (0.1 + i * 0.055)), l, font=S.font(S.MONO, int(w * 0.065)), fill=(20, 30, 16, al))
    for r in range(4):
        for c in range(3):
            x = w * (0.22 + c * 0.28); y = h * (0.52 + r * 0.11)
            d.rounded_rectangle((x - w * 0.1, y - h * 0.035, x + w * 0.1, y + h * 0.035), int(w * 0.04), fill=(70, 72, 78, 255))
    return im


def phone_layer(W, H, rect, screen, s, alpha=1.0, shake=0.0, kind='smart'):
    """a phone drawn in code at rect (x, y, w, h px), with `screen` (PIL RGBA, screen-sized) inside"""
    x, y, w, h = rect; lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if alpha <= 0.01:
        return lay
    x += shake
    if kind == 'feature':
        ph = screen.resize((int(w), int(h)), Image.LANCZOS); lay.alpha_composite(ph, (int(x), int(y)))
    else:
        d = ImageDraw.Draw(lay); r = int(w * 0.14)
        d.rounded_rectangle((x, y, x + w, y + h), r, fill=(14, 14, 16, 255), outline=(80, 80, 86, 255), width=max(1, int(2 * s)))
        b = w * 0.035; sw, sh = int(w - 2 * b), int(h - 2 * b)
        sc = screen.resize((sw, sh), Image.LANCZOS); m = Image.new('L', (sw, sh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh - 1), int(r * 0.8), fill=255)
        lay.paste(sc, (int(x + b), int(y + b)), m)
        d.rounded_rectangle((x + w * 0.36, y + b + h * 0.012, x + w * 0.64, y + b + h * 0.038), int(h * 0.013), fill=(0, 0, 0, 255))
    if alpha < 1:
        arr = np.asarray(lay).astype(np.float32); arr[..., 3] *= alpha; lay = Image.fromarray(arr.astype(np.uint8))
    sh = lay.split()[3].filter(ImageFilter.GaussianBlur(24 * s)).point(lambda v: int(v * 0.6))
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shadow.putalpha(sh)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.alpha_composite(shadow, (0, int(16 * s))); out.alpha_composite(lay)
    return out


# ---- elements -----------------------------------------------------------------------------------------------------------
# each element: dict(kind, t0, t1, ...). Geo kinds draw onto the map; stage kinds draw on top (cards, clips, phones,
# diagrams) and dim the map (key `dim`, default per kind).
GEO_KINDS = {'pin', 'ring', 'zone', 'arc', 'geolabel'}
DEFAULT_DIM = {'clip': 0.35, 'card': 0.45, 'phone': 0.5, 'chain': 0.55, 'menu': 0.6, 'day': 0.35, 'label': 0.0}


def draw_geo(a, el, T, cam, s):
    Hd, Wd = a.shape[:2]; k = el['kind']; f = env(T, el['t0'], el['t1'], el.get('fin', 0.5), el.get('fout', 0.5))
    if f <= 0:
        return a, None
    if k in ('pin', 'ring', 'geolabel'):
        x, y, vis = proj([el['lon']], [el['lat']], cam, Wd, Hd); x, y = x[0], y[0]
        if not bool(np.atleast_1d(vis)[0]):
            return a, None
        if k == 'pin':
            pop = 1 + 1.4 * math.exp(-max(0.0, T - el['t0']) * 4)
            m = np.zeros(a.shape[:2], np.float32)        # a dark ring under the light: a marker that reads on pale land
            cv2.circle(m, (int(x * 4), int(y * 4)), int(9 * s * 4), 1.0, -1, cv2.LINE_AA, shift=2)
            a = a * (1 - 0.55 * f * cv2.GaussianBlur(m, (0, 0), 2 * s))[..., None]
            core = np.zeros(a.shape[:2], np.float32)
            cv2.circle(core, (int(x * 4), int(y * 4)), int(5 * s * 4), 1.0, -1, cv2.LINE_AA, shift=2)
            col = AMBER if el.get('col') != 'red' else RED
            a = a * (1 - f * core[..., None]) + f * core[..., None] * np.clip(col * 1.1, 0, 1)
            a = glow(a, [x], [y], [0.5 * f * pop], 5 * s, col)
        if k == 'ring':
            a = rings(a, x, y, T, el['t0'], el['t1'], s, el.get('strength', 0.8), RED if el.get('col') == 'red' else WARM, el.get('size', 160))
        lab = el.get('label')
        return a, ((x, y, lab, el.get('side', 'b'), f, el.get('size_t', 34)) if lab else None)
    if k == 'zone':
        th = np.linspace(0, 2 * np.pi, 10, endpoint=False); rr = 1 + 0.1 * np.sin(th * 3 + el.get('seed', 1))
        lo = el['lon'] + el['rx'] * rr * np.cos(th); la = el['lat'] + el['ry'] * rr * np.sin(th)
        x, y, _ = proj(lo, la, cam, Wd, Hd); path = smooth_closed(np.stack([x, y], 1))
        p = ease((T - el['t0']) / el.get('draw', 1.6))
        a = stroke(a, path, p, max(2, 3 * s), amount=0.9 * f)
        fill = np.zeros((Hd, Wd), np.float32); cv2.fillPoly(fill, [np.round(path * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
        a = a + cv2.GaussianBlur(fill, (0, 0), 10 * s)[..., None] * (RED if el.get('col') == 'red' else AMBER) * 0.18 * f * ease((T - el['t0'] - 1.0) / 0.6)
        return a, None
    if k == 'arc':
        n = 60; u = np.linspace(0, 1, n)
        lo = lerp(el['lon0'], el['lon1'], u); la = lerp(el['lat0'], el['lat1'], u)
        x, y, _ = proj(lo, la, cam, Wd, Hd); pts = np.stack([x, y], 1)
        bend = np.sin(np.pi * u)[:, None] * np.array([0, -0.08 * np.hypot(*(pts[-1] - pts[0]))])
        a = stroke(a, pts + bend, ease((T - el['t0']) / el.get('draw', 1.2)), max(1.5, 2 * s), amount=0.8 * f)
        return a, None
    return a, None


def geolabels(lay, labs, s):
    """place names: cream with a dark outline and a soft shadow, readable on pale land and dark sea (as r8's labels)"""
    sh = Image.new('RGBA', lay.size, (0, 0, 0, 0)); top = Image.new('RGBA', lay.size, (0, 0, 0, 0))
    ds, dt = ImageDraw.Draw(sh), ImageDraw.Draw(top)
    for x, y, lab, side, f, size in labs:
        dx, dy, anc = {'b': (0, 46, 'ms'), 't': (0, -22, 'ms'), 'l': (-18, 10, 'rs'), 'r': (18, 10, 'ls')}[side]
        fnt = S.font(S.ALEX, max(8, int(size * s)), 700); xy = (x + dx * s, y + dy * s)
        ds.text((xy[0], xy[1] + 3 * s), lab, font=fnt, fill=(0, 0, 0, int(170 * f)), anchor=anc, direction='rtl')
        dt.text(xy, lab, font=fnt, fill=CREAM + (int(255 * f),), anchor=anc, direction='rtl',
                stroke_width=max(1, int(3 * s)), stroke_fill=(38, 30, 22, int(230 * f)))
    sh = sh.filter(ImageFilter.GaussianBlur(6 * s))
    return Image.alpha_composite(Image.alpha_composite(lay, sh), top)


def rect_anim(T, el, s, Wd, Hd, origin_xy):
    """the window's rect: opens from its origin point, held, folds back"""
    x, y, w, h = [v * s for v in el.get('rect', (0, 0, 1920, 1080))]
    ox, oy = origin_xy if origin_xy is not None else (x + w / 2, y + h / 2)
    o = ease((T - el['t0']) / el.get('open', 0.7)); c = ease((T - (el['t1'] - el.get('close', 0.5))) / el.get('close', 0.5))
    u = o * (1 - c) if el.get('fold', True) else o
    k = lerp(0.04, 1.0, u)
    cx, cy = lerp(ox, x + w / 2, u), lerp(oy, y + h / 2, u)
    alpha = clip01(u * 3) if el.get('fold', True) else env(T, el['t0'], el['t1'], el.get('fin', 0.4), el.get('fout', 0.4))
    return (cx - w * k / 2, cy - h * k / 2, w * k, h * k), alpha, u


def draw_stage(a, lay_list, el, T, cam, s, credits):
    Hd, Wd = a.shape[:2]; k = el['kind']
    if not (el['t0'] <= T < el['t1']):
        return a
    origin = None
    if 'lon' in el:
        x, y, _ = proj([el['lon']], [el['lat']], cam, Wd, Hd); origin = (x[0], y[0])
    if k == 'clip':
        rect, al, u = rect_anim(T, el, s, Wd, Hd, origin)
        seg = [g for g in el['segs'] if g[0] <= T] or el['segs'][:1]; t_s, src, frm = seg[-1][:3]
        nxt = [g for g in el['segs'] if g[0] > t_s]; dur = (nxt[0][0] if nxt else el['t1']) - t_s
        cr = seg[-1][3] if len(seg[-1]) > 3 else {}
        sp = cr.get('speed', 1.0)
        fr = clip_frame(src, frm, (dur + 0.5) * sp, max(0, T - t_s) * sp, Wd)
        push = 1 + el.get('push', 0.0) * clip01((T - el['t0']) / max(1, el['t1'] - el['t0']))
        content = cover(fr, max(4, int(rect[2])), max(4, int(rect[3])), cr.get('scale', 1.1) * push, cr.get('x', 0.5), cr.get('y', 0.5))
        if el.get('through'):        # full frame, entering through its place: no frame, no corners, soft edges while small
            a = through(a, content, rect, al, u)
        else:
            full = int(rect[2]) >= Wd - 2
            a = window(a, content, rect, s, 0 if full else 22, al, border=not full)
        if el.get('credit') and u > 0.9:
            credits.append(el['credit'])
        if el.get('label') and u > 0.6:
            lay_list.append(('label', el['label'], rect, env(T, el['t0'] + 0.6, el['t1'], 0.5, 0.4)))
        return a
    if k == 'card':
        rect, al, u = rect_anim(T, el, s, Wd, Hd, origin)
        img = image(el['img'])
        vp = (0, 0, 1, 1)
        for t_f, reg in el.get('focus', []):          # the camera inside the card: eased onto a region
            if T >= t_f:
                vp = tuple(lerp(p, q, ease((T - t_f) / 1.4)) for p, q in zip(vp, reg))
        ih, iw = img.shape[:2]; x0, y0, x1, y1 = int(vp[0] * iw), int(vp[1] * ih), int(vp[2] * iw), int(vp[3] * ih)
        sub = img[y0:max(y0 + 2, y1), x0:max(x0 + 2, x1)]
        push = 1 + el.get('push', 0.04) * clip01((T - el['t0']) / max(1, el['t1'] - el['t0']))
        content = cover(sub, max(4, int(rect[2])), max(4, int(rect[3])), push * el.get('scale', 1.0), 0.5, 0.5)
        if el.get('contain'):
            content = contain(sub, max(4, int(rect[2])), max(4, int(rect[3])))
        a = window(a, content, rect, s, 18, al)
        for t_h, reg in el.get('marks', []):            # a light drawn around what the narrator names
            if T >= t_h:
                rx0 = rect[0] + (reg[0] - vp[0]) / (vp[2] - vp[0]) * rect[2]; rx1 = rect[0] + (reg[2] - vp[0]) / (vp[2] - vp[0]) * rect[2]
                ry0 = rect[1] + (reg[1] - vp[1]) / (vp[3] - vp[1]) * rect[3]; ry1 = rect[1] + (reg[3] - vp[1]) / (vp[3] - vp[1]) * rect[3]
                pad = 16 * s; pts = S.rrect_path(rx1 - rx0 + 2 * pad, ry1 - ry0 + 2 * pad, 12 * s) + [rx0 - pad, ry0 - pad]
                a = stroke(a, pts, ease((T - t_h) / 0.8), max(2, 2.5 * s), AMBER, 0.9 * al, head=False)
        if el.get('credit') and u > 0.9:
            credits.append(el['credit'])
        if el.get('label') and u > 0.6:
            lay_list.append(('label', el['label'], rect, env(T, el['t0'] + 0.6, el['t1'], 0.5, 0.4)))
        return a
    if k == 'phone':
        lay_list.append(('phone', el, T))
        st = [x for x in el['states'] if x[0] <= T]
        if st and st[-1][1] == 'image' and st[-1][2].get('credit'):      # a real screenshot on the screen keeps its credit
            credits.append(st[-1][2]['credit'])
        return a
    if k == 'parallax':          # a still in depth, full frame (places, rooms; never a person close-up)
        al = env(T, el['t0'], el['t1'], el.get('fin', 0.35), el.get('fout', 0.35))
        a = a * (1 - al) + parallax_photo(el, T, Wd, Hd) * al
        if el.get('credit'):
            credits.append(el['credit'])
        if el.get('label'):
            lay_list.append(('label', el['label'], (0, 0, Wd, Hd), env(T, el['t0'] + 0.5, el['t1'], 0.5, 0.4)))
        return a
    if k == 'photo':             # a document or photo full frame, the camera moving inside it (focus regions, marks)
        al = env(T, el['t0'], el['t1'], el.get('fin', 0.35), el.get('fout', 0.35))
        img = image(el['img']); vp = el.get('start', (0, 0, 1, 1))
        for t_f, reg, dur in el.get('focus', []):
            if T >= t_f:
                vp = tuple(lerp(p, q, ease((T - t_f) / dur)) for p, q in zip(vp, reg))
        ih, iw = img.shape[:2]; x0, y0, x1, y1 = int(vp[0] * iw), int(vp[1] * ih), int(vp[2] * iw), int(vp[3] * ih)
        sub = img[y0:max(y0 + 2, y1), x0:max(x0 + 2, x1)]
        content = cv2.resize(sub, (Wd, Hd), interpolation=cv2.INTER_CUBIC)
        a = a * (1 - al) + content * al
        for t_h, reg in el.get('marks', []):
            if T >= t_h:
                rx0 = (reg[0] - vp[0]) / (vp[2] - vp[0]) * Wd; rx1 = (reg[2] - vp[0]) / (vp[2] - vp[0]) * Wd
                ry0 = (reg[1] - vp[1]) / (vp[3] - vp[1]) * Hd; ry1 = (reg[3] - vp[1]) / (vp[3] - vp[1]) * Hd
                u = ease((T - t_h) / 0.5)
                m = np.zeros((Hd, Wd), np.float32)                    # everything but the date steps back; the date lifts
                cv2.rectangle(m, (int(rx0 - 10 * s), int(ry0 - 8 * s)), (int(rx1 + 10 * s), int(ry1 + 8 * s)), 1.0, -1)
                m = cv2.GaussianBlur(m, (0, 0), 12 * s)[..., None]
                a = a * (1 - 0.45 * u * al * (1 - m)) + np.clip(a * 1.08, 0, 1) * 0.0
                pad = 14 * s; pts = S.rrect_path(rx1 - rx0 + 2 * pad, ry1 - ry0 + 2 * pad, 10 * s) + [rx0 - pad, ry0 - pad]
                a = stroke(a, pts, ease((T - t_h) / 0.7), max(2, 2.5 * s), AMBER, 0.8 * al, head=False)
        if el.get('credit'):
            credits.append(el['credit'])
        return a
    if k == 'alertfade':         # the opening's last image (the alert over Morocco, dimmed) letting go: a continuous hand-over
        u = 1 - ease((T - el['t0']) / (el['t1'] - el['t0']))
        if u > 0:
            a = cv2.GaussianBlur(a, (0, 0), 0.1 + 2.2 * u * s * 2) * (1 - 0.38 * u)
            lay_list.append(('alertcard', u))
        return a
    if k in ('chain', 'menu', 'day', 'icons', 'ribbon'):
        lay_list.append((k, el, T))
        return a
    if k == 'label':
        lay_list.append(('text', el, T))
    return a


def contain(img, w, h):
    ih, iw = img.shape[:2]; k = min(w / iw, h / ih); nw, nh = max(1, int(iw * k)), max(1, int(ih * k))
    r = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    bg = cv2.GaussianBlur(cover(img, w, h), (0, 0), 25) * 0.35; y0, x0 = (h - nh) // 2, (w - nw) // 2
    bg[y0:y0 + nh, x0:x0 + nw] = r; return bg


# ---- the phone element ---------------------------------------------------------------------------------------------------
def phone_screen(el, T, w, h):
    """the screen at time T: the last state whose time has come (state: (t, name, params))"""
    st = [x for x in el['states'] if x[0] <= T] or el['states'][:1]
    t_s, name, prm = st[-1]; lt = T - t_s
    if name == 'lock':
        im = screen_bg(w, h); status_bar(ImageDraw.Draw(im), w, 1, **prm.get('status', {})); return im
    if name == 'alert':
        im = screen_bg(w, h); d = ImageDraw.Draw(im); status_bar(d, w, 1, **prm.get('status', {}))
        cw = int(w * 0.9); card = alert_card(cw, prm.get('lang', 'ar'), prm.get('level', 1))
        u = ease(lt / 0.45) if prm.get('enter', True) else 1.0
        y = int(lerp(-card.size[1], h * 0.3, u)); im.alpha_composite(card, ((w - cw) // 2, max(-card.size[1] + 1, y)))
        return im
    if name == 'levels':
        im = screen_bg(w, h); cw = int(w * 0.86)
        for i, lv in enumerate((1, 2, 3)):
            u = ease((lt - i * 0.9) / 0.4)
            if u > 0:
                c = alert_card(cw, 'ar', lv).resize((cw, int(cw * 0.78 * 0.62)))
                im.alpha_composite(c, ((w - cw) // 2, int(h * (0.2 + i * 0.25) - 20 * (1 - u))))
        return im
    if name == 'sms':
        return sms_screen(w, h, prm['sender'], prm['lines'], prm.get('link'), ease((lt - prm.get('hl_at', 99)) / 0.5))
    if name == 'dots':          # a message arriving: a bubble with three dots
        im = sms_screen(w, h, 'رسالة', []); d = ImageDraw.Draw(im); y0 = int(h * 0.2)
        d.rounded_rectangle((w * 0.05, y0, w * 0.4, y0 + w * 0.14), int(w * 0.05), fill=(52, 52, 56, 255))
        for i in range(3):
            v = 0.5 + 0.5 * math.sin(lt * 6 - i * 0.9)
            d.ellipse((w * (0.1 + i * 0.09), y0 + w * 0.05, w * (0.14 + i * 0.09), y0 + w * 0.09), fill=(int(120 + 60 * v),) * 3 + (255,))
        return im
    if name == 'image':         # a real screenshot shown on the screen (proof, not a redraw)
        im = Image.open(P / prm['img']).convert('RGBA').resize((w, h), Image.LANCZOS); return im
    if name == 'off':
        im = Image.new('RGBA', (w, h), (2, 2, 3, 255)); return im
    if name == 'settings':
        return settings_screen(w, h, light_on=not (lt > prm.get('off_at', 99)), lock_glow=ease((lt - prm.get('lock_at', 99)) / 0.4))
    if name == 'langs':
        return settings_screen(w, h, lang=True)
    if name == 'feature':
        return feature_phone(w, h, sms=ease((lt - prm.get('sms_at', 0)) / 0.4))
    return screen_bg(w, h)


def draw_phone(lay, el, T, s, W, H):
    f = env(T, el['t0'], el['t1'], el.get('fin', 0.6), el.get('fout', 0.5))
    x, y, w, h = [v * s for v in el.get('rect', (960 - 230, 70, 460, 940))]
    y += 60 * s * (1 - f)
    kind = el.get('type', 'smart')
    if kind == 'feature':
        scr = phone_screen(el, T, int(w), int(h))
    else:
        scr = phone_screen(el, T, int(w * 0.93), int(h * 0.95))
    shake = 0.0
    for t_s, amp in el.get('shake', []):
        if t_s <= T < t_s + 2.5:
            shake = amp * s * math.sin((T - t_s) * 55) * math.exp(-(T - t_s) * 0.8)
    ph = phone_layer(W, H, (x, y, w, h), scr, s, f, shake, kind)
    lay = Image.alpha_composite(lay, ph)
    if el.get('caption'):
        lay = text(lay, (x + w / 2, y + h + 40 * s), el['caption'], 30, s, 600, alpha=f * env(T, el.get('cap_t', el['t0']), el['t1']))
    cr = el.get('cross'); cr = (cr, 1e9) if isinstance(cr, (int, float)) else cr
    if cr and cr[0] <= T < cr[1]:                 # "nothing arrives" / "false": a cross over the screen, for its words only
        u = ease((T - cr[0]) / 0.5) * (1 - ease((T - cr[1] + 0.3) / 0.3)); d = ImageDraw.Draw(lay)
        cx, cy, r = x + w / 2, y + h * 0.42, w * 0.22
        d.line((cx - r * u, cy - r * u, cx + r * u, cy + r * u), fill=(230, 80, 60, int(230 * f)), width=max(2, int(6 * s)))
        d.line((cx - r * u, cy + r * u, cx + r * u, cy - r * u), fill=(230, 80, 60, int(230 * f)), width=max(2, int(6 * s)))
    return lay


# ---- diagrams -------------------------------------------------------------------------------------------------------------
def icon(d, kind, x, y, r, col, s, t=0.0):
    w = max(2, int(3 * s))
    if kind == 'radar':
        d.arc((x - r, y - r * 0.6, x + r, y + r * 1.0), 200, 340, fill=col, width=w)
        d.line((x, y + r * 0.2, x, y + r), fill=col, width=w); d.line((x - r * 0.5, y + r, x + r * 0.5, y + r), fill=col, width=w)
        a = t * 2.4; d.line((x, y + r * 0.2, x + r * 0.9 * math.cos(a), y + r * 0.2 - r * 0.6 * abs(math.sin(a))), fill=col, width=max(1, w // 2))
    elif kind == 'tower':
        d.line((x, y - r, x - r * 0.6, y + r), fill=col, width=w); d.line((x, y - r, x + r * 0.6, y + r), fill=col, width=w)
        d.line((x - r * 0.3, y, x + r * 0.3, y), fill=col, width=w)
        for k in (0.5, 0.85):
            d.arc((x - r * k, y - r - r * k, x + r * k, y - r + r * k), 300, 60, fill=col, width=max(1, w // 2))
            d.arc((x - r * k, y - r - r * k, x + r * k, y - r + r * k), 120, 240, fill=col, width=max(1, w // 2))
    elif kind == 'phone':
        d.rounded_rectangle((x - r * 0.45, y - r * 0.85, x + r * 0.45, y + r * 0.85), r * 0.15, outline=col, width=w)
    elif kind == 'shelter':
        d.polygon([(x - r, y), (x, y - r * 0.8), (x + r, y)], outline=col, width=w)
        d.rectangle((x - r * 0.75, y, x + r * 0.75, y + r * 0.8), outline=col, width=w)
        d.line((x, y + r * 0.1, x, y + r * 0.6), fill=col, width=w); d.polygon([(x - r * 0.2, y + r * 0.45), (x + r * 0.2, y + r * 0.45), (x, y + r * 0.7)], fill=col)


def draw_chain(lay, el, T, s, W, H):
    """nodes appear on their words; the links between them light (scene 3: radar → system → phones, and shelters)"""
    f = env(T, el['t0'], el['t1'], 0.5, 0.5); d = ImageDraw.Draw(lay)
    nodes = el['nodes']; pts = []
    for i, (kind, t_n, label) in enumerate(nodes):
        x = (960 + (i - (len(nodes) - 1) / 2) * el.get('gap', 380)) * s; y = el.get('y', 520) * s
        pts.append((x, y))
        u = ease((T - t_n) / 0.5) * f
        if u <= 0:
            continue
        col = CREAM + (int(255 * u),)
        d.ellipse((x - 90 * s, y - 90 * s, x + 90 * s, y + 90 * s), fill=(20, 22, 26, int(200 * u)), outline=(240, 200, 140, int(160 * u)), width=max(1, int(2 * s)))
        icon(d, kind, x, y - 6 * s, 42 * s, col, s, T)
        if label:
            lay = text(lay, (x, y + 140 * s), label, 32, s, 600, alpha=u); d = ImageDraw.Draw(lay)
    for i in range(len(pts) - 1):
        t_l = nodes[i + 1][1]; u = ease((T - t_l + 0.2) / 0.6) * f
        if u > 0:
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]; x0 += 100 * s; x1 -= 100 * s
            d.line((x0, y0, lerp(x0, x1, u), y0), fill=(250, 220, 160, int(230 * f)), width=max(2, int(4 * s)))
    return lay


def draw_menu(lay, el, T, s, W, H):
    """Hawaii, 13 January 2018: the alert software's list, recreated (the drill and the real message side by side)"""
    f = env(T, el['t0'], el['t1'], 0.5, 0.5); d = ImageDraw.Draw(lay)
    x0, y0, w, h = 520 * s, 210 * s, 880 * s, 560 * s
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 14 * s, fill=(232, 232, 228, int(245 * f)), outline=(120, 120, 120, int(255 * f)))
    d.rectangle((x0, y0, x0 + w, y0 + 56 * s), fill=(40, 70, 120, int(255 * f)))
    d.text((x0 + 20 * s, y0 + 14 * s), 'Emergency Alert System · message list', font=S.font(S.MONO, int(24 * s)), fill=(240, 240, 240, int(255 * f)))
    items = el['items']; pick = el['pick']
    cur = min(len(items) - 1, int(clip01((T - el['t0'] - 0.8) / max(0.1, el['pick_at'] - el['t0'] - 0.8)) * pick + 0.0001)) if T < el['pick_at'] else pick
    for i, it in enumerate(items):
        y = y0 + (84 + i * 62) * s
        if i == cur:
            d.rectangle((x0 + 12 * s, y - 8 * s, x0 + w - 12 * s, y + 44 * s), fill=(60, 110, 190, int(255 * f)))
        d.text((x0 + 30 * s, y), it, font=S.font(S.MONO, int(26 * s)), fill=((255, 255, 255) if i == cur else (25, 25, 25)) + (int(255 * f),))
    if T >= el['yes_at']:      # the confirmation, and "Yes"
        u = ease((T - el['yes_at']) / 0.4) * f
        bx, by = x0 + 160 * s, y0 + 170 * s
        d.rounded_rectangle((bx, by, bx + 560 * s, by + 230 * s), 12 * s, fill=(250, 250, 248, int(250 * u)), outline=(80, 80, 80, int(255 * u)), width=2)
        d.text((bx + 30 * s, by + 40 * s), 'Are you sure that you want', font=S.font(S.MONO, int(24 * s)), fill=(20, 20, 20, int(255 * u)))
        d.text((bx + 30 * s, by + 76 * s), 'to send this Alert?', font=S.font(S.MONO, int(24 * s)), fill=(20, 20, 20, int(255 * u)))
        press = ease((T - el['yes_at'] - 1.4) / 0.2)
        col = (200, 60, 50) if press > 0.5 else (60, 110, 190)
        d.rounded_rectangle((bx + 330 * s, by + 150 * s, bx + 520 * s, by + 205 * s), 8 * s, fill=col + (int(255 * u),))
        d.text((bx + 425 * s, by + 177 * s), 'Yes', font=S.font(S.MONO, int(26 * s)), fill=(255, 255, 255, int(255 * u)), anchor='mm')
    lay = mono(lay, (64 * s, H - 70 * s), 'RECREATION', 20, s, f)
    return lay


def draw_day(lay, a_ref, el, T, s, W, H):
    """Valencia, 29 October 2024: the day as one line; the warnings from the morning, the alert at 20:11"""
    f = env(T, el['t0'], el['t1'], 0.5, 0.5); d = ImageDraw.Draw(lay)
    x0, x1, y = 260 * s, 1660 * s, el.get('y', 860) * s
    def X(hh):
        return x0 + (hh - 6) / (22 - 6) * (x1 - x0)
    p = ease((T - el['t0'] - 0.3) / el.get('draw', 6.0))
    d.line((x0, y, lerp(x0, x1, p), y), fill=(250, 236, 210, int(220 * f)), width=max(2, int(3 * s)))
    for hh in range(6, 23, 2):
        if X(hh) <= lerp(x0, x1, p):
            d.line((X(hh), y - 8 * s, X(hh), y + 8 * s), fill=(250, 236, 210, int(160 * f)), width=1)
            d.text((X(hh), y + 34 * s), f'{hh:02d}:00', font=S.font(S.MONO, int(18 * s)), fill=(230, 226, 216, int(170 * f)), anchor='ms')
    wa = ease((T - el['warn_at']) / 0.8) * f       # warnings all day: a band
    if wa > 0:
        d.rectangle((X(7.6), y - 22 * s, X(20.1), y - 10 * s), fill=(240, 170, 60, int(150 * wa)))
        lay = text(lay, ((X(7.6) + X(20.1)) / 2, y - 44 * s), el['warn_label'], 30, s, 600, alpha=wa); d = ImageDraw.Draw(lay)
    al = ease((T - el['alert_at']) / 0.5) * f
    if al > 0:
        xa = X(20 + 11 / 60)
        d.ellipse((xa - 12 * s, y - 12 * s, xa + 12 * s, y + 12 * s), fill=(225, 60, 45, int(255 * al)))
        lay = text(lay, (xa, y - 44 * s), '20:11', 40, s, 800, fill=(255, 120, 100), alpha=al)
    return lay


# ---- round 17: full-frame transitions, depth stills, a clean stage, icons, the timeline in depth --------------------------
def through(a, content, rect, alpha, u):
    """footage entering through its place: it grows from the point to full frame, its edges soft while small, no frame"""
    Hd, Wd = a.shape[:2]; x, y, w, h = [int(round(v)) for v in rect]
    if w < 4 or h < 4 or alpha <= 0.01:
        return a
    if content.shape[0] != h or content.shape[1] != w:
        content = cv2.resize(content, (w, h), interpolation=cv2.INTER_LINEAR)
    m = np.zeros((Hd, Wd), np.float32); cv2.rectangle(m, (x, y), (x + w, y + h), 1.0, -1)
    feather = (1 - u) * 0.18 * max(w, h) + 0.5
    m = cv2.GaussianBlur(m, (0, 0), feather) if feather > 1 else m
    full = np.zeros_like(a); xs0, ys0 = max(0, x), max(0, y); xs1, ys1 = min(Wd, x + w), min(Hd, y + h)
    if xs1 > xs0 and ys1 > ys0:
        full[ys0:ys1, xs0:xs1] = content[ys0 - y:ys1 - y, xs0 - x:xs1 - x]
        if u < 0.999:            # fill the soft edge with the nearest footage so it does not fade to black
            full = cv2.copyMakeBorder(full[ys0:ys1, xs0:xs1], ys0, Hd - ys1, xs0, Wd - xs1, cv2.BORDER_REPLICATE)
    mm = (m * alpha)[..., None]
    return a * (1 - mm) + full * mm


_CLEAN = {}


def clean_bg(Wd, Hd):
    """a deep warm-black ground with a soft light from above (no texture, no grain)"""
    if (Wd, Hd) not in _CLEAN:
        yy, xx = np.mgrid[0:Hd, 0:Wd].astype(np.float32); cx, cy = Wd * 0.5, Hd * 0.35
        r = np.sqrt(((xx - cx) / Wd) ** 2 + ((yy - cy) / Hd * 0.8) ** 2)
        k = np.clip(1 - r * 1.25, 0, 1)[..., None]
        _CLEAN[(Wd, Hd)] = np.array([0.055, 0.058, 0.066], np.float32) * (1 - k) + np.array([0.135, 0.125, 0.115], np.float32) * k
    return _CLEAN[(Wd, Hd)].copy()


_PAR = {}


def parallax_photo(el, T, Wd, Hd):
    from editor import parallax
    key = (el['img'], Wd)
    if key not in _PAR:
        dp = P / el['img'].rsplit('.', 1)[0]
        dp = Path(str(dp) + '_depth.png')
        if not dp.exists():
            from editor.depth import depth
            depth(str(P / el['img']), str(dp))
        im, d, x0, y0 = parallax.load(str(P / el['img']), str(dp), Wd, Hd, tuple(el.get('center', (0.5, 0.5))))
        blurs = [im] + [cv2.GaussianBlur(im, (0, 0), 1.6 * j * Wd / 1920) for j in range(1, 4)]
        _PAR[key] = (im, d, x0, y0, blurs)
    im, d, x0, y0, blurs = _PAR[key]
    e = ease((T - el['t0']) / max(0.1, el['t1'] - el['t0'])); s = Wd / 1920
    z0, z1 = el.get('zoom', (1.0, 1.08)); sx, sy = el.get('shift', (12, -3))
    fr = parallax.frame(im, d, x0, y0, Wd, Hd, lerp(z0, z1, e), (lerp(0, sx, e) * 6 * s, lerp(0, sy, e) * 6 * s),
                        el.get('focus', 0.6), el.get('dof', 5.0), blurs, tuple(el.get('zc', (0.5, 0.5))))
    return np.clip(fr, 0, 1).astype(np.float32)


def glyph(d, kind, x, y, r, col, s):
    """a disaster drawn simply: flood (waves), fire (a flame), quake (a broken line)"""
    w = max(2, int(3 * s))
    if kind == 'flood':
        for j in (-0.35, 0.05, 0.45):
            pts = [(x - r * 0.62 + i * r * 1.24 / 12, y + j * r + 0.12 * r * math.sin(i * math.pi / 3)) for i in range(13)]
            d.line(pts, fill=col, width=w, joint='curve')
    elif kind == 'fire':
        pts = []
        for i in range(41):
            a = math.pi * 2 * i / 40; rr = r * 0.55 * (1 - 0.45 * math.sin(a) ** 2)
            px = x + rr * math.cos(a) * (0.75 if math.sin(a) > 0 else 1.0); py = y + r * 0.15 - (r * 0.55 if math.sin(a) < 0 else 0) * abs(math.sin(a)) ** 3 - rr * math.sin(a) * 0.6
            pts.append((px, py))
        d.polygon(pts, outline=col, width=w)
    elif kind == 'quake':
        pts = [(x - r * 0.65, y), (x - r * 0.3, y), (x - r * 0.15, y - r * 0.45), (x + r * 0.05, y + r * 0.45), (x + r * 0.2, y - r * 0.2),
               (x + r * 0.3, y), (x + r * 0.65, y)]
        d.line(pts, fill=col, width=w, joint='curve')


def draw_icons(lay, el, T, s, W, H, cam):
    """disasters on the map as the camera reaches them: a badge with its glyph, the place's name under it"""
    d = ImageDraw.Draw(lay)
    for t_i, lon, lat, kind, name in el['items']:
        u = ease((T - t_i) / 0.45) * env(T, el['t0'], el['t1'], 0.01, 0.5)
        if u <= 0:
            continue
        x, y, vis = proj([lon], [lat], cam, W, H)
        if not bool(np.atleast_1d(vis)[0]):
            continue
        x, y = x[0], y[0]; pop = 1 + 0.25 * math.exp(-max(0.0, T - t_i) * 6); r = 46 * s * u * pop
        d.ellipse((x - r, y - r, x + r, y + r), fill=(22, 20, 18, int(225 * u)), outline=(240, 196, 120, int(255 * u)), width=max(1, int(2.5 * s)))
        glyph(d, kind, x, y, r * 0.95, (250, 236, 210, int(255 * u)), s)
        if name:
            lay = geolabels(lay, [(x, y - 20 * s + r, name, 'b', u, 30)], s); d = ImageDraw.Draw(lay)
    return lay


_RIB = {}


def ribbon_card(path, frm=None):
    key = (path, frm)
    if key not in _RIB:
        if frm is not None:
            img = clip_frame(path, frm, 1.0, 0.0, 960)
        else:
            img = image(path)
        _RIB[key] = img
    return _RIB[key]


def draw_ribbon(a, el, T, s, W, H):
    """the timeline in depth: a line of light along the ground, each event a picture standing on its date; the camera
    travels along time (round 16: the flat calendar was "like a powerpoint presentation ... hard to focus on")"""
    f = env(T, el['t0'], el['t1'], 0.6, 0.6)
    if f <= 0:
        return a
    cz = 0.0
    for (t0, z0), (t1, z1) in zip(el['cam'], el['cam'][1:]):
        if t0 <= T <= t1:
            cz = lerp(z0, z1, ease((T - t0) / (t1 - t0)))
    if T > el['cam'][-1][0]:
        cz = el['cam'][-1][1]
    cx, cy = el.get('cam_x', -0.22), el.get('cam_y', 0.5)
    fl = 0.9 * W; hz = H * 0.30

    def P3(x, y, z):
        dz = max(0.05, z - cz)
        return (W / 2 + fl * (x - cx) / dz, hz + fl * (cy - y) / dz, dz)
    # the line of light on the ground (y = 0), from now to the far end
    zs = np.linspace(cz + 0.35, el['z_end'], 160)
    pts = np.array([P3(0.0, 0.0, z)[:2] for z in zs])
    a = stroke(a, pts, 1.0, max(1.5, 2.2 * s), WARM, 0.75 * f, head=False)
    for z, lab in el.get('months', []):                     # months as quiet ticks on the ground
        if z > cz + 0.4:
            x0, y0, dz = P3(-0.12, 0.0, z); x1, y1, _ = P3(0.12, 0.0, z)
            m = np.zeros((H, W), np.float32); cv2.line(m, (int(x0), int(y0)), (int(x1), int(y1)), 1.0, max(1, int(2 * s)), cv2.LINE_AA)
            a = a + m[..., None] * WARM * 0.5 * f
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for i_c, (z, path, frm, date, what, t_on) in sorted(enumerate(el['cards']), key=lambda c: -c[1][0]):   # far to near
        if z <= cz + 0.25:
            continue
        side = 1 if i_c % 2 == 0 else -1                        # alternate sides of the line: no picture hides another
        xo = side * el.get('side_x', 0.72)
        u = ease((T - t_on) / 0.6) * f
        if u <= 0:
            continue
        img = ribbon_card(path, frm); ih, iw = img.shape[:2]
        hh = 0.78; ww = hh * min(1.78, iw / ih)                 # the picture stands on the line, its foot on its date
        corners = [P3(xo - ww / 2, hh * u + 0.05, z), P3(xo + ww / 2, hh * u + 0.05, z), P3(xo + ww / 2, 0.05, z), P3(xo - ww / 2, 0.05, z)]
        q = np.float32([c[:2] for c in corners]); dz = corners[0][2]
        if q[:, 0].max() < -50 or q[:, 0].min() > W + 50:
            continue
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [iw, 0], [iw, ih], [0, ih]]), q)
        warped = cv2.warpPerspective(img, M, (W, H), flags=cv2.INTER_LINEAR)
        mk = cv2.warpPerspective(np.ones((ih, iw), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
        depth_fade = clip01(1.6 - dz / 6.0) * clip01((dz - 1.2) / 0.8)   # far pictures recede; passing ones let go
        sh = cv2.GaussianBlur(mk, (0, 0), 14 * s)
        a = a * (1 - 0.5 * np.roll(sh, int(10 * s), 0)[..., None] * depth_fade)
        mm = (mk * u * depth_fade)[..., None]
        a = a * (1 - mm) + warped * mm
        lx, ly, _ = P3(0.0, 0.0, z); a = glow(a, [lx], [ly], [0.9 * u * depth_fade], 4 * s)   # the date's point on the line
        gx, gy, _ = P3(xo, 0.0, z)
        size = max(14, min(64, 56 / dz * 2.2))
        lay = text(lay, (gx, gy + 42 * s * min(1.6, 2.2 / dz)), date, size, s, 700, alpha=u * depth_fade, anchor='ms')
        if what:
            lay = text(lay, (gx, gy + 84 * s * min(1.6, 2.2 / dz)), what, size * 0.62, s, 500, fill=(226, 220, 208), alpha=u * depth_fade, anchor='ms')
    for (z0, z1, t_b) in el.get('spans', []):               # a span of time drawn on the ground: "three or four months"
        if T >= t_b:
            v = ease((T - t_b) / 1.2) * f; zz = np.linspace(max(z0, cz + 0.3), z0 + (z1 - z0) * v, 80)
            if len(zz) > 1 and zz[-1] > zz[0]:
                p2 = np.array([P3(0.0, 0.0, z)[:2] for z in zz])
                a = stroke(a, p2, 1.0, max(3, 5 * s), AMBER, 0.9 * f, head=False)
    return over_rgba(a, lay)


_AC = {}


def alert_over(a, u, s, W, H):
    """the opening minute's closing card (picture/r8_shots.py end shot), fading as the camera moves on"""
    if W not in _AC:
        c = S.card(); w = int(1180 * 0.82 * W / 1920); h = int(c.size[1] / 2 * 0.82 * W / 1920)
        _AC[W] = np.asarray(c.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    c = _AC[W]; h, w = c.shape[:2]; x0, y0 = (W - w) // 2, (H - h) // 2
    al = c[..., 3:] * u; a = a.copy()
    a[y0:y0 + h, x0:x0 + w] = a[y0:y0 + h, x0:x0 + w] * (1 - al) + c[..., :3] * al
    return a


# ---- one frame ------------------------------------------------------------------------------------------------------------
_BEATS = {}


def beats():
    if not _BEATS:
        import importlib, os
        B = importlib.import_module(os.environ.get('WORLD_BEATS', 'r15_beats'))
        _BEATS.update(keys=B.CAMERA, els=B.ELEMENTS, made=B.MADE)
    return _BEATS


def frame(T, Wd=960):
    B = beats(); Hd = Wd * 9 // 16; s = Wd / 1920
    if any(m[0] <= T < m[1] for m in B['made']):
        return np.zeros((Hd, Wd, 3), np.uint8)            # a made plate covers this time
    cam = cam_at(T, B['keys'])
    a = basemap(cam, Wd, Hd)
    a = a * (1 - 0.16 * clip01((cam[2] - 5000) / 9000))    # close up the pale land steps back, so lights and names read
    active = [e for e in B['els'] if e['t0'] <= T < e['t1']]
    labs = []
    for el in active:
        if el['kind'] in GEO_KINDS:
            a, lab = draw_geo(a, el, T, cam, s)
            if lab:
                labs.append(lab)
    dim = max([env(T, e['t0'], e['t1'], 0.6, 0.6) * e.get('dim', DEFAULT_DIM.get(e['kind'], 0.0)) for e in active] + [0.0])
    if dim > 0.01:
        a = cv2.GaussianBlur(a, (0, 0), 0.1 + 5 * s * dim) * (1 - 0.6 * dim)
    clean = max([env(T, e['t0'], e['t1'], e.get('fin', 0.6), e.get('fout', 0.6)) for e in active if e.get('bg') == 'clean'] + [0.0])
    if clean > 0.001:            # a clean stage for diagrams and the timeline: the map is not a backdrop (round 16 notes)
        a = a * (1 - clean) + clean_bg(Wd, Hd) * clean
    lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
    lay = geolabels(lay, [l for l in labs], s)
    a = over_rgba(a, lay)
    stage, credits = [], []
    for el in sorted([e for e in active if e['kind'] not in GEO_KINDS], key=lambda e: e.get('z', 0)):
        a = draw_stage(a, stage, el, T, cam, s, credits)
    lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
    for item in stage:
        if item[0] == 'phone':
            lay = draw_phone(lay, item[1], item[2], s, Wd, Hd)
        elif item[0] == 'chain':
            lay = draw_chain(lay, item[1], item[2], s, Wd, Hd)
        elif item[0] == 'menu':
            lay = draw_menu(lay, item[1], item[2], s, Wd, Hd)
        elif item[0] == 'day':
            lay = draw_day(lay, a, item[1], item[2], s, Wd, Hd)
        elif item[0] == 'icons':
            lay = draw_icons(lay, item[1], item[2], s, Wd, Hd, cam)
        elif item[0] == 'ribbon':
            a = over_rgba(a, lay); lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
            a = draw_ribbon(a, item[1], item[2], s, Wd, Hd)
        elif item[0] == 'alertcard':
            a = over_rgba(a, lay); lay = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
            a = alert_over(a, item[1], s, Wd, Hd)
        elif item[0] == 'label':
            _, lab, rect, al = item
            lay = text(lay, (rect[0] + rect[2] - 28 * s, rect[1] + rect[3] - 34 * s), lab, 46, s, 700, alpha=al, anchor='rs')
        elif item[0] == 'text':
            el, Tt = item[1], item[2]
            lay = text(lay, (el['x'] * s, el['y'] * s), el['text'], el.get('size', 48), s, el.get('weight', 700),
                       alpha=env(Tt, el['t0'], el['t1']), anchor=el.get('anchor', 'ms'))
    if credits:
        lay = mono(lay, (64 * s, Hd - 70 * s), credits[-1], 20, s)
    a = over_rgba(a, lay)
    if os.environ.get('WORLD_FINISH', 'photo') == 'none':     # round 17 on: the spec's final 'clean' finish is the only one
        return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    img = finish.finish((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), finish.params_from('photo', [], PLATE),
                        t=T, frame=int(T * FPS), seed=8)
    return img


def _job(args):
    T, Wd = args
    return frame(T, Wd).tobytes()


def extractions(t0, t1, Wd):
    """every footage-frame folder the frames in [t0, t1) read (clip segments at their speed, video ribbon cards): made
    once before the workers fork (two workers making one folder could read half-written frames), and what a farm machine
    is sent for a chunk (editor/farm.py)"""
    out = []
    for el in beats()['els']:
        if el['t1'] <= t0 or el['t0'] >= t1:
            continue
        if el['kind'] == 'clip':
            segs = el['segs']
            for i, g in enumerate(segs):
                nxt = [h for h in segs if h[0] > g[0]]; end = nxt[0][0] if nxt else el['t1']
                if end <= t0 or (el['t0'] if i == 0 else g[0]) >= t1:
                    continue
                cr = g[3] if len(g) > 3 else {}
                out.append((g[1], g[2], (end - g[0] + 0.5) * cr.get('speed', 1.0), Wd))
        elif el['kind'] == 'ribbon':
            out += [(c[1], c[2], 1.0, 960) for c in el['cards'] if c[2] is not None]
    return list(dict.fromkeys(out))


def render(name, t0, t1, Wd=960, procs=None, k0=None, k1=None, out=None):
    """frames [k0, k1) (default: the whole scene) to an mp4 (default .cache/r15/world_<scene>.mp4), on every core"""
    Hd = Wd * 9 // 16; out = Path(out) if out else OUT / f'world_{name}.mp4'; out.parent.mkdir(parents=True, exist_ok=True)
    k0 = int(round(t0 * FPS)) if k0 is None else int(k0); k1 = int(round(t1 * FPS)) if k1 is None else int(k1)
    ks = list(range(k0, k1))
    for ex in extractions(k0 / FPS, k1 / FPS, Wd):
        frames_dir(*ex)
    basemap(cam_at(k0 / FPS, beats()['keys']), Wd, Hd)     # the raster and the outlines, loaded once, shared by the workers
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    with Pool(procs or os.cpu_count()) as pool:
        for b in pool.imap(_job, [(k / FPS, Wd) for k in ks], chunksize=25):   # a second per task: held cameras reuse their map
            wr.stdin.write(b)
    wr.stdin.close(); wr.wait(); print(name, len(ks), 'frames →', out, flush=True)
    return out


def farm_plan(scenes, Wd=960, chunk_s=20):
    """editor/farm.py's contract: the work in chunks of ~chunk_s seconds, what every machine needs and what each chunk
    needs. Footage is sent as the frames a chunk reads (extracted here), never as whole sources."""
    import importlib
    B = importlib.import_module(os.environ.get('WORLD_BEATS', 'r15_beats')); root = S.ROOT; me = Path(__file__).resolve()
    stills = set()

    def walk(v):
        if isinstance(v, str):
            if len(v) < 300 and '/' in v and v.rsplit('.', 1)[-1].lower() in ('jpg', 'jpeg', 'png', 'webp') and (P / v).is_file():
                stills.add(str((P / v).relative_to(root)))
        elif isinstance(v, dict):
            [walk(x) for x in v.values()]
        elif isinstance(v, (list, tuple)):
            [walk(x) for x in v]
    walk(B.ELEMENTS)
    chunks, joins = [], {}
    for n in scenes:
        t0, t1 = B.SCENES[n]; k0, k1 = int(round(t0 * FPS)), int(round(t1 * FPS)); final = OUT / f'world_{n}.mp4'
        joins[str(final.relative_to(root))] = {'frames': k1 - k0, 'parts': []}
        for a in range(k0, k1, chunk_s * FPS):
            b = min(k1, a + chunk_s * FPS); seg = OUT / 'farm' / f'{n}_{a:06d}_{b:06d}.mp4'
            exs = extractions(a / FPS, b / FPS, Wd)
            for ex in exs:
                frames_dir(*ex)
            chunks.append({'id': seg.stem, 'frames': b - a, 'out': str(seg.relative_to(root)),
                           'needs': [str(frames_path(*ex).relative_to(root)) for ex in exs],
                           'args': [str(me.relative_to(root)), 'range', n, str(a), str(b), str(seg.relative_to(root)), '--w', str(Wd)]})
            joins[str(final.relative_to(root))]['parts'].append(seg.stem)
    common = sorted(stills) + [str(S.FONT.relative_to(root)), str(S.GEO.relative_to(root))]
    fetch = [f'mkdir -p {S.RASTER["atlas"].parent.relative_to(root)} && cd {S.RASTER["atlas"].parent.relative_to(root)} && '
             f'test -f {S.RASTER["atlas"].name} || (curl -sS -o r.zip https://naciscdn.org/naturalearth/10m/raster/'
             f'{S.RASTER["atlas"].stem}.zip && unzip -o -q r.zip {S.RASTER["atlas"].name} && rm r.zip)']
    return {'chunks': chunks, 'joins': joins, 'common': common, 'system_files': [S.MONO], 'fetch': fetch,
            'env': {k: os.environ[k] for k in ('WORLD_BEATS', 'WORLD_FINISH') if k in os.environ}}


if __name__ == '__main__':
    argv = sys.argv[1:]; Wd = 960; procs = None
    if '--w' in argv:
        i = argv.index('--w'); Wd = int(argv[i + 1]); del argv[i:i + 2]
    if '--procs' in argv:
        i = argv.index('--procs'); procs = int(argv[i + 1]); del argv[i:i + 2]
    if argv[0] == 'still':
        for t in argv[1:]:
            Image.fromarray(frame(float(t), Wd)).save(OUT / f'still_{float(t):.1f}.png')
    elif argv[0] == 'range':                       # one chunk: SCENE K0 K1 OUT (editor/farm.py runs these on each machine)
        n, k0, k1, out = argv[1], int(argv[2]), int(argv[3]), argv[4]
        render(n, 0, 0, Wd, procs, k0, k1, S.ROOT / out)
    elif '--here' in argv:                         # only this machine's cores: for a short check, never a round's render
        import importlib
        B = importlib.import_module(os.environ.get('WORLD_BEATS', 'r15_beats'))
        for n in [a for a in argv[1:] if a != '--here']:
            t0, t1 = B.SCENES[n]; render(n, t0, t1, Wd, procs)
    else:                                          # the default: the farm (Colab machines and this one; lesson 70)
        from editor.farm import farm
        farm(str(Path(__file__).resolve().relative_to(S.ROOT)), argv[1:], {k: v for k, v in os.environ.items() if k.startswith('WORLD_')},
             Wd=Wd)
