"""The looks catalogue: whole looks we made and the user kept, to be inspired by on request (looks/README.md).

    python -m editor.looks capture <project> --spec picture/<name>.json --name "Night alert" [--video <render>]
                                  [--words "the user's words"] [--keep] [--no-drive]
    python -m editor.looks use <slug> <project>       # the user asked for it as inspiration: the card, and the use logged
    python -m editor.looks update <slug> <project> --spec picture/<name>.json [--video <render>] [--words "..."]
                                  # the user approved a video made from this look and asked to carry it into the look
    python -m editor.looks history <slug>
    python -m editor.looks revert <slug> --to N        # back to version N, as a new version: nothing is lost
    python -m editor.looks list | show <slug> | keep <slug> | retire <slug>
    python -m editor.looks rename <slug> --name "New name"
    python -m editor.looks delete <slug>               # only when the user asks: the entry goes, its Drive folder to the trash
    python -m editor.looks study "Name" --source <link or file> [--words "..."]
                                  # a look learned from someone else's video (the user, 2026-12-04: "replicating and
                                  # reverse engineering an entire look from a video I like to save as look"): look.md is
                                  # filled from the study, proven on our material, kept on the user's word

A captured look is a list of versions. Each version is one approved video, measured: the plates spec (finish, type, camera,
transitions, pacing, sound) and, when there is a render, the frames (a palette of 6 colours, brightness, contrast,
saturation, stills and a contact sheet). With two versions or more, the card separates the look's **core** (what stayed
the same in every video made from it) from what **varied with the topic**: the core is what "inspired by" keeps.

The card is looks/<slug>/look.json plus look.md. In Drive, Studio/looks/<name>/ holds "About this look" and one folder
of stills per version (v1, v2 …); media never goes into git. LOOKS_DIR (environment) points the catalogue elsewhere,
for tests.
"""
import argparse, copy, datetime, json, os, re, statistics, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = os.environ.get('LOOKS_DIR') or os.path.join(REPO, 'looks')
CURRENT = ('from', 'words', 'picture', 'pacing', 'sound', 'measured', 'stills')   # top level mirrors the newest version


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40] or 'look'


def today():
    return datetime.date.today().isoformat()


def _stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]
    return dict(median=round(statistics.median(xs), 2), p10=round(q(0.1), 2), p90=round(q(0.9), 2), n=len(xs))


def from_spec(spec):
    dur = spec.get('duration') or 1
    plates = spec.get('plates', []); texts = spec.get('texts', [])
    lens = [p['end'] - p['start'] for p in plates if 'end' in p and 'start' in p]
    presets = {}
    for p in plates:
        k = (p.get('finish') or {}).get('preset', 'none'); presets[k] = presets.get(k, 0) + 1
    pushes = [dict(zoom=p['push'], seconds=round(p['end'] - p['start'], 2), track=bool(p.get('push_track'))) for p in plates if p.get('push')]
    sizes = [t.get('size') for t in texts if t.get('size')]
    return dict(
        picture=dict(
            finish=dict(presets=presets, final=spec.get('final'),
                        overrides=[(p.get('id'), (p.get('finish') or {}).get('set')) for p in plates if (p.get('finish') or {}).get('set')][:12]),
            type=dict(fonts=[f[0] for f in spec.get('fonts', [])], sizes=_stats(sizes),
                      align=sorted({t.get('align', 'right') for t in texts}), strong_shadow=sum(1 for t in texts if t.get('shadow') == 'strong'),
                      scrim=sum(1 for t in texts if t.get('scrim')), per_minute=round(len(texts) / dur * 60, 1),
                      alert_cards=len(spec.get('alerts', [])), counters=len(spec.get('counters', []))),
            camera=dict(pushes=pushes, photos_with_depth=sum(1 for p in plates if p.get('depth')), slow_motion=sum(1 for p in plates if (p.get('speed') or 1) < 1)),
            transitions=dict(fade_in=sum(1 for p in plates if p.get('fade_in')), fade_out=sum(1 for p in plates if p.get('fade_out')))),
        pacing=dict(shot_seconds=_stats(lens), cuts_per_minute=round(max(0, len(plates) - 1) / dur * 60, 1), duration_s=dur),
        sound=dict(score=spec.get('score'), beds=[(r.get('kind', 'room'), r.get('gain_db')) for r in spec.get('room', [])][:6],
                   effects=sorted({s.get('kind') for s in spec.get('sfx', [])}), duck=spec.get('duck'), music_duck=spec.get('music_duck'),
                   loudness=spec.get('lufs')))


