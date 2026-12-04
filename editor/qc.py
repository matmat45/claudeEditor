"""The check before a desk round: cheap, automatic, one picture to look at.

    python -m editor qc <video> [--spec picture/<spec>.json] [--changed 5.5-14.2,52.6-60.3] [--project <p>]

The user (2026-12-03): "checking frame by frame again and again is slow and burns quota ... the AI vision is not that
perfect, cause sometimes it get stuck, or even make a good result bad. that why the desk for, my role is to pinpoint if
anything my eyes sees feel off so it can focus on it. a pixel perfect long iterations might be more useful in reverse
engineering a look or sound in practice drills" (lesson 59). So before a round:
- the machine checks what a machine checks well: length and frame count against the spec, black or frozen stretches,
  silence gaps, loudness and peaks;
- it also lists the stock tells (`python -m editor tells`): where a default probably shows; each is fixed or justified;
- the agent looks ONCE at one contact sheet: a frame from the middle of each changed range (or twelve frames across
  the video), labelled with its time, and fixes only clear errors (a wrong word, a missing or black shot, a broken
  layout). Everything finer is the user's call on the desk; frame-exact looks are for their marks and for drills.
Prints a short report and the sheet's path; exit code 1 when a hard fault was found.
"""
import argparse, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def _ff(args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *args, '-f', 'null', '-'], capture_output=True, text=True).stderr


def _stretches(log, key):
    """(start, end) pairs from blackdetect / freezedetect / silencedetect output"""
    if key == 'black':
        return [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', log)]
    starts = [float(x) for x in re.findall(rf'{key}_start: ?([\d.]+)', log)]
    ends = [float(x) for x in re.findall(rf'{key}_end: ?([\d.]+)', log)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def check(video, spec=None, changed=None, sheet=None):
    from editor import media
    info = media.probe(video); dur = info['duration']; hard, notes = [], []
    if spec:
        sd = json.load(open(spec)).get('duration')
        if sd and abs(sd - dur) > 1.5 / info['fps']:
            hard.append(f'length {dur:.2f} s, the spec says {sd:.2f} s')
    # one decode pass for the picture, one for the sound
    log = _ff(['-i', video, '-vf', 'blackdetect=d=0.4:pix_th=0.08,freezedetect=n=0.002:d=1.5', '-an'])
    for a, b in _stretches(log, 'black'):
        if a > 0.3 and b < dur - 0.6:                       # a fade at either end is expected
            hard.append(f'black {a:.2f}-{b:.2f} s')
    for a, b in _stretches(log, 'lavfi.freezedetect.freeze'):
        b = dur if b is None else b
        if b - a >= 3:                                      # a held photo can be still; a long freeze is worth a look
            notes.append(f'still picture {a:.1f}-{b:.1f} s (a hold, or a stuck clip?)')
    if info['has_audio']:
        alog = _ff(['-i', video, '-vn', '-af', 'silencedetect=n=-50dB:d=1.2,ebur128=peak=true'])
        for a, b in _stretches(alog, 'silence'):
            b = dur if b is None else b
            if a > 0.3 and b < dur - 0.3:
                notes.append(f'silence {a:.1f}-{b:.1f} s')
        m = re.findall(r'I:\s+(-?[\d.]+) LUFS', alog); p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', alog)
        if m:
            lufs = float(m[-1]); notes.insert(0, f'loudness {lufs:.1f} LUFS' + (f', true peak {float(p[-1]):.1f} dBTP' if p else ''))
            if lufs < -24 or lufs > -11:
                hard.append(f'loudness {lufs:.1f} LUFS (the previews sit near -15)')
    else:
        hard.append('no sound track')
    tl = []                                                 # stock tells: where a default probably shows (editor/tells.py)
    try:
        from editor import tells
        for a, b in (changed and [(max(0, a - 1), b + 1) for a, b in changed]) or [(None, None)]:
            tl += tells.scan(video, a, b)
    except Exception as e:                                  # noqa: BLE001  (the screen never stops a round)
        notes.append(f'tells not run: {str(e)[:80]}')
    # the one picture to look at
    times = [(a + b) / 2 for a, b in changed] if changed else [dur * (k + 0.5) / 12 for k in range(12)]
    sheet = sheet or os.path.splitext(video)[0] + '_qc.jpg'
    _sheet(video, times, sheet, info)
    print(f'{os.path.basename(video)}: {info["w"]}x{info["h"]}, {dur:.2f} s, {info["frames"]} frames')
    for h in hard:
        print('  FAULT', h)
    for n in notes:
        print('  note ', n)
    if tl:
        print(f'  {len(tl)} stock tell(s): each is a craft decision to make or to justify (docs/direction.md), not a fault')
        from editor import tells
        tells.report(tl)
    print(f'  look once at {sheet} ({len(times)} frames: ' + ('the changed ranges' if changed else 'across the video') + ')')
    return 1 if hard else 0


def _sheet(video, times, out, info, w=480):
    from PIL import Image, ImageDraw
    import tempfile
    h = int(w * info['h'] / info['w']); cols = 3 if len(times) > 4 else 2; rows = (len(times) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w, rows * h), (12, 14, 16)); d = ImageDraw.Draw(sheet)
    with tempfile.TemporaryDirectory() as tmp:
        for k, t in enumerate(times):
            f = os.path.join(tmp, f'{k}.png')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-vf', f'scale={w}:{h}', f],
                           check=True)
            x, y = (k % cols) * w, (k // cols) * h
            sheet.paste(Image.open(f).convert('RGB'), (x, y))
            m, s = divmod(t, 60); label = f'{int(m)}:{s:05.2f}  f {int(t * info["fps"])}'
            d.rectangle([x, y, x + 8 + 7 * len(label), y + 16], fill=(0, 0, 0)); d.text((x + 4, y + 2), label, fill=(255, 255, 255))
    sheet.save(out, quality=82)


def main(argv=None):
    ap = argparse.ArgumentParser(description='the cheap check before a desk round')
    ap.add_argument('video'); ap.add_argument('--spec'); ap.add_argument('--project')
    ap.add_argument('--changed', help='time ranges that changed this round, e.g. 5.5-14.2,52.6-60.3')
    ap.add_argument('--sheet', help='where the contact sheet goes (default: beside the video)')
    a = ap.parse_args(argv)
    base = os.path.join(REPO, 'projects', a.project) if a.project else ''
    video = a.video if os.path.isabs(a.video) or not base else os.path.join(base, a.video)
    spec = a.spec and (a.spec if os.path.isabs(a.spec) or not base else os.path.join(base, a.spec))
    changed = [tuple(float(x) for x in r.split('-')) for r in a.changed.split(',')] if a.changed else None
    return check(video, spec, changed, a.sheet)


if __name__ == '__main__':
    sys.exit(main())
