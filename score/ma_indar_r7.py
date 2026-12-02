"""Ma-Indar, opening minute (picture r7): the score, composed to the picture.

D minor. One motif (piano D-F-E-A: the alert's "question") that is stated with the alert, echoes the question, turns
melancholy for "always too late", becomes a lament for Al Haouz, turns toward F major for "managing risk before", drives
the planning, darkens for Safi and Ksar El Kebir, and ends unresolved on the question "in seconds?".

Sections have their own tempo so the cuts land on downbeats (picture/minute_r7.json). No dead silence: every drop is
carried by a tail, a pedal or an impact (round 4: "the sudden silence feels weird ... it does not hit the emotion").

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_r7 OUT_DIR [--piano salamander|upright]
"""
import argparse, os
from .engine import Score, Tempo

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
    st(TREM, 'A4', 14.2, 4.4, 34, expr=[(0, 0.4), (0.6, 1.0), (1, 0.4)], pan=0.2); st(TREM, 'Bb4', 14.25, 4.3, 30, expr=[(0, 0.3), (0.6, 1.0), (1, 0.3)], pan=-0.2)
    st(CB, 'D2', 14.2, 6.6, 44, expr=[(0, 0.6), (0.45, 1.0), (0.8, 0.6), (1, 0.0)], bus='low')   # carries the breath into 0:20
    st(VA, 'Eb4', 15.0, 3.6, 30, expr=[(0, 0.0), (0.5, 1.0), (1, 0.2)], pan=-0.3)                  # a minor ninth over D: ominous
    for t, nm in ((16.9, 'D6'), (17.35, 'F6'), (17.8, 'E6')):
        pn(nm, t, 44, 2.5)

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
    run = ['D3', 'E3', 'F3', 'G3', 'A3', 'Bb3', 'C#4', 'D4']
    t0 = T.at('E', 5, 1); step = (37.55 - t0) / len(run)
    for i, nm in enumerate(run):
        st(VCS, nm, t0 + i * step, step * 0.9, 78 + i * 4, sustain=False); st(CBS, nm[:-1] + str(int(nm[-1]) - 1), t0 + i * step, step * 0.9, 74 + i * 4, sustain=False, bus='low')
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
        st(VN, top[:-1] + str(int(top[-1]) + 1) if bar in (2, 3) else top, t + 0.03, d, v + 4, expr=shape, pan=0.3)
    for t, nm in ((42.4, 'A5'), (45.3, 'F5'), (48.0, 'E5'), (50.8, 'D5')):
        pn(nm, t, 40, 2.2)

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
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--piano', default='salamander')   # r7 as delivered (round 5)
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
    print(s.render(a.out), len(s.log), 'notes')