def stills(video, spec, out_dir, n=8):
    """frames at the middle of the longest plates, a contact sheet, and the measured palette"""
    import cv2, numpy as np
    os.makedirs(out_dir, exist_ok=True)
    plates = sorted(spec.get('plates', []), key=lambda p: p['end'] - p['start'], reverse=True)[:n]
    ts = sorted((p['start'] + p['end']) / 2 for p in plates)
    files = []
    for i, t in enumerate(ts):
        f = os.path.join(out_dir, f'still_{i + 1:02d}_{t:05.1f}s.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-q:v', '2', f], check=False)
        if os.path.exists(f):
            files.append(f)
    imgs = [cv2.imread(f) for f in files]
    imgs = [i for i in imgs if i is not None]
    if not imgs:
        return files, None
    h = 270; row = [cv2.resize(i, (int(i.shape[1] * h / i.shape[0]), h)) for i in imgs]
    cols = 4; rows = [np.hstack(row[k:k + cols] + [np.zeros_like(row[0])] * (cols - len(row[k:k + cols]))) for k in range(0, len(row), cols)]
    cv2.imwrite(os.path.join(out_dir, 'contact_sheet.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    px = np.vstack([cv2.resize(i, (160, 90)).reshape(-1, 3) for i in imgs]).astype(np.float32)
    _, lab, cen = cv2.kmeans(px, 6, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lab.ravel(), minlength=6) / len(lab)
    order = np.argsort(-share)
    palette = [dict(hex='#%02x%02x%02x' % tuple(int(c) for c in cen[k][::-1]), share=round(float(share[k]), 3)) for k in order]
    hsv = np.vstack([cv2.cvtColor(cv2.resize(i, (160, 90)), cv2.COLOR_BGR2HSV).reshape(-1, 3) for i in imgs]).astype(np.float32)
    luma = hsv[:, 2] / 255
    return files, dict(palette=palette, brightness=round(float(luma.mean()), 3), contrast=round(float(luma.std()), 3),
                       saturation=round(float((hsv[:, 1] / 255).mean()), 3))


# --- comparing versions: what changed, and what stayed the same in every video (the core) ---------------------------
def _lab(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in (r, g, b)]
    x = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.9505
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.089
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def _palette_gap(a, b):
    """mean distance (CIE Lab) from each of the top colours of one palette to the nearest of the other's"""
    la, lb = [_lab(h) for h in a], [_lab(h) for h in b]
    near = lambda p, qs: min(sum((u - v) ** 2 for u, v in zip(p, q)) ** 0.5 for q in qs)
    return (sum(near(p, lb) for p in la) + sum(near(q, la) for q in lb)) / (len(la) + len(lb))


def _push(s):
    z = [p['zoom'][1] - p['zoom'][0] for p in (s.get('picture') or {}).get('camera', {}).get('pushes', []) if p.get('zoom')]
    return round(statistics.median(z), 3) if z else None


def _finish(s):
    pr = (s.get('picture') or {}).get('finish', {}).get('presets') or {}
    return max(pr, key=pr.get) if pr else None


# (label, value, how to compare, tolerance, part of the feel?) — feel dims are what "inspired by" keeps (README rule 3);
# the others are re-derived for each topic, so they are expected to move
DIMS = [
    ('brightness', lambda s: (s.get('measured') or {}).get('brightness'), 'abs', 0.06, True),
    ('contrast', lambda s: (s.get('measured') or {}).get('contrast'), 'abs', 0.04, True),
    ('saturation', lambda s: (s.get('measured') or {}).get('saturation'), 'abs', 0.06, True),
    ('main finish', _finish, 'same', None, True),
    ('texts a minute', lambda s: (s.get('picture') or {}).get('type', {}).get('per_minute'), 'abs', 1.5, True),
    ('camera push', _push, 'abs', 0.05, True),
    ('palette', lambda s: [c['hex'] for c in (s.get('measured') or {}).get('palette', [])[:3]] or None, 'palette', 28, False),
    ('fonts', lambda s: sorted((s.get('picture') or {}).get('type', {}).get('fonts') or []) or None, 'same', None, False),
    ('shot length', lambda s: ((s.get('pacing') or {}).get('shot_seconds') or {}).get('median'), 'ratio', 1.25, False),
    ('cuts a minute', lambda s: (s.get('pacing') or {}).get('cuts_per_minute'), 'ratio', 1.3, False),
]


def _fmt(label, v):
    if v is None:
        return '—'
    if label == 'palette':
        return ' '.join(v)
    if label == 'fonts':
        return ', '.join(v)
    if label == 'shot length':
        return f'{v} s'
    return str(v)


def _close(kind, tol, a, b):
    if a is None or b is None:
        return True                                    # not measured on one side: no claim either way
    if kind == 'same':
        return a == b
    if kind == 'abs':
        return abs(a - b) <= tol
    if kind == 'ratio':
        return max(a, b) / max(min(a, b), 1e-6) <= tol
    return _palette_gap(a, b) <= tol


def diff(old, new):
    """plain-words lines: what moved between two versions"""
    out = []
    for label, get, kind, tol, _ in DIMS:
        a, b = get(old), get(new)
        if a is not None and b is not None and not _close(kind, tol, a, b):
            out.append(f'{label}: {_fmt(label, a)} → {_fmt(label, b)}')
    ea, eb = set((old.get('sound') or {}).get('effects') or []), set((new.get('sound') or {}).get('effects') or [])
    if eb - ea:
        out.append('sound effects added: ' + ', '.join(sorted(eb - ea)))
    if ea - eb:
        out.append('sound effects dropped: ' + ', '.join(sorted(ea - eb)))
    if json.dumps((old.get('sound') or {}).get('score'), sort_keys=True) != json.dumps((new.get('sound') or {}).get('score'), sort_keys=True):
        out.append('score: a different cue')
    return out or ['no measurable change (the difference is in what the numbers do not see: say it in the why)']


def core(versions):
    """(the same in every video, varied with the topic): only meaningful from two different videos on"""
    vs = [v for v in versions if not v.get('reverted_to')]
    if len({json.dumps(v.get('from'), sort_keys=True) for v in vs}) < 2:
        return None, None
    same, varied = [], []
    for label, get, kind, tol, _ in DIMS:
        vals = [get(v) for v in vs if get(v) is not None]
        if len(vals) < 2:
            continue
        ok = all(_close(kind, tol, x, y) for i, x in enumerate(vals) for y in vals[i + 1:])
        (same if ok else varied).append(f"{label} ({' / '.join(_fmt(label, x) for x in vals)})")
    return same, varied


def drift(versions, new):
    """the feel dims that every version so far shared and the new one breaks"""
    vs = [v for v in versions if not v.get('reverted_to')]
    out = []
    for label, get, kind, tol, feel in DIMS:
        vals = [get(v) for v in vs if get(v) is not None]
        if feel and vals and get(new) is not None and all(_close(kind, tol, x, y) for i, x in enumerate(vals) for y in vals[i + 1:]) \
                and not all(_close(kind, tol, x, get(new)) for x in vals):
            out.append(label)
    return out


# --- the card ----------------------------------------------------------------------------------------------------------
STUDY_CARD = """# {name}
- learned from: {source} · status: {status} (study → kept on the user's word after the proof) · started {created}
- the user's words: "{words}"

Fill in from the study (`practice/README.md` → study: numbers, not adjectives), in the terms of a video's direction
(`docs/direction.md`), so "use the {name} look" can drive a whole first cut adapted to a new topic:
- **world and materials**: 
- **palette and light** (measured from frames): 
- **type** (faces, sizes, how text enters and leaves): 
- **camera and motion** (eases, speeds, how long moves last, motion blur): 
- **moves by function** (each a drill or a `craft.*` card; `editor/moves.py` for what we build): 
- **pacing** (shot lengths median / p10 / p90, cuts a minute, where it breathes): 
- **choreography** (how information arrives, holds and leaves; what the eye follows): 
- **sound** (the score's palette, the sound of the moves, the mix under the voice): 
- **signature devices** (what makes it recognisable): 
- **what it is not / where it would fight a topic**: 

## The proof
A 15-20 s piece on our own material in this look (practice desk), judged by the user: nailed / close / off.

## Drills from it
(the signature techniques, each a drill in `practice/queue.json`)

## Rights
Only the method is ours: none of the source's footage, art, music or type files enter a video (`practice/README.md` → rights).
"""


def card_md(look):
    if look.get('kind') == 'studied':
        return STUDY_CARD.format(name=look['name'], source=look['from'].get('source'), status=look['status'],
                                 created=look.get('created'), words=look.get('words') or '—')
    p, s = look['picture'], look['sound']
    m = look.get('measured') or {}
    pal = ', '.join(c['hex'] for c in m.get('palette', [])) or 'not measured'
    pushes = ', '.join(f"{x['zoom'][0]}→{x['zoom'][1]} in {x['seconds']} s" for x in p['camera']['pushes'][:4])
    same, varied = core(look.get('versions', []))
    lines = [f"# {look['name']}",
             f"- status: {look['status']} · version {look.get('version', 1)} · from {look['from']['project']} "
             f"({look['from'].get('spec')}) · updated {look.get('updated') or look.get('created')}",
             f"- the user's words: \"{look.get('words') or '—'}\"", '']
    if same is not None:
        lines += ['## The core (the same in every video made from it: what "inspired by" keeps)',
                  *(f'- {x}' for x in same or ['nothing measured stayed the same: describe the shared feel in words']),
                  '', '## Varied with the topic (re-derive these every time)', *(f'- {x}' for x in varied or ['—']), '']
    lines += ['## The current version' if same is not None else '## The feel (one video so far: the core is not separated from the topic yet)',
              f"- palette {pal}; brightness {m.get('brightness', '—')}, contrast {m.get('contrast', '—')}, saturation {m.get('saturation', '—')}",
              f"- finish: {', '.join(f'{k} ×{v}' for k, v in p['finish']['presets'].items())}; final pass {json.dumps(p['finish']['final'])[:120]}",
              f"- type: {', '.join(p['type']['fonts']) or '—'}; sizes {p['type']['sizes']}; {p['type']['per_minute']} texts a minute; aligned {', '.join(p['type']['align'])}",
              f"- camera: {len(p['camera']['pushes'])} slow pushes ({pushes}); {p['camera']['photos_with_depth']} photos with depth moves",
              f"- pacing: shots {look['pacing']['shot_seconds']}, {look['pacing']['cuts_per_minute']} cuts a minute",
              f"- sound: score {json.dumps(s['score'])[:100] if s['score'] else '—'}; effects {', '.join(s['effects']) or '—'}", '',
              '## Re-derive for each new topic (never paste)',
              "the palette from the new subject's world · the type scale for its text · the camera for its beats · the pacing for its",
              'script · the score for its emotions (looks/README.md → rules)', '',
              '## When it fits / when not', look.get('fits') or "(fill in when the look is kept: the topics and feelings it served, and what it would fight)", '',
              '## Versions']
    for v in reversed(look.get('versions', [])):
        what = f"back to v{v['reverted_to']}" if v.get('reverted_to') else ('; '.join(v.get('changes') or ['first capture']))
        lines.append(f"- v{v['v']} ({v.get('date')}, {v['from']['project']} {v['from'].get('spec')}): {what}"
                     + (f"; why: \"{v['why']}\"" if v.get('why') else ''))
    if look.get('used_in'):
        lines += ['', '## Used as inspiration in', *(f"- {u['project']} ({u['date']})" for u in look['used_in'])]
    return '\n'.join(lines) + '\n'


# --- storage -----------------------------------------------------------------------------------------------------------
def _path(slug):
    return os.path.join(LOOKS, slug, 'look.json')


def load(slug):
    f = _path(slug)
    if not os.path.exists(f):
        known = ', '.join(l['slug'] for l in all_looks()) or 'none yet'
        raise SystemExit(f'no look {slug!r} (looks: {known})')
    look = json.load(open(f, encoding='utf-8'))
    if not look.get('versions') and look.get('kind') != 'studied':   # an entry from before versions: its state is version 1
        look['versions'] = [dict(v=1, date=look.get('created'), drive_folder='', **{k: look.get(k) for k in CURRENT})]
        look['version'] = 1
    return look


def _mirror(look):
    last = look['versions'][-1]
    for k in CURRENT:
        look[k] = last.get(k)
    look['version'] = last['v']


def _save(look, drive=True):
    d = os.path.join(LOOKS, look['slug']); os.makedirs(d, exist_ok=True)
    json.dump(look, open(os.path.join(d, 'look.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    card = os.path.join(d, 'look.md')
    if look.get('kind') != 'studied' or not os.path.exists(card):   # a studied look's card is written by hand, from the study
        open(card, 'w', encoding='utf-8').write(card_md(look))
    if drive and (look.get('drive') or {}).get('id'):
        try:
            sys.path.insert(0, REPO)
            from pacer import drive as DR
            DR.write_doc('About this look', look['drive']['id'], open(card, encoding='utf-8').read())
        except Exception as e:                       # noqa: BLE001 — the repo card is the source; Drive catches up next time
            print(f'(Drive card not updated: {str(e)[:80]}; it is refreshed at the next change)')


def _media(slug, v):
    return os.path.join(LOOKS, '.cache', slug, f'v{v}')


def _find_render(pdir, spec_rel):
    base = os.path.splitext(os.path.basename(spec_rel))[0]
    for cand in (f'.cache/{base}_draft/{base}_draft.mp4', f'.cache/{base}/{base}.mp4'):
        if os.path.exists(os.path.join(pdir, cand)):
            return os.path.join(pdir, cand)


def snapshot(project, spec_rel, video=None, words=None, why=None, v=1, slug='look'):
    """one approved video, measured: the spec's look, and the frames when there is a render"""
    pdir = os.path.join(REPO, 'projects', project); spec = json.load(open(os.path.join(pdir, spec_rel), encoding='utf-8'))
    commit = subprocess.run(['git', '-C', REPO, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    snap = dict(v=v, date=today(), words=words, why=why, drive_folder=f'v{v}',
                **{'from': dict(project=project, spec=spec_rel, commit=commit)}, **from_spec(spec))
    video = video or _find_render(pdir, spec_rel)
    snap['measured'], snap['stills'] = None, []
    if video and os.path.exists(video):
        files, measured = stills(video, spec, _media(slug, v))
        snap['measured'] = measured; snap['stills'] = [os.path.basename(f) for f in files]
    return snap


def _upload(look, snap):
    """Studio/looks/<name>/v<N>/: the version's stills and contact sheet; the card at the look's top"""
    sys.path.insert(0, REPO)
    from pacer import drive as DR
    studio = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
    fid = (look.get('drive') or {}).get('id') or DR.mkdir(look['name'], DR.mkdir('looks', studio))
    look['drive'] = dict(folder=f"Studio/looks/{look['name']}", id=fid)
    if snap.get('stills'):
        vid = DR.mkdir(snap['drive_folder'], fid); media = _media(look['slug'], snap['v'])
        for f in snap['stills'] + ['contact_sheet.jpg']:
            if os.path.exists(os.path.join(media, f)) and not DR.find(f, vid):
                DR.upload(os.path.join(media, f), vid, mime='image/jpeg')


# --- actions -------------------------------------------------------------------------------------------------------------
def capture(project, spec_rel, name, video=None, words=None, keep=False, drive=True):
    slug = slugify(name)
    if os.path.exists(_path(slug)):
        raise SystemExit(f'a look called {slug} exists: carry this video into it (update {slug} …), or pick another name')
    snap = snapshot(project, spec_rel, video, words, v=1, slug=slug)
    look = dict(name=name, slug=slug, status='kept' if keep else 'candidate', created=today(), updated=today(),
                used_in=[], versions=[snap])
    _mirror(look)
    if drive:
        _upload(look, snap)
    _save(look, drive)
    print(f"look '{name}' saved as {look['status']}: {os.path.relpath(os.path.join(LOOKS, slug), REPO)}"
          + (f", stills in Drive {look['drive']['folder']}/v1" if look.get('drive') else ''))
    return look


def study(name, source, words=None):
    """a look learned from someone else's video: the card to fill from the study, the proof, then `keep`"""
    slug = slugify(name)
    if os.path.exists(_path(slug)):
        raise SystemExit(f'a look called {slug} exists')
    look = dict(name=name, slug=slug, kind='studied', status='study', created=today(), updated=today(), words=words,
                used_in=[], versions=[], drills=[], **{'from': dict(project='reference', source=source)})
    _save(look, drive=False)
    print(f"look '{name}' started as a study: {os.path.relpath(os.path.join(LOOKS, slug, 'look.md'), REPO)}\n"
          '  1. get the source and study it like a drill (python -m editor practice study …): its frames, curves and sound;\n'
          '  2. fill look.md in numbers, in the terms of a video direction; queue a drill for each signature technique;\n'
          '  3. build a 15-20 s proof on our own material (practice desk) and ask the user: nailed / close / off;\n'
          f'  4. on their yes: python -m editor.looks keep {slug}. Then "use the {name} look" drives a whole first cut.')
    return look


def use(slug, project):
    look = load(slug)
    look.setdefault('used_in', []).append(dict(project=project, date=today()))
    _save(look)
    print(card_md(look))
    print(f'→ the brief for {project} (AGENTS.md rule 8): keep the core above (or, with one version, the feel); re-derive the '
          'palette, type scale, camera, pacing and score for this topic. When the user approves the result and asks, '
          f'carry it in: python -m editor.looks update {slug} {project} --spec …')


def update(slug, project, spec_rel, video=None, words=None, why=None, drive=True):
    look = load(slug)
    v = look['versions'][-1]['v'] + 1
    snap = snapshot(project, spec_rel, video, words, why, v=v, slug=slug)
    snap['changes'] = diff(look['versions'][-1], snap)
    far = drift(look['versions'], snap)
    look['versions'].append(snap); _mirror(look); look['updated'] = today()
    if project != look['versions'][0]['from']['project'] and not any(u['project'] == project for u in look.get('used_in', [])):
        look.setdefault('used_in', []).append(dict(project=project, date=today()))   # a later round of the source is not a use
    if drive:
        try:
            _upload(look, snap)
        except Exception as e:                       # noqa: BLE001
            print(f'(Drive not updated: {str(e)[:80]})')
    _save(look, drive)
    print(f"look '{look['name']}' is now version {v}. What changed: " + '; '.join(snap['changes']))
    print(f'Earlier versions are kept: python -m editor.looks history {slug} · revert {slug} --to {v - 1}')
    if len(far) >= 3:
        print(f"Note: this moved away from what every earlier version shared ({', '.join(far)}). If the user wants both, "
              f"it may be a new look rather than a new version: say so in one line before keeping it as v{v}.")
    return look


def history(slug):
    look = load(slug)
    print(f"{look['name']} — version {look['version']} is current")
    for v in look['versions']:
        what = f"back to v{v['reverted_to']}" if v.get('reverted_to') else '; '.join(v.get('changes') or ['first capture'])
        print(f"  v{v['v']}  {v.get('date')}  {v['from']['project']} {v['from'].get('spec')}: {what}")
    same, varied = core(look['versions'])
    if same is not None:
        print('  core (the same in every video):', '; '.join(same) or '—')
        print('  varied with the topic:', '; '.join(varied) or '—')


def revert(slug, to):
    look = load(slug)
    src = next((v for v in look['versions'] if v['v'] == to), None)
    if not src:
        raise SystemExit(f'{slug} has no version {to}')
    new = copy.deepcopy(src); new.update(v=look['versions'][-1]['v'] + 1, date=today(), reverted_to=to, changes=None, why=None)
    look['versions'].append(new); _mirror(look); look['updated'] = today(); _save(look)
    print(f"look '{look['name']}' is back to version {to} (recorded as v{new['v']}; nothing was removed)")


def all_looks():
    out = []
    for s in sorted(os.listdir(LOOKS)) if os.path.isdir(LOOKS) else []:
        f = os.path.join(LOOKS, s, 'look.json')
        if os.path.exists(f):
            out.append(json.load(open(f, encoding='utf-8')))
    return out


def set_status(slug, st):
    look = load(slug); look['status'] = st; look['updated'] = today(); _save(look); print(slug, '→', st)


def rename(slug, name):
    import shutil
    look = load(slug); new = slugify(name)
    if new != slug and os.path.exists(_path(new)):
        raise SystemExit(f'a look called {new} exists')
    if (look.get('drive') or {}).get('id'):
        sys.path.insert(0, REPO)
        from pacer import drive as DR
        DR.rename(look['drive']['id'], name); look['drive']['folder'] = f'Studio/looks/{name}'
    look.setdefault('renamed', []).append(dict(date=today(), was=look['name'])); look.update(name=name, slug=new)
    if new != slug:
        shutil.move(os.path.join(LOOKS, slug), os.path.join(LOOKS, new))
        if os.path.isdir(os.path.join(LOOKS, '.cache', slug)):
            shutil.move(os.path.join(LOOKS, '.cache', slug), os.path.join(LOOKS, '.cache', new))
    _save(look); print(f'look {slug} → {new} ("{name}")')


def delete(slug):
    import shutil
    look = load(slug)
    if (look.get('drive') or {}).get('id'):
        sys.path.insert(0, REPO)
        from pacer import drive as DR
        DR.trash(look['drive']['id'])
    shutil.rmtree(os.path.join(LOOKS, slug)); shutil.rmtree(os.path.join(LOOKS, '.cache', slug), ignore_errors=True)
    print(f'look {slug} deleted' + (' (its Drive folder is in the trash for 30 days)' if (look.get('drive') or {}).get('id') else ''))


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor.looks')
    ap.add_argument('action', choices=['capture', 'study', 'use', 'update', 'history', 'revert', 'list', 'show', 'keep', 'retire', 'rename', 'delete'])
    ap.add_argument('target', nargs='?'); ap.add_argument('project', nargs='?')
    ap.add_argument('--spec'); ap.add_argument('--name'); ap.add_argument('--video'); ap.add_argument('--words'); ap.add_argument('--why')
    ap.add_argument('--to', type=int); ap.add_argument('--keep', action='store_true'); ap.add_argument('--no-drive', action='store_true')
    ap.add_argument('--source')
    a = ap.parse_args(argv)
    if a.action == 'capture':                        # capture <project> --spec … --name …
        return capture(a.target, a.spec, a.name or a.target, a.video, a.words, a.keep, not a.no_drive)
    if a.action == 'study':                          # study "Name" --source <link or file>
        return study(a.target, a.source, a.words)
    if a.action == 'use':
        return use(a.target, a.project)
    if a.action == 'update':
        return update(a.target, a.project, a.spec, a.video, a.words, a.why, not a.no_drive)
    if a.action == 'history':
        return history(a.target)
    if a.action == 'revert':
        return revert(a.target, a.to)
    if a.action == 'list':
        ls = all_looks()
        return print('\n'.join(f"■ {l['slug']}  [{l['status']}, " + (f"learned from {l['from'].get('source')}]" if l.get('kind') == 'studied'
                                 else f"v{l.get('version', 1)}]  from {l['from']['project']}") + f"  {l['name']}"
                               + (f"  ({l['drive']['folder']})" if l.get('drive') else '') for l in ls)
                     if ls else 'no looks yet: one is saved when the user approves a video\'s look (looks/README.md)')
    if a.action == 'show':
        return print(card_md(load(a.target)))
    if a.action in ('keep', 'retire'):
        return set_status(a.target, 'kept' if a.action == 'keep' else 'retired')
    if a.action == 'rename':
        return rename(a.target, a.name)
    return delete(a.target)


if __name__ == '__main__':
    main()
