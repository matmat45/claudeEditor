"""Video Review Desk rounds (the user's watching/feedback page: a claude.ai artifact with a notes database).

build_round(P, n, meta) assembles a publishable folder in projects/<p>/.cache/video_desk/:
  index.html (from review-desk/video.html), review.json, video/<track>_init.mp4 + <track>_NNN.mp4 (the preview streamed
  in 4 s segments: the desk plays at once and seeks without loading the rest; media.stream),
  thumbs/<track>.jpg (filmstrip sprite), peaks/<track>.json + _hi.json, tests/<test>_<label>.mp4 (blind options)
and keeps the round state in projects/<p>/rounds/video/desk_review.json (committed; the audio desk keeps rounds/desk_review.json). Publishing, reading notes and replying
happen with the Artifact / ArtifactData tools: docs/desks.md.

meta (projects/<p>/rounds/video/roundK.json):
  {"desk_title": "...",                          # page title (a name, e.g. "Ma-Indar Video Desk")
   "round": {"title": ..., "asks": [...], "locked": [[topic, state], ...]},
   "tracks": [{"id", "label", "short", "video": "renders/x.mp4", "made": "..."}],   # versions; first one opens.
                                                 # "made": how it was made, only for a video without a build stamp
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


ROUND_VIDEO_BYTES = 200e6     # all of a round's versions together: an artifact version holds 256 MB, the page and tests the rest


def how_made(src, tsp):
    """one plain line for the desk on how a track's video was made: from its build stamp (editor.plates writes it), or
    from the round's own `made` text. Neither: refused, so a round can never quietly show a lesser copy (lesson 56)."""
    st = src + '.build.json'
    if os.path.exists(st):
        b = json.load(open(st))
        if b.get('bytes') in (None, os.path.getsize(src)):
            w, h = b.get('size', 'x').split('x'); ran = str(b.get('ran_on', '?'))
            where = (f'a Colab {ran} GPU' if ran in ('T4', 'L4', 'A100', 'G4', 'H100')
                     else "this session's own CPU" + (ran.split("CPU", 1)[1] if ran.startswith('none:') else ''))
            return (f"Built {b.get('built', '')} from the original footage, photos and voice, at {w}×{h}"
                    + (' (a draft: full HD once the direction is approved)' if b.get('draft') else '')
                    + f", on {where}.")
    if tsp.get('made'):
        return tsp['made']
    raise SystemExit(f"{tsp['id']}: {tsp['video']} has no build stamp (or changed after it was built). Build it from "
                     "the sources (python -m editor.plates), or say in the track's \"made\" how it was made: the desk "
                     "shows it to the user. A desk copy or another compressed render is never a source (lesson 56).")


