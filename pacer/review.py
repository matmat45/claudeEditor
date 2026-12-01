"""Review Desk rounds (the user's listening/feedback page, a claude.ai artifact with a notes database).

build_round(P, ver, n, meta) assembles a publishable folder in projects/<p>/.cache/desk/:
  index.html (copied from review-desk/audio.html), review.json, audio/voice_<ver>.mp3 (128 kbps preview),
  peaks/voice_<ver>.json (100 Hz dB peaks) and peaks/voice_<ver>_hi.json (1 ms min/max, sqrt-compressed, for deep zoom)
and keeps the round state in projects/<p>/rounds/desk_review.json (committed).
Publishing, reading notes and replying happen with the Artifact / ArtifactData tools: see .claude/skills/review-round.
"""
import base64, json, os, re, shutil, subprocess
import numpy as np, soundfile as sf
from .project import REPO
from .render import TimeMap
from . import script as S


def decisions_from_log(L):
    tm = TimeMap(L); ar = re.compile(r'[؀-ۿ]'); dec = []
    for e in L['log']:
        o = tm.src_to_out(e['at'] + 0.01); t = (o if o is not None else tm.src_to_out_near(e['at'])) - 0.01; w = e.get('where', '')
        if 'PSOLA' in e['method']:
            bid = w.split()[-1]
            dec.append(dict(id='s' + bid.replace('.', '_'), kind='stretch', t=round(t, 2), block=bid,
                            label=f"Block {bid} slowed {e['method'].split('x')[1].split()[0]}×", why=e.get('why', '')))
        elif e['method'] == 'cut':
            dec.append(dict(id='cut' + str(e['from_gap']), kind='cut', t=round(t, 2), block=None, words=None, label=w,
                            before=e['cur'], after=e['target'], why=e.get('why', ''), removed=e['removed_s']))
        else:
            kind = 'scene' if w.startswith('SCENE') else ('tighten' if e['method'] == 'tighten' else 'beat')
            did = 'd' + str(e['gap']) if 'gap' in e else 'a' + str(e['at']).replace('.', '_')
            mm = re.match(r'^(\d+\.\d+)\s+(.*)$', w)
            if mm and ar.search(mm.group(2)):
                block, words, label = mm.group(1), mm.group(2), None
            else:
                block, words, label = None, None, w.replace('SCENE', 'Scene')
            dec.append(dict(id=did, kind=kind, t=round(t, 2), block=block, words=words, label=label,
                            before=e['cur'], after=e['target'], why=e.get('why', '')))
    return sorted(dec, key=lambda d: d['t'])


def scenes_on_output(P, L):
    tm = TimeMap(L); M = P.load('map.json'); blocks = [b[0] for b in M['blocks']]; bt = M['bt']
    names = dict(S.scenes_from_md(open(P.script_path, encoding='utf-8').read()))
    out = []
    for n in sorted(names):
        t = 0.0 if n == 1 else tm.src_to_out_near(bt[blocks.index(f'{n}.1')][0] - 0.05)
        out.append(dict(n=n, name=names[n], t=round(t, 2)))
    return out


def peaks(y, sr):
    hop = sr // 100; n = len(y) // hop; pk = np.abs(y[:n * hop]).reshape(n, hop).max(1)
    lo = {"rate": 100, "data": base64.b64encode(np.clip((20 * np.log10(pk + 1e-9) + 60) / 60 * 255, 0, 255).astype(np.uint8).tobytes()).decode()}
    h = sr // 1000; m = len(y) // h; seg = y[:m * h].reshape(m, h); comp = lambda v: np.sign(v) * np.sqrt(np.abs(v))
    arr = np.empty(2 * m, np.int8)
    arr[0::2] = np.clip(np.round(comp(seg.min(1)) * 127), -127, 127); arr[1::2] = np.clip(np.round(comp(seg.max(1)) * 127), -127, 127)
    hi = {"rate": 1000, "format": "int8 min,max interleaved, sqrt-compressed", "data": base64.b64encode(arr.tobytes()).decode()}
    return lo, hi


def build_round(P, ver, n, meta):
    """meta: {label, round:{title, asks, locked}, [tracks:[{id, label, short, wav}]], [range:[start, end]], [tests:[...]]}
    Without `tracks` the round plays renders/voice_<ver>.wav. Decision markers come from renders/paced_<ver>.log.json
    (all tracks share the voice's output timeline)."""
    desk = P.cache('desk'); os.makedirs(os.path.join(desk, 'audio'), exist_ok=True); os.makedirs(os.path.join(desk, 'peaks'), exist_ok=True)
    shutil.copy(os.path.join(REPO, 'review-desk', 'audio.html'), os.path.join(desk, 'index.html'))
    specs = meta.get('tracks') or [dict(id=f'voice_{ver}', label=meta['label'], wav=f'renders/voice_{ver}.wav')]
    tracks = []
    for tsp in specs:
        wav = P.p(tsp['wav']); tid = tsp['id']
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'libmp3lame', '-b:a', tsp.get('kbps', '160k'),
                        os.path.join(desk, 'audio', f'{tid}.mp3')], check=True)
        y, sr = sf.read(wav)
        if y.ndim > 1:
            y = y.mean(1)
        lo, hi = peaks(y, sr)
        json.dump(lo, open(os.path.join(desk, 'peaks', f'{tid}.json'), 'w'))
        json.dump(hi, open(os.path.join(desk, 'peaks', f'{tid}_hi.json'), 'w'))
        tracks.append({"id": tid, "label": tsp['label'], "short": tsp.get('short', tsp['label']), "src": f"audio/{tid}.mp3",
                       "peaks": f"peaks/{tid}.json", "hi": f"peaks/{tid}_hi.json", "hiRate": 1000, "duration": round(len(y) / sr, 2)})
    L = json.load(open(P.render(f'paced_{ver}.log.json')))
    state_path = P.p('rounds', 'desk_review.json')
    rv = json.load(open(state_path, encoding='utf-8')) if os.path.exists(state_path) else \
        dict(project=P.meta.get('title', P.name), projectLatin=P.meta.get('title_latin', P.name))
    rv['round'] = dict(id=f'r{n}', n=n, **meta['round'])
    rv['tracks'] = tracks
    a, b = meta.get('range', [0, 1e9])
    rv['scenes'] = [s_ for s_ in scenes_on_output(P, L) if a <= s_['t'] <= b]
    rv['decisions'] = [d for d in decisions_from_log(L) if a <= d['t'] <= b]
    rv['tests'] = meta.get('tests', [])
    json.dump(rv, open(state_path, 'w'), ensure_ascii=False, indent=1)
    shutil.copy(state_path, os.path.join(desk, 'review.json'))
    print(f"round {n} ready in {desk}: {len(tracks)} track(s), {len(rv['decisions'])} decisions, {len(rv['tests'])} test(s)")
    return desk
