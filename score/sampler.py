"""Sample player: recorded instrument notes (SFZ-mapped libraries such as VSCO 2 CE) played by the score's code.

This is how a DAW producer "plays strings": recorded single notes (velocity layers, round robins) triggered from note
events. Composition, voicing, timing, envelopes and processing stay in our code.

Libraries live outside git (audio never goes into the repo): `$SCORE_LIBS`, default `~/work/score/libs`. Install or
check them with `python -m score.libs` (sources and licences there). Plays round robins (`seq_position`); skips
release-trigger samples; no crossfades between velocity layers yet (`improve/backlog.json` → sound.sfizz-player).
"""
import os, re, functools
from fractions import Fraction
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from .dsp import SR

LIBS = os.environ.get('SCORE_LIBS', os.path.expanduser('~/work/score/libs'))   # on the Studio (persistent); docs/sound/scoring-in-code.md
NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def lib_path(*p):
    return os.path.join(LIBS, *p)


def _key(v):
    if isinstance(v, int):
        return v
    v = v.strip().lower()
    if re.match(r'^-?\d+$', v):
        return int(v)
    m = re.match(r'^([a-g])([#b]?)(-?\d)$', v)
    acc = {'#': 1, 'b': -1}.get(m.group(2), 0)
    return NOTE[m.group(1)] + acc + 12 * (int(m.group(3)) + 1)


def parse_sfz(path):
    """minimal SFZ: <control> default_path, <global>/<master>/<group>/<region> inheritance, one opcode set per line"""
    ctl, glob, grp, regions, cur = {}, {}, {}, [], None
    for raw in open(path, encoding='utf-8', errors='ignore'):
        line = raw.split('//')[0].strip()
        if not line:
            continue
        for tok in re.split(r'(<\w+>)', line):
            tok = tok.strip()
            if not tok:
                continue
            h = re.match(r'<(\w+)>', tok)
            if h:
                cur = h.group(1)
                if cur in ('global', 'master'):
                    glob = {} if cur == 'global' else dict(glob); grp = {}
                elif cur == 'group':
                    grp = {}
                elif cur == 'region':
                    regions.append({})
                continue
            if tok.startswith(('sample=', 'default_path=')):
                # a path may hold spaces (VSCO: "Cello Section"); it ends where the next opcode starts (Salamander keeps
                # sample and key range on one line: "sample=48khz24bit\A0v1.wav lokey=21 hikey=22 ...")
                parts = re.split(r'\s+(?=[a-z_]+[0-9]*=)', tok)
                k, v = parts[0].split('=', 1); pairs = [(k, v.strip())] + [tuple(x.split('=', 1)) for x in parts[1:]]
            else:
                pairs = re.findall(r'(\w+)=(\S+)', tok)
            for k, v in pairs:
                tgt = {'control': ctl, 'global': glob, 'master': glob, 'group': grp}.get(cur)
                if cur == 'region':
                    tgt = regions[-1]
                if tgt is not None:
                    tgt[k] = v
            if cur == 'region':
                regions[-1] = {**glob, **grp, **regions[-1]}
    base = os.path.dirname(path); dp = ctl.get('default_path', '').replace('\\', '/')
    out = []
    for r in regions:
        if 'sample' not in r or r.get('trigger', 'attack') != 'attack':
            continue
        key = _key(r['key']) if 'key' in r else None
        lo = _key(r.get('lokey', key if key is not None else 0)) if 'lokey' in r or key is not None else 0
        hi = _key(r.get('hikey', key if key is not None else 127)) if 'hikey' in r or key is not None else 127
        kc = _key(r.get('pitch_keycenter', key if key is not None else 60))
        out.append(dict(file=os.path.normpath(os.path.join(base, dp, r['sample'].replace('\\', '/'))), lo=lo, hi=hi, kc=kc,
                        lovel=int(r.get('lovel', 0)), hivel=int(r.get('hivel', 127)), seq_len=int(r.get('seq_length', 1)),
                        seq=int(r.get('seq_position', 1)), vol=float(r.get('volume', 0)), tune=float(r.get('tune', 0)),
                        release=float(r.get('ampeg_release', 0.3)), attack=float(r.get('ampeg_attack', 0.001)),
                        offset=int(r.get('offset', 0))))
    return out


@functools.lru_cache(maxsize=512)
def load(path):
    x, sr = sf.read(path, always_2d=True, dtype='float64')
    x = x.T
    if x.shape[0] == 1:
        x = np.vstack([x, x])
    return x[:2], sr


def pitch(x, sr, semis):
    """resample to SR and transpose by `semis` (varispeed, like a sampler): length changes with pitch"""
    # output length = len * (SR / sr) * 2^(-semis/12): longer (lower) for negative semitones
    ratio = Fraction(sr / SR * (2 ** (semis / 12))).limit_denominator(2000)
    if ratio == 1:
        return x
    return resample_poly(x, ratio.denominator, ratio.numerator, axis=1)


