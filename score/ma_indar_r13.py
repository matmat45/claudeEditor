"""Ma-Indar, opening minute (round 13): a new score, atmospheric and cinematic.

The user, round 12: "this clock one is annoying, and does not feel premium"; picked "Atmospheric" (2026-12-03): slow,
evolving sound with deep low swells and sparse piano, no ticking or groove under the voice, rhythm only in the
build-ups. Premium here means space and restraint: few notes, long tones that breathe, a wide room, deep low end, and
every entry placed on the story.

The palette (all recordings, nothing synthesised): bowed vibraphone and bowed psaltery (VCSL, CC0) and rubbed wine
glasses (VCSL) for the air; low strings played very soft as the floor, never the melody (VSCO 2 CE); the piano close and
quiet (Salamander); deep hits (concert bass drum, gong, low piano, a sub); reversed piano swells into the turns; an
ocean drum's wash under the quake footage. A new motif: A-D-E, an open, rising question.

| time | we see / hear said | the music |
|---|---|---|
| 0:00 | Polisario; "13 days after Polisario declared it is ready for war" | a low swell from nothing: strings and bowed vibraphone on D; two soft low piano notes on the cuts |
| 0:05.5 | the alert over Morocco; "Morocco launches ... Ma-Indar" | a reversed swell into the card; the motif on bowed vibraphone, a glass tone opens |
| 0:10.6 | the map; "one of the first in all of Africa" | the chord widens (Bbmaj7 to F/A): scale, a little awe |
| 0:14.2 | tanks; "a coincidence, or something they hide?" | thinned: a glass Eb rubbing against the low D |
| 0:16.8 | the voice rests 3.5 s | the music swells into the room (psaltery, strings), then settles |
| 0:19.8 | flood photos; "always slow to respond ... only reaction" | intimate piano, single notes falling, over a low chord |
| 0:26.0 | Safi flood, the Crescent; "it strikes ... relief comes after" | a low hit, bowed unrest, then F major glows for the relief |
| 0:30.5 | the TV bulletin, Ourika; "the warning stayed in the TV bulletin ..." | the only build so far: a soft low pulse and the strings climbing; at 36.4 a reversed swell |
| 0:37.6 | CCTV, the quake | the big hit; the gong rings, the ocean drum washes like rubble |
| 0:41.7 | Talat, rescue; "2,960 lives"; "the slap" | piano and bowed vibraphone, slow; a low hit on "the slap" |
| 0:48.8 | "managing after is no longer enough" | the harmony lifts to a suspension: something has to change |
| 0:52.6 | Nassif; "manage the risk before it strikes" | warm: F major, glass shimmer, the motif turned major |
| 1:00.3 | tents, the platforms map; "real planning began ..." | momentum without a beat: a slow low pulse, swelling chords; a lift into the map |
| 1:09.4 | the floods; "exposed the last missing link" | darker; low string tremolo, hits drawn in by swells |
| 1:18.3 | the alert; "how does it reach every hand, in seconds?" | the motif alone on glass and piano, unresolved |

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_r13 OUT_DIR
"""
import argparse, glob, os
import numpy as np
from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, PeakFilter, LowShelfFilter
from .engine import Score, Tempo
from . import modern as M, dsp, sampler as S
from .dsp import SR

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
CB, VC, VA, VN = 'ContrabassSusVB-Quiet.sfz', 'CelloEnsSusVib-Quiet.sfz', 'ViolaEnsSusVib-Quiet.sfz', 'ViolinEnsSusVib-Quiet.sfz'
TRC, PIZ, TIMP = 'CelloEnsTrem.sfz', 'ContrabassPizz.sfz', 'Timpani.sfz'


def m(name):
    acc = 1 if '#' in name else -1 if (len(name) > 2 and name[1] == 'b') else 0
    return N[name[0]] + acc + 12 * (int(name[-1]) + 1)


