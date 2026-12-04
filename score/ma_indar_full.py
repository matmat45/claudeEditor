"""Ma-Indar, the whole video (desk round 16): the first score for all 11:21, atmospheric and cinematic.

The user, after round 15: "Make an initial score too, I want to review the overall experience." The direction is the
user's pick (atmospheric, 2026-12-03; round 13, parked before listening). The opening minute is round 13's score as
written (score/ma_indar_r13.py); the rest is written here to the story of round 15's picture, not to its cuts (lesson
62): the same palette and the motif A-D-E (an open, rising question), rhythm only in builds, nothing ticking under the
voice, a swell in each music room (markers.json → music_room), feeling only where the story earns it.

| time | the story | the music |
|---|---|---|
| 1:22 | 2b the evidence: Casablanca, Baraka | an investigative air: a low pedal, glass, the motif in fragments |
| 1:44 | "evidence that settles it"; the dates | a reversed swell, a soft hit; a glass note on each date |
| 1:58 | the calendar | one rising psaltery note as each date lights; F major on "not a coincidence" |
| 2:13 | 3 war or disasters | thinned; low pulses on Israel, Ukraine, Taiwan; a slow build under the radar diagram |
| 2:41 | "its main purpose: disasters" | the warm turn, the motif on vibraphone |
| 2:55 | 4 the calls, the SMS queue | pressure: strings climbing in tremolo, irregular piano falling and slowing, no tick |
| 3:17 | "cell broadcast" | release: an open chord, glass, psaltery; a hit when the towers fire |
| 3:37 | every phone lights | the bloom: strings, the motif in major |
| 3:50 | the phone, the alert, three levels, silent mode | sparse piano; three rising notes; a low hit on the shake |
| 4:17 | 5 myths | light and sparse; a sting on "false" |
| 5:51 | "does a siren save lives?" | the question swells into the room |
| 5:59 | 6 the lives at stake | weight: low strings, vibraphone; the motif alone on "how many Moroccans" |
| 6:38 | 7 each disaster | tension under the footage, then the motif in major when the zone shows what an alert would do |
| 8:06 | the earthquake | the opening's quake hit returns; aftershocks as low hits |
| 8:34 | "two advanced countries" | the build into Hawaii |
| 8:49 | 8 Hawaii | the panic peak; one glass tone holds "there was no missile"; a low hit on "Yes" |
| 9:41 | 9 Valencia | a slow build through the day to a hit at 20:11; grief under Paiporta; the investigative air for the questions |
| 11:05 | 10 the ending | the motif in major, warm; the last chord rings out |

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_full OUT_DIR
"""
import argparse, glob, os
import numpy as np
from .engine import Score, Tempo
from . import modern as M, dsp, sampler as S, ma_indar_r13 as R13
from .dsp import SR

m = R13.m
CB, VC, VA, VN, TRC, PIZ, TIMP = R13.CB, R13.VC, R13.VA, R13.VN, R13.TRC, R13.PIZ, R13.TIMP
DUR = 681.506