def stretch(x, n, rng, grain=0.30, region=(0.25, 0.9)):
    """extend a sustained sample to n samples: overlap-add of Hann grains read from its stable middle (granular).
    The attack is kept as recorded; grains are jittered so no loop is audible."""
    L = x.shape[1]
    if n <= L:
        return x[:, :n]
    g = int(grain * SR); hop = g // 2; w = np.hanning(g)
    head = max(int(region[0] * L), hop); a, b = head, int(region[1] * L) - g
    if b <= a + 1:   # too short to stretch (staccato/spiccato): play as recorded, padded with silence
        return np.pad(x, ((0, 0), (0, n - L)))
    out = np.zeros((2, n + g)); out[:, :head] = x[:, :head]
    out[:, head - hop:head] *= np.linspace(1, 0, hop)   # the recorded head fades into the first grains
    pos = head - hop
    while pos < n:
        s = int(rng.uniform(a, b))
        out[:, pos:pos + g] += x[:, s:s + g] * w
        pos += hop
    return out[:, :n]


class Instrument:
    def __init__(self, sfz, lib='vsco2ce', gain_db=0.0):
        self.regions = parse_sfz(lib_path(lib, sfz)); self.gain = 10 ** (gain_db / 20); self.rr = {}
        if not self.regions:
            raise ValueError(f'no regions in {sfz}')

    def region(self, midi, vel):
        c = [r for r in self.regions if r['lo'] <= midi <= r['hi'] and r['lovel'] <= vel <= r['hivel']]
        if not c:  # outside the mapped range: nearest key centre
            c = sorted(self.regions, key=lambda r: (abs(r['kc'] - midi), abs((r['lovel'] + r['hivel']) / 2 - vel)))[:1]
        seqs = sorted({r['seq'] for r in c})
        k = (midi, c[0]['lovel']); i = self.rr.get(k, 0); self.rr[k] = i + 1
        want = seqs[i % len(seqs)]
        return [r for r in c if r['seq'] == want][0]

    def note(self, midi, vel, dur, rng, release=None, attack=None, sustain=True, detune_cents=0.0):
        """one note: vel 1..127, dur in s (key held), release in s (None = library value, capped at 2.5 s).
        sustain=True extends short samples granularly to cover dur; False plays the sample as recorded (one-shots)."""
        r = self.region(midi, vel); x, sr = load(r['file'])
        x = x[:, r['offset']:]
        x = pitch(x, sr, midi - r['kc'] + (r['tune'] + detune_cents) / 100)
        rel = min(2.5, r['release'] if release is None else release); att = r['attack'] if attack is None else attack
        n_hold = int(dur * SR); n = n_hold + int(rel * SR)
        if sustain and x.shape[1] < n:
            x = stretch(x, n, rng)
        x = x[:, :n].copy()
        env = np.ones(x.shape[1])
        a = max(1, int(att * SR)); env[:a] = np.linspace(0, 1, a) ** 2
        if x.shape[1] > n_hold:
            m = x.shape[1] - n_hold; env[n_hold:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
        else:
            f = min(x.shape[1] // 4, int(0.05 * SR)); env[-f:] *= np.linspace(1, 0, f)
        return x * env * 10 ** (r['vol'] / 20) * self.gain


@functools.lru_cache(maxsize=64)
def instrument(sfz, lib='vsco2ce'):
    return Instrument(sfz, lib)


def one_shot(relpath, lib='vsco2ce'):
    x, sr = load(lib_path(lib, relpath))
    return pitch(x, sr, 0)


class Folder:
    """a folder of recorded one-shots (VCSL-style names: '..._C#4_...'), played without an SFZ map:
    a pitched note picks the nearest recorded note and a random round robin, transposed by varispeed;
    an unpitched hit picks a random file whose name contains every given word."""
    NAME = re.compile(r'_([A-G]#?)(\d)_')

    def __init__(self, lib, rel):
        self.dir = lib_path(lib, rel)
        self.files = sorted(f for f in os.listdir(self.dir) if f.lower().endswith('.wav'))
        self.pitched = []
        for f in self.files:
            mm = self.NAME.search(f)
            if mm:
                self.pitched.append((_key(mm.group(1).lower() + mm.group(2)), f))

    @functools.lru_cache(maxsize=256)
    def _load(self, f):
        x, sr = load(os.path.join(self.dir, f))
        return x, sr

    def note(self, midi, rng):
        best = min(abs(k - midi) for k, _ in self.pitched)
        cands = [(k, f) for k, f in self.pitched if abs(k - midi) == best]
        k, f = cands[int(rng.integers(len(cands)))]
        x, sr = self._load(f)
        return pitch(x, sr, midi - k)

    def hit(self, rng, *words, semis=0.0):
        cands = [f for f in self.files if all(w.lower() in f.lower() for w in words)] or self.files
        x, sr = self._load(cands[int(rng.integers(len(cands)))])
        return pitch(x, sr, semis)


@functools.lru_cache(maxsize=32)
def folder(lib, rel):
    return Folder(lib, rel)
