"""The looks catalogue: whole looks we made and the user kept, to be inspired by on request (looks/README.md).

    python -m editor.looks capture <project> --spec picture/<name>.json --name "Night alert" [--video <render>]
                                  [--words "the user's words"] [--keep] [--no-drive] [--out DIR]
    python -m editor.looks list
    python -m editor.looks show <slug>
    python -m editor.looks keep|retire <slug>
    python -m editor.looks delete <slug>      # only when the user asks: the entry goes, its Drive folder goes to the trash

capture reads the plates spec (finish, type, camera, transitions, pacing, sound) and, when there is a render, measures
the frames (a palette of 6 colours, brightness, contrast, saturation) and makes stills and a contact sheet. The card is
looks/<slug>/look.json plus look.md; the stills go to Drive Studio/looks/<slug>/ (media never in git).
"""
import argparse, datetime, json, os, re, statistics, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = os.path.join(REPO, 'looks')


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:40] or 'look'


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


def card_md(look):
    p, s = look['picture'], look['sound']
    pal = ', '.join(c['hex'] for c in (look.get('measured') or {}).get('palette', [])) or 'not measured'
    m = look.get('measured') or {}
    return f"""# {look['name']}
- status: {look['status']} · from {look['from']['project']} ({look['from'].get('spec')}, {look['from'].get('round') or 'round not given'})
- the user's words: "{look.get('words') or '—'}"

## The feel (what to keep when inspired by it)
- palette {pal}; brightness {m.get('brightness', '—')}, contrast {m.get('contrast', '—')}, saturation {m.get('saturation', '—')}
- finish: {', '.join(f'{k} ×{v}' for k, v in p['finish']['presets'].items())}; final pass {json.dumps(p['finish']['final'])[:120]}
- type: {', '.join(p['type']['fonts']) or '—'}; sizes {p['type']['sizes']}; {p['type']['per_minute']} texts a minute; aligned {', '.join(p['type']['align'])}
- camera: {len(p['camera']['pushes'])} slow pushes ({', '.join(f"{x['zoom'][0]}→{x['zoom'][1]} in {x['seconds']} s" for x in p['camera']['pushes'][:4])}); {p['camera']['photos_with_depth']} photos with depth moves
- pacing: shots {look['pacing']['shot_seconds']}, {look['pacing']['cuts_per_minute']} cuts a minute
- sound: score {json.dumps(s['score'])[:100] if s['score'] else '—'}; effects {', '.join(s['effects']) or '—'}

## Re-derive for each new topic (never paste)
the palette from the new subject's world · the type scale for its text · the camera for its beats · the pacing for its
script · the score for its emotions (looks/README.md → rules)

## When it fits / when not
(fill in when the look is kept: the topics and feelings it served, and what it would fight)
"""


def capture(project, spec_rel, name, video=None, words=None, keep=False, drive=True, out=None):
    pdir = os.path.join(REPO, 'projects', project); spec = json.load(open(os.path.join(pdir, spec_rel), encoding='utf-8'))
    slug = slugify(name); d = out or os.path.join(LOOKS, slug)
    if not out and os.path.exists(d):
        raise SystemExit(f'a look called {slug} exists: pick another name, or delete it first')
    commit = subprocess.run(['git', '-C', REPO, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    look = dict(name=name, slug=slug, status='kept' if keep else 'candidate', created=datetime.date.today().isoformat(),
                words=words, versions=[], used_in=[],
                **{'from': dict(project=project, spec=spec_rel, commit=commit, round=None)}, **from_spec(spec))
    if not video:
        base = os.path.splitext(os.path.basename(spec_rel))[0]
        for cand in (f'.cache/{base}_draft/{base}_draft.mp4', f'.cache/{base}/{base}.mp4'):
            if os.path.exists(os.path.join(pdir, cand)):
                video = os.path.join(pdir, cand); break
    media = os.path.join(out or os.path.join(LOOKS, '.cache'), slug)
    if video and os.path.exists(video):
        files, measured = stills(video, spec, media)
        look['measured'] = measured; look['stills'] = [os.path.basename(f) for f in files]
    os.makedirs(d, exist_ok=True)
    if drive and look.get('stills'):
        sys.path.insert(0, REPO)
        from pacer import drive as DR
        studio = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
        root = DR.mkdir('looks', studio); root = root if isinstance(root, str) else root['id']
        fid = DR.mkdir(slug, root); fid = fid if isinstance(fid, str) else fid['id']
        for f in look['stills'] + ['contact_sheet.jpg']:
            if os.path.exists(os.path.join(media, f)) and not DR.find(f, fid):
                DR.upload(os.path.join(media, f), fid, mime='image/jpeg')
        DR.write_doc('About this look', fid, card_md(look))
        look['drive'] = dict(folder=f'Studio/looks/{slug}', id=fid)
    json.dump(look, open(os.path.join(d, 'look.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(d, 'look.md'), 'w', encoding='utf-8').write(card_md(look))
    print(f"look '{name}' saved as {look['status']}: {os.path.relpath(d, REPO)}" + (f", stills in Drive {look['drive']['folder']}" if look.get('drive') else ''))
    return look


def all_looks():
    out = []
    for s in sorted(os.listdir(LOOKS)) if os.path.isdir(LOOKS) else []:
        f = os.path.join(LOOKS, s, 'look.json')
        if os.path.exists(f):
            out.append(json.load(open(f, encoding='utf-8')))
    return out


def set_status(slug, st):
    f = os.path.join(LOOKS, slug, 'look.json'); look = json.load(open(f, encoding='utf-8')); look['status'] = st
    json.dump(look, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(LOOKS, slug, 'look.md'), 'w', encoding='utf-8').write(card_md(look)); print(slug, '→', st)


def delete(slug):
    import shutil
    f = os.path.join(LOOKS, slug, 'look.json')
    if not os.path.exists(f):
        raise SystemExit(f'no look {slug}')
    look = json.load(open(f, encoding='utf-8'))
    if (look.get('drive') or {}).get('id'):
        sys.path.insert(0, REPO)
        from pacer import drive as DR
        DR.trash(look['drive']['id'])
    shutil.rmtree(os.path.join(LOOKS, slug)); shutil.rmtree(os.path.join(LOOKS, '.cache', slug), ignore_errors=True)
    print(f'look {slug} deleted (its Drive folder is in the trash for 30 days)')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor.looks')
    ap.add_argument('action', choices=['capture', 'list', 'show', 'keep', 'retire', 'delete']); ap.add_argument('target', nargs='?')
    ap.add_argument('--spec'); ap.add_argument('--name'); ap.add_argument('--video'); ap.add_argument('--words')
    ap.add_argument('--keep', action='store_true'); ap.add_argument('--no-drive', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args(argv)
    if a.action == 'capture':
        return capture(a.target, a.spec, a.name or a.target, a.video, a.words, a.keep, not a.no_drive, a.out)
    if a.action == 'list':
        ls = all_looks()
        return print('\n'.join(f"■ {l['slug']}  [{l['status']}]  {l['name']} — from {l['from']['project']}" + (f"  ({l['drive']['folder']})" if l.get('drive') else '') for l in ls)
                     if ls else 'no looks yet: one is saved when the user approves a video\'s look (looks/README.md)')
    if a.action == 'show':
        return print(open(os.path.join(LOOKS, a.target, 'look.md'), encoding='utf-8').read())
    if a.action in ('keep', 'retire'):
        return set_status(a.target, 'kept' if a.action == 'keep' else 'retired')
    return delete(a.target)


if __name__ == '__main__':
    main()
