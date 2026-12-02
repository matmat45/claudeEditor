"""DSP building blocks for the score (numpy/scipy, vectorised, deterministic).

All signals are float64 at SR (48 kHz). Stereo signals are arrays of shape (2, n).
"""
import numpy as np
from scipy.signal import lfilter, fftconvolve, butter, sosfilt

SR = 48000


def midi_hz(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


def t_axis(n):
    return np.arange(n) / SR


# ---------------- oscillators ----------------
def _polyblep(t, dt):
    y = np.zeros_like(t)
    a = t < dt
    x = t[a] / dt[a]; y[a] = 2 * x - x * x - 1
    b = t > 1 - dt
    x = (t[b] - 1) / dt[b]; y[b] = x * x + 2 * x + 1
    return y


def saw(freq, n, phase0=0.0):
    """band-limited sawtooth (PolyBLEP). freq: scalar or per-sample array"""
    f = np.full(n, float(freq)) if np.ndim(freq) == 0 else np.asarray(freq, float)
    dt = f / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    return 2 * ph - 1 - _polyblep(ph, dt)


def sine(freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, float), (n,)) if np.ndim(freq) == 0 else np.asarray(freq, float)
    return np.sin(2 * np.pi * (phase0 + np.cumsum(f / SR)))


def noise(n, rng):
    return rng.standard_normal(n)


def pink(n, rng):
    w = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    x = np.fft.irfft(w / np.sqrt(f), n)
    return x / (np.std(x) + 1e-12)


# ---------------- envelopes ----------------
def adsr(n, a, d, s, r, curve=3.0):
    """attack/decay/release in seconds; release happens at the end of n"""
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    ns = max(0, n - na - nd - nr)
    seg = []
    if na: seg.append((1 - np.exp(-curve * np.linspace(0, 1, na))) / (1 - np.exp(-curve)))
    if nd: seg.append(1 - (1 - s) * (1 - np.exp(-curve * np.linspace(0, 1, nd))) / (1 - np.exp(-curve)))
    seg.append(np.full(ns, s))
    if nr: seg.append(s * np.exp(-curve * np.linspace(0, 1, nr)) * (1 - np.linspace(0, 1, nr) ** 4))
    e = np.concatenate(seg) if seg else np.zeros(n)
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def lane(points, n, t0=0.0):
    """automation lane from [(t, value), ...] (absolute seconds), linear interpolation, sampled for a segment starting at t0"""
    pts = sorted(points)
    return np.interp(t0 + t_axis(n), [p[0] for p in pts], [p[1] for p in pts])


# ---------------- filters ----------------
def biquad(kind, f0, q=0.707, gain_db=0.0):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; c, s = np.cos(w), np.sin(w); al = s / (2 * q)
    if kind == 'lp':
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'hp':
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'bp':
        b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'peak':
        b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == 'lowshelf':
        sq = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + sq), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sq)]
        a = [(A + 1) + (A - 1) * c + sq, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sq]
    elif kind == 'highshelf':
        sq = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + sq), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sq)]
        a = [(A + 1) - (A - 1) * c + sq, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sq]
    else:
        raise ValueError(kind)
    return np.array(b) / a[0], np.array(a) / a[0]


def filt(x, kind, f0, q=0.707, gain_db=0.0):
    b, a = biquad(kind, f0, q, gain_db)
    return lfilter(b, a, x, axis=-1)


