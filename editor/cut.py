"""Picture cuts: decisions (projects/<p>/picture/cut_vN.json) -> props for the motion engine -> render -> sound -> mux.

    python -m editor cut <p> --ver v1 [--scale 0.6667] [--frames 0-90] [--still 12.5,40.2]

Times in a cut are seconds or word anchors on the voice session timeline (session/timeline/words.json):
'w12' = start of word 12, 'w12e' = its end, with an optional offset ('w12e+0.3', 'w40-0.1').
A shot ends where the next one starts. Asset paths are relative to projects/<p>/.cache (the engine's public dir).
Renders are caches: projects/<p>/.cache/renders/cut_vN.mp4 (+ a log in picture/renders/cut_vN.json).
"""
import json, re, subprocess, sys, time
from pathlib import Path

import numpy as np

from . import REPO as _REPO
REPO = Path(_REPO)

ANCHOR = re.compile(r'^w(\d+)(e?)([+-]\d*\.?\d+)?$')
MOTION = REPO / 'motion'


def _words(p):
    return json.load(open(REPO / 'projects' / p / 'session' / 'timeline' / 'words.json'))['words']


def resolve(obj, words):
    """replace every word anchor string with seconds (recursively)"""
    if isinstance(obj, dict):
        return {k: resolve(v, words) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve(v, words) for v in obj]
    if isinstance(obj, str):
        m = ANCHOR.match(obj)
        if m:
            w = words[int(m.group(1))]['out']
            return round((w[1] if m.group(2) else w[0]) + float(m.group(3) or 0), 4)
    return obj


def _nat(cache, src):
    from PIL import Image
    if src.endswith(('.png', '.jpg', '.jpeg', '.webp')):
        with Image.open(cache / src) as im:
            return list(im.size)
    return None


def props(p, ver):
    pdir = REPO / 'projects' / p
    cut = json.load(open(pdir / 'picture' / f'cut_{ver}.json'))
    words = _words(p)
    r = resolve(cut, words)
    cache = pdir / '.cache'
    t0, t1 = r['range']
    shots = r['shots']
    for i, s in enumerate(shots):
        s['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else t1
        if s['end'] <= s['start']:
            raise ValueError(f"{s['id']}: ends before it starts ({s['start']} -> {s['end']})")
        if 'src' in s and s['kind'] in ('photo', 'counter'):
            s['nat'] = _nat(cache, s['src'])
        for it in s.get('items', []):
            it['nat'] = _nat(cache, it['src'])
    out = {'fps': r.get('fps', 30), 'width': 1920, 'height': 1080, 'duration': t1 - t0, 'shots': shots,
           'flashes': r.get('flashes', []), 'fadeOut': r.get('fadeOut'), 'grain': r.get('grain', 0.1)}
    return out, r


def _run(cmd, **kw):
    print('$', ' '.join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def render_video(p, ver, scale=2 / 3, frames=None, stills=None, concurrency=None):
    pdir = REPO / 'projects' / p
    pr, r = props(p, ver)
    cache = pdir / '.cache'
    (cache / 'renders').mkdir(exist_ok=True)
    pj = cache / 'renders' / f'props_{ver}.json'
    json.dump(pr, open(pj, 'w'), ensure_ascii=False)
    base = ['npx', 'remotion']
    common = ['--props', str(pj), '--public-dir', str(cache), '--browser-executable', _chromium(), '--log', 'warn']
    if stills:
        outs = []
        for t in stills:
            f = round(t * pr['fps'])
            o = cache / 'renders' / f'still_{ver}_{f:05d}.png'
            _run(base + ['still', 'src/index.ts', 'Cut', str(o), '--frame', str(f), '--scale', '0.5'] + common, cwd=MOTION)
            outs.append(o)
        return outs
    o = cache / 'renders' / f'cut_{ver}_silent.mp4'
    cmd = base + ['render', 'src/index.ts', 'Cut', str(o), '--scale', str(scale), '--codec', 'h264', '--crf', '20'] + common
    if frames:
        cmd += ['--frames', frames]
    if concurrency:
        cmd += ['--concurrency', str(concurrency)]
    t = time.time()
    _run(cmd, cwd=MOTION)
    print(f'rendered in {time.time() - t:.0f} s')
    return o, pr, r


def _chromium():
    import glob
    c = sorted(glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-*/chrome-headless-shell')) + \
        sorted(glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome'))
    return c[0] if c else ''


def _load(path, sr=48000, start=0.0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(dur)] if dur else []) + ['-i', str(path), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).copy()


