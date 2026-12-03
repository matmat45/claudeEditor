"""A modern palette made from recordings (the user, video r7: strings and grand piano "too classic ... a bit off";
the Tarik Dante bible: felt or processed piano, textured strings, pulses, sound design from recordings).

Nothing here is synthesised from scratch (the bible's Don'ts: "music synthesised from scratch"): every sound starts as a
recorded note (Salamander, VSCO 2 CE) and is played and processed the way a modern producer resamples:
- **felt piano**: the softest Salamander layers, a slow hammer, the highs taken off, a little tape (`FELT` bus chain);
- **frozen piano**: a piano note's decay held as a pad by the same grains (`cloud(..., norm=True)`): pitched, not orchestral;
- **grain clouds**: a recorded sustain cut into overlapping grains from random places, each a few cents apart and
  panned, so a string section becomes a textured pad with no orchestral attack or vibrato line (`cloud`);
- **blooms**: a chord rendered into a hall, reversed, so it swells into the moment it leads to (`bloom`);
- **muted pulses**: short low notes with the highs filtered off and echoes placed on the section's own tempo (`echoes`);
- **tape**: slow pitch wobble and soft saturation (`wobble`).
"""
import numpy as np
from . import dsp
from .dsp import SR
from . import sampler as S


def _inst(name):
    return S.instrument(name[11:], 'salamander') if name.startswith('salamander:') else S.instrument(name, 'vsco2ce')


def _shift(g, cents):
    """resample one grain by a few cents (linear interpolation: fine for ±20 cents on a pad)"""
    r = 2 ** (cents / 1200); n = g.shape[1]; idx = np.arange(0, n - 1, r)
    return np.vstack([np.interp(idx, np.arange(n), g[c]) for c in range(2)])


def cloud(inst, midi, dur, vel, rng, streams=1, grain=(0.7, 1.3), cents=0.0, width=0.7, src=(0.25, 0.85), fade=(0.4, 0.8),
          norm=False):
    """a textured pad from one recorded sustain: a few independent streams (each its own detune and place in the
    stereo field), each a chain of long Hann grains read from random places of the note's stable part, half-overlapped
    so the level stays even. The orchestral attack and the vibrato line dissolve; nothing flutters (round 10: short
    grains at a 45-90 ms hop measured as ~6 amplitude onsets a second). One stream and no detune by default: three
    streams 6 cents apart beat at about 1.5 Hz, heard as chorus phasing and a synth pad (Hydrogen QA r10, checked)."""
    I = _inst(inst)
    x = I.note(int(midi), int(vel), 3.6, rng, release=0.3, sustain=True)
    ref = np.sqrt(np.mean(x[:, int(src[0] * x.shape[1]):int(src[1] * x.shape[1])] ** 2)) + 1e-9
    L = x.shape[1]; a, b = int(src[0] * L), int(src[1] * L)
    n = int(dur * SR); out = np.zeros((2, n + int(grain[1] * SR) * 2))
    offs = np.linspace(-cents, cents, streams) if streams > 1 else [0.0]
    pans = np.linspace(-width, width, streams) if streams > 1 else [0.0]
    for k in range(streams):
        pos = -int(rng.uniform(0, grain[0]) * SR / 2); det = offs[k]
        ang = (pans[k] + 1) * np.pi / 4 if streams > 1 else np.pi / 4
        while pos < n:
            g = int(rng.uniform(*grain) * SR); g = min(g, b - a - 1); s0 = int(rng.uniform(a, b - g))
            piece = _shift(x[:, s0:s0 + g], det) if det else x[:, s0:s0 + g]
            if norm:            # a decaying source (a piano note): every grain at the same level, so the freeze is even
                piece = piece * min(4.0, ref / (np.sqrt(np.mean(piece ** 2)) + 1e-9))
            w = np.sin(np.linspace(0, np.pi, piece.shape[1])) ** 2          # Hann: half-overlap sums to one
            piece = np.vstack([piece[0] * np.cos(ang), piece[1] * np.sin(ang)]) * np.sqrt(2) * w[None]
            p0 = max(0, pos); q = piece[:, p0 - pos:]
            out[:, p0:p0 + q.shape[1]] += q
            pos += piece.shape[1] // 2
    out = out[:, :n] / np.sqrt(streams)
    fi, fo = min(int(fade[0] * SR), n // 3), min(int(fade[1] * SR), n // 3)
    out[:, :fi] *= (np.sin(np.linspace(0, np.pi / 2, fi)) ** 2)[None]
    out[:, n - fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[None]
    return out


def shape(x, expr):
    """expression across a whole sound: [(fraction, gain), ...], cosine between points"""
    L = x.shape[1]; k = np.arange(L) / max(1, L)
    pts = np.array(expr, float); idx = np.clip(np.searchsorted(pts[:, 0], k, side='right') - 1, 0, len(pts) - 2)
    u = np.clip((k - pts[idx, 0]) / np.maximum(1e-9, pts[idx + 1, 0] - pts[idx, 0]), 0, 1); u = 0.5 - 0.5 * np.cos(np.pi * u)
    return x * (pts[idx, 1] + (pts[idx + 1, 1] - pts[idx, 1]) * u)[None]


def bloom(inst, notes, dur, vel, rng, ir):
    """a chord rendered into a hall and reversed: it swells for `dur` seconds and ends on its own attack"""
    I = _inst(inst); n = int((dur + 0.6) * SR); acc = np.zeros((2, n))
    for m in notes:
        y = I.note(int(m), int(vel), dur + 0.5, rng, release=0.1, sustain=False)[:, :n]
        acc[:, :y.shape[1]] += y
    wet = dsp.convolve(acc, ir) * 0.9 + acc * 0.35
    r = wet[:, :int(dur * SR)][:, ::-1].copy()
    f = int(0.25 * SR); r[:, :f] *= np.linspace(0, 1, f)[None] ** 2
    return r


def wobble(x, rng, cents=5.0, rate=0.45):
    """tape: a slow, slightly irregular pitch wobble (a modulated delay line)"""
    n = x.shape[1]; t = np.arange(n) / SR
    lfo = np.sin(2 * np.pi * rate * t + rng.uniform(0, 6)) + 0.4 * np.sin(2 * np.pi * rate * 2.71 * t + rng.uniform(0, 6))
    depth = (2 ** (cents / 1200) - 1) / (2 * np.pi * rate)        # delay swing (s) for the wanted pitch deviation
    d = (0.004 + depth * lfo / 1.4) * SR
    idx = np.clip(np.arange(n) - d, 0, n - 1)
    return np.vstack([np.interp(idx, np.arange(n), x[c]) for c in range(2)])


def echoes(t, step, n=2, decay=0.42):
    """echo times and gains on the section's own tempo (a delay that follows the tempo map)"""
    return [(t + k * step, decay ** k) for k in range(n + 1)]
