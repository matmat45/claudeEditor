"""The film finish (editor/finish.py) and the photo depth move (editor/parallax.py) on a GPU with PyTorch.

Same parameters, same order, same look; runs on a Colab L4 through `colab/render_job.py` (docs/environment.md → Colab).
The numpy versions stay the reference and the CPU fallback. Pixel-sized parameters (grain size, weave, parallax shift)
are defined for a 1920-wide frame and scale with the width, so a 960×540 draft looks like the 1080p master.
Grain uses torch's generator (same statistics as the numpy grain, not the same pixels).
"""
import math
import numpy as np
import torch
import torch.nn.functional as Fn
from .finish import val, smooth_noise

_cache = {}


def _dev():
    return 'cuda' if torch.cuda.is_available() else 'cpu'


def _grid(h, w, dev):
    k = ('grid', h, w, dev)
    if k not in _cache:
        yy, xx = torch.meshgrid(torch.arange(h, device=dev, dtype=torch.float32), torch.arange(w, device=dev, dtype=torch.float32), indexing='ij')
        _cache[k] = (yy, xx)
    return _cache[k]


def _lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def _gauss(x, s):
    """x: 1xCxHxW, separable gaussian, reflect border (cv2's default)"""
    if s <= 0.05:
        return x
    r = int(math.ceil(4 * s)); r = min(r, x.shape[-1] - 1, x.shape[-2] - 1)
    k = torch.exp(-(torch.arange(-r, r + 1, device=x.device, dtype=torch.float32) ** 2) / (2 * s * s)); k = k / k.sum()
    c = x.shape[1]
    x = Fn.conv2d(Fn.pad(x, (r, r, 0, 0), mode='reflect'), k.view(1, 1, 1, -1).repeat(c, 1, 1, 1), groups=c)
    return Fn.conv2d(Fn.pad(x, (0, 0, r, r), mode='reflect'), k.view(1, 1, -1, 1).repeat(c, 1, 1, 1), groups=c)


