"""Measure a reference video: cuts, shot lengths, loudness, and contact sheets of the opening (one frame per shot).

Runs anywhere with ffmpeg and PySceneDetect (`pip install scenedetect opencv-python-headless`); on the Studio through the
bridge, standalone (no repo imports):
    python3 refstudy.py VIDEO.mp4 --out DIR [--sheet 0-150] [--threshold 27]
Writes DIR/<id>.json (shots, cut rate per 30 s, loudness per second) and DIR/<id>_sheet_NN.jpg (one cell per shot in the
--sheet window, with its start time and length printed on it; long shots get a cell every 2 s so camera moves show).
"""
import argparse, json, os, subprocess, sys


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k)


def probe(path):
    d = json.loads(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=width,height,r_frame_rate,codec_type',
                      '-of', 'json', path).stdout)
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    n, dd = v['r_frame_rate'].split('/')
    return float(d['format']['duration']), v['width'], v['height'], float(n) / float(dd)


def shots(path, threshold):
    from scenedetect import detect, ContentDetector, AdaptiveDetector
    # adaptive handles fast camera moves without false cuts; min 6 frames per shot
    sc = detect(path, AdaptiveDetector(adaptive_threshold=3.0, min_scene_len=6, min_content_val=threshold * 0.5),
                show_progress=False)
    return [(s.get_seconds(), e.get_seconds()) for s, e in sc]


def loudness(path):
    """momentary loudness (LUFS, 400 ms) sampled per second, from ffmpeg's ebur128"""
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'ebur128=framelog=verbose', '-f', 'null', '-'],
                       capture_output=True, text=True)
    out, nxt = [], 0.0
    for line in p.stderr.splitlines():
        if 'Parsed_ebur128' in line and ' t:' in line and ' M:' in line:
            try:
                t = float(line.split(' t:')[1].split()[0]); m = float(line.split(' M:')[1].split()[0])
            except (IndexError, ValueError):
                continue
            if t >= nxt:
                out.append(round(m, 1)); nxt += 1.0
    return out


def sheet(path, cells, out_prefix, cols=4, w=480):
    """cells: [(t, label)] -> tiled JPGs, 20 cells per sheet"""
    from PIL import Image, ImageDraw, ImageFont
    h = int(w * 9 / 16)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    except OSError:
        font = ImageFont.load_default()
    files, per = [], 20
    for si in range(0, len(cells), per):
        chunk = cells[si:si + per]
        rows = (len(chunk) + cols - 1) // cols
        img = Image.new('RGB', (cols * w, rows * h), (0, 0, 0))
        for i, (t, label) in enumerate(chunk):
            tmp = f'{out_prefix}_tmp.jpg'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1',
                            '-vf', f'scale={w}:{h}', '-q:v', '3', tmp], check=True)
            cell = Image.open(tmp).convert('RGB')
            d = ImageDraw.Draw(cell)
            d.rectangle([0, 0, w, 26], fill=(0, 0, 0))
            d.text((6, 3), label, fill=(255, 230, 0), font=font)
            img.paste(cell, ((i % cols) * w, (i // cols) * h))
            os.unlink(tmp)
        f = f'{out_prefix}_sheet_{si // per + 1:02d}.jpg'
        img.save(f, quality=85); files.append(f)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--out', default='study'); ap.add_argument('--sheet', default='0-150')
    ap.add_argument('--threshold', type=float, default=27); ap.add_argument('--no-loud', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    vid = os.path.splitext(os.path.basename(a.video))[0]
    dur, W, H, fps = probe(a.video)
    S = shots(a.video, a.threshold)
    lens = [e - s for s, e in S]
    per30 = [sum(1 for s, _ in S if k * 30 <= s < (k + 1) * 30) for k in range(int(dur // 30) + 1)]
    srt = sorted(lens)
    res = {'id': vid, 'duration': round(dur, 2), 'size': [W, H], 'fps': round(fps, 3), 'n_shots': len(S),
           'mean_shot': round(dur / max(len(S), 1), 2), 'median_shot': round(srt[len(srt) // 2], 2) if srt else None,
           'shots_per_30s': per30, 'shots': [[round(s, 3), round(e - s, 3)] for s, e in S]}
    if not a.no_loud:
        res['momentary_lufs_per_s'] = loudness(a.video)
    lo, hi = (float(x) for x in a.sheet.split('-'))
    cells = []
    for s, e in S:
        if e <= lo or s >= hi:
            continue
        t, k = max(s, lo) + min(0.25, (e - s) / 3), 0
        while t < min(e, hi) - 0.1:
            cells.append((t, f'{int(s // 60)}:{s % 60:05.2f}  {e - s:.1f}s' + (f'  +{k * 2}s' if k else '')))
            t += 2.0; k += 1
            if e - s < 3.0:
                break
    res['sheets'] = sheet(a.video, cells, os.path.join(a.out, vid)) if cells else []
    json.dump(res, open(os.path.join(a.out, vid + '.json'), 'w'))
    print(json.dumps({k: v for k, v in res.items() if k not in ('shots', 'momentary_lufs_per_s')}))


if __name__ == '__main__':
    main()