def build_round(P, n, meta):
    desk = P.cache('video_desk')
    for sub in ('video', 'thumbs', 'peaks', 'tests'):
        os.makedirs(os.path.join(desk, sub), exist_ok=True)
    html = open(os.path.join(REPO, 'review-desk', 'video.html'), encoding='utf-8').read()
    title = meta.get('desk_title') or f"{P.meta.get('title_latin', P.name)} Video Desk"
    html = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', html, count=1)
    open(os.path.join(desk, 'index.html'), 'w', encoding='utf-8').write(html)
    prev_dir = P.cache('previews')

    tracks = []; made = []
    dur_all = sum(media.probe(P.p(t['video']))['duration'] for t in meta['tracks']) or 1.0
    for tsp in meta['tracks']:
        tid = tsp['id']; src = P.p(tsp['video'])
        made.append([f"How it was made ({tsp.get('short', tid)})" if len(meta['tracks']) > 1 else 'How it was made',
                     how_made(src, tsp)])
        hgt = tsp.get('height', 480)   # 1080 when the round judges texture and grain (picture r4)
        crf = tsp.get('crf', 23)                       # in the name: a new quality is a new preview, never a stale one
        prev = os.path.join(prev_dir, f'{tid}_{hgt}p_crf{crf}.mp4')                  # the streamed preview, joined
        stj = prev + '.stream.json'; vdir = os.path.join(desk, 'video')
        fresh = os.path.exists(stj) and os.path.getmtime(stj) >= os.path.getmtime(src) and all(
            os.path.exists(os.path.join(vdir, f)) for f in [json.load(open(stj))['init']] + [x[0] for x in json.load(open(stj))['segs']])
        if fresh:
            st = json.load(open(stj))
        else:                                          # the desk streams it: playing starts at once, seeking loads only
            budget = ROUND_VIDEO_BYTES * media.probe(src)['duration'] / dur_all    # what it needs (lesson 58)
            st = media.stream(src, vdir, tid, height=hgt, crf=crf, max_bytes=budget)
            media.joined(vdir, st, prev); json.dump(st, open(stj, 'w'))
        info = media.probe(prev); src_info = media.probe(src)
        if abs(info['frames'] - src_info['frames']) > 1:
            raise RuntimeError(f"{tid}: streamed preview has {info['frames']} frames, the source {src_info['frames']}")
        size = st['bytes']; parts = [st['init']] + [x[0] for x in st['segs']]
        th = media.thumbs(prev, os.path.join(desk, 'thumbs', f'{tid}.jpg'), info)
        y, sr = media.audio_mono(prev); lo, hi = media.peaks(y, sr)
        json.dump(lo, open(os.path.join(desk, 'peaks', f'{tid}.json'), 'w'))
        json.dump(hi, open(os.path.join(desk, 'peaks', f'{tid}_hi.json'), 'w'))
        tracks.append(dict(id=tid, label=tsp['label'], short=tsp.get('short', tsp['label']),
                           fps=round(info['fps'], 6), fps_str=info['fps_str'], w=info['w'], h=info['h'],
                           duration=round(info['frames'] / info['fps'], 4), frames=info['frames'],
                           video=dict(parts=[f'video/{p}' for p in parts], bytes=size, type='video/mp4',
                                      mse=dict(mime=st['mime'], init=f"video/{st['init']}",
                                               segs=[[f'video/{x[0]}', x[1], x[2]] for x in st['segs']])),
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
    rv['round']['locked'] = [l for l in rv['round'].get('locked', []) if not str(l[0]).startswith('How it was made')] + made
    rv['tracks'] = tracks
    rv['shots'] = _load(P, meta.get('shots'))
    rv['scenes'] = _load(P, meta.get('scenes'))
    rv['words'] = _load(P, meta.get('words'))
    rv['tests'] = tests
    json.dump(rv, open(state_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.copy(state_path, os.path.join(desk, 'review.json'))
    files = sorted(os.path.relpath(os.path.join(d, f), desk) for d, _, fs in os.walk(desk) for f in fs
                   if not f.endswith('.m3u8'))             # artifacts do not serve playlists; the page needs none
    try:   # the round's number and its renders go where a later chat looks (found 2026-12-04: the counter said 9 at round 17,
        #        and no render after round 8 was in Drive although GUIDE §9 promises every version is kept)
        dk = P.meta.setdefault('desks', {}).setdefault('video', {}); dk['rounds'] = max(int(dk.get('rounds') or 0), n); P.save_meta()
        from . import storage
        for t in meta['tracks']:
            storage.keep_async(P.name, P.p(t['video']), n, t['id'])
        print(f"  each version's full-quality render is going to Drive (versions/picture_r{n}/), detached; rounds/video/kept.json says when")
    except Exception as e:                             # noqa: BLE001
        print('  (render not kept in Drive:', str(e)[:80] + '; python -m editor keep <p> <video> --round N)')
    print(f"round {n} ready in {desk}: {len(tracks)} version(s), {len(rv['shots'])} shots, {len(tests)} test(s)")
    print('publish files:', json.dumps([f for f in files if f != 'index.html']))
    return desk
