"""Turn fetched terrain (terrain_fetch.py) into a Blender-ready kit: 16-bit height PNG, aligned colour texture, places
in local km. Standalone (Studio): needs numpy, tifffile + imagecodecs, Pillow.

    python3 terrain_prep.py --dir terrain --bbox W S E N --centre LON LAT [--step 2]

Local frame: x east, y north, kilometres from the centre (equirectangular at the centre latitude; fine for <100 km).
"""
import argparse, glob, json, math, os
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default='terrain'); ap.add_argument('--bbox', nargs=4, type=float, required=True)
    ap.add_argument('--centre', nargs=2, type=float, required=True); ap.add_argument('--step', type=int, default=2)
    a = ap.parse_args()
    import tifffile
    from PIL import Image
    W, S, E, N = a.bbox; lon0, lat0 = a.centre
    # mosaic the 1-degree tiles (each 3600x3600 at 1 arcsec below 50 deg; pixel centres; first row = north edge)
    tiles = {}
    for f in glob.glob(os.path.join(a.dir, 'Copernicus_DSM_COG_10_*_DEM.tif')):
        b = os.path.basename(f).split('_')
        lat = int(b[4][1:]) * (1 if b[4][0] == 'N' else -1); lon = int(b[6][1:]) * (1 if b[6][0] == 'E' else -1)
        tiles[(lat, lon)] = f
    res = 1 / 3600
    lats = np.arange(N, S, -res * a.step); lons = np.arange(W, E, res * a.step)
    H = np.zeros((len(lats), len(lons)), np.float32)
    cache = {}
    for (lat, lon), f in tiles.items():
        rows = np.where((lats < lat + 1) & (lats >= lat))[0]; cols = np.where((lons >= lon) & (lons < lon + 1))[0]
        if not len(rows) or not len(cols):
            continue
        if f not in cache:
            cache[f] = tifffile.imread(f)
        t = cache[f]; n = t.shape[0]
        r = np.clip(((lat + 1 - lats[rows]) / (1 / n)).astype(int), 0, n - 1); c = np.clip(((lons[cols] - lon) / (1 / t.shape[1])).astype(int), 0, t.shape[1] - 1)
        H[np.ix_(rows, cols)] = t[np.ix_(r, c)]
    hmin, hmax = float(H.min()), float(H.max())
    Image.fromarray(((H - hmin) / (hmax - hmin) * 65535).astype(np.uint16)).save(os.path.join(a.dir, 'height16.png'))
    # colour: sample the mercator mosaic at each grid cell
    meta = json.load(open(os.path.join(a.dir, 's2c2016_z12.jpg.json')))
    img = np.asarray(Image.open(os.path.join(a.dir, meta['file'])).convert('RGB'))
    z = meta['zoom']; x0, y0 = meta['tiles'][0], meta['tiles'][1]; n2 = 2 ** z
    X = ((lons + 180) / 360 * n2 - x0) * 256
    Y = ((1 - np.arcsinh(np.tan(np.radians(lats))) / math.pi) / 2 * n2 - y0) * 256
    xi = np.clip(X.astype(int), 0, img.shape[1] - 1); yi = np.clip(Y.astype(int), 0, img.shape[0] - 1)
    Image.fromarray(img[np.ix_(yi, xi)]).save(os.path.join(a.dir, 'colour.jpg'), quality=92)
    kx = 111.32 * math.cos(math.radians(lat0)); ky = 110.57
    size = [(E - W) * kx, (N - S) * ky]
    centre_px = [(lon0 - W) / (E - W), (N - lat0) / (N - S)]
    places = []
    pf = os.path.join(a.dir, 'places.json')
    if os.path.exists(pf):
        for p in json.load(open(pf)):
            if W < p['lon'] < E and S < p['lat'] < N:
                r = int((N - p['lat']) / (N - S) * (len(lats) - 1)); c = int((p['lon'] - W) / (E - W) * (len(lons) - 1))
                places.append(dict(p, x=(p['lon'] - lon0) * kx, y=(p['lat'] - lat0) * ky, h=float(H[r, c]) / 1000))
    kit = {'bbox': a.bbox, 'centre': a.centre, 'grid': [len(lons), len(lats)], 'size_km': size, 'hmin_km': hmin / 1000,
           'hmax_km': hmax / 1000, 'origin_km': [(W - lon0) * kx, (S - lat0) * ky], 'centre_uv': centre_px,
           'places': places,
           'credits': ['Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA',
                       'Sentinel-2 cloudless 2016 by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016), CC BY 4.0',
                       'Places © OpenStreetMap contributors, ODbL']}
    json.dump(kit, open(os.path.join(a.dir, 'kit.json'), 'w'), ensure_ascii=False)
    print(json.dumps({k: v for k, v in kit.items() if k != 'places'}), len(places), 'places')


if __name__ == '__main__':
    main()
