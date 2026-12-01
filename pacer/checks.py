"""Verification after every render. Report these numbers to the user; never say "fine" without them."""
import json, re, subprocess
import numpy as np, soundfile as sf
from .project import H
from .render import TimeMap


def word_integrity(P, ver, removed_blocks=()):
    """Every aligned word must arrive whole: inside one copied span (sample-exact) or inside a PSOLA-stretched block,
    and untouched by cleaning. Returns counts + the exceptions (expected: alignment-edge cases in silence)."""
    A = P.load('words_aligned.json'); L = json.load(open(P.render(f'paced_{ver}.log.json')))
    E = json.load(open(P.p(L['edits']), encoding='utf-8'))
    V = L['verify']; g = np.load(P.cache('clean_gain.npy')); y, sr = P.take(); vo = P.voiced()
    stretch = set(E.get('stretch', {}))
    ok = st = 0; split = []; touched = []
    for w in A:
        if w['block'] in removed_blocks:
            continue
        s, e = w.get('s_ac', w['s']), w.get('e_ac', w['e'])
        if w['rom'] == '*' or w['score'] < 0.5:
            a, b = int(w['s'] / H), int(w['e'] / H); vk = np.where(vo[a:b])[0]
            if len(vk) == 0:
                continue
            s, e = (a + vk[0]) * H, (a + vk[-1] + 1) * H
        if g[int(s * sr):int(e * sr)].min() < 0.999:
            touched.append(w['word'])
        if w['block'] in stretch:
            st += 1; continue
        if any(x['src'] <= s and e <= x['src'] + x['dur'] for x in V):
            ok += 1
        else:
            split.append((w['block'], w['word'], round(s, 2)))
    return dict(words=ok + st + len(split), sample_exact=ok, psola=st, split=split, cleaned_into=touched)


def clicks_in(path):
    """click-like events in quiet context (stop-consonant bursts also match: check them against the take)"""
    from scipy.signal import butter, sosfilt
    y, sr = sf.read(path)
    if y.ndim > 1:
        y = y.mean(1)
    hp = sosfilt(butter(4, 4000, 'high', fs=sr, output='sos'), y); E = np.abs(hp); w = int(.002 * sr); n = len(y) // w
    blk = E[:n * w].reshape(n, w).max(1); lvl = np.sqrt((y[:n * w].reshape(n, w) ** 2).mean(1)); out = []
    for i in range(10, n - 10):
        if 20 * np.log10(blk[i] + 1e-12) < -55:
            continue
        ctx = np.r_[lvl[i - 10:i - 1], lvl[i + 2:i + 11]]
        if 20 * np.log10(np.sqrt(np.mean(ctx ** 2)) + 1e-12) > -50:
            continue
        if blk[i] / (np.median(np.r_[blk[i - 10:i - 1], blk[i + 2:i + 11]]) + 1e-9) < 20:
            continue
        t = i * w / sr
        if not out or t - out[-1] > 0.01:
            out.append(round(t, 2))
    return out


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r); pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)
    return dict(lufs=float(I[-1]) if I else None, true_peak=float(pk[-1]) if pk else None)
