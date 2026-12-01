"""2.5D camera move on a still photo from its depth map (Depth Anything V2 Small, Apache-2.0), with depth of field and
the film finish — in code, controllable (the user, r3: "if its ideal in code, so do it in code").

    python -m editor.parallax PHOTO DEPTH16.png OUT.mp4 --dur 5 --fps 25 [--zoom 1.04 1.12] [--shift 18 -6]
        [--focus 0.55] [--dof 9] [--center 0.5 0.6] [--preset photo]

Depth: 16-bit, larger = nearer (Depth Anything's relative inverse depth). The output pixel looks back into the photo
through a camera that zooms and slides; near pixels move more than far ones (fixed-point iterations on the depth so
edges do not smear). Depth of field: blur grows with |depth - focus|. Ease: smoothstep over the whole move.
"""
import argparse, subprocess
import numpy as np
import cv2
from . import finish as F


def load(photo, depth, W, H, center):
    im = cv2.cvtColor(cv2.imread(photo), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    d = cv2.imread(depth, cv2.IMREAD_UNCHANGED).astype(np.float32)
    d = cv2.resize(d, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR)
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    # cover-fit to W x H around `center` (fractions of the photo)
    s = max(W / im.shape[1], H / im.shape[0]) * 1.12          # margin for the move
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); d = cv2.resize(d, (im.shape[1], im.shape[0]))
    cx, cy = center[0] * im.shape[1], center[1] * im.shape[0]
    x0 = int(np.clip(cx - W / 2 * 1.0, 0, im.shape[1] - W)); y0 = int(np.clip(cy - H / 2, 0, im.shape[0] - H))
    return im, d, x0, y0


def frame(im, d, x0, y0, W, H, zoom, shift, focus, dof, blurs, zc=(0.5, 0.5)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * zc[0], H * zc[1]   # the camera pushes toward this point of the output frame
    # output -> photo coordinates, iterate on depth so near objects keep their edges
    bx = x0 + cx + (xx - cx) / zoom; by = y0 + cy + (yy - cy) / zoom
    sx, sy = bx.copy(), by.copy()
    for _ in range(3):
        dd = cv2.remap(d, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        sx = bx - shift[0] * (dd - 0.5); sy = by - shift[1] * (dd - 0.5)
    dd = cv2.remap(d, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    layers = [cv2.remap(b, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) for b in blurs]
    coc = np.clip(np.abs(dd - focus) * dof / (len(blurs) - 1), 0, len(blurs) - 1 - 1e-3) if dof > 0 else np.zeros_like(dd)
    i = coc.astype(int); f = (coc - i)[..., None]
    stack = np.stack(layers, 0)
    a = np.take_along_axis(stack, i[None, ..., None].repeat(3, -1), 0)[0]
    b = np.take_along_axis(stack, np.minimum(i + 1, len(blurs) - 1)[None, ..., None].repeat(3, -1), 0)[0]
    return a * (1 - f) + b * f


def render(photo, depth, out, dur=5.0, fps=25, W=1920, H=1080, zoom=(1.04, 1.12), shift=(18, -6), focus=0.55, dof=9.0,
           center=(0.5, 0.6), preset='photo', seed=11, finish_over=None, zc=(0.5, 0.5)):
    im, d, x0, y0 = load(photo, depth, W, H, center)
    levels = 4
    s = W / 1920                                  # pixel amounts are for a 1920-wide frame
    blurs = [im] + [cv2.GaussianBlur(im, (0, 0), 1.6 * k * s) for k in range(1, levels)]
    P = F.params_from(preset, None, finish_over)
    n = int(round(dur * fps))
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for k in range(n):
        u = k / max(1, n - 1); e = u * u * (3 - 2 * u)
        z = zoom[0] + (zoom[1] - zoom[0]) * e
        sh = (shift[0] * e, shift[1] * e)
        fr = frame(im, d, x0, y0, W, H, z, (sh[0] * 6 * s, sh[1] * 6 * s), focus, dof, blurs, zc)
        fr8 = (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
        wr.stdin.write(F.finish(fr8, P, t=k / fps, frame=k, seed=seed).tobytes())
    wr.stdin.close(); wr.wait()
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('photo'); ap.add_argument('depth'); ap.add_argument('out')
    ap.add_argument('--dur', type=float, default=5); ap.add_argument('--fps', type=float, default=25)
    ap.add_argument('--zoom', nargs=2, type=float, default=[1.04, 1.12]); ap.add_argument('--shift', nargs=2, type=float, default=[18, -6])
    ap.add_argument('--focus', type=float, default=0.55); ap.add_argument('--dof', type=float, default=9)
    ap.add_argument('--center', nargs=2, type=float, default=[0.5, 0.6]); ap.add_argument('--preset', default='photo')
    ap.add_argument('--zc', nargs=2, type=float, default=[0.5, 0.5], help='push toward this point of the output frame')
    a = ap.parse_args()
    print(render(a.photo, a.depth, a.out, a.dur, a.fps, zoom=a.zoom, shift=a.shift, focus=a.focus, dof=a.dof, center=a.center, preset=a.preset, zc=a.zc))
