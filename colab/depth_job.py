"""Depth maps for photos (Depth Anything V2 Small, Apache-2.0) on a Colab GPU, for editor/parallax.py and the GPU depth move.

    JOBDIR/photos/*.jpg|png  ->  JOBDIR/out/<stem>_depth.png  (16-bit, larger = nearer, the model's relative inverse depth)
    JOBDIR/fetch.json (optional): [{"page": url, "pick": "regex", "out": "name"}] or [{"url": url, "out": "name"}]
      downloads into JOBDIR/out/ (for hosts the driving machine cannot reach, e.g. NASA from a Claude cloud session)
"""
import glob, json, os, re, sys, time, urllib.request
JOB = sys.argv[1]; OUT = os.path.join(JOB, 'out'); os.makedirs(OUT, exist_ok=True)
T = {}
fetch = os.path.join(JOB, 'fetch.json')
if os.path.exists(fetch):
    for f in json.load(open(fetch)):
        t = time.time(); url = f.get('url')
        if not url:
            html = urllib.request.urlopen(urllib.request.Request(f['page'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read().decode('utf8', 'ignore')
            cands = sorted(set(re.findall(r'https?://[^"\'\s>]+', html)))
            cands = [c for c in cands if re.search(f['pick'], c)]
            print('candidates', cands[:12]); url = cands[0]
        dst = os.path.join(OUT, f['out'])
        urllib.request.urlretrieve(url, dst); T['fetch_' + f['out']] = [url, os.path.getsize(dst), round(time.time() - t, 1)]
        print('fetched', url, os.path.getsize(dst))
photos = sorted(glob.glob(os.path.join(JOB, 'photos', '*')))
if photos:
    import numpy as np, torch, cv2
    from transformers import pipeline
    t = time.time()
    pipe = pipeline('depth-estimation', model='depth-anything/Depth-Anything-V2-Small-hf', device=0 if torch.cuda.is_available() else -1)
    T['model_load'] = round(time.time() - t, 1)
    from PIL import Image
    for p in photos:
        t = time.time(); im = Image.open(p).convert('RGB')
        d = pipe(im)['predicted_depth']
        d = d.squeeze().float().cpu().numpy()
        d = cv2.resize(d, im.size, interpolation=cv2.INTER_CUBIC)
        d = (d - d.min()) / max(1e-6, d.max() - d.min())
        stem = os.path.splitext(os.path.basename(p))[0]
        cv2.imwrite(os.path.join(OUT, stem + '_depth.png'), (d * 65535).astype(np.uint16))
        T[stem] = round(time.time() - t, 2); print('depth', stem, im.size)
json.dump(T, open(os.path.join(OUT, 'timing.json'), 'w')); print('JOB_DONE', T)
