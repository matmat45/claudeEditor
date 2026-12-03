"""Ma-Indar picture r8: the four shots the round 5 notes and the round 6 answers changed, in motion (video desk round 7).

    python projects/ma-indar/picture/r8_shots.py [alert nassif platforms end] [--w 960]
    python projects/ma-indar/picture/r8_shots.py splice      # into the r7 minute → .cache/r8/minute_r8_draft.mp4

The map language is the atlas relief look (the user's blind pick, round 6, option 2). Times are the minute's (s).
- alert (5.55-14.2): the alert's outline traced by light over Morocco, its surface swept in right to left (the way Arabic
  reads), held; it tips back onto Rabat and becomes the point the signal leaves from, while the camera pulls back to
  Africa (one move, started under the card at 7.0 so the 3x pull-back takes 7.2 s).
- nassif (52.6-60.3): his MAP interview photo in depth (Depth Anything V2 Small on CPU), a slide past the armchair with
  a rack focus onto him; the role, then the name, build as the narrator says them.
- platforms (64.85-69.4): Morocco in the same look; on "12 منصة إغاثة جهوية" one light per region, north to south,
  at the regional capital (only Ameur, Salé, is a published site: there the light sits on it, labelled سلا).
- end (78.3-81.72): the alert drawn again over Morocco on "كيفاش توصل الإنذار", held to the minute's last frame.
Sound in the splice: the r7 mix with its alert tone removed (853 + 960 Hz notched, 5.9-7.6 s): the user, round 6.
"""
import math, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import stills_r8 as S  # noqa: E402  (fonts, the card, light strokes, the map paths)
from editor import reliefmap, finish, parallax  # noqa: E402

FPS = 25; OUT = S.C / 'r8'; OUT.mkdir(parents=True, exist_ok=True)
W1, H1 = 1920, 1080                         # composition size; written at --w (draft 960)
ATLAS = str(S.RASTER['atlas']); GEO = str(S.GEO)
WARM = np.array([1.0, 0.88, 0.66], np.float32)
SHOTS = {'alert': (5.55, 14.2), 'nassif': (52.6, 60.3), 'platforms': (64.85, 69.4), 'end': (78.3, 81.72)}
PLATFORMS = [  # (lon, lat, label, side) north to south; regional capitals, Ameur (Salé) for Rabat-Salé-Kénitra
    (-5.80, 35.77, 'طنجة', 'l'), (-1.91, 34.68, 'وجدة', 'r'), (-6.72, 34.05, 'سلا', 'l', -9), (-5.00, 34.03, 'فاس', 'r'),
    (-7.59, 33.57, 'الدار البيضاء', 'l', 6), (-6.36, 32.34, 'بني ملال', 'l'), (-4.43, 31.93, 'الرشيدية', 'r'),
    (-8.01, 31.63, 'مراكش', 'r'), (-9.60, 30.43, 'أكادير', 'l'), (-10.06, 28.99, 'كلميم', 'l'),
    (-13.20, 27.15, 'العيون', 'l'), (-15.96, 23.68, 'الداخلة', 'l')]


def clip01(x):
    return min(1.0, max(0.0, x))


def ease(u):
    u = clip01(u); return u * u * (3 - 2 * u)


def lerp(a, b, e):
    return a + (b - a) * e


def mapframe(center, radius, rings=None):
    return reliefmap.build(ATLAS, GEO, None, 'atlas', center=center, radius=radius, size=(W1, H1), rings=rings, ss=1)


def screen(lon, lat, center, radius):
    x, y, _ = reliefmap.forward(np.array([lon]), np.array([lat]), W1, H1, center[0], center[1], radius)
    return float(x[0]), float(y[0])


def glow_point(a, x, y, amount, r=5):
    m = np.zeros(a.shape[:2], np.float32); cv2.circle(m, (int(x), int(y)), r, 1.0, -1, cv2.LINE_AA)
    g = m + cv2.GaussianBlur(m, (0, 0), 10) * 2.5 + cv2.GaussianBlur(m, (0, 0), 34) * 3
    return a + np.clip(g, 0, 3)[..., None] * WARM * amount


_CARD = {}


def card_rgba():
    if 'c' not in _CARD:
        c = S.card(); w = int(1180 * 0.82); h = int(c.size[1] / 2 * 0.82)
        _CARD['c'] = np.asarray(c.resize((w * 2, h * 2), Image.LANCZOS)).astype(np.float32) / 255   # kept at 2x for warps
        _CARD['wh'] = (w, h)
    return _CARD['c'], _CARD['wh']


