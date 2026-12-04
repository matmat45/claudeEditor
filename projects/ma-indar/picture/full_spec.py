"""Ma-Indar, the whole video: the shot list (plan_full_video.md, step 2) and the plates specs it writes (step 4).

    python projects/ma-indar/picture/full_spec.py            # writes picture/full_s2b.json ... full_s10.json
    python -m editor.plates projects/ma-indar/picture/full_s4.json --draft --gpu      # one scene
    python -m editor.join <out.mp4> <opening minute> <scene builds...>                # the whole video

One table, SHOTS: each shot starts at a time on the voice timeline and lasts until the next one. A shot names its
source by a key (FILES below); a key with no file yet becomes a placeholder plate, marked on screen as one (never a
stand-in passed off as the real thing), so the whole video can be watched before every piece is found.
Rules on record (plan_full_video.md): no counters or slide text; official clips remastered (crop, finish); credits as
quiet mono lines; place · date labels only where the picture cannot say it; one map language.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent; P = HERE.parent; C = P / '.cache'
sys.path.insert(0, str(HERE))
import stills_r8 as S  # noqa: E402

R = '.cache/research/'       # footage fetched from the Studio (research/full/*.md says what each file is)
# key: (path relative to the project, credit line or None)
FILES = {}

SCENES = [('s2b', 81.72, 133.54), ('s3', 133.54, 174.83), ('s4', 174.83, 257.31), ('s5', 257.31, 359.44),
          ('s6', 359.44, 398.04), ('s7', 398.04, 528.75), ('s8', 528.75, 581.09), ('s9', 581.09, 664.57),
          ('s10', 664.57, 681.506)]

# (at, key, from, options). options: crop scale/x/y, speed, finish preset, sound (dB or None = mute), label, why
SHOTS = []

ARCHIVE = {'preset': 'archive', 'set': {'grain': {'amount': 0}, 'vignette': {'amount': 0}, 'weave': {'amp': 0}, 'tone': {'sat': 0.82}}}
PHOTO = {'preset': 'photo', 'set': {'grain': {'amount': 0}, 'vignette': {'amount': 0}, 'tone': {'sat': 0.85}}}
NONE = {'preset': 'none'}
FINAL = {'preset': 'graphic', 'set': {'grain': {'amount': 0.045, 'size': 1.3, 'chroma': 0.15},
                                      'vignette': {'amount': 0.38, 'inner': 0.5, 'outer': 1.2},
                                      'halation': {'amount': 0.12, 'threshold': 0.72, 'radius': 0.015, 'tint': [1.0, 0.5, 0.22]}}}


def credit_text(t, a, b):
    return {'text': t, 'mono': True, 'at': a + 0.2, 'out': b - 0.2, 'size': 22, 'color': 'rgba(244,240,232,0.86)',
            'tracking': 0.12, 'rise': 0, 'shadow': True, 'left': 64, 'bottom': 50, 'align': 'left'}


def label_text(t, a, b):
    return {'text': t, 'at': a + 0.4, 'out': b - 0.3, 'size': 56, 'weight': 700, 'right': 120, 'bottom': 118,
            'align': 'right', 'shadow': 'strong', 'scrim': True}


def resolve(key):
    """a key's file: an exact path, or a pattern (glob) under the project; None when nothing matches yet"""
    if key not in FILES:
        return None, None
    pat, cred = FILES[key]
    if (P / pat).exists():
        return pat, cred
    hits = sorted(P.glob(pat))
    return (str(hits[0].relative_to(P)), cred) if hits else (None, None)


def depth_for(src):
    """the photo's depth map beside it (Depth Anything, editor/depth.py), made once"""
    f = P / src; d = f.with_name(f.stem + '_depth.png')
    if not d.exists():
        from editor.depth import depth
        depth(str(f), str(d))
    return str(d.relative_to(P))


def placeholder(key, what, dur):
    """a marked placeholder: the slate says what is missing (the desk lists them too)"""
    out = C / 'full' / f'ph_{key}.mp4'
    if out.exists():
        return out
    im = Image.new('RGB', (1920, 1080), (28, 33, 38)); d = ImageDraw.Draw(im)
    d.text((960, 500), 'PLACEHOLDER', font=S.font(S.MONO, 44), fill=(200, 190, 170), anchor='mm')
    d.text((960, 570), what[:90], font=S.font(S.MONO, 26), fill=(160, 155, 145), anchor='mm')
    png = C / 'full' / f'ph_{key}.png'; im.save(png)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', str(png), '-t', str(max(dur, 1) + 30), '-r', '25',
                    '-vf', 'scale=960:540', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(out)], check=True)
    return out


CCTV = {'preset': 'cctv', 'set': {'grain': {'amount': 0}, 'vignette': {'amount': 0}}}
NAMED = {'archive': ARCHIVE, 'photo': PHOTO, 'none': NONE, 'cctv': CCTV}


