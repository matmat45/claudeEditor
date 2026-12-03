"""Ma-Indar, opening minute: the modern score (video round 10), two palettes for a blind test.

The user on the r7 score (strings and grand piano, video round 5): "too classic ... in this case it feels just a bit off"
(the second time, after audio r12). Not criticised, so kept: the composition of `score/ma_indar_r7.py` (sections on the
cuts, the motif D-F-E-A, the harmony, the impacts, no dead silence). Changed: the sound world, made from recordings
(`score/modern.py`), never synthesised.

Brief
- Feeling: a question that will not go away; tension under information, one earned lament (Al Haouz), resolve, then
  the question again.
- One idea: the motif is the alert's question; everything else is texture and pulse around it.
- Sound's role: thinking music under the narration (sparse, under 2 kHz, about 2 onsets a second at most), feeling only
  at Al Haouz; carries the cuts (pulse stops on the alert, impacts on the quake and the floods).
- Bible rules that apply: modern palette, no drone that stays, no dead silence, no sound that announces itself, every
  sound ducks under the voice, no orchestral section sound, nothing synthesised from scratch.
- A "felt": felt piano (soft layers, slow hammer, dark, tape wobble and saturation) carries motif and harmony, left to
  ring; frozen piano (a note's decay held) only where feeling is earned (the hook's question, the quake's tail, the
  lament); a gong pitched down for the quake's ring; no string sound at all (QA r10); pulses from muted piano; a bowed cymbal pitched down for air; reversed piano blooms into the turns. No drums.
- B "pulse": the same harmony (felt piano) and frozen piano, but the thinking sections ride a pulse of soft marimba and log drum with a
  low bass-drum heartbeat on the downbeats; the motif on marimba with echoes on the tempo; felt piano for the lament.
A generic shortcut a fresh ear could call out: a "felt piano + pads" palette is common in documentaries. Why it is
here anyway: the user asked for this family by name in the bible's alternatives, and the composition, not the
palette, carries the identity (the motif, the climbs, the hits on the cuts).

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_r10 OUT_DIR --palette A|B
"""
import argparse, glob, os
import numpy as np
from pedalboard import (Pedalboard, HighpassFilter, LowpassFilter, LadderFilter, PeakFilter, LowShelfFilter, Compressor, Distortion)
from .engine import Score, Tempo
from . import modern as M, dsp, sampler as S
from .dsp import SR

MAR, PERC = 'Marimba.sfz', 'GM-StylePerc.sfz'
KICK, LOG_LO, LOG_HI = 36, 77, 76          # GM-StylePerc.sfz keys (read on the Studio): bass drum, log drums low and high
N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def m(name):
    acc = 1 if '#' in name else -1 if (len(name) > 2 and name[1] == 'b') else 0
    return N[name[0]] + acc + 12 * (int(name[-1]) + 1)


def chains(kind):
    L24, L12 = LadderFilter.Mode.LPF24, LadderFilter.Mode.LPF12
    return {
        'felt': {'fx': Pedalboard([HighpassFilter(45), Distortion(drive_db=2.5), LadderFilter(mode=L12, cutoff_hz=2000, resonance=0.08, drive=1.3),
                                   PeakFilter(330, -3.5, 0.9), PeakFilter(2400, -3.0, 0.8),
                                   Compressor(threshold_db=-26, ratio=2.0, attack_ms=12, release_ms=220)]), 'hall': 0.30, 'room': 0.40},
        'pulse': {'fx': Pedalboard([HighpassFilter(60), LadderFilter(mode=L24, cutoff_hz=1600, resonance=0.12), PeakFilter(3000, -3.0, 0.8),
                                    Compressor(threshold_db=-24, ratio=2.5, attack_ms=5, release_ms=120)]), 'hall': 0.16, 'room': 0.30},
        'texture': {'fx': Pedalboard([HighpassFilter(90), PeakFilter(320, -5.0, 0.7), LadderFilter(mode=L12, cutoff_hz=3200, resonance=0.0),
                                      PeakFilter(2500, -3.0, 0.7)]), 'hall': 0.45, 'room': 0.0},
        'bloom': {'fx': Pedalboard([HighpassFilter(70), LowpassFilter(3500)]), 'hall': 0.20, 'room': 0.0},
        'air': {'fx': Pedalboard([HighpassFilter(250), LowpassFilter(4200), PeakFilter(2500, -4.0, 0.7)]), 'hall': 0.5, 'room': 0.0},
        'perc': {'fx': Pedalboard([HighpassFilter(32), LowShelfFilter(80, 2.0), LowpassFilter(1800),
                                   Compressor(threshold_db=-22, ratio=3.0, attack_ms=8, release_ms=150)]), 'hall': 0.14, 'room': 0.35},
    }


