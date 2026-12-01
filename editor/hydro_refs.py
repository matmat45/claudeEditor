"""Parallel Hydrogen passes over reference videos (runs on the Studio, standalone; Antigravity CLI signed in).

    python3 hydro_refs.py --refs refs --out hydro [--chunk 300] [--jobs 6] [--opening 150]

For each video: the opening (0..--opening s) gets a full shot log; the whole video, in --chunk pieces, gets a list of
moments worth studying frame by frame. Pieces are 480p H.264 with audio (Hydrogen watches and listens). Each job is one
`agy -p` with --json-schema; results land in hydro/<id>_<kind>_<start>.json with times made absolute. Jobs already done
are skipped, so the script can be re-run after a failure.
"""
import argparse, glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AGY = os.path.expanduser('~/.local/bin/agy')
MODEL = 'gemini-4-hydrogen-high'

SHOT_SCHEMA = {"type": "object", "required": ["shots"], "properties": {"shots": {"type": "array", "items": {
    "type": "object", "required": ["t", "on_screen", "kind", "camera", "audio"], "properties": {
        "t": {"type": "number", "description": "shot start, seconds from the start of THIS clip"},
        "on_screen": {"type": "string"},
        "kind": {"type": "string", "enum": ["archive_footage", "stock_footage", "drone", "news_clip", "talking_head", "presenter",
                                            "photo", "document", "map_2d", "map_3d", "globe", "motion_graphic", "explainer_animation",
                                            "3d_render", "text_card", "screen_recording", "chart", "collage", "other"]},
        "text": {"type": "string", "description": "on-screen text, verbatim"},
        "camera": {"type": "string", "description": "camera move or animation move"},
        "treatment": {"type": "string", "description": "grade, texture, frame, mask, cut-out, parallax, overlays"},
        "transition_in": {"type": "string", "description": "how this shot arrives: hard cut, whip, match cut, glitch, zoom-through..."},
        "audio": {"type": "string", "description": "voice line (verbatim), music (what it does), sound effects (what, exactly when)"},
        "cut_on": {"type": "string", "description": "what the cut lands on: a word, a beat, a sound effect, nothing"}}}}}}

MOMENT_SCHEMA = {"type": "object", "required": ["moments", "summary"], "properties": {
    "summary": {"type": "string", "description": "what this piece covers and how it is edited, 3 sentences"},
    "music": {"type": "string", "description": "music in this piece: style, when it enters, drops, changes"},
    "moments": {"type": "array", "items": {"type": "object",
                "required": ["t_start", "t_end", "category", "what", "why", "priority"], "properties": {
        "t_start": {"type": "number", "description": "seconds from the start of THIS clip"},
        "t_end": {"type": "number"},
        "category": {"type": "string", "enum": ["explainer_animation", "map", "document_or_text", "footage_treatment",
                                                "photo_treatment", "transition", "sound_design", "music_moment", "pacing_device",
                                                "hook", "data_visual", "3d", "other"]},
        "what": {"type": "string", "description": "exactly what happens on screen and in the sound"},
        "why": {"type": "string", "description": "why it explains well or feels premium/expensive"},
        "technique": {"type": "string", "description": "how it is most likely built (software, layers, moves)"},
        "priority": {"type": "integer", "description": "1 = must study frame by frame, 2 = useful, 3 = minor"}}}}}}

SHOT_PROMPT = """You are helping a documentary editor study a reference video. Do not run shell commands. Open the video file
{clip} directly with your file viewing tool: you can see the frames and hear the audio. If you cannot, say so and stop.
This clip is the OPENING of "{title}" by {channel}. Log EVERY shot in order (a new shot at every cut or every major change
inside an animation). Times are seconds from the start of this clip; be precise to 0.1 s. Quote the voice verbatim.
For audio, separate voice / music / sound effects and say exactly when sound effects hit relative to the cut."""

MOMENT_PROMPT = """You are helping a documentary editor study a reference video. Do not run shell commands. Open the video file
{clip} directly with your file viewing tool: you can see the frames and hear the audio. If you cannot, say so and stop.
This clip is minutes {m0}-{m1} of "{title}" by {channel}. The editor admires how this channel's animations explain ideas,
its pacing, how footage and images are handled, and how sound is used with picture: it feels expensive and premium.
Point out the moments in this clip worth studying frame by frame, with precise times (seconds from the start of this
clip). Be concrete (what moves where, which sound lands on which frame). Prefer fewer, better moments: at most 12."""


