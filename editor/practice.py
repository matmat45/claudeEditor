"""Practice drills: learn a technique by imitating it (practice/README.md).

    python -m editor practice new <slug> --kind transition|effect|animation|type|camera|pacing|music|sound|other
                                 --title "..." [--source URL-or-file] [--words "the user's words"] [--for <project> --at 0:42]
    python -m editor practice list
    python -m editor practice study <slug> --video FILE [--from S --to S] [--label ref]
    python -m editor practice compare <slug> --ref FILE --ours FILE [--ref-from S] [--ours-from S] [--dur S]

study   every frame (JPG, numbered), a contact sheet, curves on one time axis (motion, zoom, rotation, brightness,
        saturation, cut score, sound level, onsets) and study.json with the numbers: phases, easing, cuts, sync.
compare a side-by-side video with frame counters, both sets of curves overlaid, and compare.json: motion correlation,
        peak timing offsets in frames, brightness and sound correlation. Iterate until the numbers and your eyes agree.
Outputs go to practice/.cache/<slug>/ (media never goes into git).
"""
import argparse, datetime, json, os, subprocess, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = os.path.join(REPO, 'practice')
QUEUE = os.path.join(PR, 'queue.json')
KINDS = ['transition', 'effect', 'animation', 'type', 'camera', 'pacing', 'music', 'sound', 'other']


def _queue():
    return json.load(open(QUEUE, encoding='utf-8')) if os.path.exists(QUEUE) else []


