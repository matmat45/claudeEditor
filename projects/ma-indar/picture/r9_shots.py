"""Ma-Indar picture r9: Nassif (52.6-60.3) three ways, for a blind test on the video desk (round 9).

    python projects/ma-indar/picture/r9_shots.py [a b c] [--w 960]
    Inputs from colab/still_motion_job.py (Colab GPUs): .cache/jobs/sm_sharp/out/ (SHARP) and .cache/jobs/sm_layers/out/
    The shots go into the minute as plates of the spec (`python -m editor.plates`), never spliced into a desk copy.

Round 8's note (0:59.32, two circles): "double hands and double head. you see the problem with using the wrong or bad
tools for the job ... when I say dont make a still picture look boring, I dont mean default to 2.5D. 2.5D has its ideal
uses ... I dont mean scrap 2.5D tho". Round 8 warped one image by a small CPU depth map: no room behind him, so his
edges were dragged onto the armchair (backlog picture.layered-2p5d).

Brief (all three): the feeling is meeting the man behind the quote, calm authority in his own office; the one idea is
"this is who said it"; text only his role, then his name, on the narrator's words (round 8's type, unchanged); sound
unchanged (the r5 score, the modern score comes next).
- a: Apple's SHARP rebuilds the photo as 3D Gaussians; a real camera slides past the armchair and pushes in a little,
     the focus pulls from the armchair onto him from SHARP's own depth.
- b: layers done properly: BiRefNet cuts him out, LaMa fills the room behind him, Depth Anything V2 Large shapes the
     room; he moves as one clean layer in front of it, the room softens behind him.
- c: no depth at all: the photo as a photo, cut like an editor would: the office wide with a slow drift, then a hard cut
     on his name to a closer frame, a slower push. Motion from the edit, not from a fake camera.
"""
import subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import r8_shots as R  # noqa: E402  (type, credit, ease, the finish without grain)
from editor import finish, parallax  # noqa: E402

S = R.S; FPS = 25; T0, T1 = 52.6, 60.3
JOB_S = S.C / 'jobs/sm_sharp/out'; JOB_L = S.C / 'jobs/sm_layers/out'; PHOTO = S.C / 'assets/nassif_map_2026-11-23.jpg'
OUT = S.C / 'r9'; OUT.mkdir(parents=True, exist_ok=True)
SHARP_MOVE = 'slide_m'
FACE = (1010, 630)                      # his face in the photo (1920 x 1280)


def frames():
    return list(range(int(round(T0 * FPS)), int(round(T1 * FPS))))


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def crop(im, cx, cy, cw, Wd, Hd):
    """a cw-wide 16:9 window of im centred on (cx, cy) in photo pixels, sub-pixel, resampled to Wd x Hd"""
    ch = cw * 9 / 16; s = Wd / cw
    M = np.float32([[s, 0, -(cx - cw / 2) * s], [0, s, -(cy - ch / 2) * s]])
    return cv2.warpAffine(im, M, (Wd, Hd), flags=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)


def dof(im, coc, k):
    """blend 4 blur levels by a per-pixel circle of confusion 0..3 (k: pixel scale)"""
    lv = [im] + [cv2.GaussianBlur(im, (0, 0), 1.6 * j * k) for j in range(1, 4)]
    c = np.clip(coc, 0, 3 - 1e-3); i = c.astype(int); f = (c - i)[..., None]; st = np.stack(lv, 0)
    a = np.take_along_axis(st, i[None, ..., None].repeat(3, -1), 0)[0]
    b = np.take_along_axis(st, np.minimum(i + 1, 3)[None, ..., None].repeat(3, -1), 0)[0]
    return a * (1 - f) + b * f


# ---- a: SHARP ------------------------------------------------------------------------------------------------------
_A = {}