def card_layer(quad, sweep=1.0, alpha=1.0):
    """the card warped onto quad (tl, tr, br, bl); `sweep` reveals it from the right edge (Arabic reads right to left)"""
    c, _ = card_rgba(); ch, cw = c.shape[:2]
    if sweep < 1:
        x = np.arange(cw, dtype=np.float32); edge = cw * (1 - sweep)
        m = np.clip((x - edge) / (0.05 * cw) + 0.5, 0, 1)
        c = c.copy(); c[..., 3] *= m[None, :]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]]), np.float32(quad))
    wc = cv2.warpPerspective(c, M, (W1, H1), flags=cv2.INTER_AREA)
    return wc[..., :3], wc[..., 3:4] * alpha


def over(a, rgb, al, shadow=0.5, glow=0.0):
    sh = cv2.GaussianBlur(al[..., 0], (0, 0), 40)[..., None]
    a = a * (1 - shadow * np.roll(sh, 30, 0)) * (1 - al) + rgb * al
    if glow:
        a = a + cv2.GaussianBlur(al[..., 0], (0, 0), 60)[..., None] * glow * WARM * 0.35
    return a


def card_box():
    _, (w, h) = card_rgba(); x0, y0 = (W1 - w) / 2, (H1 - h) / 2
    return x0, y0, w, h


def trace(a, progress, intensity=1.0):
    x0, y0, w, h = card_box()
    st = S.light_stroke((W1, H1), S.rrect_path(w, h, 52 * 0.82) + [x0, y0], progress, 3, head=progress < 1)
    return a + st[..., None] * WARM * 0.9 * intensity


def credit(img, text, alpha=1.0):
    if alpha <= 0:
        return img
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); s = img.size[0] / 1920
    d.text((64 * s, img.size[1] - 70 * s), text, font=S.font(S.MONO, int(20 * s)), fill=(244, 240, 232, int(200 * alpha)))
    return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')


# ---- shots: each returns a float RGB frame at W1 x H1 for minute time T ----------------------------------------------
MOR = (-8.0, 30.5)


def alert(T):
    # camera: a slow drift in, then from 7.0 one 7.2 s pull-back (log radius) to Africa; the centre follows later
    if T < 7.0:
        R = lerp(2600, 2750, (T - 5.55) / 1.45); ctr = MOR
    else:
        e = ease((T - 7.0) / 7.2); R = math.exp(lerp(math.log(2750), math.log(900), e))
        e2 = ease((T - 8.5) / 5.7); ctr = (lerp(MOR[0], 12, e2), lerp(MOR[1], 5, e2))
    rings = None if T < 10.8 else 0.62 * ease((T - 10.8) / 2.2) + 0.13 * ease((T - 13.0) / 1.2)
    a = mapframe(ctr, R, rings)
    v = ease((T - 9.7) / 1.2)                                  # the tip back onto Rabat
    held = ease((T - 6.3) / 0.6) * (1 - v)
    dim = 1 - 0.38 * ease((T - 5.65) / 0.8) * (1 - v)
    if held > 0.01:
        a = cv2.GaussianBlur(a, (0, 0), 0.1 + 2.2 * held)
    a = a * dim
    p = ease((T - 5.62) / 0.8)
    if T < 9.7:
        x0, y0, w, h = card_box(); q = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
        sweep = ease((T - 6.3) / 0.6)
        if sweep > 0:
            rgb, al = card_layer(q, sweep); a = over(a, rgb, al, glow=0.6 * sweep)
        a = trace(a, p, intensity=1 - ease((T - 6.9) / 0.5))
    else:
        rx, ry = screen(-6.84, 34.02, ctr, R)
        x0, y0, w, h = card_box(); bx, by = lerp(x0 + w / 2, rx, v), lerp(y0 + h, ry, v)
        sc = lerp(1.0, 0.07, v); th = math.radians(80 * v)
        bw = w * sc; tw = bw * (1 - 0.35 * math.sin(th)); hh = h * sc * math.cos(th)
        q = [(bx - tw / 2, by - hh), (bx + tw / 2, by - hh), (bx + bw / 2, by), (bx - bw / 2, by)]
        fade = 1 - ease((v - 0.55) / 0.45)
        if fade > 0:
            rgb, al = card_layer(q, 1.0, fade); a = over(a, rgb, al, shadow=0.5 * fade, glow=0.8 * fade)
        flash = ease((T - 10.4) / 0.5) * (1 - 0.7 * ease((T - 10.9) / 1.0))
        if flash > 0:
            a = glow_point(a, rx, ry, 0.5 * flash)
    return a


