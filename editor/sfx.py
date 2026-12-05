"""Sound designed for a move, made in code (library craft.sound-with-the-move; never a stock whoosh pack).

Every generator returns a stereo float32 array at `sr` that is `dur` seconds long and puts its peak (the cut, the
hit, the landing) at `peak` seconds, so a spec places it with `start = t_cut - peak`:

    air    the camera's own movement: band-passed noise that swells into the cut and sweeps up (a whip) or down (a
           push), with a little stereo travel; a breath, not a whoosh
    rise   a reversed-reverb swell that leads into a cut and stops on it (the sound arrives before the picture)
    hit    a low landing on a cut: a sub thump (pitch falling 62 → 38 Hz), a short body of filtered noise, a tail
    glint  a light igniting: a soft high partial cluster with a slow decay (the platforms' lights)

    python -m editor.sfx demo OUT.wav     every kind, one after the other, to listen to
"""
import sys
import numpy as np

SR = 48000


def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def _bandpass(x, f_lo, f_hi, sr):
    """a time-varying band-pass by FFT blocks (f_lo/f_hi arrays per sample), simple and smooth enough for noise"""
    out = np.zeros_like(x); blk = 1024; hop = blk // 2; win = np.hanning(blk).astype(np.float32)
    freqs = np.fft.rfftfreq(blk, 1 / sr)
    for i in range(0, len(x) - blk, hop):
        c = i + hop
        lo, hi = f_lo[min(c, len(x) - 1)], f_hi[min(c, len(x) - 1)]
        sp = np.fft.rfft(x[i:i + blk] * win)
        g = np.clip((freqs - lo * 0.7) / (lo * 0.3 + 1), 0, 1) * np.clip((hi * 1.3 - freqs) / (hi * 0.3 + 1), 0, 1)
        out[i:i + blk] += np.fft.irfft(sp * g, blk).astype(np.float32)
    return out


def _env(n, peak_i, attack_pow=2.2, release_s=0.25, sr=SR):
    t = np.arange(n, dtype=np.float32)
    a = np.clip(t / max(peak_i, 1), 0, 1) ** attack_pow
    r = np.exp(-np.clip(t - peak_i, 0, None) / (release_s * sr))
    return np.where(t <= peak_i, a, r).astype(np.float32)


def _stereo(x, pan_from=-0.3, pan_to=0.3):
    p = np.linspace(pan_from, pan_to, len(x), dtype=np.float32)
    return np.stack([x * np.sqrt(0.5 * (1 - p)), x * np.sqrt(0.5 * (1 + p))], 1)


def air(dur=0.9, peak=0.55, direction='up', sr=SR, seed=1):
    n = int(dur * sr); pk = int(peak * sr); t = np.arange(n) / n
    lo, hi = (np.interp(t, [0, peak / dur, 1], [300, 900, 1400]), np.interp(t, [0, peak / dur, 1], [1500, 5200, 7000])) \
        if direction == 'up' else (np.interp(t, [0, peak / dur, 1], [700, 260, 120]), np.interp(t, [0, peak / dur, 1], [4200, 1600, 700]))
    x = _bandpass(_noise(n + 2048, seed), np.r_[lo, lo[-1:].repeat(2048)], np.r_[hi, hi[-1:].repeat(2048)], sr)[:n]
    x = x / (np.abs(x).max() + 1e-9) * _env(n, pk, 2.6, 0.12, sr)
    return _stereo(x, -0.35, 0.35) * 0.9


def rise(dur=1.4, sr=SR, seed=2):
    """peak at the very end: place it with start = t_cut - dur"""
    n = int(dur * sr); t = np.arange(n) / sr
    x = _bandpass(_noise(n + 2048, seed), np.full(n + 2048, 180.0), np.full(n + 2048, 3800.0), sr)[:n]
    tail = np.exp(-(dur - t) / 0.45).astype(np.float32)                # a reverb tail played backwards
    tone = 0.25 * np.sin(2 * np.pi * (110 + 40 * t / dur) * t).astype(np.float32)
    x = (x / (np.abs(x).max() + 1e-9) + tone) * tail
    x[-int(0.012 * sr):] *= np.linspace(1, 0, int(0.012 * sr))         # stops on the cut, no click
    return _stereo(x, -0.2, 0.2) * 0.85


def hit(dur=1.6, peak=0.02, sr=SR, seed=3):
    n = int(dur * sr); t = np.arange(n) / sr
    f = 38 + 24 * np.exp(-t / 0.08)
    sub = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.42)
    body = _bandpass(_noise(n + 2048, seed), np.full(n + 2048, 60.0), np.full(n + 2048, 900.0), sr)[:n]
    body = body / (np.abs(body).max() + 1e-9) * np.exp(-t / 0.07) * 0.5
    x = (sub + body).astype(np.float32)
    x[:int(peak * sr)] *= np.linspace(0, 1, int(peak * sr))
    return _stereo(x / (np.abs(x).max() + 1e-9), 0, 0) * 0.95


def glint(dur=1.8, peak=0.01, sr=SR, seed=4, base=1760.0):
    n = int(dur * sr); t = np.arange(n) / sr; rng = np.random.default_rng(seed)
    x = sum(np.sin(2 * np.pi * base * r * t + rng.uniform(0, 6)) * np.exp(-t / (0.5 / r)) for r in (1.0, 1.5, 2.01, 3.0))
    x = x.astype(np.float32); x[:int(peak * sr) + 1] *= np.linspace(0, 1, int(peak * sr) + 1)
    return _stereo(x / (np.abs(x).max() + 1e-9), rng.uniform(-0.5, 0), rng.uniform(0, 0.5)) * 0.5


KINDS = {'air': air, 'rise': rise, 'hit': hit, 'glint': glint}


def make(kind, sr=SR, **k):
    """a spec's sfx entry → audio (k: dur, peak, direction, seed, base)"""
    return KINDS[kind](sr=sr, **{a: v for a, v in k.items() if a in ('dur', 'peak', 'direction', 'seed', 'base')})


def peak_of(kind, **k):
    """where the kind's peak sits from its start (rise: at its end)"""
    if kind == 'rise':
        return k.get('dur', 1.4)
    return k.get('peak', {'air': 0.55, 'hit': 0.02, 'glint': 0.01}[kind])


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'demo':
        import soundfile as sf
        parts = [air(), air(direction='down', seed=5), rise(), hit(), glint()]
        gap = np.zeros((SR // 2, 2), np.float32)
        sf.write(sys.argv[2], np.concatenate(sum([[p, gap] for p in parts], [])), SR)
        print(sys.argv[2])
    else:
        print(__doc__)
