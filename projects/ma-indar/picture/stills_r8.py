"""Ma-Indar picture r8, stills for video desk round 6 (the user's answers to the round 5 plan, 2026-12-03).

    python projects/ma-indar/picture/stills_r8.py      # writes projects/ma-indar/.cache/stills_r8/*.png

1. Africa in two map looks (blind A/B): the same frame, Morocco lifted, the signal rings mid-way.
2. The alert drawn by light on the map, in three moments: traced, held, laid onto Morocco (becoming the rings' source).
3. Abdellah Nassif introduced on the photo from his MAP interview (2026-11-23), name and role in Alexandria.
Briefs: projects/ma-indar/README.md → r8. Sources and licences: projects/ma-indar/picture/assets.json.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from editor import reliefmap, finish  # noqa: E402

P = ROOT / 'projects/ma-indar'; C = P / '.cache'; OUT = C / 'stills_r8'; OUT.mkdir(parents=True, exist_ok=True)
GEO = C / 'geo/ne_10m_admin_0_countries_mar.geojson'
RASTER = {'atlas': C / 'relief/HYP_HR_SR_OB_DR.tif', 'natural': C / 'relief/NE1_HR_LC_SR_W_DR.tif'}
FONT = C / 'fonts'; ALEX = str(FONT / 'Alexandria[wght].ttf'); KUFI = str(FONT / 'NotoKufiArabic[wght].ttf')
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
RABAT = (-6.84, 34.02)
W, H = 1920, 1080
assert features.check('raqm'), 'Pillow needs libraqm for Arabic shaping'

ALERT = json.load(open(P / 'picture/minute_r7.json'))['alerts'][0]


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def fin(img, preset='photo', **over):
    return finish.finish(np.asarray(img.convert('RGB')), finish.params_from(preset, [], over), seed=8)


def credit(im, text):
    d = ImageDraw.Draw(im); f = font(MONO, 20)
    d.text((64, H - 50 - 20), text, font=f, fill=(244, 240, 232, 200))
    return im


def text_layer(items, size=(W, H)):
    """items: (xy, text, font, fill, anchor). Strong soft shadow, no box (bible: type)."""
    lay = Image.new('RGBA', size, (0, 0, 0, 0)); sh = Image.new('RGBA', size, (0, 0, 0, 0))
    dl, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh)
    for xy, t, f, fill, anchor in items:
        ds.text((xy[0], xy[1] + 3), t, font=f, fill=(0, 0, 0, 210), anchor=anchor, direction='rtl' if anchor[0] == 'r' else None)
        dl.text(xy, t, font=f, fill=fill, anchor=anchor, direction='rtl' if anchor[0] == 'r' else None)
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    return Image.alpha_composite(sh, lay)


# ---- 1. Africa, two looks -------------------------------------------------------------------------------------------
def africa(style, rings=0.45, out=None):
    p = OUT / f'_africa_{style}.png'
    reliefmap.build(str(RASTER[style]), str(GEO), str(p), style, center=(12, 5), radius=900, rings=rings, ss=2)
    im = Image.fromarray(fin(Image.open(p), 'photo', vignette={'amount': 0.28, 'inner': 0.55, 'outer': 1.25}))
    credit(im, 'NATURAL EARTH').save(out or OUT / f'africa_{style}.png')


# ---- 2. the alert drawn by light ------------------------------------------------------------------------------------
def card(scale=2):
    """The remastered alert card (same words and design as r7: motion/src/plates.tsx → Alert), drawn at 2x."""
    s = scale; cw = 1180 * s; pad = 64 * s
    big = font(ALEX, 68 * s, 800); kind = font(KUFI, 42 * s, 600); date = font(ALEX, 34 * s, 500)
    body = font(KUFI, 40 * s, 400); src = font(KUFI, 33 * s, 600)
    lines = ALERT['body']; lh = int(40 * s * 1.6)
    ch = int((52 + 68 + 10 + 42 * 1.5 + 8 + 34 * 1.3 + 30 + 1 + 24 + 20 + 33 * 1.5 + 46) * s) + lh * len(lines)
    im = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    grad = np.linspace([251, 250, 247], [241, 239, 233], ch).astype(np.uint8)[:, None, :].repeat(cw, 1)
    mask = Image.new('L', (cw, ch), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), 52 * s, fill=255)
    im.paste(Image.fromarray(grad), (0, 0), mask)
    d = ImageDraw.Draw(im); y = 52 * s; cx = cw // 2
    # warning sign (the official yellow triangle)
    tri = [(pad + 60 * s, y + 7 * 1.2 * s), (pad + 114 * s, y + 104 * s), (pad + 6 * s, y + 104 * s)]
    d.polygon(tri, fill=(245, 179, 1)); d.rounded_rectangle((pad + 55 * s, y + 40 * s, pad + 65 * s, y + 80 * s), 5 * s, fill=(29, 26, 20))
    d.ellipse((pad + 54 * s, y + 87 * s, pad + 66 * s, y + 99 * s), fill=(29, 26, 20))
    d.text((cx, y), ALERT['title'], font=big, fill=(23, 21, 15), anchor='mt'); y += int(78 * s)
    d.text((cx, y), ALERT['kind'], font=kind, fill=(178, 58, 18), anchor='mt', direction='rtl'); y += int(66 * s)
    d.text((cx, y), f"{ALERT['date']}  ·  {ALERT['time']}", font=date, fill=(85, 80, 74), anchor='mt'); y += int(56 * s)
    d.line((pad, y, cw - pad, y), fill=(0, 0, 0, 23), width=max(1, s)); y += int(24 * s)
    for l in lines:
        if l:
            d.text((cw - pad, y), l, font=body, fill=(23, 21, 15), anchor='rt', direction='rtl')
        y += lh if l else int(lh * 0.45)
    d.text((cw - pad, y + 10 * s), ALERT['source'], font=src, fill=(85, 80, 74), anchor='rt', direction='rtl')
    y += int((10 + 33 * 1.5 + 46) * s)                               # the card ends where its words end
    out = im.crop((0, 0, cw, y)); m = Image.new('L', out.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, y - 1), 52 * s, fill=255)
    out.putalpha(m)
    return out


def rrect_path(w, h, r, n=64):
    """Points along a rounded rectangle, starting top-centre, clockwise (for a stroke traced by light)."""
    pts = []
    corners = [(w - r, r, -90), (w - r, h - r, 0), (r, h - r, 90), (r, r, 180)]
    pts.append((w / 2, 0))
    for cx, cy, a0 in corners:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append((w / 2, 0))
    return np.array(pts)


def light_stroke(size, pts, progress, width=3.0, head=True):
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; L = seg[-1] * progress
    keep = pts[seg <= L]
    m = np.zeros(size[::-1], np.float32)
    if len(keep) > 1:
        cv2.polylines(m, [np.round(keep * 16).astype(np.int32)], False, 1.0, int(width), cv2.LINE_AA, shift=4)
    glow = cv2.GaussianBlur(m, (0, 0), 6) * 1.2 + cv2.GaussianBlur(m, (0, 0), 22) * 0.9
    if head and len(keep):
        hx, hy = keep[-1]; hd = np.zeros_like(m); cv2.circle(hd, (int(hx), int(hy)), 4, 1.0, -1)
        glow += cv2.GaussianBlur(hd, (0, 0), 14) * 6
    return np.clip(m + glow, 0, 1.6)


def morocco_map(rings=None, radius=3900, center=(-8.5, 29.0), dim=1.0):
    p = OUT / f'_morocco_{radius}_{rings}.png'
    reliefmap.build(str(RASTER['atlas']), str(GEO), str(p), 'atlas', center=center, radius=radius, rings=rings, ss=2)
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255 * dim
    return a


def comp_card(base, cardim, quad, alpha=1.0, glow=0.0):
    """Warp the card onto quad (4 corners: tl, tr, br, bl) over base (float RGB)."""
    c = np.asarray(cardim).astype(np.float32) / 255; ch, cw = c.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]), np.float32(quad))
    wc = cv2.warpPerspective(c, M, (W, H), flags=cv2.INTER_AREA)
    a = wc[..., 3:4] * alpha
    shadow = cv2.GaussianBlur(a[..., 0], (0, 0), 40)[..., None]
    out = base * (1 - 0.55 * np.roll(shadow, 30, 0)) * (1 - a) + wc[..., :3] * a
    if glow:
        g = cv2.GaussianBlur(a[..., 0], (0, 0), 60)[..., None] * glow
        out = out + g * np.array([1.0, 0.88, 0.66], np.float32) * 0.35
    return out


def alert_frames():
    cardim = card(); cw, ch = 1180 * 0.82, cardim.size[1] / 2 * 0.82   # card() is drawn at 2x        # on screen, a little smaller than r7
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    quad = [(x0, y0), (x0 + cw, y0), (x0 + cw, y0 + ch), (x0, y0 + ch)]
    base = morocco_map(dim=0.62)
    # a) traced: the card's outline drawn in light over Morocco, the land dims under it
    st = light_stroke((W, H), rrect_path(cw, ch, 52 * 0.82) + [x0, y0], 0.62, 3)
    a = base + st[..., None] * np.array([1.0, 0.88, 0.66], np.float32) * 0.9
    save(a, 'alert_a_traced.png')
    # b) held: the card filled, words in place; the map breathes behind it, slightly soft (depth)
    b = cv2.GaussianBlur(base, (0, 0), 2.2) * 0.9
    b = comp_card(b, cardim, quad, glow=0.6)
    save(b, 'alert_b_held.png')
    # c) laid onto the land: the card tips back about its lower edge and shrinks onto Rabat as the camera pulls back;
    #    the first ring leaves the point where it lands
    R = 2300; ctr = (-7.0, 27.0); base_c = morocco_map(rings=0.09, radius=R, center=ctr)
    x, y, _ = reliefmap.forward(np.array([RABAT[0]]), np.array([RABAT[1]]), W, H, ctr[0], ctr[1], R)
    px, py = float(x[0]), float(y[0])
    sw, tilt = 250, 0.24                                       # nearly flat on the land, centred on Rabat
    top_w = sw * 0.80; hgt = sw * ch / cw * tilt
    q = [(px - top_w / 2, py - hgt * 0.55), (px + top_w / 2, py - hgt * 0.55), (px + sw / 2, py + hgt * 0.45), (px - sw / 2, py + hgt * 0.45)]
    c = comp_card(base_c, cardim, q, alpha=0.80, glow=1.2)
    hd = np.zeros((H, W), np.float32); cv2.circle(hd, (int(px), int(py)), 5, 1.0, -1)
    c = c + (cv2.GaussianBlur(hd, (0, 0), 18) * 5)[..., None] * np.array([1.0, 0.88, 0.66], np.float32) * 0.5
    save(c, 'alert_c_laid.png')


def save(a, name, preset='photo'):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im = Image.fromarray(fin(im, preset, vignette={'amount': 0.3, 'inner': 0.55, 'outer': 1.25}))
    credit(im, 'NATURAL EARTH').save(OUT / name)


# ---- 3. Nassif ------------------------------------------------------------------------------------------------------
def nassif():
    src = C / 'assets/nassif_map_2026-11-23.jpg'
    im = Image.open(src).convert('RGB'); w, h = im.size              # 1920x1280
    s = 1.12; cw, ch = w / s, w / s * 9 / 16; fx, fy = 0.55, 0.46     # a slow push ends near his face
    x0 = min(max(fx * w - cw / 2, 0), w - cw); y0 = min(max(fy * h - ch / 2, 0), h - ch)
    im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    # quiet the office on the left where the words sit (a soft scrim, never a box)
    ramp = np.clip((0.52 - np.linspace(0, 1, W)) / 0.35, 0, 1) ** 1.4
    a = a * (1 - 0.38 * ramp)[None, :, None]
    im = Image.fromarray(fin(Image.fromarray((a * 255).astype(np.uint8)), 'photo'))
    name = font(ALEX, 64, 700); role = font(ALEX, 34, 500)
    xr = 730                                                          # clear of his face and hands
    lay = text_layer([((xr, 880), 'عبد الله نصيف', name, (250, 247, 240, 255), 'rs'),
                      ((xr, 936), 'مدير تدبير المخاطر الطبيعية بوزارة الداخلية', role, (241, 237, 230, 240), 'rs')])
    # (round 6: superseded by the moving shot in r8_shots.py; the name is the user's spelling, نصيف)
    im = Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')
    credit(im, 'MAP').save(OUT / 'nassif.png')


if __name__ == '__main__':
    what = sys.argv[1:] or ['africa', 'alert', 'nassif']
    if 'africa' in what:
        africa('atlas'); africa('natural')
    if 'alert' in what:
        alert_frames()
    if 'nassif' in what:
        nassif()
    print('\n'.join(sorted(str(p.relative_to(ROOT)) for p in OUT.glob('[!_]*.png'))))
