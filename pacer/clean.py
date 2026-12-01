"""Clicks, pause cleaning and the cleaned source.

clicks(P)  -> data/clicks.json   digital clicks in quiet context (RVC output carries ~35 per 10 min: 0.5 ms spikes)
clean(P)   -> data/clean_zones.json + .cache/clean_gain.npy
prep(P)    -> .cache/source_clean.wav + data/declick.json

PAUSE CLEANER. Between two voiced stretches, everything that is not part of a word is faded to silence (the voice
chain lays one continuous room tone under the whole track later). That removes inhales, ticks, blips, RVC buzz/hum.
Two layers decide what is "part of a word":
 1. acoustic (calibrated on the user's round-5 marks):
    after the voice: events in the first 0.3 s that are consonant-like (peak > -27.5 dB, or 4-9 kHz hiss > 0.45 in any
    40 ms slice, or peak > -31 dB when the word ends in a fricative letter) or short releases after stop letters stay;
    short quiet blips are skipped; the first inhale-like event ends the protection (40 ms natural release kept).
    before the next voice: walk back over contiguous sound (crossing <= 60 ms closures next to loud blocks, cap 0.4 s);
    if that stops at real silence, protect from there (+20 ms); otherwise 180 ms (breathy/fricative first letter) or 70 ms.
 2. word guard (forced alignment, overrides 1): nothing inside an aligned word is cleaned
    reliable words (score >= 0.5): span -60 ms / +80 ms ; number wildcards and low-confidence words: voiced core +-120 ms.
Hard check: nothing louder than -27.5 dB is ever attenuated; nothing in a guarded word is touched.
"""
import re, json
import numpy as np, soundfile as sf
from .project import H
from . import script as S

FRIC_END = set('سشصزثذفحخهجظعغ')
FRIC_START = set('هحخشسصفثزجظعغ')
STOP_END = set('تطكقبدءأ')


def clicks(P):
    from scipy.signal import butter, sosfilt
    y0, sr = P.take()
    hp = sosfilt(butter(4, 4000, 'high', fs=sr, output='sos'), y0); E = np.abs(hp)
    w = int(.002 * sr); n = len(y0) // w
    blk = E[:n * w].reshape(n, w).max(1)
    lvl = np.sqrt((y0[:n * w].reshape(n, w) ** 2).mean(1))
    found = []
    for i in range(10, n - 10):
        pk = blk[i]
        if 20 * np.log10(pk + 1e-12) < -55:
            continue
        ctx = np.r_[lvl[i - 10:i - 1], lvl[i + 2:i + 11]]
        c = 20 * np.log10(np.sqrt(np.mean(ctx ** 2)) + 1e-12)
        if c > -50:
            continue
        if pk / (np.median(np.r_[blk[i - 10:i - 1], blk[i + 2:i + 11]]) + 1e-9) < 20:
            continue
        t = i * w / sr
        if not found or t - found[-1] > 0.01:
            found.append(t)
    P.save('clicks.json', [round(t, 6) for t in found])
    np.save(P.cache('clicks.npy'), np.array(found))
    return found


def _runs(n, cond):
    r = []; k = 0
    while k < n:
        if cond(k):
            m = k
            while m < n and cond(m):
                m += 1
            r.append([k, m]); k = m
        else:
            k += 1
    return r