def compose(piano):
    R13.Score = lambda d: Score(DUR)            # the opening minute as written, on the whole film's timeline
    s = R13.compose(piano); rng = s.rng; P = piano; V = 'vcsl'
    VIB = S.folder(V, 'Idiophones/Struck Idiophones/Vibraphone/Bowed')
    PSA = S.folder(V, 'Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow')
    GLS = S.folder(V, 'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow')
    BD = S.folder(V, 'Membranophones/Struck Membranophones/Bass Drum 1')
    GONG = S.folder(V, 'Idiophones/Struck Idiophones/Gong 1')
    OCEAN = S.folder(V, 'Membranophones/Other Membranophones/Ocean Drum')
    hall = dsp.reverb_ir(np.random.default_rng(6), seconds=3.0, predelay=0.02, damp_hz=4800)

    def held(F, nm, t, dur, vel, bus, fin=0.8, fout=1.5, name='held'):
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

    def floor(names, t, dur, vel, expr=((0, 0.0), (0.4, 1.0), (1, 0.8))):
        for j, nm in enumerate(names):
            st((CB, VC, VC, VA)[min(j, 3)], nm, t + 0.03 * j, dur, vel - 3 * j, expr, bus='low' if j == 0 else 'strings')

    def pad(chords, t0, t1, vel, expr_in=0.6):
        """chords held one after another across [t0, t1] (the floor that breathes under information)"""
        n = len(chords); d = (t1 - t0) / n
        for i, ch in enumerate(chords):
            floor(list(ch), t0 + i * d, d + 0.4, vel, ((0, expr_in if i else 0.0), (0.5, 1.0), (1, 0.75 if i < n - 1 else 0.0)))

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

    def motif(t, key='D', inst='vib', vel=72, step=0.9, major=False):
        notes = {('D', False): ('A4', 'D5', 'E5'), ('D', True): ('A4', 'D5', 'F#5'), ('F', True): ('C5', 'F5', 'G5'),
                 ('F', False): ('C5', 'F5', 'G5')}[(key, major)]
        for i, nm in enumerate(notes):
            if inst == 'vib':
                vib(nm, t + i * step, 3.6 - i * 0.4, vel, fin=0.35, fout=1.3)
            elif inst == 'glass':
                gls(nm, t + i * step, 3.4 - i * 0.4, vel - 6, fin=0.5, fout=1.3)
            else:
                pn(nm, t + i * step, vel - 26, 2.6)

    def room(t0, t1, chord, vel=62):
        """a music room (the voice rests): the music swells into it, then settles"""
        swell([n for n in chord], t0 + 0.9, 0.9, vel - 8)
        floor(chord[:4], t0, t1 - t0 + 0.6, vel, ((0, 0.2), (0.45, 1.0), (1, 0.0)))
        psa(chord[-1][:-1] + '4', t0 + 0.3, t1 - t0, vel + 8, fin=0.8, fout=1.0)

    Dm = ('D2', 'A2', 'F3', 'D4'); Bb = ('Bb1', 'F2', 'D3', 'Bb3'); Fmaj = ('F2', 'C3', 'A3', 'F4'); Gm = ('G1', 'D2', 'Bb2', 'G3')
    A7 = ('A1', 'E2', 'C#3', 'G3'); Csus = ('C2', 'G2', 'D3', 'G3'); Dsus = ('D2', 'A2', 'E3', 'A3'); Dmaj = ('D2', 'A2', 'F#3', 'D4')

    # ---- 2b the evidence (81.72-133.54) ------------------------------------------------------------------------------------
    st(CB, 'D2', 81.7, 22.0, 40, ((0, 0.6), (0.1, 1.0), (0.9, 0.9), (1, 0.0)), bus='low')        # the low pedal: the case
    gls('A4', 82.4, 6.0, 54, fin=2.0, fout=2.0)
    pn('D4', 86.5, 38); pn('A4', 89.0, 36)
    vib('F4', 92.7, 5.0, 58, fin=1.5, fout=1.5); pn('D4', 92.8, 38)                              # Baraka
    floor(['Bb1', 'F2', 'D3'], 96.5, 7.0, 40)
    swell(['D2', 'A2', 'D3', 'F3'], 104.3, 1.2, 58); hit(104.3, 0.45)                           # the evidence
    floor(list(Dm), 104.3, 7.8, 44); psa('A4', 107.0, 4.5, 64, fin=1.2, fout=1.2)
    gls('D5', 112.2, 1.6, 60, fin=0.3, fout=0.8)
    gls('E5', 113.0, 2.6, 64, fin=0.2, fout=1.2); gls('A5', 114.7, 3.0, 64, fin=0.2, fout=1.5)    # the two dates
    floor(list(Bb), 112.2, 5.8, 42)
    pad([Bb, Fmaj, Gm, Csus], 117.8, 127.0, 44)                                                 # the calendar
    for t, nm in ((118.6, 'D4'), (120.2, 'F4'), (122.7, 'A4'), (124.2, 'C5')):
        psa(nm, t, 3.0, 66, fin=0.3, fout=1.2)
    floor(list(Fmaj), 127.0, 3.8, 50, ((0, 0.4), (0.4, 1.0), (1, 0.6))); motif(127.2, 'F', 'vib', 70, major=True)
    room(130.6, 133.6, Fmaj, 54)

    # ---- 3 war or disasters (133.54-174.83) ----------------------------------------------------------------------------------
    st(CB, 'D2', 133.6, 15.0, 42, ((0, 0.4), (0.2, 1.0), (1, 0.8)), bus='low')
    gls('Eb5', 136.5, 5.0, 50, fin=1.5, fout=1.5); pn('A3', 141.1, 36)
    floor(['G1', 'D2', 'Bb2'], 141.1, 7.7, 42)
    for t in (148.9, 150.4, 151.9):                                                             # Israel, Ukraine, Taiwan
        hit(t, 0.32); gls('Eb5' if t < 151 else 'E5', t + 0.05, 1.6, 52, fin=0.1, fout=1.0)
    T = Tempo([('R', 153.9, 161.3, 4, 3)]); b = T['R']['beat']                                    # the diagram: a slow build
    for bar, ch in enumerate((Dm, Bb, Gm, A7), 1):
        t = T.at('R', bar, 1); floor(list(ch), t, 3 * b + 0.1, 42 + 3 * bar, ((0, 0.6), (1, 1.0)))
        for q in range(3):
            if q == 0 or bar >= 3:
                s.note(TIMP, m('D2') if bar < 4 else m('A1'), t + q * b, 1.0, 40 + 5 * bar, bus='perc', sustain=False)
    swell(list(Fmaj), 161.4, 1.0, 54)
    pad([Fmaj, ('A1', 'F2', 'C3', 'A3'), Bb], 161.4, 167.6, 50); motif(162.0, 'F', 'vib', 72, major=True)   # disasters: warm
    for t, nm in ((168.4, 'A4'), (169.3, 'D5'), (170.2, 'E5')):
        pn(nm, t, 42, 2.6)                                                                      # "why all this?" unresolved
    room(172.4, 174.9, Dsus, 56)

    # ---- 4 why not a normal SMS (174.83-257.31) ------------------------------------------------------------------------------
    st(TRC, 'D3', 174.9, 4.8, 40, ((0, 0.2), (1, 1.0)))                                         # the calls: everyone at once
    gls('D5', 175.2, 4.0, 52, fin=1.0, fout=0.8); gls('Eb5', 176.4, 2.8, 48, fin=1.0, fout=0.8)
    for i, (t, nm) in enumerate(((180.2, 'A4'), (181.6, 'F4'), (183.5, 'D4'), (185.8, 'E4'), (188.6, 'C4'), (192.4, 'A3'))):
        pn(nm, t, 42 - i * 2, 2.8)                                                              # the queue: falling, slowing
    st(TRC, 'A2', 179.5, 9.0, 38, ((0, 0.3), (1, 0.8)))
    st(TRC, 'D3', 188.6, 7.6, 40, ((0, 0.6), (0.8, 1.0), (1, 0.2)))
    st(CB, 'D2', 179.5, 17.0, 44, ((0, 0.3), (0.6, 1.0), (1, 0.4)), bus='low')
    gls('Eb5', 190.5, 5.0, 46, fin=2.0, fout=1.0)                                              # the network chokes
    swell(['D2', 'A2', 'D3', 'F#3', 'A3'], 196.6, 1.4, 64)                                      # cell broadcast: release
    floor(list(Dsus), 196.6, 4.6, 46); gls('A5', 197.0, 4.0, 60, fin=0.6, fout=1.4)
    pad([Dsus, Gm, Bb], 201.2, 212.2, 46)
    for t, nm in ((201.6, 'D4'), (203.2, 'A4'), (204.8, 'E5')):                                 # radio: slow psaltery
        psa(nm, t, 2.8, 62, fin=0.3, fout=1.2)
    vib('D5', 207.2, 4.4, 60, fin=2.5, fout=0.8)                                                # the zone traced
    swell(['G1', 'D2', 'G2', 'Bb2', 'D3'], 212.6, 1.0, 58); hit(212.6, 0.5)                    # the towers fire
    floor(list(Dmaj), 216.6, 8.6, 56, ((0, 0.0), (0.3, 1.0), (1, 0.7)))                        # every phone: the bloom
    motif(216.9, 'D', 'vib', 80, major=True); gls('F#5', 218.6, 5.0, 64, fin=1.0, fout=2.0)
    st(VN, 'A4', 217.0, 7.5, 44, ((0, 0.0), (0.5, 1.0), (1, 0.4)))
    pad([('G1', 'D2', 'B2', 'G3'), Dmaj], 225.1, 229.6, 44)
    floor(['D2', 'A2', 'F3'], 229.6, 3.8, 38)
    pn('D4', 230.9, 36); gls('A4', 233.4, 3.2, 58, fin=0.4, fout=1.2); motif(233.6, 'D', 'piano', 68)   # the alert appears
    pad([Bb, Fmaj], 236.6, 243.0, 40)
    for t, nm in ((243.0, 'D4'), (243.9, 'F4'), (244.8, 'A4')):                                 # three levels
        pn(nm, t, 42, 2.0)
    hit(248.2, 0.55); st(TRC, 'D3', 248.0, 6.6, 44, ((0, 0.8), (0.5, 1.0), (1, 0.0)))          # even on silent
    room(254.7, 257.3, Fmaj, 54)

    # ---- 5 myths and questions (257.31-359.44) ------------------------------------------------------------------------------
    pad([Fmaj, ('A1', 'F2', 'C3', 'A3'), Bb, Csus], 257.4, 279.4, 38)
    for t, nm in ((258.0, 'C5'), (261.4, 'A4'), (267.6, 'F4'), (270.0, 'C5'), (272.6, 'D5'), (275.4, 'A4')):
        pn(nm, t, 36, 2.6)
    gls('G4', 269.8, 3.0, 52, fin=0.4, fout=1.2)
    st(CB, 'D2', 280.6, 15.0, 40, ((0, 0.3), (0.3, 1.0), (1, 0.6)), bus='low')                # the scam: a darker floor
    gls('Eb5', 280.8, 4.0, 46, fin=1.0, fout=1.0); pn('A3', 289.2, 38); pn('D4', 290.6, 36)
    pad([Dm, Bb], 296.4, 304.0, 40)
    hit(304.3, 0.35); gls('Eb5', 304.35, 2.0, 50, fin=0.05, fout=1.4)                         # "false"
    floor(['F2', 'C3', 'A3'], 307.1, 4.0, 40)
    pad([Gm, ('D2', 'A2', 'D3', 'F3')], 311.9, 321.3, 42); psa('D4', 312.8, 5.0, 64, fin=1.5, fout=1.5)   # the villages
    pad([Fmaj, Csus, Bb, Fmaj], 322.1, 338.0, 38)
    for t, nm in ((326.8, 'A4'), (330.6, 'Eb4'), (336.2, 'C4')):
        pn(nm, t, 38, 2.4)
    floor(['Bb1', 'F2', 'D3'], 339.2, 11.0, 36)                                                 # the settings
    swell(['D2', 'A2', 'D3', 'F3'], 351.0, 1.0, 50)
    floor(list(Dm), 350.8, 5.0, 44); motif(352.0, 'D', 'piano', 66)                              # "does it save lives?"
    room(355.8, 359.4, ('Bb1', 'F2', 'D3', 'A3'), 58)

    # ---- 6 the lives at stake (359.44-398.04) --------------------------------------------------------------------------------
    pad([Dm, Bb], 359.5, 364.1, 42); gls('A4', 359.8, 4.0, 54, fin=1.0, fout=1.2)
    pad([Dm, Gm, Bb, A7], 364.1, 377.8, 46); vib('F4', 364.6, 6.5, 62, fin=2.0, fout=2.0)        # Bangladesh: weight
    st(VN, 'D5', 370.0, 7.6, 40, ((0, 0.0), (0.5, 1.0), (1, 0.3)))
    pad([Fmaj, Bb], 377.8, 386.3, 44); psa('C5', 378.2, 4.6, 64, fin=1.5, fout=1.4)              # the money: warmth
    motif(386.6, 'D', 'piano', 68)                                                              # "how many Moroccans?"
    st(CB, 'D2', 386.4, 9.0, 40, ((0, 0.0), (0.3, 1.0), (1, 0.7)), bus='low')
    for i, t in enumerate((391.4, 391.9, 392.4, 392.9, 393.4, 393.9)):                          # the pins, one by one
        pn(('D3', 'F3', 'A3', 'D3', 'F3', 'A3')[i], t, 36, 1.8)
    room(395.0, 398.0, Dm, 58)

    # ---- 7 Morocco's disasters, one by one (398.04-528.75) ------------------------------------------------------------------
    def case(t_open, t_zone, t_end, low='D2', glass='Eb5', big=0.5, zone_len=6.0):
        hit(t_open, big); st(TRC, low[:-1] + '3', t_open, t_zone - t_open, 40, ((0, 0.3), (0.5, 0.9), (1, 0.6)))
        st(CB, low, t_open, t_zone - t_open, 42, ((0, 0.6), (0.5, 1.0), (1, 0.5)), bus='low')
        gls(glass, t_open + 1.0, min(5.0, t_zone - t_open - 1), 46, fin=1.5, fout=1.2)
        swell(['D2', 'A2', 'D3', 'F#3'], t_zone, 0.9, 54)                                      # the zone: what an alert would do
        floor(list(Dmaj), t_zone, zone_len, 48, ((0, 0.0), (0.3, 1.0), (1, 0.6)))
        motif(t_zone + 0.5, 'D', 'vib', 74, major=True)

    case(398.2, 408.9, 418.4, big=0.6, zone_len=9.0)
    pad([Dmaj, ('G1', 'D2', 'B2', 'G3')], 418.4, 423.7, 42)                                     # "in seconds, no crier"
    case(423.9, 432.2, 438.4, low='C2', glass='D5', big=0.5)
    pad([('G1', 'D2', 'B2', 'G3'), Dsus], 438.4, 446.8, 40)
    pn('A3', 441.9, 38); pn('E4', 443.0, 36)                                                    # "even with minutes"
    case(446.9, 461.8, 466.8, low='D2', glass='Eb5', big=0.45, zone_len=5.0)                    # Guelmim, Tata (one arc)
    hit(453.4, 0.35)
    case(467.0, 477.3, 483.8, low='Bb1', glass='E5', big=0.6, zone_len=6.5)                     # Safi
    floor(['D2', 'A2', 'D3'], 483.8, 2.8, 40)
    swell(['D1', 'A1', 'D2', 'A2', 'D3', 'F3'], 486.6, 1.3, 74); hit(486.6, 1.0)                # the quake, as in the opening
    s.add(OCEAN.hit(rng) * 0.35, 486.9, 'wash')
    floor(['D1', 'D2', 'A2'], 486.7, 5.4, 46, ((0, 1.0), (0.5, 0.7), (1, 0.9)))
    pad([('A1', 'E2', 'A2', 'C3'), Dm], 492.0, 498.2, 40); gls('E5', 492.4, 3.4, 48, fin=1.0, fout=1.2)   # Japan
    pad([Dm, Bb, Gm], 498.2, 508.6, 44)
    for t, big in ((499.0, 0.5), (502.0, 0.3), (502.7, 0.25), (503.4, 0.22)):                    # the shock, the aftershocks
        hit(t, big)
    psa('D4', 504.6, 4.0, 62, fin=1.0, fout=1.4)                                                # "where to go"
    swell(list(Fmaj), 508.6, 1.0, 56)
    pad([Fmaj, Bb], 508.6, 514.6, 50); motif(509.0, 'F', 'vib', 74, major=True)                 # "can save many lives"
    T = Tempo([('K', 514.6, 524.7, 4, 3)]); b = T['K']['beat']                                    # the build into Hawaii
    for bar, ch in enumerate((Dm, Bb, Gm, A7), 1):
        t = T.at('K', bar, 1); floor(list(ch), t, 3 * b + 0.1, 42 + 4 * bar, ((0, 0.7), (1, 1.0)))
        for q in range(3):
            s.note(TIMP, m('D2') if bar < 4 else m('A1'), t + q * b, 1.0, 40 + 6 * bar + (6 if q == 0 else 0), bus='perc', sustain=False)
    st(TRC, 'A3', 518.6, 6.0, 42, ((0, 0.2), (1, 1.0)))
    room(524.7, 528.7, A7, 64)

    # ---- 8 Hawaii (528.75-581.09) --------------------------------------------------------------------------------------------
    st(CB, 'D2', 528.8, 8.2, 40, ((0, 0.0), (0.3, 1.0), (1, 0.7)), bus='low'); gls('A4', 529.2, 6.0, 48, fin=1.5, fout=1.0)
    hit(537.6, 0.7); gls('Eb5', 537.7, 6.0, 58, fin=0.1, fout=1.5); gls('E5', 538.4, 5.0, 52, fin=0.3, fout=1.5)   # the alert
    st(TRC, 'D3', 537.6, 8.4, 46, ((0, 0.9), (0.5, 0.7), (1, 1.0)))
    T = Tempo([('H', 546.2, 553.4, 5, 2)]); b = T['H']['beat']                                    # people flee: the panic
    for bar, ch in enumerate((Dm, Bb, Gm, A7, A7), 1):
        t = T.at('H', bar, 1); floor(list(ch), t, 2 * b + 0.1, 46 + 4 * bar, ((0, 0.8), (1, 1.0)))
        for q in range(2):
            s.note(TIMP, m('D2') if bar < 4 else m('A1'), t + q * b, 1.0, 46 + 6 * bar, bus='perc', sustain=False)
    st(VN, 'A4', 546.2, 7.2, 46, ((0, 0.3), (1, 1.0)))
    gls('D5', 553.6, 5.0, 62, fin=0.05, fout=2.5)                                               # "no missile": one tone holds
    for t, nm in ((559.2, 'E5'), (560.4, 'D5'), (561.8, 'A4')):                                 # the menu
        pn(nm, t, 38, 2.0)
    st(CB, 'D2', 559.0, 7.8, 40, ((0, 0.0), (0.6, 1.0), (1, 0.4)), bus='low')
    hit(564.6, 0.5)                                                                             # "Yes"
    pad([Gm, Dm], 567.0, 573.4, 40); pn('Bb3', 568.6, 38)                                       # Canada
    pad([Bb, A7], 573.4, 578.0, 40); pn('A3', 574.8, 36)                                        # Britain
    room(578.0, 581.0, Dm, 58)

    # ---- 9 Valencia and transparency (581.09-664.57) -------------------------------------------------------------------------
    st(CB, 'D2', 581.1, 8.8, 42, ((0, 0.4), (0.3, 1.0), (1, 0.8)), bus='low'); gls('Eb5', 583.4, 5.0, 46, fin=1.5, fout=1.2)
    T = Tempo([('V', 589.9, 599.7, 6, 2)]); b = T['V']['beat']                                    # the day: a slow build
    for bar, ch in enumerate((Dm, Dm, Bb, Bb, Gm, A7), 1):
        t = T.at('V', bar, 1); floor(list(ch), t, 2 * b + 0.1, 40 + 3 * bar, ((0, 0.7), (1, 1.0)))
        if bar >= 3:
            s.note(TIMP, m('D2') if bar < 6 else m('A1'), t, 1.0, 38 + 5 * bar, bus='perc', sustain=False)
    st(TRC, 'D3', 594.0, 5.6, 40, ((0, 0.2), (1, 1.0)))
    swell(['A1', 'E2', 'A2', 'C#3', 'E3'], 599.7, 1.0, 66); hit(599.7, 0.75)                     # 20:11
    pad([Dm, Bb], 601.9, 608.4, 46); vib('F4', 602.2, 5.6, 62, fin=1.5, fout=1.5)               # Paiporta: grief
    st(VN, 'D5', 603.0, 5.6, 40, ((0, 0.0), (0.5, 1.0), (1, 0.3)))
    floor(['G1', 'D2', 'Bb2'], 608.5, 5.6, 40); pn('D4', 608.8, 36)                             # Mazón
    floor(list(Csus), 614.4, 4.4, 44); psa('G4', 614.8, 3.8, 62, fin=1.0, fout=1.2)              # trust: transparency
    st(CB, 'D2', 618.9, 33.5, 40, ((0, 0.4), (0.1, 1.0), (0.9, 0.9), (1, 0.4)), bus='low')    # the questions: the case again
    gls('A4', 619.4, 5.0, 50, fin=1.5, fout=1.5)
    motif(624.4, 'D', 'piano', 64)
    floor(['Bb1', 'F2', 'D3'], 630.9, 7.6, 40); gls('E5', 632.2, 4.0, 50, fin=1.0, fout=1.4)
    floor(['G1', 'D2', 'Bb2'], 638.9, 8.0, 40); pn('A4', 639.4, 36); pn('E4', 642.0, 34)
    floor(list(Dsus), 647.1, 5.2, 40)
    st(TRC, 'D3', 652.5, 7.8, 42, ((0, 0.3), (0.6, 1.0), (1, 0.4))); gls('Eb5', 652.8, 4.0, 52, fin=0.6, fout=1.2)   # the button
    motif(657.4, 'D', 'glass', 66)
    room(660.4, 664.5, ('Bb1', 'F2', 'D3', 'A3'), 58)

    # ---- 10 the ending (664.57-681.5) --------------------------------------------------------------------------------------
    swell(list(Dmaj), 664.6, 1.0, 54)
    pad([Dmaj, ('G1', 'D2', 'B2', 'G3'), Dmaj], 664.6, 676.0, 50)
    motif(665.2, 'D', 'vib', 76, major=True); gls('F#5', 667.0, 6.0, 60, fin=1.5, fout=2.0)
    pn('A4', 674.4, 40); pn('D5', 675.4, 38); pn('F#5', 676.4, 36)
    floor(list(Dmaj), 676.0, 5.5, 46, ((0, 0.6), (0.3, 1.0), (1, 0.0)))
    vib('A4', 677.0, 4.4, 62, fin=1.0, fout=3.0)
    return s


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out')
    a = ap.parse_args()
    from .sampler import LIBS
    c = sorted(glob.glob(os.path.join(LIBS, 'salamander', '**', '*.sfz'), recursive=True))
    piano = 'salamander:' + os.path.relpath(c[0], os.path.join(LIBS, 'salamander'))
    s = compose(piano)
    print(s.render(a.out, chains=R13.CHAINS), len(s.log), 'events')
