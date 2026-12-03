"""Ride a score's level section by section to a reference contour, then to the reference's loudness.

    python -m score.fader IN.wav SECTIONS.json REF.wav OUT.wav [--max 10] [--trim H=-2,I=-2]

Why: two palettes of one composition must be compared at the same level in every section, or the blind pick is biased
(score attempts r9: "match palettes in the music rooms too"); and the minute's mix (the picture spec's `score.gain_db`)
was set on the r7 score, whose section contour the user did not criticise. The gain moves on 0.4 s ramps centred on
the section boundaries (cuts), measured as integrated loudness (ITU-R BS.1770) per section. Runs where pyloudnorm is
(any machine with requirements.txt; the Studio does not need it).
"""
import argparse, json
import numpy as np, soundfile as sf, pyloudnorm as pyln


def section_lufs(x, sr, secs):
    meter = pyln.Meter(sr, block_size=0.4); out = []
    for _, a, b in secs:
        y = x[int(a * sr):int(b * sr)]
        out.append(meter.integrated_loudness(y) if len(y) > 0.5 * sr else np.nan)
    return np.array(out)


def ride(x, sr, secs, gains_db, ramp=0.4):
    n = len(x); t = np.arange(n) / sr; g = np.zeros(n)
    g[:] = gains_db[0]
    for k in range(1, len(secs)):
        b = secs[k][1]; u = np.clip((t - (b - ramp / 2)) / ramp, 0, 1); u = 0.5 - 0.5 * np.cos(np.pi * u)
        g += (gains_db[k] - gains_db[k - 1]) * u
    return x * (10 ** (g / 20))[:, None]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('sections'); ap.add_argument('ref'); ap.add_argument('out')
    ap.add_argument('--max', type=float, default=10.0)
    ap.add_argument('--trim', default='', help='per-section offsets from the reference contour, e.g. H=-2,I=-2')
    a = ap.parse_args()
    secs = json.load(open(a.sections)); x, sr = sf.read(a.inp); r, sr2 = sf.read(a.ref); assert sr == sr2
    li, lr = section_lufs(x, sr, secs), section_lufs(r, sr, secs)
    d = np.nan_to_num(lr - li, nan=0.0); d = np.clip(d - np.median(d), -a.max, a.max)    # the contour only
    trim = dict((k, float(v)) for k, v in (x.split('=') for x in a.trim.split(',') if x))
    d = d + np.array([trim.get(n, 0.0) for n, _, _ in secs])
    y = ride(x, sr, secs, d)
    m = pyln.Meter(sr); y *= 10 ** ((m.integrated_loudness(r) - m.integrated_loudness(y)) / 20)
    if np.abs(y).max() > 10 ** (-1 / 20):     # peaks (a drum) are limited, not the whole score turned down: equal loudness
        from .dsp import limit
        y = limit(y.T, -1.0).T
    sf.write(a.out, y.astype(np.float32), sr, subtype='FLOAT')
    lo = section_lufs(y, sr, secs)
    for (n, _, _), g, v, w in zip(secs, d, lo, lr):
        print(f'{n:3s} ride {g:+5.1f} dB   now {v:6.1f}   ref {w:6.1f} LUFS')
    print('integrated', round(m.integrated_loudness(y), 1), 'ref', round(m.integrated_loudness(r), 1), 'peak', round(20 * np.log10(np.abs(y).max()), 1))


if __name__ == '__main__':
    main()