def clean(P):
    import librosa
    y, sr = P.take(); N = len(y); hop = int(sr * H)
    db = P.db()
    Sx = np.abs(librosa.stft(y.astype(np.float32), n_fft=1024, hop_length=hop)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024)
    band = lambda a, b: Sx[(fr >= a) & (fr < b)].sum(0)
    hi_ratio = band(4000, 9000) / (band(500, 9000) + 1e-9)
    voiced = P.voiced()
    W = P.transcript_words()
    strip = lambda w: re.sub(r'[^؀-ۿ]', '', w)

    def word_before(t):
        c = [w for w in W if w[0] < t - 0.03]; return strip(c[-1][2]) if c else ''

    def word_after(t):
        c = [w for w in W if w[0] >= t - 0.15]; return strip(c[0][2]) if c else ''
    runs = []; k = 0; n = len(voiced)
    while k < n:
        if voiced[k]:
            m = k
            while m < n and (voiced[m] or (m + 8 < n and voiced[m:m + 8].any())):
                m += 1
            runs.append([k, m]); k = m
        else:
            k += 1
    zones = []
    for (a0, v_end), (v_next, _) in zip(runs[:-1], runs[1:]):
        if (v_next - v_end) * H < 0.12:
            continue
        wb = word_before(v_end * H); wa = word_after(v_next * H)
        tail_end = v_end + int(0.04 / H); kind = 'inhale/decay'; k = v_end; lim = min(v_next, v_end + int(0.30 / H))
        while k < lim:
            if db[k] <= -60:
                k += 1; continue
            m = k
            while m < v_next and db[m] > -60:
                m += 1
            seg = db[k:m]; pk = seg.max(); dur = (m - k) * H
            hiss = max([float(np.median(hi_ratio[j:j + 8])) for j in range(k, max(k + 1, m - 7)) if db[j:j + 8].mean() > -40] or [0])
            if pk > -27.5 or hiss > 0.45 or (pk > -31 and wb[-1:] in FRIC_END):
                tail_end = max(tail_end, m); kind = 'consonant'; k = m; continue
            if dur < 0.08 and wb[-1:] in STOP_END:
                tail_end = max(tail_end, m); kind = kind if kind == 'consonant' else 'release'; k = m; continue
            if dur < 0.12:
                k = m; continue
            break
        on_guard = 0.18 if (wa[:1] in FRIC_START or (wa[:1] in 'وف' and wa[1:2] in FRIC_START)) else 0.07
        if wa[:1] == 'ف':
            on_guard = 0.18
        j = v_next
        while j > v_end and (v_next - j) * H < 0.40:
            if db[j - 1] > -60:
                j -= 1; continue
            q = j
            while q > v_end and db[q - 1] <= -60 and (j - q) * H < 0.06:
                q -= 1
            if q > v_end and db[q - 1] > -60 and (j - q) * H < 0.06 and db[max(v_end, q - int(0.06 / H)):q].max() > -35:
                j = q; continue
            break
        found_silence = j > v_end and (v_next - j) * H < 0.40 and db[j - 1] <= -60
        end = j - int(0.02 / H) if found_silence else min(v_next - int(on_guard / H), j - int(0.015 / H))
        start = tail_end
        if (end - start) * H >= 0.06:
            zones.append(dict(s=round(start * H, 3), e=round(end * H, 3), kind=kind, before=wb, after=wa, guard=on_guard))
    # ---- word guard (forced alignment) ----
    A = P.load('words_aligned.json')
    prot = np.zeros(N, bool)
    for w in A:
        if w['rom'] != '*' and w['score'] >= 0.5:
            prot[max(0, int((w.get('s_ac', w['s']) - 0.06) * sr)):min(N, int((w.get('e_ac', w['e']) + 0.08) * sr))] = True
        else:
            a, b = int(w['s'] / H), int(w['e'] / H); vk = np.where(voiced[a:b])[0]
            if len(vk):
                prot[max(0, int((a + vk[0]) * H * sr - 0.12 * sr)):min(N, int((a + vk[-1] + 1) * H * sr + 0.12 * sr))] = True
    zones2 = []
    for z in zones:
        a, b = int(z['s'] * sr), int(z['e'] * sr)
        free = ~prot[a:b]; k = 0
        while k < len(free):
            if free[k]:
                m = k
                while m < len(free) and free[m]:
                    m += 1
                if (m - k) / sr >= 0.06:
                    zones2.append(dict(z, s=round((a + k) / sr, 3), e=round((a + m) / sr, 3)))
                k = m
            else:
                k += 1
    g = np.ones(N)
    for z in zones2:
        a, b = int(z['s'] * sr), int(z['e'] * sr); r = min(int(.02 * sr), (b - a) // 3)
        g[a:b] = 0; ramp = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r)); g[a:a + r] = ramp; g[b - r:b] = ramp[::-1]
    assert not np.any((g < 0.999) & prot), "cleaning touches an aligned word"
    att = np.where(g < 0.7)[0]
    loud = [f for f in np.unique(att // hop) if f < len(db) and db[f] > -27.5]
    assert not loud, f"cleaning would attenuate audio louder than -27.5 dB at {[round(f * H, 2) for f in loud[:5]]}"
    np.save(P.cache('clean_gain.npy'), g.astype(np.float32))
    P.save('clean_zones.json', zones2)
    return zones2


def prep(P):
    """de-click (clicks next to speech; the rest sit in cleaned pauses) + apply the cleaning gain"""
    from scipy.signal import butter, sosfiltfilt
    y, sr = P.take(); y = y.copy()
    g = np.load(P.cache('clean_gain.npy')).astype(np.float64)
    cl = P.load('clicks.json')
    lp = sosfiltfilt(butter(4, 2500, 'low', fs=sr, output='sos'), y)
    fixed = []
    for t in cl:
        k = int(t * sr)
        if g[max(0, k - 80):k + 80].max() < 0.05:
            continue
        w = int(0.002 * sr); seg = np.abs(y[k - w:k + w] - lp[k - w:k + w]); c = k - w + int(np.argmax(seg))
        a, b = c - int(0.002 * sr), c + int(0.002 * sr); f = int(0.001 * sr)
        mix = np.r_[np.linspace(0, 1, f), np.ones(b - a - 2 * f), np.linspace(1, 0, f)]
        y[a:b] = y[a:b] * (1 - mix) + lp[a:b] * mix; fixed.append(round(c / sr, 4))
    y = y * g
    sf.write(P.cache('source_clean.wav'), y, sr, subtype='FLOAT')
    P.save('declick.json', fixed)
    return fixed