def tv_lowpass(x, cutoff, q=0.6, block=256):
    """time-varying 2-pole lowpass (cutoff per sample), block-wise with carried state. x: (n,) or (2, n)"""
    x2 = np.atleast_2d(x); out = np.zeros_like(x2); zi = np.zeros((x2.shape[0], 2))
    n = x2.shape[1]
    for i in range(0, n, block):
        fc = float(np.clip(cutoff[min(i + block // 2, n - 1)], 30, SR * 0.45))
        b, a = biquad('lp', fc, q)
        out[:, i:i + block], zi = lfilter(b, a, x2[:, i:i + block], axis=-1, zi=zi)
    return out if np.ndim(x) == 2 else out[0]


def sos(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=-1)


# ---------------- stereo & time effects ----------------
def pan(x, p):
    """mono -> stereo, constant power, p in [-1, 1]"""
    a = (p + 1) * np.pi / 4
    return np.vstack([x * np.cos(a), x * np.sin(a)])


def widen(st, amount=0.3):
    m = (st[0] + st[1]) / 2; s = (st[0] - st[1]) / 2 * (1 + amount)
    return np.vstack([m + s, m - s])


def chorus(x, rng, depth_ms=6.0, rate=0.25, mix=0.5):
    """stereo chorus from mono or stereo: two modulated delays with different phases"""
    x2 = np.atleast_2d(x)
    if x2.shape[0] == 1:
        x2 = np.vstack([x2, x2])
    n = x2.shape[1]; idx = np.arange(n); out = np.zeros_like(x2)
    for ch in range(2):
        ph = rng.uniform(0, 2 * np.pi)
        d = (depth_ms / 2 * (1 + np.sin(2 * np.pi * rate * idx / SR + ph)) + 8) * SR / 1000
        out[ch] = (1 - mix) * x2[ch] + mix * np.interp(idx - d, idx, x2[ch], left=0)
    return out


def pingpong(st, time_s, feedback=0.35, mix=0.25, lp=3500):
    """stereo ping-pong delay"""
    n = st.shape[1]; d = int(time_s * SR); out = st.copy()
    tapL = np.zeros(n); tapR = np.zeros(n); src = (st[0] + st[1]) / 2; g = 1.0
    for k in range(1, 8):
        g *= feedback
        sh = d * k
        if sh >= n or g < 0.01:
            break
        tgt = tapL if k % 2 else tapR
        tgt[sh:] += g * src[:n - sh]
    wet = np.vstack([tapL, tapR]); wet = sos(wet, 'low', lp, 2)
    return out + mix * wet


def reverb_ir(rng, seconds=3.2, predelay=0.02, damp_hz=4500, low_rt_mult=1.15, er=True, width=1.0):
    """stereo hall IR: decorrelated noise tails, frequency-dependent decay, early reflections"""
    n = int(seconds * SR); t = t_axis(n); irs = []
    for ch in range(2):
        nz = rng.standard_normal(n)
        lo = sos(nz, 'low', 600, 2); mid = sos(sos(nz, 'high', 600, 2), 'low', damp_hz, 2); hi = sos(nz, 'high', damp_hz, 2)
        rt = seconds * 0.8
        ir = lo * np.exp(-6.9 * t / (rt * low_rt_mult)) + mid * np.exp(-6.9 * t / rt) + 0.5 * hi * np.exp(-6.9 * t / (rt * 0.45))
        ir *= np.minimum(1, t / 0.03)  # soft onset of the tail
        if er:
            for k in range(14):
                ti = rng.uniform(0.004, 0.09); ir[int(ti * SR)] += rng.choice([-1, 1]) * 0.6 * np.exp(-ti * 18)
        ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
        irs.append(ir)
    m = max(len(i) for i in irs); ir = np.vstack([np.pad(i, (0, m - len(i))) for i in irs])
    if width < 1:
        mid = ir.mean(0); ir = mid + width * (ir - mid)
    return ir / np.sqrt(np.sum(ir ** 2) / 2)


def convolve(st, ir):
    return np.vstack([fftconvolve(st[c], ir[c])[:st.shape[1]] for c in range(2)])


# ---------------- dynamics ----------------
def envelope_db(x, win_s=0.01, hop_s=0.005):
    """RMS envelope in dB, per hop (mono mix of stereo)"""
    m = np.atleast_2d(x).mean(0); w = int(win_s * SR); h = int(hop_s * SR)
    n = len(m) // h; pad = np.pad(m, (w, w))
    e = np.array([np.sqrt(np.mean(pad[i * h + w // 2:i * h + w // 2 + w] ** 2)) for i in range(n)])
    return 20 * np.log10(e + 1e-9), h


def smooth_gain(target_db, hop, attack_s, release_s):
    """one-pole smoothing with separate attack (gain going down) and release (going up)"""
    a = np.exp(-hop / (attack_s * SR)); r = np.exp(-hop / (release_s * SR)); g = np.zeros_like(target_db); cur = 0.0
    for i, v in enumerate(target_db):
        k = a if v < cur else r
        cur = k * cur + (1 - k) * v; g[i] = cur
    return g


def apply_gain_db(x, g_db, hop):
    n = np.atleast_2d(x).shape[1]; idx = np.arange(len(g_db)) * hop + hop // 2
    g = 10 ** (np.interp(np.arange(n), idx, g_db) / 20)
    return x * g


def duck(music, voice, depth_db=6.0, thresh_db=-45, attack=0.08, release=0.6):
    """sidechain ducking of music under the voice (voice: mono at SR)"""
    v, hop = envelope_db(voice, 0.03, 0.005)
    tgt = np.where(v > thresh_db, -depth_db, 0.0)
    return apply_gain_db(music, smooth_gain(tgt, hop, attack, release), hop)


def compress(x, thresh_db=-18, ratio=2.0, attack=0.02, release=0.25, makeup_db=0.0):
    e, hop = envelope_db(x, 0.02, 0.005)
    over = np.maximum(0, e - thresh_db); tgt = -over * (1 - 1 / ratio)
    return apply_gain_db(x, smooth_gain(tgt, hop, attack, release) + makeup_db, hop)


def limit(x, ceiling_db=-1.0, lookahead_s=0.005, release_s=0.08):
    """peak limiter (4x-oversampled peak estimate is approximated by 1.12 headroom factor)"""
    st = np.atleast_2d(x); hop = int(0.001 * SR); n = st.shape[1]; nb = n // hop + 1
    pk = np.zeros(nb)
    a = np.abs(st).max(0)
    for i in range(nb):
        seg = a[i * hop:(i + 1) * hop]
        pk[i] = seg.max() if len(seg) else 0
    la = int(lookahead_s * SR / hop) + 1
    pk = np.array([pk[i:i + la].max() for i in range(nb)]) * 1.12
    ceil = 10 ** (ceiling_db / 20)
    tgt = 20 * np.log10(np.minimum(1, ceil / np.maximum(pk, 1e-9)))
    g = smooth_gain(tgt, hop, 0.0005, release_s)
    g = np.minimum(g, tgt)  # never exceed instantaneous need
    return apply_gain_db(st, g, hop) if np.ndim(x) == 2 else apply_gain_db(st, g, hop)[0]


def softclip(x, drive=1.0):
    return np.tanh(drive * x) / np.tanh(drive)