def blur(img, sigma):
    """HxWxC; large gaussian via a downscaled pass, as editor/finish.py"""
    h, w = img.shape[:2]; k = max(1, int(sigma / 6))
    x = img.permute(2, 0, 1)[None]
    small = Fn.interpolate(x, size=(max(1, h // k), max(1, w // k)), mode='area')
    small = _gauss(small, sigma / k)
    return Fn.interpolate(small, size=(h, w), mode='bilinear', align_corners=False)[0].permute(1, 2, 0)


def tone(x, p, t):
    lift = val(p.get('lift', 0), t); con = val(p.get('contrast', 1), t); sat = val(p.get('sat', 1), t); warm = val(p.get('warm', 0), t)
    lum = _lum(x)[..., None]
    x = lum + (x - lum) * sat
    x = (x - 0.5) * con + 0.5
    x = x * (1 - lift) + lift
    return x * torch.tensor([1 + warm, 1, 1 - warm], device=x.device) * val(p.get('gain', 1), t)


def leak(x, p, t, seed):
    amt = val(p.get('amount', 0), t)
    if amt <= 0:
        return x
    h, w = x.shape[:2]; yy, xx = _grid(h, w, x.device)
    side = p.get('side', 'right'); col = torch.tensor(val(p.get('color', [1.0, 0.55, 0.22]), t), device=x.device, dtype=torch.float32)
    u = xx / w if side == 'left' else 1 - xx / w if side == 'right' else yy / h if side == 'top' else 1 - yy / h
    v = yy / h if side in ('left', 'right') else xx / w
    field = torch.zeros((h, w), device=x.device)
    for i in range(3):
        c = 0.5 + 0.35 * smooth_noise(t, seed + 11 * i, 0.08 + 0.03 * i); rad = 0.22 + 0.1 * i
        field = field + torch.exp(-(((u + 0.08) / (rad * 0.9)) ** 2 + ((v - c) / (rad * 1.8)) ** 2)) * (0.6 / (i + 1))
    g = (field.clamp(0, 1) * amt)[..., None] * col
    return 1 - (1 - x) * (1 - g.clamp(0, 1))


def glow(x, p, t, tint=None):
    amt = val(p.get('amount', 0), t)
    if amt <= 0:
        return x
    th = val(p.get('threshold', 0.7), t); rad = val(p.get('radius', 0.02), t)
    m = ((_lum(x) - th) / max(1e-3, 1 - th)).clamp(0, 1) ** 1.5
    b = blur(x * m[..., None], rad * x.shape[1])
    if tint is not None:
        b = b.mean(-1, keepdim=True) * torch.tensor(tint, device=x.device, dtype=torch.float32)
    return x + amt * b


def warp(x, dx, dy, scale=1.0):
    """as cv2.warpAffine with [[s,0,(1-s)w/2+dx],[0,s,(1-s)h/2+dy]], reflect border; x: HxWxC"""
    h, w = x.shape[:2]; yy, xx = _grid(h, w, x.device)
    xs = (xx - (1 - scale) * w / 2 - dx) / scale; ys = (yy - (1 - scale) * h / 2 - dy) / scale
    g = torch.stack([2 * xs / (w - 1) - 1, 2 * ys / (h - 1) - 1], -1)[None]
    return Fn.grid_sample(x.permute(2, 0, 1)[None], g, mode='bilinear', padding_mode='reflection', align_corners=True)[0].permute(1, 2, 0)


def ca(x, p, t):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    return torch.cat([warp(x[..., :1], 0, 0, 1 + a), x[..., 1:2], warp(x[..., 2:], 0, 0, 1 - a)], -1)


def vignette(x, p, t):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    h, w = x.shape[:2]; yy, xx = _grid(h, w, x.device)
    r = torch.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    i0, i1 = val(p.get('inner', 0.5), t), val(p.get('outer', 1.2), t)
    f = ((r - i0) / (i1 - i0)).clamp(0, 1); f = f * f * (3 - 2 * f)
    return x * (1 - a * f)[..., None]


def grain(x, p, t, seed, frame):
    a = val(p.get('amount', 0), t)
    if a <= 0:
        return x
    h, w = x.shape[:2]; s = w / 1920
    size = val(p.get('size', 1.3), t) * s; chroma = val(p.get('chroma', 0.2), t)
    g = torch.Generator(device=x.device); g.manual_seed(int(seed * 100003 + frame))
    n = torch.randn((3, max(1, int(h / size)), max(1, int(w / size))), generator=g, device=x.device)
    n = n[:1] * (1 - chroma) + n * chroma
    n = Fn.interpolate(n[None], size=(h, w), mode='bicubic', align_corners=False)[0].permute(1, 2, 0)
    lum = _lum(x)
    return x + a * (0.35 + 2.6 * lum * (1 - lum))[..., None] * n


def finish(x, P, t=0.0, frame=0, seed=7):
    """x: HxWx3 float32 tensor in 0..1 (on the GPU) -> same, clipped"""
    s = x.shape[1] / 1920
    if 'tone' in P: x = tone(x, P['tone'], t)
    if 'clarity' in P:      # as editor/finish.py: local contrast, then a light sharpen
        c = P['clarity']; r = max(1.0, val(c.get('radius', 0.012), t) * x.shape[1])
        x = x + val(c.get('amount', 0), t) * (x - blur(x, r))
    if 'sharpen' in P:
        c = P['sharpen']; r = max(0.4, val(c.get('radius', 0.8), t) * s)
        x = x + val(c.get('amount', 0), t) * (x - _gauss(x.permute(2, 0, 1)[None], r)[0].permute(1, 2, 0))
    if 'leak' in P: x = leak(x, P['leak'], t, seed)
    if 'halation' in P: x = glow(x, P['halation'], t, tint=val(P['halation'].get('tint', [1, .4, .2]), t))
    if 'bloom' in P: x = glow(x, P['bloom'], t)
    if 'ca' in P: x = ca(x, P['ca'], t)
    if 'vignette' in P: x = vignette(x, P['vignette'], t)
    if 'weave' in P:
        wv = P['weave']; amp = val(wv.get('amp', 0), t); jit = val(wv.get('jitter', 0), t); fq = val(wv.get('freq', 0.7), t)
        if amp > 0 or jit > 0:
            r = np.random.default_rng(seed * 7919 + frame)
            dx = amp * smooth_noise(t, seed + 1, fq) + r.normal(0, jit); dy = 0.5 * amp * smooth_noise(t, seed + 2, fq * 0.8) + r.normal(0, jit * 0.6)
            x = warp(x, dx * s, dy * s, 1.006)
    if 'flicker' in P:
        x = x * (1 + val(P['flicker'].get('amp', 0), t) * smooth_noise(t * 9, seed + 3, 1.3))
    if 'grain' in P: x = grain(x, P['grain'], t, seed, frame)
    return x.clamp(0, 1)


def to_tensor(fr, dev=None):
    return torch.from_numpy(np.array(fr, copy=True)).to(dev or _dev()).float() / 255.0


def to_uint8(x):
    return (x * 255 + 0.5).clamp(0, 255).to(torch.uint8).cpu().numpy()


# ---- photo depth move (editor/parallax.py) ----

def parallax_frames(photo, depth, n, W, H, zoom=(1.04, 1.12), shift=(18, -6), focus=0.55, dof=9.0, center=(0.5, 0.6), zc=(0.5, 0.5)):
    """yields n float tensors HxWx3 (0..1) of the eased push-in with depth parallax and depth of field"""
    from . import parallax as PX
    import cv2
    im, d, x0, y0 = PX.load(photo, depth, W, H, center)
    dev = _dev(); s = W / 1920
    blurs = torch.stack([torch.from_numpy(b) for b in [im] + [cv2.GaussianBlur(im, (0, 0), 1.6 * k * s) for k in range(1, 4)]], 0).to(dev)  # L,h,w,3
    L, hi, wi = blurs.shape[:3]
    dt = torch.from_numpy(d).to(dev)[None, None]
    bl = blurs.permute(0, 3, 1, 2).reshape(1, L * 3, hi, wi)
    yy, xx = _grid(H, W, dev); cx, cy = W * zc[0], H * zc[1]

    def samp(img, sx, sy):
        g = torch.stack([2 * sx / (wi - 1) - 1, 2 * sy / (hi - 1) - 1], -1)[None]
        return Fn.grid_sample(img, g, mode='bilinear', padding_mode='reflection', align_corners=True)[0]

    for k in range(n):
        u = k / max(1, n - 1); e = u * u * (3 - 2 * u)
        z = zoom[0] + (zoom[1] - zoom[0]) * e
        shx, shy = shift[0] * e * 6 * s, shift[1] * e * 6 * s
        bx = x0 + cx + (xx - cx) / z; by = y0 + cy + (yy - cy) / z
        sx, sy = bx, by
        for _ in range(3):
            dd = samp(dt, sx, sy)[0]
            sx = bx - shx * (dd - 0.5); sy = by - shy * (dd - 0.5)
        dd = samp(dt, sx, sy)[0]
        layers = samp(bl, sx, sy).reshape(L, 3, H, W)
        if dof > 0:
            coc = ((dd - focus).abs() * dof / (L - 1)).clamp(0, L - 1 - 1e-3)
        else:
            coc = torch.zeros_like(dd)
        i = coc.long(); f = (coc - i)[None]
        a = torch.gather(layers, 0, i[None, None].expand(1, 3, H, W))[0]
        b = torch.gather(layers, 0, (i + 1).clamp(max=L - 1)[None, None].expand(1, 3, H, W))[0]
        yield (a * (1 - f) + b * f).permute(1, 2, 0).clamp(0, 1)
