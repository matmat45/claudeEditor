"""Rebuild a project's picture working set on a fresh machine: python -m editor kit <p>

Into projects/<p>/.cache/ (the motion engine's public dir), idempotent:
  fonts/   open-licence fonts (SIL OFL) from the google/fonts repository on GitHub
  geo/     Natural Earth countries (public domain), point-of-view edition per channel, simplified by editor/geo.py
  relief/  Natural Earth 10m relief rasters (public domain) for editor/reliefmap.py, ~1 GB unpacked, ~1 min
  tex/     desk, paper and film-grain textures (generated, seeded)
  assets/  every file listed in picture/assets.json, from Drive (or its public `fetch_url` when it has no Drive copy yet)
  depth    every `depth` map a picture spec names, made on the CPU from its photo when missing (editor/depth.py)
  voice/   the signed-off voice from the session (project.json -> previews 'session_vN/voice_vN.wav')
plus `npm install` in motion/ when node_modules is missing.
"""
import json, os, subprocess, sys, urllib.request
from pathlib import Path

from . import REPO as _REPO

REPO = Path(_REPO)
FONTS = {
    'NotoKufiArabic[wght].ttf': 'ofl/notokufiarabic/NotoKufiArabic%5Bwght%5D.ttf',
    'NotoNaskhArabic[wght].ttf': 'ofl/notonaskharabic/NotoNaskhArabic%5Bwght%5D.ttf',
    'ArefRuqaa-Regular.ttf': 'ofl/arefruqaa/ArefRuqaa-Regular.ttf',
    'IBMPlexSansArabic-Bold.ttf': 'ofl/ibmplexsansarabic/IBMPlexSansArabic-Bold.ttf',
    'Alexandria[wght].ttf': 'ofl/alexandria/Alexandria%5Bwght%5D.ttf',          # the channel's display face (bible)
}
NE_RASTER = 'https://naciscdn.org/naturalearth/10m/raster/'
RELIEF = ['HYP_HR_SR_OB_DR', 'NE1_HR_LC_SR_W_DR']     # reliefmap styles 'atlas' and 'natural'
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/'
# which point-of-view edition of the borders a channel uses (Natural Earth publishes one per country)
POV = {'tarik-dante': 'mar'}
NEAR = 'ESP,PRT,FRA,ITA,GRC,TUR,SAU,YEM,OMN,ARE,ISR,PSE,JOR,SYR,IRQ,LBN,KWT,QAT,IRN,CYP,MLT,GIB'.split(',')


def _get(url, dest):
    if not dest.exists():
        print('  fetch', dest.name)
        with urllib.request.urlopen(url) as r, open(dest, 'wb') as f:
            f.write(r.read())


