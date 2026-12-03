"""Video Review Desk rounds (the user's watching/feedback page: a claude.ai artifact with a notes database).

build_round(P, n, meta) assembles a publishable folder in projects/<p>/.cache/video_desk/:
  index.html (from review-desk/video.html), review.json, video/<track>.p<k>.mp4 (480p preview split in ≤ 14 MB parts),
  thumbs/<track>.jpg (filmstrip sprite), peaks/<track>.json + _hi.json, tests/<test>_<label>.mp4 (blind options)
and keeps the round state in projects/<p>/rounds/video/desk_review.json (committed; the audio desk keeps rounds/desk_review.json). Publishing, reading notes and replying
happen with the Artifact / ArtifactData tools: docs/desks.md.

meta (projects/<p>/rounds/video/roundK.json):
  {"desk_title": "...",                          # page title (a name, e.g. "Ma-Indar Video Desk")
   "round": {"title": ..., "asks": [...], "locked": [[topic, state], ...]},
   "tracks": [{"id", "label", "short", "video": "renders/x.mp4"}],   # versions; first one opens
   "shots": "renders/x.shots.json" | [...],      # [{id, n, t, t2, label, kind, source, why}] on the output timeline
   "scenes": [{n, name, t}], "words": "path to words.json" (optional, [{w, t, t2}]),
   "tests": [{"id", "question", "hint", "options": [{"label", "video"}]}]}
"""
import json, os, re, shutil
from . import REPO
from . import media


def _load(P, v):
    if isinstance(v, str):
        return json.load(open(P.p(v), encoding='utf-8'))
    return v or []


def build_round(P, n, meta):
    desk = P.cache('video_desk')
    for sub in ('video', 'thumbs', 'peaks', 'tests'):
        os.makedirs(os.path.join(desk, sub), exist_ok=True)
    html = open(os.path.join(REPO, 'review-desk', 'video.html'), encoding='utf-8').read()
    title = meta.get('desk_title') or f"{P.meta.get('title_latin', P.name)} Video Desk"
    html = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', html, count=1)
    open(os.path.join(desk, 'index.html'), 'w', encoding='utf-8').write(html)
    prev_dir = P.cache('previews')

    tracks = []
    for tsp in meta['tracks']:
        tid = tsp['id']; src = P.p(tsp['video'])
        hgt = tsp.get('height', 480)   # 1080 when the round judges texture and grain (picture r4)
        crf = tsp.get('crf', 23)                       # in the name: a new quality is a new preview, never a stale one
        prev = os.path.join(prev_dir, f'{tid}_{hgt}p_crf{crf}.mp4')
        if not os.path.exists(prev) or os.path.getmtime(prev) < os.path.getmtime(src):
            media.preview(src, prev, height=hgt, crf=crf)
        info = media.probe(prev); src_info = media.probe(src)
        parts, size = media.split(prev, os.path.join(desk, 'video'), tid)
        th = media.thumbs(prev, os.path.join(desk, 'thumbs', f'{tid}.jpg'), info)
        y, sr = media.audio_mono(prev); lo, hi = media.peaks(y, sr)
        json.dump(lo, open(os.path.join(desk, 'peaks', f'{tid}.json'), 'w'))
        json.dump(hi, open(os.path.join(desk, 'peaks', f'{tid}_hi.json'), 'w'))
        tracks.append(dict(id=tid, label=tsp['label'], short=tsp.get('short', tsp['label']),
                           fps=round(info['fps'], 6), fps_str=info['fps_str'], w=info['w'], h=info['h'],
                           duration=round(info['frames'] / info['fps'], 4), frames=info['frames'],
                           video=dict(parts=[f'video/{p}' for p in parts], bytes=size, type='video/mp4'),
                           thumbs=dict(src=f'thumbs/{tid}.jpg', **th),
                           peaks=f'peaks/{tid}.json', hi=f'peaks/{tid}_hi.json', hiRate=1000,
                           master=dict(path=tsp['video'], w=src_info['w'], h=src_info['h'], frames=src_info['frames'])))
        print(f'  {tid}: {info["w"]}x{info["h"]} {info["fps_str"]} fps, {info["frames"]} frames, '
              f'{size / 1e6:.1f} MB in {len(parts)} part(s), {th["count"]} thumbs')

    tests = []
    for t in meta.get('tests', []):
        opts = []
        for o in t['options']:
            name = f"{t['id']}_{o['label']}.mp4"; media.preview(P.p(o['video']), os.path.join(desk, 'tests', name))
            if os.path.getsize(os.path.join(desk, 'tests', name)) > 14_000_000:
                raise SystemExit(f'blind-test option {name} is over 14 MB: keep options short')
            opts.append(dict(label=o['label'], src=f'tests/{name}'))
        tests.append(dict(id=t['id'], question=t['question'], hint=t.get('hint', ''), options=opts))

    state_path = P.p('rounds', 'video', 'desk_review.json')
    rv = json.load(open(state_path, encoding='utf-8')) if os.path.exists(state_path) else {}
    rv.update(project=P.meta.get('title', P.name), projectLatin=P.meta.get('title_latin', ''))
    rv['round'] = dict(id=f'r{n}', n=n, **meta['round'])
    rv['tracks'] = tracks
    rv['shots'] = _load(P, meta.get('shots'))
    rv['scenes'] = _load(P, meta.get('scenes'))
    rv['words'] = _load(P, meta.get('words'))
    rv['tests'] = tests
    json.dump(rv, open(state_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.copy(state_path, os.path.join(desk, 'review.json'))
    files = sorted(os.path.relpath(os.path.join(d, f), desk) for d, _, fs in os.walk(desk) for f in fs)
    print(f"round {n} ready in {desk}: {len(tracks)} version(s), {len(rv['shots'])} shots, {len(tests)} test(s)")
    print('publish files:', json.dumps([f for f in files if f != 'index.html']))
    return desk
