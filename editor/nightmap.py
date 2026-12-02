"""A map plate from real satellite imagery: NASA Black Marble (Earth at night, public domain) cropped to a region, with
one country's outline drawn in code as a soft glow. Used as a `photo` plate with a flat depth map (camera push only).

    python -m editor.nightmap BLACKMARBLE.jpg COUNTRIES.geojson MAR OUT.jpg --bbox -32 44 68 -16 [--glow 255,170,60]

Equirectangular image: x = (lon + 180) / 360 * W, y = (90 - lat) / 180 * H. The country's geometry comes from the
point-of-view edition chosen per channel (docs/environment.md → picture kit).
"""
import argparse, json
import numpy as np
import cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def build(bm, geo, code, out, bbox, glow=(255, 214, 160), lift=1.25, flat_depth=None):
    im = Image.open(bm).convert('RGB'); W, H = im.size
    lon0, lat0, lon1, lat1 = bbox
    X = lambda lon: (lon + 180) / 360 * W; Y = lambda lat: (90 - lat) / 180 * H
    x0, y0, x1, y1 = int(X(lon0)), int(Y(lat0)), int(X(lon1)), int(Y(lat1))
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32) / 255
    # cinematic night grade (Ma-Indar r6, the user on r5: "the aesthetics of the map does not feel right"): Black
    # Marble's purple-blue terrain becomes a deep, slightly cool near-black; city lights stay warm (sodium); the
    # contrast is in the lights, not in a tint
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lights = np.clip((lum - 0.22) / 0.45, 0, 1) ** 1.2
    terrain = (lum ** 1.05)[..., None] * np.array([0.56, 0.62, 0.70], np.float32) * 1.35
    glowc = np.array([1.0, 0.80, 0.52], np.float32)
    a = terrain * (1 - lights[..., None]) + (lum[..., None] * 1.15 * glowc) * lights[..., None]
    a = a + cv2.GaussianBlur(lights, (0, 0), max(2, a.shape[1] / 700))[..., None] * glowc * 0.25   # lights bloom a little
    h, w = a.shape[:2]
    g = json.load(open(geo)); line = np.zeros((h, w), np.float32); fill = np.zeros((h, w), np.float32)
    for f in g['features']:
        p = f['properties']
        if code not in (p.get('ADM0_A3'), p.get('ISO_A3'), p.get('SOV_A3'), p.get('ADM0_A3_MA')):
            continue
        geom = f['geometry']; polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
        for poly in polys:
            for ring in poly[:1]:
                pts = np.array([[(X(lon) - x0), (Y(lat) - y0)] for lon, lat in ring], np.int32)
                cv2.fillPoly(fill, [pts], 1.0); cv2.polylines(line, [pts], True, 1.0, max(1, w // 2400), cv2.LINE_AA)
    col = np.array(glow, np.float32) / 255
    halo = cv2.GaussianBlur(line, (0, 0), w / 400) * 1.6 + cv2.GaussianBlur(line, (0, 0), w / 120) * 0.9
    a = a * (1 - 0.3 * (1 - fill[..., None]))                     # the rest of the world steps back
    a = a + fill[..., None] * col * 0.035 + np.clip(halo, 0, 1)[..., None] * col * 0.45 + line[..., None] * col * 0.8
    cv2.imwrite(out, cv2.cvtColor((np.clip(a, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])
    if flat_depth:
        cv2.imwrite(flat_depth, np.full((h // 4, w // 4), 32768, np.uint16))
    ys, xs = np.nonzero(fill)
    return {'size': [w, h], 'country_center': [float(xs.mean() / w), float(ys.mean() / h)] if len(xs) else None}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('bm'); ap.add_argument('geo'); ap.add_argument('code'); ap.add_argument('out')
    ap.add_argument('--bbox', nargs=4, type=float, required=True); ap.add_argument('--glow', default='255,214,160')
    ap.add_argument('--depth')
    a = ap.parse_args()
    print(build(a.bm, a.geo, a.code, a.out, a.bbox, tuple(int(v) for v in a.glow.split(',')), flat_depth=a.depth))