def platforms_shot(T):
    ctr = (-8.6, 29.3); R = lerp(3900, 4100, (T - 64.85) / 4.55)
    a = mapframe(ctr, R)
    pts = []
    for i, (lon, lat, name, side, *dy) in enumerate(PLATFORMS):
        ti = 67.1 + i * 0.12; u = ease((T - ti) / 0.35)
        if u <= 0:
            continue
        x, y = screen(lon, lat, ctr, R)
        pop = 1 + 1.2 * math.exp(-max(0.0, T - ti) * 5)           # a small flare as each one lights
        a = glow_point(a, x, y, 0.32 * u * pop, r=4)
        pts.append((x, y + (dy[0] if dy else 0), name, side, ease((T - ti - 0.1) / 0.4)))
    return a, pts


def labels(img, pts, s):
    """city names: cream with a dark outline and a soft shadow, readable on land and sea alike"""
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    dl, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh); f = S.font(S.ALEX, int(30 * s), 600)
    for x, y, name, side, u in pts:
        if u <= 0:
            continue
        x, y = x * s, y * s; dx = (-16 if side == 'l' else 16) * s; anchor = 'rm' if side == 'l' else 'lm'
        ds.text((x + dx, y + 3 * s), name, font=f, fill=(0, 0, 0, int(170 * u)), anchor=anchor, direction='rtl')
        dl.text((x + dx, y), name, font=f, fill=(252, 248, 238, int(255 * u)), anchor=anchor, direction='rtl',
                stroke_width=max(1, int(3 * s)), stroke_fill=(38, 30, 22, int(230 * u)))
    sh = sh.filter(ImageFilter.GaussianBlur(6 * s))
    return Image.alpha_composite(Image.alpha_composite(img.convert('RGBA'), sh), lay).convert('RGB')


def end_shot(T):
    ctr = (-8.3, 30.2); R = lerp(2700, 2950, (T - 78.3) / 3.42)
    a = mapframe(ctr, R)
    held = ease((T - 78.8) / 0.5)
    if held > 0.01:
        a = cv2.GaussianBlur(a, (0, 0), 0.1 + 2.2 * held)
    a = a * (1 - 0.38 * ease((T - 78.3) / 0.5))
    x0, y0, w, h = card_box(); q = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
    if held > 0:
        rgb, al = card_layer(q, held); a = over(a, rgb, al, glow=0.6 * held)
    return trace(a, ease((T - 78.32) / 0.6), intensity=1 - ease((T - 79.3) / 0.5))


# ---- Nassif: depth parallax with a rack focus, the type built on the words ---------------------------------------------
_NA = {}


def nassif_frame(T, Wd, Hd):
    if 'im' not in _NA:
        im, d, x0, y0 = parallax.load(str(S.C / 'assets/nassif_map_2026-11-23.jpg'), str(S.C / 'assets/nassif_map_2026-11-23_depth.png'),
                                      Wd, Hd, (0.54, 0.50))        # framed above the photo's ©DR corner mark
        k = Wd / 1920; blurs = [im] + [cv2.GaussianBlur(im, (0, 0), 1.6 * j * k) for j in range(1, 4)]
        fy, fx = int(0.40 * d.shape[0]), int(0.55 * d.shape[1])
        _NA.update(im=im, d=d, x0=x0, y0=y0, blurs=blurs, face=float(np.median(d[fy - 20:fy + 20, fx - 20:fx + 20])))
    N = _NA; e = ease((T - 52.6) / 7.7); s = Wd / 1920
    zoom = lerp(1.0, 1.09, e); sh = (lerp(0, 16, e) * 6 * s, lerp(0, -3, e) * 6 * s)
    focus = lerp(0.92, N['face'], ease((T - 52.7) / 1.1))   # from the armchair in front onto him
    fr = parallax.frame(N['im'], N['d'], N['x0'], N['y0'], Wd, Hd, zoom, sh, focus, 9.0, N['blurs'], (0.58, 0.42))
    img = Image.fromarray((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8))
    img = Image.fromarray(finish.finish(np.asarray(img), finish.params_from('photo', []), t=T, frame=int(T * FPS), seed=11))
    # type: the role on "والي مديرية ...", the name on "عبد الله نصيف"; each focuses in and rises a little, then leaves the
    # same way as the quote ends
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for txt, size, wgt, y, t_in, col in [('مدير تدبير المخاطر الطبيعية', 34, 500, 690, 53.4, (241, 237, 230)),
                                          ('وزارة الداخلية', 28, 400, 734, 53.6, (226, 221, 212)),
                                          ('عبد الله نصيف', 64, 700, 640, 55.25, (250, 247, 240))]:
        u = ease((T - t_in) / 0.55) * (1 - ease((T - 59.2) / 0.5))
        if u <= 0:
            continue
        one = S.text_layer([((640 * s, (y + 14 * (1 - u)) * s), txt, S.font(S.ALEX, int(size * s), wgt), col + (255,), 'rs')], img.size)
        one = one.filter(ImageFilter.GaussianBlur(5 * s * (1 - u)))
        al = np.asarray(one).astype(np.float32); al[..., 3] *= u
        lay = Image.alpha_composite(lay, Image.fromarray(al.astype(np.uint8)))
    img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')
    return credit(img, 'MAP')


