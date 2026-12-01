"""Map data for the picture engine: Natural Earth countries -> light SVG paths (motion/ MapScene).

Source: Natural Earth 1:10m admin-0, public domain (naturalearthdata.com), in a point-of-view edition. For Moroccan
channels use the Morocco view (`ne_10m_admin_0_countries_mar`): Morocco includes the Sahara, no internal border.

Projection: equirectangular with x = lon * cos(lat0), y = -lat (degrees), lat0 = 30. Simple, and shapes read right at
the latitudes of North Africa; the engine's camera works in the same units.
"""
import json, math, sys
from pathlib import Path

LAT0 = 30.0
K = math.cos(math.radians(LAT0))


def _dp(pts, tol):
    """Douglas-Peucker on a list of (x, y)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-12
        best, idx = 0.0, None
        for i in range(a + 1, b):
            x0, y0 = pts[i]
            d = abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / n
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def project(lon, lat):
    return lon * K, -lat


def _ring_path(ring, tol, min_area):
    pts = [project(*p[:2]) for p in ring]
    # drop tiny islands
    area = 0.5 * abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1])))
    if area < min_area:
        return ''
    # a closed ring has first == last, which gives Douglas-Peucker a zero-length baseline: split at the farthest point
    far = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
    pts = _dp(pts[:far + 1], tol)[:-1] + _dp(pts[far:], tol)
    if len(pts) < 4:
        return ''
    return 'M' + 'L'.join(f'{x:.3f},{y:.3f}' for x, y in pts) + 'Z'


def build(src, out, codes=None, continents=None, tol=0.02, min_area=0.02):
    g = json.load(open(src))
    res = {'projection': {'kind': 'equirect', 'lat0': LAT0, 'x': 'lon*cos(lat0)', 'y': '-lat'}, 'source': Path(src).name,
           'licence': 'Natural Earth, public domain', 'countries': {}}
    for f in g['features']:
        p = f['properties']
        code = p.get('ADM0_A3')
        if codes and code not in codes and not (continents and p.get('CONTINENT') in continents):
            continue
        if not codes and continents and p.get('CONTINENT') not in continents:
            continue
        geom = f['geometry']
        polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
        d = ''.join(_ring_path(poly[0], tol, min_area) for poly in polys)
        if d:
            res['countries'][code] = {'name': p.get('NAME'), 'name_ar': p.get('NAME_AR'), 'd': d}
    json.dump(res, open(out, 'w'), ensure_ascii=False)
    return res


if __name__ == '__main__':
    # python -m editor.geo <src.geojson> <out.json> [CODES,...] [--continents Africa,Europe]
    a = sys.argv[1:]
    conts = None
    if '--continents' in a:
        i = a.index('--continents'); conts = a[i + 1].split(','); del a[i:i + 2]
    r = build(a[0], a[1], a[2].split(',') if len(a) > 2 else None, conts)
    print(len(r['countries']), 'countries ->', a[1])
