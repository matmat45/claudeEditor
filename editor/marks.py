"""See what the user marked: draw each note's marks on the exact frame of the full-quality render.

Input: the notes exported from the desk (ArtifactData list → projects/<p>/rounds/video/notes_rK.json, a list of {id, data,
version}). A note can carry marks on several frames (`draws`; older notes have one `draw`). For every marked frame it writes, in projects/<p>/.cache/marks/<round>/:
  n<no>_f<frame>.png       the whole frame with the marks (as the user drew them, scaled to the render)
  n<no>_f<frame>_zoom.png  the marked region enlarged, marks drawn thin, so the detail under them stays visible
and prints each note with its marks in pixel coordinates of the render. Claude then opens the PNGs to look.
"""
import json, os
from PIL import Image, ImageDraw, ImageFont
from . import media

COL = {'red': (255, 69, 58), 'yellow': (255, 214, 10), 'cyan': (63, 208, 240), 'white': (255, 255, 255)}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def _preview(P, tid):
    """the desk's preview of a track: editor/desk.py names it {id}_{height}p_crf{crf}.mp4 (the newest one), older rounds {id}_480p.mp4"""
    import glob
    found = sorted(glob.glob(os.path.join(P.cache('previews'), f'{tid}_*p*.mp4')), key=os.path.getmtime)
    return found[-1] if found else os.path.join(P.cache('previews'), f'{tid}_480p.mp4')


def flat(doc):
    """Accept {id, data:{...}} (store export) or flat dicts."""
    if isinstance(doc, dict) and isinstance(doc.get('data'), dict):
        return {'id': doc.get('id'), **doc['data']}
    return doc


def bbox(s):
    if s['k'] in ('box', 'ellipse'):
        return s['x'], s['y'], s['x'] + s['w'], s['y'] + s['h']
    if s['k'] == 'arrow':
        return min(s['x1'], s['x2']), min(s['y1'], s['y2']), max(s['x1'], s['x2']), max(s['y1'], s['y2'])
    if s['k'] == 'pen':
        xs, ys = s['p'][0::2], s['p'][1::2]; return min(xs), min(ys), max(xs), max(ys)
    return s['x'], s['y'], s['x'], s['y']


def describe(s, W, H):
    px = lambda u, v: f'({round(u * W)}, {round(v * H)})'
    if s['k'] in ('box', 'ellipse'):
        return f"{s['c']} {'box' if s['k'] == 'box' else 'circle'} {px(s['x'], s['y'])}–{px(s['x'] + s['w'], s['y'] + s['h'])}"
    if s['k'] == 'arrow':
        return f"{s['c']} arrow from {px(s['x1'], s['y1'])} to {px(s['x2'], s['y2'])}"
    if s['k'] == 'pen':
        a, b, c, d = bbox(s); return f"{s['c']} pen stroke over {px(a, b)}–{px(c, d)} ({len(s['p']) // 2} points)"
    return f"{s['c']} pin {s.get('n', 1)} at {px(s['x'], s['y'])}"