def _save_queue(q):
    json.dump(q, open(QUEUE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def cache(slug, *p):
    d = os.path.join(PR, '.cache', slug, *p); os.makedirs(d, exist_ok=True); return d


def new(slug, kind, title, source=None, words=None, for_project=None, at=None):
    today = datetime.date.today().isoformat(); did = f'{today}_{slug}'
    d = os.path.join(PR, did)
    if os.path.exists(d):
        raise SystemExit(f'{did} exists')
    os.makedirs(d)
    open(os.path.join(d, 'brief.md'), 'w', encoding='utf-8').write(f"""# {title}
- kind: {kind}
- given: {today}{f", for {for_project} at {at}" if for_project else " (practice mode)"}
- source: {source or '(to fill: link, Drive path or inbox file)'}
- the user's words: "{words or '(verbatim)'}"

## What to reproduce
(the exact moment, in frames; what makes it work for the user)

## Done means
(the fidelity we need: timing and motion match / look match / indistinguishable in a blind pick; plus 2-3 variations)

## Brief (AGENTS.md rule 8)
feeling · the one idea · how it would sit in our channels · rules and don'ts that apply
""")
    open(os.path.join(d, 'attempts.md'), 'w', encoding='utf-8').write(f'# Attempts: {title}\n\n| # | what changed | numbers vs the reference | verdict |\n|---|---|---|---|\n')
    q = _queue(); q.append(dict(id=did, title=title, kind=kind, status='queued', given=today, source=source, words=words,
                                **({'for': {'project': for_project, 'at': at}} if for_project else {})))
    _save_queue(q); print('drill', did, '→', os.path.relpath(d, REPO))
    return did


def show():
    q = _queue()
    if not q:
        return print('no drills yet (practice/queue.json); start one with: python -m editor practice new <slug> ...')
    for x in q:
        f = x.get('for'); print(f"■ {x['id']}  [{x['kind']}, {x['status']}]  {x['title']}" + (f"  (for {f['project']} at {f.get('at')})" if f else ''))


def summary():
    q = _queue(); open_ = [x for x in q if x.get('status') not in ('done', 'parked')]
    return f"{len(open_)} drill(s) open, {len(q) - len(open_)} done/parked" if q else ''


# ---------- measuring ----------
def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                          '-show_entries', 'format=duration', '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    d = json.loads(out); s = d['streams'][0]; n, k = s['r_frame_rate'].split('/')
    return dict(w=s['width'], h=s['height'], fps=float(n) / float(k), dur=float(d['format']['duration']))


def frames(path, t0=0.0, dur=None, width=320):
    """grey + colour frames at native fps, downscaled to `width` (enough for motion curves)"""
    info = probe(path); W = width; H = int(round(info['h'] * W / info['w'] / 2) * 2)
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', path] + (['-t', str(dur)] if dur else []) + \
          ['-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return arr, info


def audio_env(path, t0, dur, fps, n):
    """sound level (dB) and onset strength per video frame; zeros when there is no audio"""
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', path] + (['-t', str(dur)] if dur else []) + \
          ['-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    y = np.frombuffer(raw, np.float32) if raw else np.zeros(1, np.float32)
    hop = 22050 / fps; lev = np.zeros(n); ons = np.zeros(n)
    for i in range(n):
        seg = y[int(i * hop):int((i + 1) * hop)]
        lev[i] = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-6) if len(seg) else -120
    ons[1:] = np.maximum(0, np.diff(lev)); return lev, ons


def curves(arr):
    import cv2
    n = len(arr); H, W = arr.shape[1:3]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = W / 2, H / 2
    rx, ry = xx - cx, yy - cy; rr = np.sqrt(rx ** 2 + ry ** 2) + 1e-3
    grey = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in arr]
    hsv = [cv2.cvtColor(f, cv2.COLOR_RGB2HSV) for f in arr]
    C = {k: np.zeros(n) for k in ('motion', 'dx', 'dy', 'zoom', 'rotation', 'luma', 'sat', 'cut')}   # + running totals below
    for i in range(n):
        C['luma'][i] = grey[i].mean() / 255; C['sat'][i] = hsv[i][..., 1].mean() / 255
        if i == 0:
            continue
        fl = cv2.calcOpticalFlowFarneback(grey[i - 1], grey[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
        fx, fy = fl[..., 0], fl[..., 1]
        C['motion'][i] = np.sqrt(fx ** 2 + fy ** 2).mean() / W * 100           # % of the width per frame
        C['dx'][i] = fx.mean() / W * 100; C['dy'][i] = fy.mean() / H * 100
        C['zoom'][i] = ((fx * rx + fy * ry) / rr).mean() / W * 100             # + expanding (push in), - contracting
        C['rotation'][i] = ((fy * rx - fx * ry) / rr).mean() / W * 100        # + clockwise on screen
        h1 = cv2.calcHist([grey[i - 1]], [0], None, [32], [0, 256]).ravel(); h2 = cv2.calcHist([grey[i]], [0], None, [32], [0, 256]).ravel()
        C['cut'][i] = 0.5 * np.abs(h1 / h1.sum() - h2 / h2.sum()).sum()     # 0 same picture .. 1 totally different
    # slow camera moves (a pull-back over seconds) are too small per frame to see: their running totals show them
    C['zoom_total'] = np.cumsum(C['zoom']); C['pan_total'] = np.cumsum(C['dx'])
    return C


def phases(motion, fps):
    """motion events: start/peak/end frames and the easing (frames from 10 % to 90 % of the peak, before and after)"""
    ev = []; thr = max(0.15, 0.25 * motion.max()) if motion.max() > 0 else 1e9; i = 0; n = len(motion)
    while i < n:
        if motion[i] >= thr:
            j = i
            while j < n and motion[j] >= thr * 0.4:
                j += 1
            s = i
            while s > 0 and motion[s - 1] > 0.1 * motion[i:j].max():
                s -= 1
            seg = motion[s:j]; pk = s + int(seg.argmax()); p = motion[pk]
            up10 = next((k for k in range(s, pk + 1) if motion[k] >= 0.1 * p), s); up90 = next((k for k in range(s, pk + 1) if motion[k] >= 0.9 * p), pk)
            dn90 = next((k for k in range(pk, j) if motion[k] <= 0.9 * p), pk); dn10 = next((k for k in range(pk, j) if motion[k] <= 0.1 * p), j - 1)
            ev.append(dict(start=s, peak=pk, end=j - 1, frames=j - s, seconds=round((j - s) / fps, 3), peak_speed=round(float(p), 3),
                           ease_in_frames=up90 - up10, ease_out_frames=dn10 - dn90,
                           shape='fast-in/slow-out' if (up90 - up10) < (dn10 - dn90) else 'slow-in/fast-out' if (up90 - up10) > (dn10 - dn90) else 'symmetric'))
            i = j
        else:
            i += 1
    return ev


def plot(C, lev, ons, fps, out_png, title, other=None):
    """stacked curves on one frame axis, drawn with OpenCV (no plotting dependency); red = ref, teal = ours"""
    import cv2
    rows = [('motion', 'motion %w/f'), ('zoom', 'zoom +in/-out'), ('zoom_total', 'zoom, running'), ('rotation', 'rotation'),
            ('dx', 'pan x'), ('pan_total', 'pan x, running'),
            ('luma', 'brightness'), ('sat', 'saturation'), ('cut', 'cut score'), ('lev', 'sound dB')]
    n = len(lev); W, ph, left, top = 1400, 110, 130, 34
    img = np.full((top + ph * len(rows) + 30, W, 3), 255, np.uint8)
    cv2.putText(img, title[:150], (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 40, 40), 1, cv2.LINE_AA)
    xs = lambda i: int(left + (W - left - 20) * i / max(1, n - 1))
    series = [(C, lev, (91, 73, 209))] + ([(other[0], other[1], (140, 121, 0))] if other else [])   # BGR: red, teal
    for r, (k, lab) in enumerate(rows):
        y0 = top + r * ph; cv2.rectangle(img, (left, y0 + 6), (W - 20, y0 + ph - 6), (235, 235, 235), 1)
        cv2.putText(img, lab, (8, y0 + ph // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (60, 60, 60), 1, cv2.LINE_AA)
        vals = [np.asarray(lv if k == 'lev' else C2[k], float)[:n] for C2, lv, _ in series]
        lo = min(v.min() for v in vals); hi = max(v.max() for v in vals); hi = hi if hi > lo else lo + 1
        cv2.putText(img, f'{hi:.2f}', (left - 52, y0 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (120, 120, 120), 1, cv2.LINE_AA)
        cv2.putText(img, f'{lo:.2f}', (left - 52, y0 + ph - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (120, 120, 120), 1, cv2.LINE_AA)
        if k == 'lev':
            for f in np.nonzero(ons > max(6, ons.max() * 0.5))[0]:
                cv2.line(img, (xs(f), y0 + 6), (xs(f), y0 + ph - 6), (73, 174, 237), 1)
        for v, (_, _, col) in zip(vals, series):
            pts = np.array([[xs(i), int(y0 + ph - 8 - (ph - 16) * (v[i] - lo) / (hi - lo))] for i in range(len(v))], np.int32)
            cv2.polylines(img, [pts], False, col, 2 if col == series[0][2] else 1, cv2.LINE_AA)
    for f in range(0, n, max(1, int(round(fps)))):                          # one tick a second, labelled in frames
        x = xs(f); cv2.line(img, (x, top + ph * len(rows)), (x, top + ph * len(rows) + 6), (90, 90, 90), 1)
        cv2.putText(img, f'f{f}', (x - 10, top + ph * len(rows) + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (90, 90, 90), 1, cv2.LINE_AA)
    cv2.imwrite(out_png, img)


def sheet(arr, out_jpg, cols=8, every=1):
    import cv2
    sel = list(range(0, len(arr), every)); H, W = arr.shape[1:3]; rows = (len(sel) + cols - 1) // cols
    img = np.full((rows * (H + 18), cols * W, 3), 20, np.uint8)
    for k, i in enumerate(sel):
        r, c = divmod(k, cols); y = r * (H + 18); img[y + 18:y + 18 + H, c * W:(c + 1) * W] = arr[i]
        cv2.putText(img, f'f{i}', (c * W + 4, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (230, 230, 230), 1, cv2.LINE_AA)
    cv2.imwrite(out_jpg, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])


def study(slug, video, t0=0.0, t1=None, label='ref'):
    import cv2
    dur = (t1 - t0) if t1 else None
    arr, info = frames(video, t0, dur, 320); fps = info['fps']; n = len(arr)
    C = curves(arr); lev, ons = audio_env(video, t0, dur, fps, n)
    d = cache(slug, 'study_' + label); fd = os.path.join(d, 'frames'); os.makedirs(fd, exist_ok=True)
    big, _ = frames(video, t0, dur, 640)
    for i, f in enumerate(big[:400]):
        cv2.imwrite(os.path.join(fd, f'f{i:04d}.jpg'), cv2.cvtColor(f, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    sheet(arr, os.path.join(d, 'sheet.jpg'), every=max(1, n // 96))
    plot(C, lev, ons, fps, os.path.join(d, 'curves.png'), f'{slug} · {label} · {os.path.basename(video)} from {t0:.2f}s')
    ev = phases(C['motion'], fps); cuts = [int(i) for i in np.nonzero(C['cut'] > 0.35)[0]]
    onsets = [int(i) for i in np.nonzero(ons > max(6, ons.max() * 0.5))[0]]
    sync = [dict(event_peak=e['peak'], nearest_onset=min(onsets, key=lambda o: abs(o - e['peak'])),
                 offset_frames=min(onsets, key=lambda o: abs(o - e['peak'])) - e['peak']) for e in ev] if onsets else []
    res = dict(video=video, from_s=t0, frames=n, fps=round(fps, 4), size=[info['w'], info['h']], motion_events=ev, cuts=cuts,
               flashes=[int(i) for i in np.nonzero(np.diff(C['luma']) > 0.12)[0] + 1], sound_onsets=onsets,
               sound_vs_motion=sync, curves={k: [round(float(v), 4) for v in C[k]] for k in C}, level_db=[round(float(v), 1) for v in lev])
    json.dump(res, open(os.path.join(d, 'study.json'), 'w'), indent=1)
    print(f'{n} frames at {fps:.3f} fps → {os.path.relpath(d, REPO)}/ (frames/, sheet.jpg, curves.png, study.json)')
    for e in ev:
        print(f"  move f{e['start']}–f{e['end']} ({e['seconds']} s), peak f{e['peak']} at {e['peak_speed']} %w/f, "
              f"ease in {e['ease_in_frames']} f / out {e['ease_out_frames']} f ({e['shape']})")
    if cuts:
        print('  cuts at frames', cuts)
    if sync:
        print('  sound vs motion (frames, + = sound after the peak):', [s['offset_frames'] for s in sync])
    return res


def compare(slug, ref, ours, ref_from=0.0, ours_from=0.0, dur=None):
    a, ia = frames(ref, ref_from, dur, 320); b, ib = frames(ours, ours_from, dur, 320)
    n = min(len(a), len(b)); a, b = a[:n], b[:n]; fps = ia['fps']
    Ca, Cb = curves(a), curves(b); la, oa = audio_env(ref, ref_from, dur, fps, n); lb, ob = audio_env(ours, ours_from, dur, ib['fps'], n)
    d = cache(slug, 'compare'); k = len([x for x in os.listdir(d) if x.startswith('compare_')]) + 1
    plot(Ca, la, oa, fps, os.path.join(d, f'compare_{k}.png'), f'{slug} · attempt {k} · ref (red) vs ours (teal)', other=(Cb, lb))
    def corr(x, y):
        return float(np.corrcoef(x, y)[0, 1]) if np.std(x) > 1e-9 and np.std(y) > 1e-9 else float('nan')
    ea, eb = phases(Ca['motion'], fps), phases(Cb['motion'], fps)
    offs = [min((e2['peak'] - e1['peak'] for e2 in eb), key=abs) for e1 in ea] if eb else []
    res = dict(attempt=k, frames=n, motion_corr=round(corr(Ca['motion'], Cb['motion']), 3), zoom_corr=round(corr(Ca['zoom'], Cb['zoom']), 3),
               luma_corr=round(corr(Ca['luma'], Cb['luma']), 3), sound_corr=round(corr(la, lb), 3),
               peak_offsets_frames=offs, ref_events=ea, ours_events=eb,
               ease_ref=[(e['ease_in_frames'], e['ease_out_frames']) for e in ea], ease_ours=[(e['ease_in_frames'], e['ease_out_frames']) for e in eb])
    json.dump(res, open(os.path.join(d, f'compare_{k}.json'), 'w'), indent=1)
    sbs = os.path.join(d, f'compare_{k}.mp4')
    flt = ('[0:v]scale=-2:540,setsar=1,drawtext=text=\'REF %{frame_num}\':x=12:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5[a];'
           '[1:v]scale=-2:540,setsar=1,drawtext=text=\'OURS %{frame_num}\':x=12:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5[b];[a][b]hstack=inputs=2[v]')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(ref_from), '-i', ref, '-ss', str(ours_from), '-i', ours]
    cmd += (['-t', str(dur)] if dur else ['-frames:v', str(n)]) + ['-filter_complex', flt, '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', sbs]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print('side-by-side not made:', r.stderr[-300:])
    print(f"attempt {k}: motion corr {res['motion_corr']}, zoom corr {res['zoom_corr']}, brightness corr {res['luma_corr']}, "
          f"sound corr {res['sound_corr']}, peak offsets {offs} frames → {os.path.relpath(d, REPO)}/compare_{k}.*")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor practice')
    ap.add_argument('action', choices=['new', 'list', 'study', 'compare']); ap.add_argument('slug', nargs='?')
    ap.add_argument('--kind', choices=KINDS, default='other'); ap.add_argument('--title'); ap.add_argument('--source'); ap.add_argument('--words')
    ap.add_argument('--for', dest='for_project'); ap.add_argument('--at')
    ap.add_argument('--video'); ap.add_argument('--from', dest='t0', type=float, default=0.0); ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--label', default='ref')
    ap.add_argument('--ref'); ap.add_argument('--ours'); ap.add_argument('--ref-from', type=float, default=0.0); ap.add_argument('--ours-from', type=float, default=0.0)
    ap.add_argument('--dur', type=float)
    a = ap.parse_args(argv)
    if a.action == 'list':
        return show()
    if not a.slug:
        raise SystemExit('which drill? (slug)')
    if a.action == 'new':
        return new(a.slug, a.kind, a.title or a.slug, a.source, a.words, a.for_project, a.at)
    if a.action == 'study':
        return study(a.slug, a.video, a.t0, a.t1, a.label)
    return compare(a.slug, a.ref, a.ours, a.ref_from, a.ours_from, a.dur)


if __name__ == '__main__':
    main()
