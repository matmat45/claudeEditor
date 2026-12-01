"""Fetch real terrain for a 3D place shot (runs on the Studio or anywhere with open network; standard library only).

    python3 terrain_fetch.py --bbox W S E N --out DIR [--zoom 12]

- Elevation: Copernicus DEM GLO-30 (1-degree Cloud-Optimized GeoTIFFs on AWS open data). Licence: free for any use,
  credit "Copernicus DEM © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by
  the European Union and ESA".
- Ground colour: EOX Sentinel-2 cloudless **2016** (CC BY 4.0; later years are CC BY-NC-SA: never use those), web
  mercator tiles stitched to one JPEG with its bounds in a JSON sidecar. Credit "Sentinel-2 cloudless 2016 by EOX IT
  Services GmbH (contains modified Copernicus Sentinel data 2016)".
"""
import argparse, io, json, math, os, urllib.request

UA = {'User-Agent': 'TarikDanteStudio/1.0 (documentary research; low volume)'}


def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(dest, 'wb') as f:
        f.write(r.read())
    return dest


def dem(bbox, out):
    w, s, e, n = bbox
    files = []
    for lat in range(math.floor(s), math.ceil(n)):
        for lon in range(math.floor(w), math.ceil(e)):
            ns = f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}"; ew = f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}"
            name = f'Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM'
            files.append(get(f'https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif', os.path.join(out, name + '.tif')))
    return files


def deg2tile(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def tile2deg(x, y, z):
    n = 2 ** z
    lon = x / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lat, lon


def imagery(bbox, out, z):
    from PIL import Image
    w, s, e, n = bbox
    x0, y0 = (int(v) for v in deg2tile(n, w, z)); x1, y1 = (int(v) for v in deg2tile(s, e, z))
    tdir = os.path.join(out, f's2c2016_z{z}'); os.makedirs(tdir, exist_ok=True)
    img = Image.new('RGB', ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            p = get(f'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg', os.path.join(tdir, f'{y}_{x}.jpg'))
            img.paste(Image.open(p).convert('RGB'), ((x - x0) * 256, (y - y0) * 256))
    north, west = tile2deg(x0, y0, z); south, east = tile2deg(x1 + 1, y1 + 1, z)
    f = os.path.join(out, f's2c2016_z{z}.jpg'); img.save(f, quality=92)
    json.dump({'file': os.path.basename(f), 'projection': 'EPSG:3857', 'zoom': z, 'tiles': [x0, y0, x1, y1],
               'bounds_deg': {'west': west, 'south': south, 'east': east, 'north': north}}, open(f + '.json', 'w'), indent=1)
    return f


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--bbox', nargs=4, type=float, required=True); ap.add_argument('--out', default='terrain'); ap.add_argument('--zoom', type=int, default=12)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    print(json.dumps({'dem': dem(a.bbox, a.out), 'imagery': imagery(a.bbox, a.out, a.zoom)}))
