"""Ma-Indar, opening minute (round 11): r7's score, re-spotted against the story (lesson 62).

The user, round 10: the modern palettes were "not contextual at all, it didnt match the story, the visuals vibe ...
even the previous one was better". So r7's writing stays the base and each scene is checked against this sheet:

| time | we see | the narrator says | the viewer feels | the music |
|---|---|---|---|---|
| 0:00 | Polisario fighters | 13 days after Polisario declared it is ready for war | threat, a news hook | a low war pulse |
| 0:05.5 | the alert over Morocco | Morocco launches an emergency system called Ma-Indar | a reveal | a reversed swell INTO the card, the motif with it |
| 0:10.6 | the map | one of the first in all of Africa | weight, pride with a doubt | strings open, high motif echo |
| 0:14.2 | tanks | a coincidence, or something they hide from us? | suspicion | thin under the line; then the music owns the 3.5 s room (16.8-20.3): the war pulse returns under the motif, darkened |
| 0:19.8 | flood photos (Guelmim 2014, Tata 2024) | always slow to respond; for decades, only reaction | sober memory | solo piano, low pedal |
| 0:26.0 | Safi flood, the Crescent | the disaster strikes, people are surprised, relief comes after | three beats | impact, agitation, then light |
| 0:30.5 | the TV bulletin, Ourika | warnings stayed in the TV bulletin, never reached the roads or douars | frustration, then dread | a clockwork pulse that builds; in the 1.6 s before the quake no trailer run: the ground draws breath (a reversed swell) |
| 0:37.6 | CCTV of the quake | until the Al Haouz earthquake, September 2023 | shock | the impact; the low ring carries the CCTV |
| 0:41.7 | Talat, rescue | that tragedy took 2,960 lives | grief | the lament, low and plain (no romantic violin sheen on top) |
| 0:45.6 | rescue, aerial | the slap that woke the state: managing after is no longer enough | realisation | a hard low accent on "the slap"; the lament thins to a suspension; its tail carries the 1.4 s room |
| 0:52.6 | Nassif | Morocco must move to managing risk before it strikes | a turn, resolve | the motif turns toward F major, soft |
| 1:00.3 | tents, the platforms map | real planning began: 7.6 bn dirhams, 12 relief platforms | momentum, purpose | a purposeful pulse; a lift on the map |
| 1:09.4 | Safi souk, Ksar El Kebir floods | right after, the floods exposed the last missing link | urgency, setback | darker; each flood hit drawn in by a reversed swell |
| 1:18.3 | the alert again | how does the alert reach every hand in seconds? | the open question | the motif alone, unresolved |

D minor. One motif (piano D-F-E-A: the alert's "question") that is stated with the alert, echoes the question, turns
melancholy for "always too late", becomes a lament for Al Haouz, turns toward F major for "managing risk before", drives
the planning, darkens for Safi and Ksar El Kebir, and ends unresolved on the question "in seconds?".

Sections have their own tempo so the cuts land on downbeats (picture/minute_r9a.json). No dead silence: every drop is
carried by a tail, a pedal or an impact (round 4: "the sudden silence feels weird ... it does not hit the emotion").

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_r11 OUT_DIR [--piano salamander|upright]
"""
import argparse, os
import numpy as np
from .engine import Score, Tempo
from pedalboard import Pedalboard, HighpassFilter, LowpassFilter
from . import modern as M, dsp

CB, VC, VA, VN = 'ContrabassSusVB-Quiet.sfz', 'CelloEnsSusVib-Quiet.sfz', 'ViolaEnsSusVib-Quiet.sfz', 'ViolinEnsSusVib-Quiet.sfz'
VCS, CBS, VNS, TREM = 'CelloEnsSpic.sfz', 'ContrabassSpic.sfz', 'ViolinEnsSpic.sfz', 'ViolinEnsTrem.sfz'
N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def m(name):
    """'D4' -> 62, 'Bb2' -> 46, 'C#4' -> 61"""
    acc = 1 if '#' in name else -1 if (len(name) > 2 and name[1] == 'b') else 0
    return N[name[0]] + acc + 12 * (int(name[-1]) + 1)