def specs():
    shots = sorted(SHOTS, key=lambda s: s[0]); missing = []
    for sh in shots:                                   # a finish may be named ('archive') or given in full
        if isinstance(sh[3].get('finish'), str):
            sh[3]['finish'] = NAMED[sh[3]['finish']]
    for name, t0, t1 in SCENES:
        mine = [s for s in shots if t0 - 1e-6 <= s[0] < t1]
        plates, texts = [], []
        for i, (at, key, frm, o) in enumerate(mine):
            end = mine[i + 1][0] if i + 1 < len(mine) else t1
            a, b = round(at - t0, 3), round(end - t0, 3)
            pl = {'id': f'{name}_{i:02d}_{key}', 'start': a, 'end': b, 'why': o.get('why', '')}
            src, cred = resolve(key)
            if src and src.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                dp = depth_for(src)
                z = o.get('zoom', [1.03, 1.09]); sh = o.get('shift', [-6 if i % 2 else 6, 2])
                pl.update(photo=src, depth=dp, parallax={'zoom': z, 'shift': sh, 'focus': 0.6, 'dof': 4, 'center': [0.5, 0.55], 'zc': [0.5, 0.55]},
                          finish=o.get('finish', PHOTO))
                if cred:
                    texts.append(credit_text(cred, a, b))
            elif src:
                pl.update(src=src, **{'from': frm})
                pl['finish'] = o.get('finish', NONE if key.startswith('made_') else PHOTO)
                if not key.startswith('made_'):
                    c = CROPS.get(key, {})
                    pl['crop'] = {'scale': o.get('scale', c.get('scale', 1.12)), 'x': o.get('x', c.get('x', 0.5)), 'y': o.get('y', c.get('y', 0.5))}
                if o.get('speed'):
                    pl['speed'] = o['speed']
                pl['sound'] = {'gain_db': o['sound'], 'lead': 0.2, 'tail': 0.4} if o.get('sound') is not None else {'mute': True}
                if cred:
                    texts.append(credit_text(cred, a, b))
            else:
                ph = placeholder(key, o.get('want', key), b - a)
                pl.update(src=str(ph.relative_to(P)), **{'from': 0}, finish=NONE, sound={'mute': True})
                missing.append((name, round(at, 1), key, o.get('want', '')))
            if o.get('label'):
                texts.append(label_text(o['label'], a, b))
            for t in o.get('texts', []):
                texts.append(dict(t, at=round(t['at'] - t0, 3), out=round(t['out'] - t0, 3)))
            plates.append(pl)
        alerts = [dict(al, at=round(al['at'] - t0, 3), out=round(al['out'] - t0, 3)) for al in ALERTS if t0 <= al['at'] < t1]
        spec = {'about': f'Ma-Indar whole video, scene {name} ({t0}-{t1} s on the voice): picture/full_spec.py, plan_full_video.md',
                't0': t0, 'duration': round(t1 - t0, 3), 'fps': 25, 'voice': '.cache/voice/voice_v9.wav', 'gpu_policy': 'draft',
                'plates': plates, 'texts': texts, 'counters': [], 'final': FINAL, 'alerts': alerts,
                'room': [{'start': 0, 'end': round(t1 - t0, 3), 'gain_db': -42}], 'sfx': [], 'lufs': -15, 'end_fade': 0.0,
                'fonts': [['Alexandria', 'fonts/Alexandria[wght].ttf', '100 900'], ['Noto Kufi Arabic', 'fonts/NotoKufiArabic[wght].ttf', '100 900']]}
        json.dump(spec, open(HERE / f'full_{name}.json', 'w'), indent=1, ensure_ascii=False)
    return missing


ALERTS = []
CROPS = {}


def desk_files():
    """the desk's shot list and words for the whole video: the opening minute's shots, then this table's"""
    shots = [dict(x) for x in json.load(open(P / 'rounds/video/shots_minute_r13.json'))]
    sh = sorted(SHOTS, key=lambda s: s[0]); end = SCENES[-1][2]
    for i, (at, key, frm, o) in enumerate(sh):
        t2 = sh[i + 1][0] if i + 1 < len(sh) else end
        src, cred = resolve(key)
        shots.append({'id': f's{len(shots) + 1:03d}', 'n': len(shots) + 1, 't': round(at, 2), 't2': round(t2, 2),
                      'label': o.get('label') or o.get('want') or key.replace('made_', 'made: ').replace('_', ' '),
                      'kind': 'made' if key.startswith('made_') else ('placeholder' if not src else 'plate'),
                      'source': cred or '', 'why': o.get('why', '')})
    json.dump(shots, open(P / 'rounds/video/shots_full.json', 'w'), indent=1, ensure_ascii=False)
    w = json.load(open(P / 'session/timeline/words.json'))['words']
    json.dump([{'w': x['word'], 't': x['out'][0], 't2': x['out'][1]} for x in w], open(P / 'rounds/video/words_full.json', 'w'),
              ensure_ascii=False)

if __name__ == '__main__':
    from full_table import FILES as F, SHOTS as SH, ALERTS as AL, CROPS as CR   # noqa: E402  (the table, apart from the machinery)
    FILES.update(F); SHOTS.extend(SH); ALERTS.extend(AL); CROPS.update(CR)
    miss = specs(); desk_files()
    print(len(SHOTS), 'shots;', len(miss), 'placeholders')
    for m in miss:
        print('  placeholder', *m)