def compose(piano):
    s = Score(81.72); rng = s.rng; P = piano; V = 'vcsl'
    VIB = S.folder(V, 'Idiophones/Struck Idiophones/Vibraphone/Bowed')
    PSA = S.folder(V, 'Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow')
    GLS = S.folder(V, 'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow')
    BD = S.folder(V, 'Membranophones/Struck Membranophones/Bass Drum 1')
    GONG = S.folder(V, 'Idiophones/Struck Idiophones/Gong 1')
    OCEAN = S.folder(V, 'Membranophones/Other Membranophones/Ocean Drum')
    hall = dsp.reverb_ir(np.random.default_rng(5), seconds=3.0, predelay=0.02, damp_hz=4800)

    def held(F, nm, t, dur, vel, bus, fin=0.8, fout=1.5, name='held'):
        """a recorded sustain held for `dur`: copies chained with crossfades past their attack, faded in and out"""
        L = int(dur * SR); out = np.zeros((2, L)); pos = 0; xf = int(0.9 * SR); first = True
        while pos < L:
            y = F.note(m(nm), rng)
            if not first:
                y = y[:, int(min(1.2, y.shape[1] / SR / 3) * SR):]
            y = y[:, :max(xf * 2, y.shape[1] - int(0.4 * SR))].copy()
            n = min(y.shape[1], L - pos)
            if not first:
                k = min(xf, n); w = np.sin(np.linspace(0, np.pi / 2, k)) ** 2
                y[:, :k] *= w[None]; out[:, pos:pos + k] *= (1 - w)[None]
            out[:, pos:pos + n] += y[:, :n]
            if pos + n >= L:
                break
            pos += n - xf; first = False
        fi, fo = min(int(fin * SR), L // 2), min(int(fout * SR), L // 2)
        out[:, :fi] *= (np.sin(np.linspace(0, np.pi / 2, fi)) ** 2)[None]
        out[:, L - fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[None]
        s.add(out * (vel / 127) ** 1.5, t, bus); s.log.append(dict(inst=name, midi=m(nm), t=round(t, 3), dur=dur, vel=vel, bus=bus))

    vib = lambda nm, t, dur, vel, **k: held(VIB, nm, t, dur, vel, 'air', name='vib_bowed', **k)
    psa = lambda nm, t, dur, vel, **k: held(PSA, nm, t, dur, vel, 'air', name='psaltery', **k)
    gls = lambda nm, t, dur, vel, **k: held(GLS, nm, t, dur, vel, 'glass', name='glass', **k)

    def st(inst, nm, t, dur, vel, expr=((0, 0.0), (0.4, 1.0), (1, 0.8)), bus='strings', **k):
        s.note(inst, m(nm), t, dur, vel, bus=bus, expr=list(expr), **k)

    def floor(names, t, dur, vel, expr=((0, 0.0), (0.4, 1.0), (1, 0.8))):   # low strings, very soft: the floor
        for j, nm in enumerate(names):
            st((CB, VC, VC, VA)[min(j, 3)], nm, t + 0.03 * j, dur, vel - 3 * j, expr, bus='low' if j == 0 else 'strings')

    def pn(nm, t, vel, dur=3.0):
        s.note(P, m(nm), t + rng.normal(0, 0.01), dur, vel, bus='piano', sustain=False)

    def hit(t, big=1.0):
        pn('D1', t, int(92 * big), 4); pn('D2', t + 0.006, int(84 * big), 4)
        x = BD.hit(rng, 'v7' if big > 0.9 else 'v5'); s.add(x * (int(118 * big) / 127) ** 1.6, t, 'perc')
        g = GONG.hit(rng, 'fff' if big > 0.9 else '2_f', semis=-5); s.add(g * (0.55 * big), t + 0.01, 'perc')
        s.sub(t, f0=52, f1=27, dur=2.5 + 2 * big, gain_db=-15 + 8 * big)
        s.log.append(dict(inst='hit', t=round(t, 3), vel=int(100 * big), bus='perc'))

    def swell(names, t_end, dur, vel):
        x = M.bloom(P, [m(n) for n in names], dur, vel, rng, hall) * (vel / 100.0) ** 1.1
        s.add(x, t_end - dur, 'swell'); s.log.append(dict(inst='swell', t=round(t_end - dur, 3), vel=vel, bus='swell'))

    # A: the threat, from nothing
    floor(['D2', 'D3', 'A3'], 0.0, 5.9, 46, ((0, 0.0), (0.7, 1.0), (1, 0.7)))
    vib('A3', 0.4, 5.6, 70, fin=2.5, fout=1.0)
    pn('D1', 0.02, 56, 4); pn('D1', 2.9, 50, 3); pn('A1', 2.905, 44, 3)
    swell(['D2', 'A2', 'D3', 'F3', 'A3'], 5.55, 1.5, 60)
    # B: the reveal, the motif A-D-E; the chord widens for "the first in Africa"
    pn('D2', 5.55, 62, 4); pn('A2', 5.56, 54, 4); pn('F3', 5.57, 50, 4)
    floor(['D2', 'A2', 'F3', 'D4'], 5.55, 5.0, 50)
    for t, nm in ((6.0, 'A4'), (6.9, 'D5'), (7.8, 'E5')):
        vib(nm, t, 4.2 - (t - 6.0), 82, fin=0.35, fout=1.2)
    gls('D5', 7.2, 3.6, 70, fin=1.5, fout=1.5)
    floor(['Bb1', 'F2', 'D3', 'A3'], 10.3, 2.2, 54, ((0, 0.4), (0.5, 1.0), (1, 0.9)))
    floor(['A1', 'F2', 'C3', 'A3'], 12.3, 2.3, 52, ((0, 0.9), (0.6, 0.8), (1, 0.0)))
    pn('A4', 10.64, 46); pn('C5', 12.3, 42)
    gls('F4', 10.6, 3.4, 60, fin=1.2, fout=1.4)
    # C: the question, thinned; then the room swells
    st(CB, 'D2', 14.2, 6.0, 44, ((0, 0.7), (0.45, 1.0), (1, 0.0)), bus='low')
    gls('Eb5', 14.3, 3.0, 58, fin=0.8, fout=1.0)
    for j, nm in enumerate(('G3', 'Bb3', 'D4')):
        psa(nm, 16.7 + 0.15 * j, 3.4, 78, fin=1.4, fout=1.0)
    floor(['G1', 'D2', 'Bb2', 'A3'], 16.8, 3.2, 56, ((0, 0.0), (0.6, 1.0), (1, 0.3)))
    vib('A4', 17.4, 2.6, 66, fin=1.0, fout=1.0)
    # D1: intimate piano, single notes falling over a low chord
    for t, ch in zip((19.8, 21.35, 22.9, 24.45), (('D2', 'A2', 'F3'), ('Bb1', 'F2', 'D3'), ('G1', 'D2', 'Bb2'), ('A1', 'E2', 'C#3'))):
        floor(list(ch), t, 1.7, 40, ((0, 0.5), (0.5, 1.0), (1, 0.8)))
    for t, nm, v in ((20.1, 'A4', 44), (21.4, 'F4', 42), (22.7, 'D4', 42), (24.0, 'E4', 40), (25.2, 'C#4', 40)):
        pn(nm, t, v, 2.6)
    # D2: strikes, unrest, relief
    hit(26.0, 0.75)
    for j, nm in enumerate(('D4', 'Eb4')):
        psa(nm, 26.1 + 0.2 * j, 2.3, 74, fin=0.3, fout=0.6)
    st(TRC, 'D3', 26.0, 2.4, 46, ((0, 0.3), (0.5, 1.0), (1, 0.0)))
    floor(['F2', 'C3', 'A3', 'F4'], 28.4, 2.3, 50, ((0, 0.0), (0.35, 1.0), (1, 0.8)))
    gls('A4', 28.5, 2.2, 66, fin=0.6, fout=1.0)
    pn('A4', 28.6, 44); pn('C5', 29.3, 40)
    # E: the only build so far: a soft low pulse; the strings climb; then the reversed swell
    T = Tempo([('E', 30.5, 37.6, 5, 2)]); b = T['E']['beat']
    for bar, ch in enumerate((('D2', 'A2', 'F3', 'D4'), ('Bb1', 'F2', 'D3', 'Bb3'), ('F2', 'C3', 'A3', 'F4'), ('A1', 'E2', 'C#3', 'A3'), ('A1', 'E3', 'C#4', 'A4')), 1):
        t = T.at('E', bar, 1)
        floor(list(ch), t, 2 * b + 0.1, 44 + 4 * bar, ((0, 0.7), (1, 1.0)))
        for q in range(2):
            tq = t + q * b
            if tq < 36.3:
                s.note(PIZ, m(ch[0]) + (12 if ch[0][-1] == '1' else 0), tq, 0.6, 58 + 5 * bar, bus='low', sustain=False)
                if bar >= 3:
                    s.note(TIMP, m('D2') if bar < 4 else m('A1'), tq, 1.0, 44 + 6 * bar, bus='perc', sustain=False)
    gls('D5', 33.0, 3.4, 62, fin=2.0, fout=0.3)
    swell(['D1', 'A1', 'D2', 'A2', 'D3', 'F3'], 37.6, 1.3, 76)
    # the quake
    hit(37.6, 1.0)
    s.add(OCEAN.hit(rng) * 0.35, 37.9, 'wash'); s.log.append(dict(inst='ocean', t=37.9, vel=50, bus='wash'))
    floor(['D1', 'D2', 'A2'], 37.7, 4.1, 48, ((0, 1.0), (0.5, 0.7), (1, 0.9)))
    # F: grief: piano and bowed vibraphone, slow
    for t, ch, top in ((41.73, ('D2', 'A2', 'F3'), 'A4'), (44.45, ('Bb1', 'F2', 'D3'), 'F4'), (47.17, ('G1', 'D2', 'Bb2'), 'D4')):
        for j, nm in enumerate(ch):
            pn(nm, t + 0.03 * j, 46 - 3 * j, 3.2)
        pn(top, t + 0.6, 42, 2.4)
        floor(list(ch), t, 2.8, 38, ((0, 0.3), (0.5, 1.0), (1, 0.7)))
    vib('F4', 42.0, 6.0, 64, fin=2.0, fout=2.0)
    hit(45.57, 0.55)
    # 48.8: "no longer enough": the harmony lifts to a suspension
    floor(['Bb1', 'F2', 'C3', 'G3'], 48.82, 3.9, 48, ((0, 0.2), (0.6, 1.0), (1, 0.6)))
    vib('C4', 49.2, 3.4, 66, fin=1.4, fout=1.0); psa('G4', 49.6, 3.0, 70, fin=1.5, fout=1.0)
    swell(['F2', 'C3', 'F3', 'A3'], 52.6, 1.0, 46)
    # G: Nassif: warm, the motif turned major
    floor(['Bb1', 'F2', 'D3', 'A3'], 52.6, 3.9, 46); floor(['A1', 'F2', 'C3', 'A3'], 56.4, 3.9, 46)
    for t, nm in ((53.0, 'C5'), (53.9, 'F5'), (54.8, 'G5')):
        vib(nm, t, 3.6, 72, fin=0.35, fout=1.3)
    gls('A4', 56.3, 4.0, 62, fin=1.6, fout=1.6)
    pn('A4', 56.6, 42); pn('C5', 58.2, 40)
    # H: momentum without a beat: a slow low pulse, swelling chords; a lift into the map
    T = Tempo([('H', 60.3, 69.4, 3, 4)]); b = T['H']['beat']
    for bar, ch in enumerate((('F2', 'C3', 'A3', 'F4'), ('D2', 'A2', 'F3', 'D4'), ('Bb1', 'F2', 'D3', 'Bb3')), 1):
        t = T.at('H', bar, 1)
        floor(list(ch), t, 4 * b + 0.1, 48 + 3 * bar, ((0, 0.5), (0.7, 1.0), (1, 0.85)))
        for q in range(4):
            s.note(PIZ, m(ch[0]) + 12 * (ch[0][-1] == '1'), t + q * b, 0.8, 54 + 4 * bar + (8 if q == 0 else 0), bus='low', sustain=False)
        pn(ch[2][:-1] + '4', t + 0.02, 44, 2.4)
    psa('C5', 62.0, 3.0, 66, fin=1.2, fout=1.0)
    swell(['F2', 'C3', 'F3', 'A3', 'C4'], 64.85, 1.0, 48)
    gls('D5', 64.85, 3.6, 66, fin=0.4, fout=1.6)
    # I: the floods: darker; low string tremolo, hits drawn in by swells
    swell(['Bb1', 'F2', 'Bb2', 'D3'], 69.4, 0.9, 62); hit(69.4, 0.75)
    st(TRC, 'D3', 69.5, 8.6, 44, ((0, 0.3), (0.5, 0.8), (0.8, 1.0), (1, 0.0)))
    floor(['Bb1', 'F2', 'D3'], 69.4, 4.3, 50); floor(['G1', 'D2', 'Bb2'], 73.75, 4.4, 52, ((0, 0.6), (0.8, 1.0), (1, 0.0)))
    vib('Eb4', 70.2, 3.4, 60, fin=1.2, fout=1.0)
    swell(['G1', 'D2', 'G2', 'Bb2'], 73.75, 0.8, 62); hit(73.75, 0.75)
    psa('A4', 74.6, 3.4, 68, fin=1.5, fout=1.0)
    # J: the question: the motif alone on glass and piano, unresolved
    for t, nm, v in ((78.5, 'A4', 46), (79.3, 'D5', 44), (80.1, 'E5', 42)):
        pn(nm, t, v, 2.6)
    gls('D5', 78.4, 3.3, 58, fin=0.8, fout=1.0)
    st(CB, 'D2', 78.3, 3.4, 40, ((0, 0.0), (0.3, 1.0), (1, 0.7)), bus='low')
    return s


CHAINS = {
    'air': {'fx': Pedalboard([HighpassFilter(140), PeakFilter(2600, -3.5, 0.8), LowpassFilter(7500)]), 'hall': 0.55, 'room': 0.10},
    'glass': {'fx': Pedalboard([HighpassFilter(250), PeakFilter(2400, -4.0, 0.8), LowpassFilter(6000)]), 'hall': 0.70, 'room': 0.0},
    'perc': {'fx': Pedalboard([HighpassFilter(30), LowpassFilter(6000), LowShelfFilter(90, 1.5)]), 'hall': 0.25, 'room': 0.15},
    'wash': {'fx': Pedalboard([HighpassFilter(120), LowpassFilter(3000)]), 'hall': 0.30, 'room': 0.0},
    'swell': {'fx': Pedalboard([HighpassFilter(55), LowpassFilter(4500)]), 'hall': 0.12, 'room': 0.0},
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out')
    a = ap.parse_args()
    from .sampler import LIBS
    c = sorted(glob.glob(os.path.join(LIBS, 'salamander', '**', '*.sfz'), recursive=True))
    piano = 'salamander:' + os.path.relpath(c[0], os.path.join(LIBS, 'salamander'))
    s = compose(piano)
    print(s.render(a.out, chains=CHAINS), len(s.log), 'events')