def compose(kind, piano):
    T = Tempo([('A', 0, 5.55, 2, 4), ('B', 5.55, 14.2, 3, 4), ('C', 14.2, 19.8, 2, 4), ('D1', 19.8, 26.0, 2, 4),
               ('D2', 26.0, 30.5, 2, 3), ('E', 30.5, 37.6, 5, 2), ('F0', 37.6, 41.73, 1, 4), ('F', 41.73, 52.6, 4, 4),
               ('G', 52.6, 60.3, 2, 4), ('H', 60.3, 69.4, 3, 4), ('I', 69.4, 78.3, 3, 4), ('J', 78.3, 81.72, 1, 4)])
    s = Score(81.72, seed=10 if kind == 'A' else 11); P = piano; B_ = kind == 'B'
    hall = dsp.reverb_ir(np.random.default_rng(5), seconds=3.0, predelay=0.02, damp_hz=4800)

    def felt(name, t, vel, dur=1.6, **k):         # the softest layers, a slow hammer (felt), dark bus
        s.note(P, m(name), t, dur, int(vel * 0.8), bus='felt', sustain=False, attack=0.012, **k)

    def motif(name, t, vel, dur=1.8):
        if not B_:
            felt(name, t, vel, dur); return
        for tt, g in M.echoes(t, 0.75 * T_beat(t), n=2, decay=0.38):    # marimba, echoes on the tempo
            s.note(MAR, m(name), tt, 0.6, int(vel * 0.9 * g ** 0.8), bus='pulse', sustain=False, pan=(0.25 if tt > t else 0) * (1 if int(tt * 7) % 2 else -1))

    def T_beat(t):
        x = [q for q in T.s if q['t0'] <= t < q['t1']]
        return (x[0] if x else T.s[-1])['beat']

    def mute(name, t, vel, step=None, n=0):        # a muted pulse note (A: felt piano; B: marimba), echoes optional
        if not B_ and m(name) < m('A2'):           # a low muted piano read as a rubbery synth bass (Hydrogen QA r10)
            name = name[:-1] + str(int(name[-1]) + 1)
        for tt, g in (M.echoes(t, step, n) if step else [(t, 1.0)]):
            if B_:
                s.note(MAR, m(name), tt, 0.14, int(vel * g), bus='pulse', sustain=False, release=0.06)
            else:
                s.note(P, m(name), tt, 0.16, int(vel * 0.75 * g), bus='pulse', sustain=False, release=0.07, attack=0.008)

    def perc(key, t, vel, pitch=0.0):
        if B_:
            s.note(PERC, key, t, 0.5, vel, bus='perc', sustain=False, detune=pitch * 100, human=True)

    def pad(inst, name, t, dur, vel, expr=((0, 0.0), (0.3, 1.0), (1, 0.85)), pan=0.0, bus='texture'):
        frozen = inst == P                          # frozen piano: the decay held, every grain even
        x = M.shape(M.cloud(inst, m(name), dur, vel, s.rng, norm=frozen, src=(0.12, 0.7) if frozen else (0.25, 0.85)), expr) * (vel / 100.0) ** 1.1
        if pan:
            ang = (pan + 1) * np.pi / 4; x = np.vstack([x[0] * np.cos(ang), x[1] * np.sin(ang)]) * np.sqrt(2)
        s.add(x, t, bus); s.log.append(dict(inst='cloud:' + inst, midi=m(name), t=round(t, 3), dur=round(dur, 3), vel=vel, bus=bus))

    def chord_pad(names, t, dur, vel, expr=((0, 0.0), (0.3, 1.0), (1, 0.85))):   # frozen piano (QA r10: string clouds read as synth strings)
        for j, nm in enumerate(names):
            pad(P, nm, t + 0.03 * j, dur, vel - 3 * j, expr, pan=(-0.3, 0.3)[j % 2] * (j > 0))

    gong_src = S.one_shot('Percussion/gongHit_p.wav'); scrape_src = S.one_shot('Percussion/gongscrape_pp.wav')

    def metal(src, t, dur, gain_db, semis, expr=((0, 0.0), (0.15, 1.0), (0.7, 0.7), (1, 0.0))):   # bowed / struck metal, pitched down
        x = S.pitch(src, SR, semis)[:, :int(dur * SR)]
        s.add(M.shape(x, list(expr)), t, 'air', gain_db)

    def felt_chord(names, t, dur, vel):            # harmony on the felt piano, left to ring (no pad, no drone)
        for j, nm in enumerate(names):
            felt(nm, t + 0.012 * j + s.rng.normal(0, 0.006), vel - 3 * j, dur)

    def bloom(names, t_end, dur, vel):
        x = M.bloom(P, [m(n) for n in names], dur, vel, s.rng, hall) * (vel / 100.0) ** 1.1
        s.add(x, t_end - dur, 'bloom')

    air_src = S.one_shot('Percussion/susCymb1-bow-1.wav')

    def air(t, dur, gain_db, semis=-12):           # a bowed cymbal an octave down: air without a drone
        x = S.pitch(air_src, SR, semis)[:, :int(dur * SR)]
        s.add(M.shape(x, [(0, 0.0), (0.35, 1.0), (0.75, 0.8), (1, 0.0)]), t, 'air', gain_db)

    def hit(t, strength=1.0):                       # low piano cluster + sub (+ B: the bass drum)
        felt('D1', t, int(104 * strength), 4); felt('A1', t + 0.005, int(96 * strength), 4)
        s.note(P, m('D2'), t + 0.01, 4, int(98 * strength), bus='low', sustain=False)
        s.sub(t, f0=56, f1=27, dur=3.5, gain_db=-4 - 8 * (1 - strength))
        perc(KICK, t, int(118 * strength), pitch=-4)

    # A (0-5.55): the hook. A low muted pulse in eighths, air above it, the low D as the floor
    b8 = T['A']['beat'] / 2; acc = [100, 56, 70, 56, 90, 58, 74, 62]
    for bar in (1, 2):
        notes = ['D2'] * 8 if bar == 1 else ['D2'] * 6 + ['F2', 'E2']
        for i, nm in enumerate(notes):
            t = T.at('A', bar, 1 + i / 2)
            mute(nm, t, acc[i] - 8)
            if B_ and i in (0, 4):
                perc(LOG_LO, t, 70 if i == 0 else 56)
        if B_:
            perc(KICK, T.at('A', bar, 1), 70 if bar == 1 else 84, pitch=-4)   # bar 1 soft: the first word (QA r10)
    air(0.05, 5.6, -8)
    felt('D1', 0.02, 66, 4); felt('D2', 0.03, 60, 4)

    # B (5.55-14.2): the alert and the name. The pulse stops; the motif with the card; the texture opens with the map
    felt_chord(['D3', 'A3', 'F4'], 5.55, 3.4, 40)
    for t, nm in ((6.0, 'D4'), (6.72, 'F4'), (7.44, 'E4'), (8.16, 'A3')):
        motif(nm, t, 58)
    bloom(['Bb1', 'F2', 'D3', 'A3'], 9.0, 1.3, 46)
    felt_chord(['F2', 'D3', 'A3', 'F4'], 9.02, 5.0, 46)
    felt('Bb1', 9.0, 60, 4); felt('Bb2', 9.01, 54, 4)
    for t, nm in ((11.2, 'D6'), (11.9, 'F6'), (12.6, 'E6')):
        motif(nm if not B_ else nm[:-1] + '5', t, 44, 2.0)

    # C (14.2-19.8): "a coincidence, or something they hide?": a close cluster in the clouds, a low pedal, the echo
    pad(P, 'A4', 14.2, 4.6, 34, expr=((0, 0.3), (0.6, 1.0), (1, 0.3)), pan=0.25)
    pad(P, 'Bb4', 14.3, 4.4, 30, expr=((0, 0.2), (0.6, 1.0), (1, 0.3)), pan=-0.25)
    pad(P, 'D2', 14.2, 6.6, 46, expr=((0, 0.6), (0.45, 1.0), (0.8, 0.6), (1, 0.0)))
    pad(P, 'Eb4', 15.0, 3.8, 30, expr=((0, 0.0), (0.5, 1.0), (1, 0.2)), pan=-0.3)
    metal(scrape_src, 14.3, 5.2, -10, -7)
    air(14.4, 5.0, -14, semis=-17)
    for t, nm in ((16.9, 'D6'), (17.35, 'F6'), (17.8, 'E6')):
        motif(nm if not B_ else nm[:-1] + '5', t, 40, 2.4)

    # D1 (19.8-26.0): "always slow to respond": A: felt piano alone over a low cloud; B: a light marimba arpeggio
    chords = (('D2', 'A2', 'F3'), ('Bb1', 'F2', 'D3'), ('G1', 'D2', 'Bb2'), ('A1', 'E2', 'C#3'))
    for t, ch in zip((19.85, 21.4, 22.95, 24.5), chords):
        r = s.rng.normal(0, 0.03)
        felt(ch[0], t + r, 58, 2.6); felt(ch[1], t + r + 0.012, 52, 2.6)
        if B_:
            for q in (0, 2, 3):                     # under the narration: about 2 attacks a second with the melody
                mute(ch[(q % 2) + 1][:-1] + str(int(ch[(q % 2) + 1][-1]) + 1), t + q * 0.3875, 54 - 6 * (q % 2))
            perc(KICK, t, 64, pitch=-5)
    for t, nm, v in ((20.2, 'D5', 54), (20.95, 'F5', 52), (21.7, 'E5', 50), (22.5, 'D5', 50), (23.3, 'C5', 48), (24.0, 'Bb4', 48), (24.8, 'A4', 50)):
        felt(nm, t + s.rng.normal(0, 0.04), v + 4, 2.2)
    bloom(['D2', 'A2', 'D3', 'F3'], 26.0, 0.8, 48)

    # D2 (26.0-30.5): "the disaster strikes ... relief comes after": an impact, agitation, then light
    hit(26.0, 0.92)
    b8 = T['D2']['beat'] / 2
    for i in range(6):
        mute('D3' if i % 2 == 0 else 'F3', 26.0 + i * b8, 66 + i * 4)
        if B_ and i % 2 == 0:
            perc(LOG_LO, 26.0 + i * b8, 60 + i * 3)
    felt_chord(['F3', 'A3', 'C5'], 28.5, 2.2, 42)
    felt('C6', 28.65, 44, 2.0); felt('F2', 28.55, 46, 2.0)

    # E (30.5-37.6): "the information stays in the TV bulletin": a clockwork pulse and a climb into the earthquake
    b8 = T['E']['beat'] / 2; k = 0
    for bar in range(1, 6):
        steps = (0, 1) if bar <= 3 else (0, 0.5, 1, 1.5)
        for i in steps:
            t = T.at('E', bar, 1 + i)
            if bar == 5 and i >= 1:
                break
            mute('A4', t, int(46 + 4 * k + (8 if i in (0, 1) else -6))); k += 1
        if B_:
            perc(KICK, T.at('E', bar, 1), 60 + bar * 7, pitch=-4)
    climb = [('D3', 'F3', 'A3'), ('G2', 'D3', 'Bb3'), ('Bb2', 'F3', 'D4'), ('A2', 'E3', 'C#4'), ('A2', 'E3', 'C#4')]
    for bar, ch in enumerate(climb, 1):
        t = T.at('E', bar, 1); d = T.beats('E', 2) + 0.1
        felt_chord(list(ch), t, d + 0.3, 36 + bar * 5)
        felt(ch[0][:-1] + '4' if bar < 4 else 'A3', t, 44 + bar * 3, 1.2)
    run = ['D3', 'E3', 'F3', 'G3', 'A3', 'Bb3', 'C#4', 'D4']
    t0 = T.at('E', 5, 1); step = (37.55 - t0) / len(run)
    for i, nm in enumerate(run):
        mute(nm, t0 + i * step, 72 + i * 4)
        if B_:
            perc(LOG_LO if i < 4 else LOG_HI, t0 + i * step, 60 + i * 5)
    bloom(['D1', 'A1', 'D2', 'A2', 'D3'], 37.6, 1.6, 66)

    # the earthquake (37.6): the impact; its tail and a low cloud carry under the CCTV, then become the lament
    hit(37.6, 1.0)
    metal(gong_src, 37.6, 6.0, -4, -7, expr=((0, 1.0), (0.6, 0.6), (1, 0.0)))      # the quake rings out in metal
    pad(P, 'D2', 37.7, 4.4, 52, expr=((0, 0.6), (0.5, 0.8), (1, 0.9)))
    pad(P, 'A2', 37.8, 4.1, 42, expr=((0, 0.2), (0.35, 0.9), (1, 0.9)))
    air(38.2, 3.8, -16, semis=-19)

    # F (41.73-52.6): Al Haouz, the toll: the one feeling moment. A slow lament in clouds, sparse high felt piano
    lam = [(('D2', 'D3', 'A3', 'F4', 'A4'), 'A4'), (('Bb1', 'Bb2', 'F3', 'D4', 'F4'), 'D5'), (('A1', 'F3', 'C4', 'A4', 'C5'), 'C5'),
           (('Bb1', 'D3', 'A3', 'E4', 'A4'), 'A4')]
    for bar, (ch, top) in enumerate(lam, 1):
        t = T.at('F', bar, 1); d = T.beats('F', 4) + 0.6
        shp = ((0, 0.45), (0.45, 1.0), (1, 0.8)) if bar < 4 else ((0, 0.8), (0.5, 0.7), (0.85, 0.35), (1, 0.0))
        v = (42, 48, 52, 44)[bar - 1]
        chord_pad(list(ch), t, d + (1.6 if bar == 4 else 0), v, expr=shp)       # the last bar rings into Nassif (QA r10: a cliff at 0:54)
        pad(P, top, t + 0.05, d + (1.6 if bar == 4 else 0), v + 2, expr=shp, pan=0.3)
        felt(ch[0], t, 40 + bar * 2, 3.0)
    for t, nm in ((42.4, 'A5'), (45.3, 'F5'), (48.0, 'E5'), (50.8, 'D5')):
        felt(nm, t, 42, 2.4)
    if not B_:
        air(44.0, 8.0, -18, semis=-12)

    # G (52.6-60.3): Nassif, "manage the risk before": the motif turns toward F major, a soft cloud under it
    felt('Bb1', 52.65, 46, 3.8); felt('F2', 52.66, 40, 3.8); felt('A2', 52.67, 36, 3.8)
    felt('A1', 56.5, 46, 3.8); felt('F2', 56.51, 40, 3.8); felt('C3', 56.52, 36, 3.8)
    for t, nm in ((52.95, 'F5'), (53.9, 'A5'), (54.85, 'G5'), (55.8, 'C5'), (56.8, 'D5'), (57.75, 'F5'), (58.7, 'E5'), (59.4, 'C5')):
        motif(nm if not B_ else nm[:-1] + '4', t, 46, 1.8)
    bloom(['F2', 'C3', 'F3', 'A3'], 60.3, 1.2, 50)

    # H (60.3-69.4): "real planning began ... 12 regional relief platforms": a purposeful pulse
    b8 = T['H']['beat'] / 2
    harm = [('F2', 'F3', 'A3', 'C4', 'A4'), ('D2', 'D3', 'F3', 'A3', 'D5'), ('Bb1', 'Bb2', 'F3', 'D4', 'F5')]
    for bar, ch in enumerate(harm, 1):
        for i in range(8):
            t = T.at('H', bar, 1 + i / 2)
            mute(ch[1], t, 56 + bar * 6 + (10 if i % 4 == 0 else 0))
            if B_ and i in (0, 3, 6):
                perc(LOG_LO, t, 58 + bar * 4)
        if B_:
            perc(KICK, T.at('H', bar, 1), 76 + bar * 4, pitch=-4); perc(KICK, T.at('H', bar, 3), 62 + bar * 4, pitch=-4)
        t = T.at('H', bar, 1); d = T.beats('H', 4) + 0.3
        for q in range(4):
            felt(ch[2 + q % 3], T.at('H', bar, 1 + q), 42 + bar * 2, 0.8)
        felt(ch[0], t, 56 + bar * 3, 2.0)

    # I (69.4-78.3): "Safi floods ... Ksar El Kebir ... the last missing link": darker, impacts on the cuts, rings out
    b8 = T['I']['beat'] / 2
    harm = [('Bb1', 'Bb2', 'F3', 'D4', 'F5'), ('G1', 'G2', 'D3', 'Bb3', 'D5'), ('A1', 'A2', 'E3', 'C#4', 'E5')]
    for bar, ch in enumerate(harm, 1):
        for i in range(8):
            t = T.at('I', bar, 1 + i / 2)
            if t > 77.95:
                break
            mute(ch[1], t, 70 + bar * 5 + (10 if i % 4 == 0 else 0))
            if B_ and i in (0, 3, 6):
                perc(LOG_LO, t, 64 + bar * 4)
        if B_ and bar < 3:
            perc(KICK, T.at('I', bar, 3), 74 + bar * 4, pitch=-4)
        t = T.at('I', bar, 1); d = min(T.beats('I', 4) + 0.3, 78.3 - t) + (2.4 if bar == 3 else 0)
        felt_chord([ch[0], ch[2], ch[3]], t, d, 46 + bar * 4)
    for t in (69.4, 73.75):
        hit(t, 0.8)

    # J (78.3-81.72): "how does the alert reach every citizen's hand, in seconds?": the motif alone, unresolved
    for t, nm, v in ((78.55, 'D5', 56), (79.25, 'F5', 54), (79.95, 'E5', 52), (80.65, 'A4', 50)):
        motif(nm if not B_ else nm[:-1] + str(int(nm[-1]) - 1), t, v, 3.0)
    felt('D2', 78.3, 40, 3.4)

    if 'felt' in s.buses:                           # a little tape on the felt piano
        s.buses['felt'] = M.wobble(s.buses['felt'], np.random.default_rng(12), cents=5.0, rate=0.33)   # between "too clean" (QA r10b) and "grainy warble" (QA r10d)
    return s, T


def salamander():
    c = sorted(glob.glob(os.path.join(S.LIBS, 'salamander', '**', '*.sfz'), recursive=True))
    return 'salamander:' + os.path.relpath(c[0], os.path.join(S.LIBS, 'salamander'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--palette', default='A', choices=['A', 'B'])
    a = ap.parse_args()
    s, T = compose(a.palette, salamander())
    print(s.render(a.out, chains=chains(a.palette)), len(s.log), 'notes')
    import json                                     # the sections, for the level contour (score/fader.py)
    json.dump([[x['name'], x['t0'], x['t1']] for x in T.s], open(os.path.join(a.out, 'sections.json'), 'w'))