def sh(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True)


def cut(src, t0, dur, dst):
    if not os.path.exists(dst):
        sh('ffmpeg', '-v', 'error', '-y', '-ss', str(t0), '-t', str(dur), '-i', src, '-vf', 'scale=-2:480', '-r', '24',
           '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-crf', '28', '-c:a', 'aac', '-b:a', '96k', '-ac', '1', dst)


def job(spec):
    out = spec['out']
    if os.path.exists(out):
        return out, 'skip'
    # cut from the light copy when there is one (480p H.264 decodes ~20x faster than the 1080p AV1 originals)
    light = os.path.join(spec['light'], spec['id'] + '.mp4') if spec.get('light') else None
    cut(light if light and os.path.exists(light) else spec['src'], spec['t0'], spec['dur'], spec['clip'])
    schema = SHOT_SCHEMA if spec['kind'] == 'shots' else MOMENT_SCHEMA
    p = subprocess.run([AGY, '--model', MODEL, '-p', spec['prompt'], '--output-format', 'json', '--json-schema', json.dumps(schema),
                        '--print-timeout', '15m'], capture_output=True, text=True, cwd=os.path.dirname(spec['clip']) or '.')
    try:
        env = json.loads(p.stdout)
        data = env.get('structured_output') or json.loads(env['response'])
    except Exception:
        open(out + '.err', 'w').write(p.stdout[-5000:] + '\n---\n' + p.stderr[-5000:])
        return out, 'error'
    t0 = spec['t0']
    for s in data.get('shots', []):
        s['t'] = round(s['t'] + t0, 2)
    for m in data.get('moments', []):
        m['t_start'] = round(m['t_start'] + t0, 2); m['t_end'] = round(m['t_end'] + t0, 2)
    data.update({'id': spec['id'], 'kind': spec['kind'], 't0': t0, 'dur': spec['dur'], 'model': MODEL,
                 'usage': env.get('usage'), 'seconds': env.get('duration_seconds')})
    json.dump(data, open(out, 'w'), ensure_ascii=False, indent=1)
    return out, 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--refs', default='refs'); ap.add_argument('--out', default='hydro'); ap.add_argument('--chunk', type=int, default=300)
    ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--opening', type=int, default=150); ap.add_argument('--only'); ap.add_argument('--light', default='refs480')
    a = ap.parse_args()
    clips = os.path.join(a.out, 'clips'); os.makedirs(clips, exist_ok=True)
    specs = []
    for src in sorted(glob.glob(os.path.join(a.refs, '*.mp4'))):
        vid = os.path.splitext(os.path.basename(src))[0]
        if a.only and vid not in a.only.split(','):
            continue
        info = json.load(open(os.path.join(a.refs, vid + '.info.json')))
        dur, title, ch = info['duration'], info['title'], info.get('channel')
        c = os.path.join(clips, f'{vid}_open.mp4')
        specs.append({'light': a.light, 'id': vid, 'kind': 'shots', 'src': src, 't0': 0, 'dur': a.opening, 'clip': os.path.abspath(c),
                      'out': os.path.join(a.out, f'{vid}_shots_0.json'),
                      'prompt': SHOT_PROMPT.format(clip=os.path.basename(c), title=title, channel=ch)})
        for t0 in range(0, int(dur), a.chunk):
            d = min(a.chunk, dur - t0)
            if d < 20:
                continue
            c = os.path.join(clips, f'{vid}_{t0}.mp4')
            specs.append({'light': a.light, 'id': vid, 'kind': 'moments', 'src': src, 't0': t0, 'dur': d, 'clip': os.path.abspath(c),
                          'out': os.path.join(a.out, f'{vid}_moments_{t0}.json'),
                          'prompt': MOMENT_PROMPT.format(clip=os.path.basename(c), m0=round(t0 / 60, 1), m1=round((t0 + d) / 60, 1),
                                                         title=title, channel=ch)})
    print(len(specs), 'jobs', flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for out, st in ex.map(job, specs):
            print(st, out, flush=True)
    print('HYDRO_DONE', flush=True)


if __name__ == '__main__':
    main()
