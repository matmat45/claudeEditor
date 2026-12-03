"""Scoring in code (the user, 2026-12-02: "you try composing yourself with code ... high quality samples if needed ...
without ai generation music for now ... a premium way must exist").

A cue is written like a composer writes in a DAW: sections with their own tempo and metre placed on the picture (so the
cuts land on downbeats), notes on recorded instruments (VSCO 2 CE strings, Salamander or VSCO piano: `score/sampler.py`)
with velocity, expression curves (swells, fades inside a held note), human timing, then a mix by bus (strings, piano,
low/percussion), room and hall reverbs, a pocket for the voice (1.5-4 kHz dip), glue compression and a limiter.

Runs where the libraries are: the user's Studio (`~/work/score/libs`, persistent). Output: a stereo 48 kHz WAV the length
of the picture, plus stems.
"""
import json, os
import numpy as np
import soundfile as sf
from . import dsp
from .dsp import SR
from . import sampler as S


class Tempo:
    """sections [(t0_seconds, bars, beats_per_bar, t1_seconds)]: each section's tempo is set so its bars fill it exactly"""
    def __init__(self, sections):
        self.s = []
        for name, t0, t1, bars, bpb in sections:
            beat = (t1 - t0) / (bars * bpb)
            self.s.append(dict(name=name, t0=t0, t1=t1, bars=bars, bpb=bpb, beat=beat, bpm=60 / beat))

    def __getitem__(self, name):
        return [x for x in self.s if x['name'] == name][0]

    def at(self, name, bar=1, beat=1.0):
        """time in seconds of bar (1-based), beat (1-based, fractional ok) in a section"""
        x = self[name]
        return x['t0'] + ((bar - 1) * x['bpb'] + (beat - 1)) * x['beat']

    def beats(self, name, n):
        return n * self[name]['beat']


