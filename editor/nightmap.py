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


def build(bm, geo, code, out, bbox, glow=(255, 170, 60), lift=1.25, flat_depth=None):
    im = Image.open(bm).convert('RGB'); W, H = im.size
    lon0, lat0, lon1, lat1 = bbox
    X = lambda lon: (lon + 180) / 360 * W; Y = lambda lat: (90 - lat) / 180 * H
    x0, y0, x1, y1 = int(X(lon0)), int(Y(lat0)), int(X(lon1)), int(Y(lat1))
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32) / 255
    a = np.clip(a * lift, 0, 1)                                  # the night image is dark: open it a little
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
                cv2.fillPoly(fill, [pts], 1.0); cv2.polylines(line, [pts], True, 1.0, max(2, w // 1400), cv2.LINE_AA)
    col = np.array(glow, np.float32) / 255
    halo = cv2.GaussianBlur(line, (0, 0), w / 300) * 2.2 + cv2.GaussianBlur(line, (0, 0), w / 90) * 1.2
    a = a * (1 - 0.35 * (1 - fill[..., None]))                    # the rest of the world steps back
    a = a + fill[..., None] * col * 0.07 + np.clip(halo, 0, 1)[..., None] * col * 0.6 + line[..., None] * col * 0.9
    cv2.imwrite(out, cv2.cvtColor((np.clip(a, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 94])
    if flat_depth:
        cv2.imwrite(flat_depth, np.full((h // 4, w // 4), 32768, np.uint16))
    ys, xs = np.nonzero(fill)
    return {'size': [w, h], 'country_center': [float(xs.mean() / w), float(ys.mean() / h)] if len(xs) else None}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('bm'); ap.add_argument('geo'); ap.add_argument('code'); ap.add_argument('out')
    ap.add_argument('--bbox', nargs=4, type=float, required=True); ap.add_argument('--glow', default='255,170,60')
    ap.add_argument('--depth')
    a = ap.parse_args()
    print(build(a.bm, a.geo, a.code, a.out, a.bbox, tuple(int(v) for v in a.glow.split(',')), flat_depth=a.depth))