def draw(img, shapes, region=None, thin=False):
    """Draw normalized shapes on img. region=(x0,y0,x1,y1) in normalized coords when img is a crop."""
    W, H = img.size; x0, y0, x1, y1 = region or (0, 0, 1, 1)
    P = lambda u, v: ((u - x0) / (x1 - x0) * W, (v - y0) / (y1 - y0) * H)
    base = W / (x1 - x0)
    lw = max(2, round(base * 0.0042 * (0.5 if thin else 1)))
    d = ImageDraw.Draw(img)
    for s in shapes:
        c = COL.get(s['c'], COL['red'])
        for col, w in (((0, 0, 0), lw + 3), (c, lw)):
            if s['k'] == 'box':
                a, b = P(s['x'], s['y']); e, f = P(s['x'] + s['w'], s['y'] + s['h']); d.rectangle([a, b, e, f], outline=col, width=w)
            elif s['k'] == 'ellipse':
                a, b = P(s['x'], s['y']); e, f = P(s['x'] + s['w'], s['y'] + s['h']); d.ellipse([a, b, e, f], outline=col, width=w)
            elif s['k'] == 'arrow':
                import math
                a, b = P(s['x1'], s['y1']); e, f = P(s['x2'], s['y2']); d.line([a, b, e, f], fill=col, width=w)
                ang = math.atan2(f - b, e - a); hl = max(10, lw * 4.2)
                for da in (-0.45, 0.45):
                    d.line([e, f, e - hl * math.cos(ang + da), f - hl * math.sin(ang + da)], fill=col, width=w)
            elif s['k'] == 'pen':
                pts = [P(s['p'][i], s['p'][i + 1]) for i in range(0, len(s['p']) - 1, 2)]
                if len(pts) > 1:
                    d.line(pts, fill=col, width=w, joint='curve')
        if s['k'] == 'pin':
            a, b = P(s['x'], s['y']); r = max(10, lw * 3.3)
            d.ellipse([a - r - 2, b - r - 2, a + r + 2, b + r + 2], fill=(0, 0, 0)); d.ellipse([a - r, b - r, a + r, b + r], fill=c)
            f = ImageFont.truetype(FONT, int(r * 1.2)); t = str(s.get('n', 1))
            d.text((a, b), t, fill=(17, 17, 17) if s['c'] != 'red' else (255, 255, 255), font=f, anchor='mm')
    return img


def render_marks(P, notes_path, rid=None, use='master'):
    notes = [flat(d) for d in json.load(open(P.p(notes_path), encoding='utf-8'))]
    state = json.load(open(P.p('rounds', 'video', 'desk_review.json'), encoding='utf-8'))
    rid = rid or state['round']['id']
    tracks = {t['id']: t for t in state['tracks']}
    mine = sorted([n for n in notes if n.get('round') == rid], key=lambda n: (n['t'], n.get('created', 0)))
    out = P.cache('marks', rid); infos = {}; report = []
    for no, n in enumerate(mine, 1):
        line = f"#{no} {n['t']:.3f}s f{n.get('frame')}" + (f"→{n['t2']:.3f}s f{n.get('frame2')}" if n.get('t2') is not None else '')
        line += f" [{n.get('track')}] {n.get('shotLabel') or ''} tags={n.get('tags')} text={n.get('text')!r}"
        D = [e for e in (n.get('draws') or ([n['draw']] if n.get('draw') else [])) if e and e.get('shapes')]
        if not D:
            report.append(line); continue
        tr = tracks[n['track']]
        src = P.p(tr['master']['path']) if use == 'master' and os.path.exists(P.p(tr['master']['path'])) else \
            _preview(P, tr['id'])
        info = infos.setdefault(src, media.probe(src))
        for k, d in enumerate(D, 1):
            fno = round(d['frame'] / tr['fps'] * info['fps']) if abs(info['fps'] - tr['fps']) > 1e-3 else d['frame']
            base = os.path.join(out, f'n{no}_f{d["frame"]}')
            media.frame(src, fno, base + '_clean.png', info)
            img = Image.open(base + '_clean.png').convert('RGB'); W, H = img.size
            draw(img.copy(), d['shapes']).save(base + '.png')
            bx = [bbox(s) for s in d['shapes']]
            a, b, c, e = min(v[0] for v in bx), min(v[1] for v in bx), max(v[2] for v in bx), max(v[3] for v in bx)
            pad = max(0.06, 0.3 * max(c - a, e - b)); a, b, c, e = max(0, a - pad), max(0, b - pad), min(1, c + pad), min(1, e + pad)
            crop = img.crop((round(a * W), round(b * H), round(c * W), round(e * H)))
            scale = max(1, 900 / max(1, crop.width)); crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.LANCZOS)
            draw(crop, d['shapes'], region=(a, b, c, e), thin=True).save(base + '_zoom.png')
            os.remove(base + '_clean.png')
            line += f"\n    [{k}/{len(D)}] frame {d['frame']} ({d['frame'] / tr['fps']:.3f} s) of {os.path.basename(src)} ({W}x{H}): " + '; '.join(describe(s, W, H) for s in d['shapes'])
            line += f"\n    → {base}.png  and  {base}_zoom.png"
        report.append(line)
    print('\n'.join(report) if report else f'no notes for {rid}')
    return out
