"""Sound under picture in a reference: split the opening into voice / the rest (Demucs), then measure per 0.25 s how loud
the voice and the bed are, where the bed drops out, and which transient hits in the bed land on picture cuts.

Standalone (Studio, through the bridge):  python3 refsound.py VIDEO.mp4 --study study/<id>.json --span 0-150 --out study
Needs ffmpeg, demucs (CPU is fine), numpy, soundfile. Writes study/<id>_sound.json.
"""
import argparse, json, os, subprocess, tempfile
import numpy as np


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--study'); ap.add_argument('--span', default='0-150'); ap.add_argument('--out', default='study')
    a = ap.parse_args()
    import soundfile as sf
    vid = os.path.splitext(os.path.basename(a.video))[0]
    lo, hi = (float(x) for x in a.span.split('-'))
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, f'{vid}.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(lo), '-t', str(hi - lo), '-i', a.video, '-ac', '2', '-ar', '44100', wav], check=True)
    subprocess.run(['python3', '-m', 'demucs', '--two-stems', 'vocals', '-n', 'htdemucs', '-o', tmp, wav], check=True,
                   capture_output=True)
    d = os.path.join(tmp, 'htdemucs', vid)
    voc, sr = sf.read(os.path.join(d, 'vocals.wav')); bed, _ = sf.read(os.path.join(d, 'no_vocals.wav'))
    voc, bed = voc.mean(1), bed.mean(1)
    hop = int(sr * 0.25)
    n = len(voc) // hop
    rms = lambda x: np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    v, b = db(rms(voc)), db(rms(bed))
    full = db(rms(voc + bed))
    # transient hits in the bed: 10 ms energy jumps > 9 dB over the previous 100 ms
    h2 = int(sr * 0.01); m = len(bed) // h2
    e = db(np.sqrt(np.mean(bed[:m * h2].reshape(m, h2) ** 2, axis=1)))
    prev = np.convolve(e, np.ones(10) / 10, mode='full')[:m]
    prev = np.concatenate([[e[0]] * 10, prev[:-10]])
    hits = [round(lo + i * 0.01, 2) for i in range(10, m) if e[i] - prev[i] > 9 and e[i] > -45 and (i == 10 or e[i - 1] - prev[i - 1] <= 9)]
    res = {'id': vid, 'span': [lo, hi], 'step': 0.25, 'voice_db': [round(x, 1) for x in v], 'bed_db': [round(x, 1) for x in b],
           'mix_db': [round(x, 1) for x in full], 'bed_hits': hits}
    voiced = v > -40
    res['voice_share'] = round(float(voiced.mean()), 3)
    res['bed_under_voice_db'] = round(float(np.median((b - v)[voiced])), 1) if voiced.any() else None
    res['bed_alone_db'] = round(float(np.median(b[~voiced])), 1) if (~voiced).any() else None
    res['bed_silent_share'] = round(float((b < -50).mean()), 3)
    if a.study and os.path.exists(a.study):
        cuts = [s for s, _ in json.load(open(a.study))['shots'] if lo < s < hi]
        near = [c for c in cuts if any(abs(c - h) <= 0.08 for h in hits)]
        res['cuts_in_span'] = len(cuts); res['cuts_with_bed_hit'] = len(near); res['cuts_with_hit_at'] = near
    json.dump(res, open(os.path.join(a.out, f'{vid}_sound.json'), 'w'))
    print(json.dumps({k: v for k, v in res.items() if not k.endswith('_db') or k.startswith('bed_under') or k.startswith('bed_alone')}))


if __name__ == '__main__':
    main()