def frame_a(k, T, Wd, Hd):
    if 'cap' not in _A:
        _A['cap'] = cv2.VideoCapture(str(JOB_S / f'nassif_{SHARP_MOVE}.mp4')); _A['k'] = -1
    cap = _A['cap']; j = k - frames()[0]
    while _A['k'] < j:                                       # frames come in order within one worker's chunk
        ok, fr = cap.read(); _A['k'] += 1; _A['fr'] = fr
    im = cv2.cvtColor(_A['fr'], cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    d = cv2.imread(str(JOB_S / f'nassif_{SHARP_MOVE}_depth/{j:04d}.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 1000
    d = cv2.resize(d, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR); d[d <= 0] = d[d > 0].max()
    disp = 1 / d; h, w = d.shape
    near = float(np.percentile(disp, 99.5)); far = float(np.percentile(disp, 1))
    fy, fx = int(FACE[1] / 1280 * h), int(FACE[0] / 1920 * w)
    face = float(np.median(disp[fy - 25:fy + 25, fx - 25:fx + 25]))
    chair = float(np.percentile(disp, 97))
    focus = R.lerp(chair, face, R.ease((T - 52.7) / 1.1))
    im = dof(im, np.abs(disp - focus) / max(1e-6, near - far) * 7.0, w / 1920)
    a = crop(im, 0.54 * w, 0.47 * h, w / 1.06, Wd, Hd)    # a hair inside the render: no edge the move uncovers
    return a


# ---- b: layers -----------------------------------------------------------------------------------------------------
_B = {}


def frame_b(k, T, Wd, Hd):
    if 'im' not in _B:
        im = cv2.cvtColor(cv2.imread(str(PHOTO)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        fill = cv2.cvtColor(cv2.imread(str(JOB_L / 'nassif_fill.png')), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        m = cv2.imread(str(JOB_L / 'nassif_mask.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        fd = cv2.imread(str(JOB_L / 'nassif_fill_depth.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
        d = cv2.imread(str(JOB_L / 'nassif_depth.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
        # cover-fit like round 8 (1.12 margin for the move), around the same centre
        s = max(Wd / 1920, Hd / 1280) * 1.12
        rs = lambda x: cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        im, fill, m, fd = rs(im), rs(fill), rs(m), rs(fd)
        x0 = int(np.clip(0.54 * im.shape[1] - Wd / 2, 0, im.shape[1] - Wd)); y0 = int(np.clip(0.50 * im.shape[0] - Hd / 2, 0, im.shape[0] - Hd))
        kk = Wd / 1920
        _B.update(im=im, fill=fill, m=m, fd=fd, x0=x0, y0=y0, k=kk,
                  blurs=[fill] + [cv2.GaussianBlur(fill, (0, 0), 1.6 * j * kk) for j in range(1, 4)],
                  him=float(np.median(cv2.resize(d, (fd.shape[1], fd.shape[0]))[m > 0.5])))   # his depth: one layer
    B = _B; e = R.ease((T - T0) / (T1 - T0)); s = Wd / 1920
    zoom = R.lerp(1.0, 1.07, e); sh = (R.lerp(0, 16, e) * 6 * s, R.lerp(0, -3, e) * 6 * s)
    # the room: its own depth, soft behind him once the focus has settled on him
    room_focus = R.lerp(0.9, B['him'], R.ease((T - 52.7) / 1.1))
    bg = parallax.frame(B['fill'], B['fd'], B['x0'], B['y0'], Wd, Hd, zoom, sh, room_focus, 7.0, B['blurs'], (0.58, 0.42))
    # him: one rigid layer at his own depth, so nothing of him is stretched or doubled
    H_, W_ = Hd, Wd; cx, cy = W_ * 0.58, H_ * 0.42
    ox = -sh[0] * (B['him'] - 0.5); oy = -sh[1] * (B['him'] - 0.5)
    M = np.float32([[zoom, 0, cx - zoom * (B['x0'] + cx + ox)], [0, zoom, cy - zoom * (B['y0'] + cy + oy)]])
    fg = cv2.warpAffine(B['im'], M, (W_, H_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    al = cv2.warpAffine(B['m'], M, (W_, H_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]
    soft = R.ease((T - 52.6) / 0.6)                              # he starts as soft as the armchair, then lands
    fg = fg if soft >= 1 else cv2.GaussianBlur(fg, (0, 0), max(0.01, 3.2 * B['k'] * (1 - soft)))
    return fg * al + bg * (1 - al)


# ---- c: the photo as a photo, two frames cut on his name ------------------------------------------------------------
_C = {}


def frame_c(k, T, Wd, Hd):
    if 'im' not in _C:
        _C['im'] = cv2.cvtColor(cv2.imread(str(PHOTO)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    im = _C['im']; cut = 55.25                                   # the name's word
    if T < cut:                                                  # the office, wide, drifting right
        e = (T - T0) / (cut - T0)
        cw = 1920 / R.lerp(1.06, 1.10, e); return crop(im, R.lerp(990, 1030, e), R.lerp(612, 600, e), cw, Wd, Hd)
    e = (T - cut) / (T1 - cut)                                   # closer: his face right of centre, room for the type
    cw = R.lerp(1180, 1120, e); sc = 1920 / cw
    cx = FACE[0] - (1180 - 960) / sc; cy = FACE[1] - (430 - 540) / sc
    return crop(im, cx, cy, cw, Wd, Hd)


FRAME = {'a': frame_a, 'b': frame_b, 'c': frame_c}


def render(v, Wd=960):
    Hd = Wd * 9 // 16; out = OUT / f'nassif_{v}.mp4'
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{Hd}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', str(out)],
                          stdin=subprocess.PIPE)
    for k in frames():
        T = k / FPS
        img = to_img(FRAME[v](k, T, Wd, Hd))
        img = Image.fromarray(finish.finish(np.asarray(img), finish.params_from('photo', [], R.PLATE), t=T, frame=k, seed=11))
        wr.stdin.write(np.asarray(R.nassif_type(img, T, Wd / 1920)).tobytes())
    wr.stdin.close(); wr.wait()
    print('nassif', v, len(frames()), 'frames →', out.relative_to(S.ROOT))
    return out


if __name__ == '__main__':
    argv = sys.argv[1:]; Wd = 960
    if '--w' in argv:
        i = argv.index('--w'); Wd = int(argv[i + 1]); del argv[i:i + 2]
    for v in (argv or ['a', 'b', 'c']):
        render(v, Wd)