class Score:
    def __init__(self, dur, seed=7):
        self.dur = dur; self.n = int(dur * SR) + 8 * SR; self.rng = np.random.default_rng(seed)
        self.buses = {}; self.log = []

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = np.zeros((2, self.n))
        return self.buses[name]

    def note(self, inst, midi, t, dur, vel, bus='strings', pan=0.0, expr=None, gain_db=0.0, human=True, release=None,
             attack=None, sustain=True, detune=0.0, layers=None):
        """one recorded note. expr: [(fraction_of_note, gain), ...] expression inside the note (swell, fade)"""
        I = S.instrument(inst[11:], 'salamander') if inst.startswith('salamander:') else S.instrument(inst, 'vsco2ce')
        if layers is None:
            layers = 2 if (sustain and bus != 'piano' and 'Spic' not in inst) else 1
        if human:   # players are not a grid (Hydrogen QA r7: "grid-locked timing, uniform velocities")
            t += self.rng.normal(0, 0.014 if bus != 'piano' else 0.010); vel = int(np.clip(vel + self.rng.normal(0, 6), 1, 127))
            detune += self.rng.normal(0, 2.5) if sustain else 0.0
        if human and not sustain and bus != 'piano':   # bowed short notes: lengths and weights vary (QA r7b: "mechanical")
            dur *= self.rng.uniform(0.72, 1.22); gain_db += self.rng.normal(0, 1.2)
        x = I.note(int(midi), int(vel), max(0.05, dur), self.rng, release=release, attack=attack, sustain=sustain, detune_cents=detune)
        if sustain and layers > 1:      # a section is many players: a second take, slightly detuned and late, thickens it
            y = I.note(int(midi), int(vel), max(0.05, dur), self.rng, release=release, attack=attack, sustain=True,
                       detune_cents=detune + self.rng.choice([-1, 1]) * self.rng.uniform(5, 9))
            d = int(self.rng.uniform(0.012, 0.028) * SR); y = np.pad(y, ((0, 0), (d, 0)))[:, :x.shape[1]]
            if y.shape[1] < x.shape[1]:
                y = np.pad(y, ((0, 0), (0, x.shape[1] - y.shape[1])))
            x = (x + 0.7 * y[::-1]) / 1.25     # the second desk sits on the other side
        x = x * (vel / 100.0) ** 1.1 * 10 ** (gain_db / 20)
        L = x.shape[1]; k = np.arange(L) / max(1, int(dur * SR))
        if expr:            # curved expression (cosine between points), not straight gain ramps
            pts = np.array(expr, float); idx = np.clip(np.searchsorted(pts[:, 0], k, side='right') - 1, 0, len(pts) - 2)
            u = np.clip((k - pts[idx, 0]) / np.maximum(1e-9, pts[idx + 1, 0] - pts[idx, 0]), 0, 1); u = 0.5 - 0.5 * np.cos(np.pi * u)
            x = x * (pts[idx, 1] + (pts[idx + 1, 1] - pts[idx, 1]) * u)
        if sustain and dur > 1.2 and bus != 'piano':   # bow pressure breathes inside a held note
            tt = np.arange(L) / SR; f1, f2 = self.rng.uniform(0.12, 0.22), self.rng.uniform(0.27, 0.41)
            f3 = self.rng.uniform(0.05, 0.09)
            x = x * (1 + 0.10 * np.sin(2 * np.pi * f1 * tt + self.rng.uniform(0, 6)) + 0.05 * np.sin(2 * np.pi * f2 * tt + self.rng.uniform(0, 6))
                     + 0.08 * np.sin(2 * np.pi * f3 * tt + self.rng.uniform(0, 6)))
        if pan:                       # balance a stereo recording (constant power), keeping its own image
            ang = (pan + 1) * np.pi / 4
            x = np.vstack([x[0] * np.cos(ang) * np.sqrt(2), x[1] * np.sin(ang) * np.sqrt(2)])
        i = int(max(0, t) * SR); j = min(self.n, i + x.shape[1])
        self.bus(bus)[:, i:j] += x[:, :j - i]
        self.log.append(dict(inst=inst, midi=int(midi), t=round(float(t), 3), dur=round(float(dur), 3), vel=int(vel), bus=bus))

    def chord(self, inst, notes, t, dur, vel, **k):
        for i, m in enumerate(notes):
            self.note(inst, m, t + i * 0.004, dur, vel, **k)

    def add(self, x, t, bus='low', gain_db=0.0):
        i = int(t * SR); j = min(self.n, i + x.shape[1])
        self.bus(bus)[:, i:j] += x[:, :j - i] * 10 ** (gain_db / 20)

    # ---- sound design from recorded material + a sub for weight (hybrid scoring practice) ----
    def sub(self, t, f0=60, f1=32, dur=2.6, gain_db=-6):
        n = int(dur * SR); tt = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-tt * 2.2)
        ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(ph) * np.exp(-tt * 1.4) * np.clip(tt / 0.01, 0, 1)
        self.add(np.vstack([x, x]), t, 'low', gain_db)

    def render(self, out_dir, voice=None, chains=None):
        """mix the buses: room/hall, voice pocket, glue, limiter; writes stems and the mix.
        chains: {bus: {'fx': Pedalboard, 'hall': send, 'room': send}} for buses a cue adds or re-voices (score/modern.py)"""
        from pedalboard import Pedalboard, HighpassFilter, LowShelfFilter, PeakFilter, HighShelfFilter, Compressor
        os.makedirs(out_dir, exist_ok=True)
        hall = dsp.reverb_ir(np.random.default_rng(3), seconds=3.6, predelay=0.03, damp_hz=5200, low_rt_mult=1.1)
        room = dsp.reverb_ir(np.random.default_rng(4), seconds=1.3, predelay=0.012, damp_hz=7000)
        sends = {'strings': (0.58, hall, 0.10), 'piano': (0.52, hall, 0.24), 'low': (0.30, hall, 0.0), 'high': (0.6, hall, 0.0)}   # the piano in the strings' hall
        eq = {'strings': Pedalboard([HighpassFilter(45), LowShelfFilter(180, 1.0), PeakFilter(290, -1.8, 0.9), PeakFilter(2400, -3.0, 0.7), HighShelfFilter(9000, -1.5)]),
              'piano': Pedalboard([HighpassFilter(55), LowShelfFilter(260, 1.5), PeakFilter(2400, -2.5, 0.8), HighShelfFilter(4000, -3.5)]),
              'low': Pedalboard([HighpassFilter(24), PeakFilter(90, 1.5, 0.8)]),
              'high': Pedalboard([HighpassFilter(300), PeakFilter(3000, -3.0, 0.8)])}
        for name, c in (chains or {}).items():
            eq[name] = c.get('fx', Pedalboard([])); sends[name] = (c.get('hall', 0.3), hall, c.get('room', 0.0))
        mix = np.zeros((2, self.n)); stems = {}
        for name, x in self.buses.items():
            y = eq.get(name, Pedalboard([]))(x.astype(np.float32), SR).astype(np.float64)
            wet_amt, ir, room_amt = sends.get(name, (0.3, hall, 0.0))
            wet = dsp.convolve(y, ir) * wet_amt
            if room_amt:
                wet = wet + dsp.convolve(y, room) * room_amt
            stems[name] = y + wet
            mix += stems[name]
        # the voice pocket: the narrator's presence range is left open (docs/sound: under narration, little above 2 kHz)
        bus = Pedalboard([PeakFilter(2000, -2.0, 0.7), Compressor(threshold_db=-20, ratio=1.8, attack_ms=25, release_ms=250)])
        mix = bus(mix.astype(np.float32), SR).astype(np.float64)
        mix = mix[:, :int(self.dur * SR)]
        mix = dsp.limit(mix, -1.0)
        sf.write(os.path.join(out_dir, 'score.wav'), mix.T.astype(np.float32), SR, subtype='FLOAT')
        for k, v in stems.items():
            sf.write(os.path.join(out_dir, f'stem_{k}.wav'), v[:, :int(self.dur * SR)].T.astype(np.float32), SR, subtype='FLOAT')
        json.dump(self.log, open(os.path.join(out_dir, 'notes.json'), 'w'))
        return os.path.join(out_dir, 'score.wav')
