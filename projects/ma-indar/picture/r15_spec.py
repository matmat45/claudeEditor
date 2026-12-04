"""Ma-Indar round 15: the plates specs of scenes 2b-9 from the world renders and the made shots (r15_beats.py).

    python projects/ma-indar/picture/r15_spec.py      # writes picture/r15_<scene>.json and rounds/video/shots_r15.json

Each scene: the world render (r15_world.py → .cache/r15/world_<scene>.mp4) as plates, cut around the made shots
(full_shots.py → .cache/full/<name>.mp4) at their times; each clip window's own sound in `sounds`; the voice; room tone.
Everything is already finished in code (finish none); the spec's `final` adds the film's grain, vignette and halation once.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; P = HERE.parent; sys.path.insert(0, str(HERE))
import r15_beats as B  # noqa: E402
from full_spec import FINAL  # noqa: E402

NONE = {'preset': 'none'}
FONTS = [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900'], ['Noto Kufi Arabic', 'fonts/NotoKufiArabic[wght].ttf', '100 900']]


def spec(name):
    t0, t1 = B.SCENES[name]; plates = []; cur = t0
    made = sorted([m for m in B.MADE if t0 <= m[0] < t1])
    for m0, m1, mk in made:
        if m0 > cur + 0.01:
            plates.append({'id': f'{name}_world_{len(plates)}', 'src': f'.cache/r15/world_{name}.mp4', 'from': round(cur - t0, 3),
                           'start': round(cur - t0, 3), 'end': round(m0 - t0, 3), 'finish': NONE, 'why': 'the world (r15_world.py)'})
        plates.append({'id': f'{name}_{mk}', 'src': f'.cache/full/{mk}.mp4', 'from': 0, 'start': round(m0 - t0, 3),
                       'end': round(min(m1, t1) - t0, 3), 'finish': NONE, 'why': f'made: full_shots.py {mk}'})
        cur = min(m1, t1)
    if cur < t1 - 0.01:
        plates.append({'id': f'{name}_world_{len(plates)}', 'src': f'.cache/r15/world_{name}.mp4', 'from': round(cur - t0, 3),
                       'start': round(cur - t0, 3), 'end': round(t1 - t0, 3), 'finish': NONE, 'why': 'the world (r15_world.py)'})
    sounds = []
    for el in B.ELEMENTS:
        if el['kind'] == 'clip' and el.get('sound') is not None and t0 <= el['t0'] < t1:
            segs = el['segs']
            for i, g in enumerate(segs):
                end = segs[i + 1][0] if i + 1 < len(segs) else el['t1']
                sounds.append({'src': g[1], 'from': g[2], 'start': round(g[0] - t0, 3), 'end': round(end - t0, 3), 'gain_db': el['sound']})
    return {'about': f'Ma-Indar round 15, scene {name}: one animated world (r15_world.py, r15_beats.py); lesson 66',
            't0': t0, 'duration': round(t1 - t0, 3), 'fps': 25, 'voice': '.cache/voice/voice_v9.wav', 'gpu_policy': 'draft',
            'plates': plates, 'texts': [], 'counters': [], 'alerts': [], 'final': FINAL, 'sounds': sounds,
            'room': [{'start': 0, 'end': round(t1 - t0, 3), 'gain_db': -42}], 'sfx': [], 'lufs': -15, 'end_fade': 0.0, 'fonts': FONTS}


def desk_shots():
    """the desk's shot list: the opening minute's, then one row per beat (world moves, windows, phones, made shots)"""
    shots = [dict(x) for x in json.load(open(P / 'rounds/video/shots_minute_r13.json'))]
    rows = []
    for m0, m1, mk in B.MADE:
        rows.append((m0, m1, f'made: {mk}', 'made'))
    names = {'clip': 'footage window', 'card': 'document', 'phone': 'the phone', 'chain': 'diagram', 'menu': 'recreation', 'day': 'the day line'}
    for el in B.ELEMENTS:
        if el['kind'] in names:
            lab = el.get('label') or el.get('credit') or names[el['kind']]
            rows.append((el['t0'], el['t1'], f"{names[el['kind']]}: {lab}" if lab != names[el['kind']] else lab, el['kind']))
    for t, tt, lab, kind in sorted(rows):
        shots.append({'id': f's{len(shots) + 1:03d}', 'n': len(shots) + 1, 't': round(t, 2), 't2': round(tt, 2), 'label': lab, 'kind': kind,
                      'source': '', 'why': ''})
    shots += [s for s in json.load(open(P / 'rounds/video/shots_full.json')) if s['t'] >= 664.5]
    json.dump(shots, open(P / 'rounds/video/shots_r15.json', 'w'), indent=1, ensure_ascii=False)
    return len(shots)


def spine_report():
    """lesson 66's check: per scene, footage windows per minute and the share of time the picture explains (world, phone,
    diagrams, made shots) rather than shows footage. A scene over 3 windows a minute or under 50 % explaining is named."""
    out = []
    for n, (t0, t1) in B.SCENES.items():
        dur = t1 - t0; clips = [e for e in B.ELEMENTS if e['kind'] == 'clip' and t0 <= e['t0'] < t1]
        foot = sum(min(e['t1'], t1) - e['t0'] for e in clips); per_min = len(clips) / (dur / 60)
        flag = ' ← check' if per_min > 3 or foot / dur > 0.5 else ''
        out.append(f'{n}: {len(clips)} footage windows ({per_min:.1f}/min), {100 * (1 - foot / dur):.0f} % explaining{flag}')
    return out


if __name__ == '__main__':
    print('\n'.join(spine_report()))
    for n in B.SCENES:
        json.dump(spec(n), open(HERE / f'r15_{n}.json', 'w'), indent=1, ensure_ascii=False)
    print(len(B.SCENES), 'specs;', desk_shots(), 'desk rows')