def mix_audio(p, ver, r, sr=48000):
    """voice (as delivered) + the cut's clips, placed on the output timeline. Returns the wav path and a log."""
    pdir = REPO / 'projects' / p
    t0, t1 = r['range']
    n = int(round((t1 - t0) * sr))
    v = _load(pdir / r['voice']['src'], sr, t0, t1 - t0)[:n]
    out = np.zeros(n, np.float32)
    out[:len(v)] += v * 10 ** (r['audio'].get('voice_gain_db', 0) / 20)
    log = []
    for c in r['audio'].get('clips', []):
        a = _load(pdir / c['src'], sr, c.get('from', 0), c['dur'])
        L = len(a)
        env = np.ones(L, np.float32)
        fi, fo = int(c.get('fade_in', 0.01) * sr), int(c.get('fade_out', 0.05) * sr)
        if fi: env[:fi] = np.linspace(0, 1, fi)
        if fo: env[-fo:] *= np.linspace(1, 0, fo)
        a = a * env * 10 ** (c.get('gain_db', 0) / 20)
        i = int(round((c['at'] - t0) * sr))
        j = min(n, i + L)
        out[i:j] += a[:j - i]
        log.append({'what': c.get('what'), 'at': c['at'], 'dur': c['dur'], 'gain_db': c.get('gain_db', 0)})
    peak = float(np.abs(out).max())
    if peak > 0.98:
        out *= 0.98 / peak
        log.append({'limited_by_db': round(20 * np.log10(peak / 0.98), 2)})
    wav = pdir / '.cache' / 'renders' / f'cut_{ver}_mix.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-c:a', 'pcm_s24le', str(wav)],
                   input=out.astype(np.float32).tobytes(), check=True)
    return wav, log


def build(p, ver, scale=2 / 3, frames=None, concurrency=None):
    from . import kit
    kit.ensure(p)
    silent, pr, r = render_video(p, ver, scale, frames, concurrency=concurrency)
    wav, alog = mix_audio(p, ver, r)
    pdir = REPO / 'projects' / p
    final = pdir / '.cache' / 'renders' / f'cut_{ver}.mp4'
    _run(['ffmpeg', '-v', 'error', '-y', '-i', str(silent), '-i', str(wav), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', str(final)])
    (pdir / 'picture' / 'renders').mkdir(exist_ok=True)
    log = {'ver': ver, 'file': final.name, 'duration_s': pr['duration'], 'scale': scale, 'shots': [{'id': s['id'], 'kind': s['kind'], 'start': s['start'], 'end': s['end'],
           'beat': s.get('beat')} for s in pr['shots']], 'audio': alog, 'rendered': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    json.dump(log, open(pdir / 'picture' / 'renders' / f'cut_{ver}.json', 'w'), ensure_ascii=False, indent=1)
    return final


if __name__ == '__main__':
    print(json.dumps(props(sys.argv[1], sys.argv[2])[0], ensure_ascii=False)[:2000])


def check_marks(p, ver, out=None):
    """Draw every mark box of a cut on its crop (contact sheet), to verify positions before rendering."""
    from PIL import Image, ImageDraw
    pdir = REPO / 'projects' / p
    cut = json.load(open(pdir / 'picture' / f'cut_{ver}.json'))
    tiles = []
    for s in cut['shots']:
        for it in s.get('items', []):
            if not it.get('marks'):
                continue
            im = Image.open(pdir / '.cache' / it['src']).convert('RGB')
            d = ImageDraw.Draw(im)
            for m in it['marks']:
                d.rectangle(m['box'], outline=(255, 0, 0) if m['type'] == 'circle' else (0, 200, 0), width=6)
            c = im.crop(it['crop'])
            c.thumbnail((900, 600))
            ImageDraw.Draw(c).text((8, 8), f"{s['id']} {it['src']}", fill=(255, 0, 0))
            tiles.append(c)
    W = 900
    H = sum(t.height + 10 for t in tiles)
    sheet = Image.new('RGB', (W, H), 'gray')
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y)); y += t.height + 10
    out = out or pdir / '.cache' / 'renders' / f'marks_{ver}.jpg'
    sheet.save(out, quality=85)
    return out