# ---- rendering ---------------------------------------------------------------------------------------------------------
def render_frame(args):
    shot, T, Wd = args; Hd = Wd * 9 // 16; s = Wd / 1920
    if shot == 'nassif':
        return np.asarray(nassif_frame(T, Wd, Hd)).tobytes()
    pts = None
    if shot == 'alert':
        a = alert(T)
    elif shot == 'platforms':
        a, pts = platforms_shot(T)
    else:
        a = end_shot(T)
    a = cv2.resize(np.clip(a, 0, 1).astype(np.float32), (Wd, Hd), interpolation=cv2.INTER_AREA)
    img = finish.finish((a * 255 + 0.5).astype(np.uint8), finish.params_from('photo', [], {'vignette': {'amount': 0.28, 'inner': 0.55, 'outer': 1.25}}),
                        t=T, frame=int(T * FPS), seed=8)
    img = Image.fromarray(img)
    if pts:
        img = labels(img, pts, s)
    cr = {'alert': (11.6, 13.9), 'platforms': (65.0, 69.2), 'end': (78.6, 81.72)}[shot]
    img = credit(img, 'NATURAL EARTH', ease((T - cr[0]) / 0.4) * (1 - ease((T - cr[1]) / 0.4)))
    return np.asarray(img).tobytes()


def frames_of(shot):
    t0, t1 = SHOTS[shot]
    return [k for k in range(int(math.ceil(t0 * FPS - 1e-6)), int(math.ceil(t1 * FPS - 1e-6)))]


def render(shot, Wd=960, procs=4):
    Hd = Wd * 9 // 16; ks = frames_of(shot); out = OUT / f'{shot}.mp4'
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', str(out)],
                          stdin=subprocess.PIPE)
    with Pool(procs) as pool:
        for b in pool.imap(render_frame, [(shot, k / FPS, Wd) for k in ks], chunksize=2):
            wr.stdin.write(b)
    wr.stdin.close(); wr.wait()
    print(shot, len(ks), 'frames →', out.relative_to(S.ROOT))
    return out


def splice(src, out):
    """the r7 minute (desk copy) with the new shots in place, and the alert tone notched out of its mix"""
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(src)],
                        capture_output=True, text=True, check=True).stdout.strip().split(',')
    Wd, Hd = int(pr[0]), int(pr[1]); fsz = Wd * Hd * 3
    new = {}
    for shot in SHOTS:
        ks = frames_of(shot)
        rd = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(OUT / f'{shot}.mp4'), '-vf', f'scale={Wd}:{Hd}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                            capture_output=True, check=True).stdout
        for i, k in enumerate(ks):
            new[k] = rd[i * fsz:(i + 1) * fsz] if (i + 1) * fsz <= len(rd) else None
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(src), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    notch = ','.join(f'bandreject=f={f}:width_type=h:w=60' for f in (853, 960, 853, 960, 1706, 1920))
    af = (f"[1:a]asplit=2[x][y];[x]atrim=0:5.9,asetpts=PTS-STARTPTS[a0];[y]atrim=5.9,asetpts=PTS-STARTPTS,asplit=2[m][z];"
          f"[m]atrim=0:1.7,asetpts=PTS-STARTPTS,{notch}[a1];[z]atrim=1.7,asetpts=PTS-STARTPTS[a2];[a0][a1][a2]concat=n=3:v=0:a=1[a]")
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS), '-i', '-',
                           '-i', str(src), '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '16',
                           '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', str(out)], stdin=subprocess.PIPE)
    k = 0
    while True:
        b = rd.stdout.read(fsz)
        if len(b) < fsz:
            break
        wr.stdin.write(new.get(k) or b); k += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    print('spliced', k, 'frames →', out)


if __name__ == '__main__':
    argv = sys.argv[1:]; Wd = 960
    if '--w' in argv:
        i = argv.index('--w'); Wd = int(argv[i + 1]); del argv[i:i + 2]
    args = argv
    if args[:1] == ['splice']:
        splice(Path(args[1]), OUT / 'minute_r8_draft.mp4')
    else:
        for shot in (args or list(SHOTS)):
            render(shot, Wd)