def textures(d):
    import numpy as np
    from PIL import Image, ImageFilter
    d.mkdir(parents=True, exist_ok=True)
    if (d / 'grain7.png').exists():
        return
    rng = np.random.default_rng(7)
    W, H = 1920, 1080
    low = Image.fromarray((rng.random((H // 24, W // 24)) * 255).astype('uint8')).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30))
    low = np.asarray(low, float) / 255
    fine = rng.normal(0, 1, (H, W))
    yy, xx = np.mgrid[0:H, 0:W]
    vig = np.clip(1 - 0.45 * np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) ** 2, 0, 1)
    img = np.array([20, 23, 29], float)[None, None, :] * (0.8 + 0.4 * low[..., None]) * vig[..., None] + fine[..., None] * 3.5
    Image.fromarray(np.clip(img, 0, 255).astype('uint8')).save(d / 'board.png')
    p = rng.normal(0, 1, (1024, 1024))
    Image.fromarray(np.clip(235 + p * 9, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.6)).save(d / 'paper.png')
    for i in range(8):
        g = rng.normal(128, 26, (540, 960))
        Image.fromarray(np.clip(g, 0, 255).astype('uint8')).resize((W, H), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.5)).save(d / f'grain{i}.png')


def relief(d):
    import zipfile
    d.mkdir(parents=True, exist_ok=True)
    for name in RELIEF:
        if (d / f'{name}.tif').exists():
            continue
        z = d / f'{name}.zip'; _get(NE_RASTER + name + '.zip', z)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(d)
        z.unlink()


def fetched(pdir):
    """assets with no Drive copy yet but a public `fetch_url` (picture/assets.json)"""
    al = Path(pdir) / 'picture' / 'assets.json'
    for a in (json.load(open(al))['assets'] if al.exists() else []):
        if a.get('fetch_url') and not a.get('drive_id'):
            dest = Path(pdir) / a['file'] if a['file'].startswith('.cache/') else Path(pdir) / '.cache' / a['file']
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                _get(a['fetch_url'], dest)
            except Exception as e:                       # one refused site must not stop the rest of the kit
                print(f"  COULD NOT FETCH {a['id']} ({str(e)[:60]}): keep a copy in Drive once it is here "
                      f"(python -m editor kit {Path(pdir).name} --keep)")


def depths(pdir):
    """the depth maps the picture specs name (`photo` + `depth`), remade from their photos when missing"""
    from .depth import depth
    seen = set()
    for spec in sorted((Path(pdir) / 'picture').glob('*.json')):
        try:
            plates = json.load(open(spec)).get('plates', [])
        except Exception:
            continue
        for pl in plates if isinstance(plates, list) else []:
            ph, dp = pl.get('photo'), pl.get('depth')
            if ph and dp and dp not in seen and not (Path(pdir) / dp).exists() and (Path(pdir) / ph).exists():
                seen.add(dp); print('  depth', dp); depth(str(Path(pdir) / ph), str(Path(pdir) / dp))


def assets(pdir):
    """every asset of the project that has a Drive copy (picture/assets.json: drive_id for its file, drive_ids for extra
    files such as a photo pair or a derived stem), downloaded where the build looks for it. Paths starting with .cache/
    are the project's own (as the specs write them); older entries are relative to the cache."""
    from pacer import drive
    al = Path(pdir) / 'picture' / 'assets.json'
    if not al.exists():
        return
    for a in json.load(open(al))['assets']:
        files = dict(a.get('drive_ids', {}))
        if a.get('drive_id'):
            files[a['file']] = a['drive_id']
        for f, fid in files.items():
            dest = Path(pdir) / f if f.startswith('.cache/') else Path(pdir) / '.cache' / f
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                print('  drive', f); drive.download(fid, str(dest))


def made(pdir):
    """files we make ourselves (picture/assets.json: `made_by`, a script of the project) that have no Drive copy yet:
    made here by running that script. Once made, `python -m editor kit <p> --keep` puts them in the project's Drive work
    folder, so the next fresh machine downloads them in seconds (round 8's shots took minutes to make on a CPU)."""
    al = Path(pdir) / 'picture' / 'assets.json'
    todo = {}
    for a in (json.load(open(al))['assets'] if al.exists() else []):
        f = a.get('file')                               # sample libraries (the score) have no single file
        if not f:
            continue
        dest = Path(pdir) / f if f.startswith('.cache/') else Path(pdir) / '.cache' / f
        if a.get('made_by') and not a.get('drive_id') and not dest.exists():
            todo.setdefault(a['made_by'], []).append(a.get('made_arg') or '')
    for script, args in todo.items():
        print('  make', script, *[x for x in args if x])
        r = subprocess.run([sys.executable, str(Path(pdir) / script), *[x for x in args if x]], cwd=str(REPO))
        if r.returncode:                                # the rest of the kit (the voice, the footage) still comes down
            print(f'  MISS {script} {" ".join(args)} failed (exit {r.returncode}): the build names what is missing')


def keep(pdir):
    """upload the files we made (assets with `made_by`) or fetched from a public page (`fetch_url`) that have no Drive
    copy yet, into the project's Drive work folder, and record their ids: the kit then restores them on a fresh machine
    in seconds (a news site that refused the kit's download stopped it on 2026-12-03)"""
    from pacer import drive
    pdir = Path(pdir); al = pdir / 'picture' / 'assets.json'; raw = al.read_text(); d = json.loads(raw)
    folder = json.load(open(pdir / 'project.json'))['drive']['work']; n = 0
    for a in d['assets']:
        f = a.get('file', ''); src = pdir / f if f.startswith('.cache/') else pdir / '.cache' / f
        if f and (a.get('made_by') or a.get('fetch_url')) and not a.get('drive_id') and src.is_file():
            a['drive_id'] = drive.upload(str(src), folder, name=f.replace('.cache/', '').replace('/', '_'))['id']; n += 1
            print('  kept in Drive', f)
    al.write_text(json.dumps(d, ensure_ascii=False, indent=1 if raw.startswith('{\n "') else 2) + '\n')
    print(f'{n} file(s) kept in the project\'s Drive work folder')


def ensure(p):
    from . import geo
    pdir = REPO / 'projects' / p
    meta = json.load(open(pdir / 'project.json'))
    cache = pdir / '.cache'
    (cache / 'fonts').mkdir(parents=True, exist_ok=True)
    for name, path in FONTS.items():
        _get('https://raw.githubusercontent.com/google/fonts/main/' + path, cache / 'fonts' / name)
    g = cache / 'geo'
    g.mkdir(exist_ok=True)
    pov = POV.get(meta.get('channel'))
    src = f'ne_10m_admin_0_countries_{pov}.geojson' if pov else 'ne_10m_admin_0_countries.geojson'
    _get(NE + src, g / src)
    if not (g / 'world_mar.json').exists():
        geo.build(g / src, g / 'world_mar.json', NEAR, ['Africa'])
    if not (g / 'morocco_fine.json').exists():
        geo.build(g / src, g / 'morocco_fine.json', ['MAR', 'DZA', 'ESP', 'MRT', 'PRT', 'GIB', 'TUN', 'MLI'], tol=0.004, min_area=0.001)
    textures(cache / 'tex')
    relief(cache / 'relief')
    fetched(pdir)
    from pacer import drive
    assets(pdir)
    depths(pdir)
    made(pdir)
    v = cache / 'voice'
    v.mkdir(exist_ok=True)
    for k, x in meta.get('previews', {}).items():
        if k.startswith('session_') and not (v / Path(k).name).exists():
            print('  drive', k); drive.download(x['drive_id'], str(v / Path(k).name))
    if not (REPO / 'motion' / 'node_modules').exists():
        subprocess.run(['npm', 'install', '--no-audit', '--no-fund'], cwd=REPO / 'motion', check=True)
    print('kit ready:', cache)


if __name__ == '__main__':
    import sys
    ensure(sys.argv[1])