def compose(piano):
    T = Tempo([('A', 0, 5.55, 2, 4), ('B', 5.55, 14.2, 3, 4), ('C', 14.2, 19.8, 2, 4), ('D1', 19.8, 26.0, 2, 4),
               ('D2', 26.0, 30.5, 2, 3), ('E', 30.5, 37.6, 5, 2), ('F0', 37.6, 41.73, 1, 4), ('F', 41.73, 52.6, 4, 4),
               ('G', 52.6, 60.3, 2, 4), ('H', 60.3, 69.4, 3, 4), ('I', 69.4, 78.3, 3, 4), ('J', 78.3, 81.72, 1, 4)])
    s = Score(81.72)
    P = piano
    pn = lambda name, t, vel, dur=1.5, **k: s.note(P, m(name), t, dur, vel, bus='piano', sustain=False, **k)
    st = lambda inst, name, t, dur, vel, **k: s.note(inst, m(name), t, dur, vel, bus=k.pop('bus', 'strings'), **k)
    hall = dsp.reverb_ir(np.random.default_rng(5), seconds=3.0, predelay=0.02, damp_hz=4800)

    def swell(names, t_end, dur, vel):              # a piano chord into a hall, reversed: it rises INTO the cut at t_end
        x = M.bloom(P, [m(n) for n in names], dur, vel, s.rng, hall) * (vel / 100.0) ** 1.1
        s.add(x, t_end - dur, 'swell')
        s.log.append(dict(inst='swell', midi=m(names[0]), t=round(t_end - dur, 3), dur=dur, vel=vel, bus='swell'))

    # A: the hook (Polisario): a low spiccato ostinato, a high tremolo held, the piano's low D as the floor
    b8 = T['A']['beat'] / 2; acc = [100, 58, 70, 58, 92, 60, 76, 64]
    for bar in (1, 2):
        notes = ['D3'] * 8 if bar == 1 else ['D3'] * 6 + ['F3', 'E3']
        for i, nm in enumerate(notes):
            t = T.at('A', bar, 1 + i / 2)
            st(VCS, nm, t, b8 * 0.9, acc[i], sustain=False)
            st(CBS, 'D2' if nm == 'D3' else nm[:-1] + '2', t, b8 * 0.9, acc[i] - 8, sustain=False, bus='low')
    st(TREM, 'A4', 0.1, 5.4, 44, expr=[(0, 0.25), (0.8, 1.0), (1, 0.8)], pan=0.25)
    pn('D1', 0.02, 72, 4); pn('D2', 0.03, 66, 4)
    swell(['D2', 'A2', 'D3', 'F3', 'A3'], 5.55, 1.4, 58)          # the reveal: the music rises into the alert card

    # B: the alert and the name: the ostinato stops; the motif with the card; the strings open as the map pulls back
    st(VN, 'A5', 5.55, 3.45, 30, expr=[(0, 0.0), (0.3, 1.0), (1, 0.85)], pan=0.3)
    st(VA, 'F4', 5.55, 3.45, 34, expr=[(0, 0.0), (0.4, 1.0), (1, 0.9)], pan=-0.2)
    st(VC, 'D3', 5.55, 3.45, 36, expr=[(0, 0.0), (0.4, 1.0), (1, 0.9)])
    for t, nm in ((6.0, 'D4'), (6.72, 'F4'), (7.44, 'E4'), (8.16, 'A3')):     # an octave lower: under the voice (QA r7)
        pn(nm, t, 56, 2.0)
    st(CB, 'D2', 5.2, 2.8, 40, expr=[(0, 1.0), (0.6, 0.8), (1, 0.0)], bus='low')   # the ostinato's floor bleeds under the card
    sw = [(0, 0.3), (0.85, 1.0), (1, 0.8)]
    st(CB, 'Bb1', 9.0, 4.9, 52, expr=sw, bus='low'); st(VC, 'Bb2', 9.0, 4.9, 56, expr=sw); st(VC, 'F3', 9.02, 4.9, 52, expr=sw)
    st(VA, 'D4', 9.03, 4.9, 54, expr=sw, pan=-0.25); st(VN, 'A4', 9.05, 4.9, 56, expr=sw, pan=0.25); st(VN, 'F5', 9.6, 4.3, 50, expr=sw, pan=0.35)
    pn('Bb1', 9.0, 62, 4); pn('Bb2', 9.01, 56, 4)
    for t, nm in ((11.2, 'D6'), (11.9, 'F6'), (12.6, 'E6')):
        pn(nm, t, 48, 2.0)

    # C: "a coincidence, or something they hide?": a tremolo cluster over a low pedal; the motif's echo rings into the breath
    st(TREM, 'A4', 14.2, 2.9, 28, expr=[(0, 0.4), (0.7, 1.0), (1, 0.3)], pan=0.2); st(TREM, 'Bb4', 14.25, 2.8, 26, expr=[(0, 0.3), (0.7, 1.0), (1, 0.3)], pan=-0.2)
    st(CB, 'D2', 14.2, 6.6, 44, expr=[(0, 0.6), (0.45, 1.0), (0.8, 0.6), (1, 0.0)], bus='low')   # carries the breath into 0:20
    st(VA, 'Eb4', 15.0, 3.6, 30, expr=[(0, 0.0), (0.5, 1.0), (1, 0.2)], pan=-0.3)                  # a minor ninth over D: ominous
    # the room 16.8-20.3 (the voice rests): the war pulse of the hook returns under the motif, darkened to a tritone
    b8 = T['C']['beat'] / 2; acc = [88, 56, 64, 56, 80, 58, 70]
    for i in range(7):
        t = T.at('C', 2, 1 + i / 2)
        st(VCS, 'D3', t, b8 * 0.9, acc[i] - 6, sustain=False)
        st(CBS, 'D2', t, b8 * 0.9, acc[i] - 14, sustain=False, bus='low')
    for t, (a, b), v in zip((T.at('C', 2, 1), T.at('C', 2, 2), T.at('C', 2, 3), T.at('C', 2, 4)),
                            (('D3', 'D4'), ('F3', 'F4'), ('E3', 'E4'), ('Ab2', 'Ab3')), (62, 60, 58, 60)):
        pn(a, t, v, 2.4); pn(b, t + 0.01, v - 6, 2.4)
    st(VC, 'D3', T.at('C', 2, 1), 2.7, 44, expr=[(0, 0.2), (0.6, 1.0), (1, 0.3)])

    # D1: "always slow to respond ... built only on reaction": solo piano, low cello pedal
    for t, (a, b) in zip((19.85, 21.4, 22.95, 24.5), (('D2', 'A2'), ('Bb1', 'F2'), ('G1', 'D2'), ('A1', 'E2'))):
        r = s.rng.normal(0, 0.035); pn(a, t + r, 62, 2.6); pn(b, t + r + 0.012, 56, 2.6)
    for t, nm, v in ((20.2, 'D5', 54), (20.95, 'F5', 52), (21.7, 'E5', 50), (22.5, 'D5', 50), (23.3, 'C5', 48), (24.0, 'Bb4', 48), (24.8, 'A4', 50)):
        pn(nm, t + s.rng.normal(0, 0.04), v + 6, 2.2)
    st(VC, 'D3', 19.9, 6.0, 34, expr=[(0, 0.0), (0.2, 1.0), (1, 0.8)]); st(CB, 'D2', 19.95, 6.0, 32, expr=[(0, 0.0), (0.25, 1.0), (1, 0.7)], bus='low')
    st('CelloEnsTrem.sfz', 'D3', 25.25, 0.78, 50, expr=[(0, 0.2), (1, 1.0)], release=0.08)   # a one-beat swell into the impact

    # D2: "the disaster strikes, people are surprised, and relief comes after": an impact, agitation, then light
    pn('D1', 26.0, 104, 3); pn('A1', 26.005, 96, 3); pn('D2', 26.01, 98, 3); s.sub(26.0, f0=56, f1=28, dur=3.0, gain_db=-6)
    st(CBS, 'D2', 26.0, 0.3, 104, sustain=False, bus='low')
    b8 = T['D2']['beat'] / 2
    for i in range(6):
        st(VCS, 'D3' if i % 2 == 0 else 'F3', 26.0 + i * b8, b8 * 0.9, 70 + i * 4, sustain=False)
    st(TREM, 'D5', 26.1, 2.4, 46, expr=[(0, 0.4), (1, 1.0)], pan=0.25); st(TREM, 'F5', 26.15, 2.35, 42, expr=[(0, 0.4), (1, 1.0)], pan=-0.25)
    lite = [(0, 0.0), (0.3, 1.0), (1, 0.9)]
    for inst, nm, v, p in ((VC, 'F3', 40, 0), (VA, 'A3', 38, -0.2), (VN, 'C5', 38, 0.2), (VN, 'F5', 34, 0.35)):
        st(inst, nm, 28.55, 2.0, v, expr=lite, pan=p)
    pn('C6', 28.65, 44, 2.0)

    # E: "even when the meteorology warns, the information stays in the TV bulletin ... never reaches the douars":
    # a clockwork pulse and a harmonic climb that build into the earthquake
    b8 = T['E']['beat'] / 2
    k = 0
    for bar in range(1, 6):
        steps = (0, 1) if bar <= 3 else (0, 0.5, 1, 1.5)        # quarters under the fast narration, eighths for the build
        for i in steps:
            t = T.at('E', bar, 1 + i)
            if bar == 5 and i >= 1:
                break
            st(VNS, 'A5', t, b8 * 0.8, int(42 + 4 * k + (8 if i in (0, 1) else -6)), sustain=False, pan=0.3); k += 1
    chords = [('D3', 'F3', 'A3'), ('G2', 'D3', 'Bb3'), ('Bb2', 'F3', 'D4'), ('A2', 'E3', 'C#4'), ('A2', 'E3', 'C#4')]
    for bar, ch in enumerate(chords, 1):
        t = T.at('E', bar, 1); d = T.beats('E', 2) + 0.05
        for j, nm in enumerate(ch):
            st((VC, VC, VA)[j], nm, t + 0.01 * j, d, 38 + bar * 7, expr=[(0, 0.8), (1, 1.0)])
        pn(ch[0][:-1] + '4' if bar < 4 else 'A3', t, 46 + bar * 3, 1.2)
    swell(['D1', 'A1', 'D2', 'A2', 'D3'], 37.6, 1.3, 72)          # the voice stops at 36.4: the ground draws breath
    st(TREM, 'A5', 35.4, 2.15, 50, expr=[(0, 0.3), (1, 1.0)], release=0.12, pan=0.25); st(TREM, 'E5', 35.45, 2.1, 48, expr=[(0, 0.3), (1, 1.0)], release=0.12, pan=-0.25)
    # the earthquake (37.6): a low impact; its tail and a low pedal carry under the CCTV (no dead silence)
    pn('D1', 37.6, 112, 4); pn('A1', 37.605, 104, 4); pn('D2', 37.61, 106, 4); s.sub(37.6, f0=56, f1=26, dur=4.0, gain_db=-3)
    st(CBS, 'D2', 37.6, 0.4, 112, sustain=False, bus='low')
    st(CB, 'D2', 37.7, 4.2, 54, expr=[(0, 1.0), (0.5, 0.7), (1, 0.9)], bus='low')      # the impact blooms into a low decay
    st(VC, 'D3', 37.75, 4.1, 50, expr=[(0, 0.2), (0.35, 0.9), (1, 1.0)])                # ... that becomes the lament
    st(VC, 'A2', 37.8, 4.0, 44, expr=[(0, 0.2), (0.35, 0.9), (1, 0.9)]); st(VA, 'A3', 38.2, 3.6, 38, expr=[(0, 0.0), (0.5, 0.8), (1, 1.0)], pan=-0.2)

    # F: Al Haouz, the toll: a slow string lament; sparse high piano
    lam = [(('D2', 'D3', 'A3', 'F4', 'A4'), 'A4'), (('Bb1', 'Bb2', 'F3', 'D4', 'F4'), 'D5'), (('A1', 'F3', 'C4', 'A4', 'C5'), 'C5'), (('Bb1', 'D3', 'A3', 'E4', 'A4'), 'A4')]   # bar 4: a suspension (QA r7: pivot, don't switch)
    for bar, (ch, top) in enumerate(lam, 1):
        t = T.at('F', bar, 1); d = T.beats('F', 4) + 0.08
        shape = [(0, 0.55), (0.5, 1.0), (1, 0.85)] if bar < 4 else [(0, 0.8), (0.5, 0.7), (1, 0.35)]
        v = (40, 46, 50, 42)[bar - 1]
        insts = (CB, VC, VC, VA, VN)
        for j, nm in enumerate(ch):
            st(insts[j], nm, t + 0.012 * j, d, v - (4 if j == 0 else 0), expr=shape, bus='low' if j == 0 else 'strings', pan=(0, -0.15, 0.1, -0.25, 0.25)[j])
    for t, nm in ((42.4, 'A5'), (46.4, 'F5'), (48.0, 'E5'), (50.8, 'D5')):
        pn(nm, t, 40, 2.2)

    pn('D1', 45.57, 98, 2.6); pn('A1', 45.575, 90, 2.6); s.sub(45.57, gain_db=-12)   # "the slap that woke the state"
    st(CBS, 'D2', 45.57, 0.3, 104, sustain=False, bus='low')

    # G: Nassif, "manage the risk before it strikes": the motif turns toward F major, a soft pad under it
    pn('Bb1', 52.65, 46, 3.8); pn('F2', 52.66, 40, 3.8); pn('A2', 52.67, 36, 3.8)           # Bbmaj7: bittersweet (QA r7: not "corporate")
    pn('A1', 56.5, 46, 3.8); pn('F2', 56.51, 40, 3.8); pn('C3', 56.52, 36, 3.8)             # F/A
    st(VC, 'C3', 59.1, 1.25, 40, expr=[(0, 0.15), (1, 1.0)], release=0.25)                   # a pickup swell into "real planning"

    for t, nm in ((52.95, 'F5'), (53.9, 'A5'), (54.85, 'G5'), (55.8, 'C5'), (56.8, 'D5'), (57.75, 'F5'), (58.7, 'E5'), (59.4, 'C5')):
        pn(nm, t, 46, 1.8)
    for inst, nm, p in ((VC, 'F3', 0), (VA, 'A3', -0.2), (VN, 'C5', 0.2)):
        st(inst, nm, 52.6, 7.7, 26, expr=[(0, 0.0), (0.25, 1.0), (1, 0.9)], pan=p)

    # H: "from that moment, real planning began ... 7.6 billion ... 12 regional relief platforms": a purposeful pulse
    b8 = T['H']['beat'] / 2
    harm = [('F2', 'F3', 'A3', 'C4', 'A4'), ('D2', 'D3', 'F3', 'A3', 'D5'), ('Bb1', 'Bb2', 'F3', 'D4', 'F5')]
    for bar, ch in enumerate(harm, 1):
        for i in range(8):
            t = T.at('H', bar, 1 + i / 2)
            st(VCS, ch[1], t, b8 * 0.85, 58 + bar * 7 + (10 if i % 4 == 0 else 0), sustain=False)
        t = T.at('H', bar, 1); d = T.beats('H', 4) + 0.05
        st(CB, ch[0], t, d, 40 + bar * 5, bus='low', expr=[(0, 0.8), (1, 1.0)])
        st(VA, ch[2], t, d, 36 + bar * 5, expr=[(0, 0.8), (1, 1.0)], pan=-0.2); st(VN, ch[3], t, d, 36 + bar * 5, expr=[(0, 0.8), (1, 1.0)], pan=0.15)
        st(VN, ch[4], t + 0.02, d, 40 + bar * 6, expr=[(0, 0.7), (1, 1.0)], pan=0.3)
        for q in range(4):
            pn(ch[2 + q % 3], T.at('H', bar, 1 + q), 42 + bar * 2, 0.8)
        st(CBS, ch[0][:-1] + '2', t, b8 * 0.9, 78 + bar * 4, sustain=False, bus='low'); pn(ch[0], t, 58 + bar * 3, 2.0)   # weight (QA r7)

    swell(['F2', 'C3', 'F3', 'A3'], 64.85, 1.0, 50)               # the platforms appear on the map
    swell(['Bb1', 'F2', 'Bb2', 'D3'], 69.4, 0.9, 62)              # each flood drawn in
    swell(['G1', 'D2', 'G2', 'Bb2'], 73.75, 0.8, 62)

    # I: "Safi floods ... Ksar El Kebir ... exposed the last missing link": darker, hits on the cuts, a climb
    b8 = T['I']['beat'] / 2
    harm = [('Bb1', 'Bb2', 'F3', 'D4', 'F5'), ('G1', 'G2', 'D3', 'Bb3', 'D5'), ('A1', 'A2', 'E3', 'C#4', 'E5')]
    for bar, ch in enumerate(harm, 1):
        for i in range(8):
            t = T.at('I', bar, 1 + i / 2)
            if t > 77.95:
                break
            st(VCS, ch[1], t, b8 * 0.85, 74 + bar * 5 + (10 if i % 4 == 0 else 0), sustain=False)
        t = T.at('I', bar, 1); d = min(T.beats('I', 4) + 0.05, 78.3 - t); rel = 0.3 if bar < 3 else 2.2   # the last bar rings out
        st(CB, ch[0], t, d, 50 + bar * 5, bus='low', release=rel)
        st(VA, ch[2], t, d, 46 + bar * 5, pan=-0.2, release=rel); st(VN, ch[3], t, d, 46 + bar * 5, pan=0.15, release=rel)
        st(TREM, ch[4], t + 0.02, d, 44 + bar * 7, expr=[(0, 0.6), (1, 1.0)], pan=0.3, release=rel)
    for t in (69.4, 73.75):
        pn('D1', t, 96, 2.5); pn('A1', t + 0.005, 88, 2.5); s.sub(t, gain_db=-14); st(CBS, 'D2', t, 0.3, 100, sustain=False, bus='low')

    # J: "how does the alert reach every citizen's hand, in seconds?": the motif alone, unresolved
    for t, nm, v in ((78.55, 'D5', 56), (79.25, 'F5', 54), (79.95, 'E5', 52), (80.65, 'A4', 50)):
        pn(nm, t, v, 3.0)
    st(VN, 'A5', 78.3, 3.4, 26, expr=[(0, 0.0), (0.3, 1.0), (1, 0.7)], pan=0.3); st(CB, 'D2', 78.3, 3.4, 30, expr=[(0, 0.0), (0.3, 1.0), (1, 0.6)], bus='low')
    return s, T


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--piano', default='salamander')
    a = ap.parse_args()
    piano = 'UprightPiano.sfz'
    if a.piano == 'salamander':
        import glob
        from .sampler import LIBS
        c = sorted(glob.glob(os.path.join(LIBS, 'salamander', '**', '*.sfz'), recursive=True))
        if c:
            piano = 'salamander:' + os.path.relpath(c[0], os.path.join(LIBS, 'salamander'))
    s, T = compose(piano)
    for x in T.s:
        print(f"{x['name']:3s} {x['t0']:6.2f}-{x['t1']:6.2f}  {x['bars']} bars of {x['bpb']}  {x['bpm']:.1f} bpm")
    print(s.render(a.out, chains={'swell': {'fx': Pedalboard([HighpassFilter(55), LowpassFilter(4500)]), 'hall': 0.12, 'room': 0.0}}), len(s.log), 'notes')
