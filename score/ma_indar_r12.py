"""Ma-Indar, opening minute (round 12): a new score in a new genre, the investigative pulse.

The user, round 11: "i expected you to make something new, q new more fitting genre" (not r7 recycled); picked
"Investigative pulse" over a modern Moroccan palette (2026-12-03). The genre: the explainer-documentary score (Johnny
Harris, Sam Ellis territory), loop- and groove-based rather than through-composed: a plucked ostinato that ticks like a
clock (kalimba, with an mbira interlocking in the full sections), a low pizzicato bass, hand percussion (muted frame
drum as the heartbeat, a small shaker), low hits and reversed swells at the turns, piano only where feeling is earned.
The arrangement thins and fills with the story; the harmony is a short loop that changes colour per scene. Nothing
orchestral held, no vibrato strings, nothing synthesised (recordings: VCSL CC0, VSCO 2 CE CC0, Salamander CC BY 3.0).

The idea the whole minute hangs on: Ma-Indar is about seconds, so the music is a clock. It ticks under the threat, the
reveal and the backstory, races into the quake, and **stops for the first time at the quake** (the only silence of
the pulse, earned). It stays stopped through the grief, and starts ticking again, alone, on "managing the crisis after
it happens is no longer enough": the realisation is that time matters. From Nassif on it grows into purpose, darkens
for the floods, and is left ticking alone under the last question, "in seconds?".

| time | we see / hear said | the music |
|---|---|---|
| 0:00 | Polisario; "13 days after Polisario declared it is ready for war" | heartbeat drum, bass pizz on D, the clock (kalimba) quiet: threat |
| 0:05.5 | the alert over Morocco; "Morocco launches ... Ma-Indar" | a reversed swell into the card, a low hit, then the full loop (Dm Bb F C) |
| 0:14.2 | tanks; "a coincidence, or something they hide?" | thinned to the clock over a D pedal with an Eb rub (suspicion) |
| 0:16.8 | the voice rests 3.5 s | the groove returns full, a tom fill into the next scene |
| 0:19.8 | flood photos; "always slow to respond ... only reaction" | thinking: clock, bass, shaker; Dm Bb Gm A |
| 0:26.0 | Safi flood, the Crescent; "it strikes, people are surprised, relief comes after" | a hit, a beat of agitation, then F major rings for the relief |
| 0:30.5 | the TV bulletin, Ourika; "the warning stayed in the TV bulletin ..." | the build: a layer each bar; at 36.4 everything drops into a reversed swell |
| 0:37.6 | CCTV, the quake | the big hit; the clock stops; the low ring carries the CCTV |
| 0:41.7 | Talat, rescue; "2,960 lives"; "the slap that woke the state" | piano alone, low and slow; a hit on "the slap" |
| 0:48.8 | aerial; "managing after is no longer enough" | the clock starts again, alone |
| 0:52.6 | Nassif; "manage the risk before it strikes" | bass returns, the loop turns major (Bb F C F) |
| 1:00.3 | tents, the platforms map; "7.6 bn dirhams, 12 platforms" | full groove: purpose; a lift into the map |
| 1:09.4 | Safi souk, Ksar El Kebir; "the floods exposed the last missing link" | minor again, driving; hits drawn in by swells |
| 1:18.3 | the alert; "how does it reach every hand, in seconds?" | the clock alone over a low D, unresolved |

Tempo map: r7's sections (cuts on downbeats), 77-88 bpm in the pulse sections.

    SCORE_LIBS=~/work/score/libs python3 -m score.ma_indar_r12 OUT_DIR
"""
import argparse, glob, os
import numpy as np
from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, PeakFilter, Compressor
from .engine import Score, Tempo
from . import modern as M, dsp, sampler as S

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
BASS = 'ContrabassPizz.sfz'


def m(name):
    acc = 1 if '#' in name else -1 if (len(name) > 2 and name[1] == 'b') else 0
    return N[name[0]] + acc + 12 * (int(name[-1]) + 1)


CH = {   # chord -> (bass root, kalimba tones low to high)
    'Dm': ('D2', ['D4', 'F4', 'A4', 'D5']), 'Bb': ('Bb1', ['D4', 'F4', 'Bb4', 'D5']), 'F': ('F2', ['C4', 'F4', 'A4', 'C5']),
    'C': ('C2', ['C4', 'E4', 'G4', 'C5']), 'Gm': ('G1', ['D4', 'G4', 'Bb4', 'D5']), 'A': ('A1', ['C#4', 'E4', 'A4', 'C#5']),
    'Eb': ('D2', ['Eb4', 'G4', 'Bb4', 'D5']), 'Dsus': ('D2', ['D4', 'E4', 'A4', 'D5']),
}
PAT = [0, 2, 1, 2, 3, 2, 1, 2]           # the clock's eighth-note figure over the chord tones


def compose(piano):
    T = Tempo([('A', 0, 5.55, 2, 4), ('B', 5.55, 14.2, 3, 4), ('C', 14.2, 19.8, 2, 4), ('D1', 19.8, 26.0, 2, 4),
               ('D2', 26.0, 30.5, 2, 3), ('E', 30.5, 37.6, 5, 2), ('F0', 37.6, 41.73, 1, 4), ('F', 41.73, 52.6, 4, 4),
               ('G', 52.6, 60.3, 2, 4), ('H', 60.3, 69.4, 3, 4), ('I', 69.4, 78.3, 3, 4), ('J', 78.3, 81.72, 1, 4)])
    s = Score(81.72); rng = s.rng; P = piano
    V = 'vcsl'
    KAL = S.folder(V, 'Idiophones/Plucked Idiophones/Kalimba, Kenya')
    MBI = S.folder(V, 'Idiophones/Plucked Idiophones/Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B')
    FRAME = S.folder(V, 'Membranophones/Struck Membranophones/Frame Drum')
    BD = S.folder(V, 'Membranophones/Struck Membranophones/Bass Drum 1')
    SHK = S.folder(V, 'Idiophones/Struck Idiophones/Shaker, Small')
    TOM = S.folder(V, 'Membranophones/Struck Membranophones/Tom 1/Mallet')
    hall = dsp.reverb_ir(np.random.default_rng(5), seconds=3.0, predelay=0.02, damp_hz=4800)

    def put(x, t, bus, vel, name, dur=None):
        if dur is not None:
            n = min(x.shape[1], int(dur * dsp.SR)); x = x[:, :n].copy(); f = min(n, int(0.04 * dsp.SR))
            x[:, n - f:] *= np.linspace(1, 0, f)[None]
        t = max(0.0, t + rng.normal(0, 0.006))
        s.add(x * (vel / 127) ** 1.6, t, bus); s.log.append(dict(inst=name, t=round(t, 3), vel=vel, bus=bus))

    def kal(nm, t, vel, dur=1.2):
        put(KAL.note(m(nm), rng), t, 'pluck', vel, 'kalimba', dur)

    def mbi(nm, t, vel, dur=1.0):
        put(MBI.note(m(nm), rng), t, 'pluck2', vel, 'mbira', dur)

    def bass(nm, t, vel, dur=0.5):
        s.note(BASS, m(nm), t, dur, vel, bus='low', sustain=False)

    def pn(nm, t, vel, dur=2.0):
        s.note(P, m(nm), t, dur, vel, bus='piano', sustain=False)

    def heart(t, vel):     # the heartbeat: a muted frame drum, low
        put(FRAME.hit(rng, 'HDrumL', 'Muted'), t, 'perc', vel, 'frame')

    def shk(t, vel):
        put(SHK.hit(rng, 'Double'), t, 'perc', vel, 'shaker')

    def tom(t, vel, semis=0.0):
        put(TOM.hit(rng, semis=semis), t, 'perc', vel, 'tom')

    def hit(t, big=1.0):      # low piano + concert bass drum + sub: an impact on a cut
        pn('D1', t, int(96 * big)); pn('A1', t + 0.004, int(88 * big)); pn('D2', t + 0.008, int(90 * big))
        put(BD.hit(rng, 'v7' if big > 0.9 else 'v5'), t, 'perc', int(120 * big), 'bassdrum')
        s.sub(t, f0=56, f1=28, dur=2.2 + 2 * big, gain_db=-14 + 8 * big)

    def swell(names, t_end, dur, vel):
        x = M.bloom(P, [m(n) for n in names], dur, vel, rng, hall) * (vel / 100.0) ** 1.1
        s.add(x, t_end - dur, 'swell'); s.log.append(dict(inst='swell', t=round(t_end - dur, 3), vel=vel, bus='swell'))

    def loop(sec, chords, kv=56, mb=0, bv=0, hv=0, sv=0, until=None, per='bar'):
        """the groove over a section: chords one per bar (or per half bar); kalimba eighths (the clock), mbira
        interlocking a sixteenth later (mb>0), bass pizz on the beats (bv>0), heartbeat on 1 and the and of 2
        (hv>0), shaker on the offbeats (sv>0). `until`: stop before this time."""
        x = T[sec]; beats = x['bars'] * x['bpb']; b = x['beat']; step = 2 if per == 'half' else x['bpb']
        for k in range(beats * 2):
            t = x['t0'] + k * b / 2
            if until is not None and t >= until - 0.02:
                break
            beat = k // 2; ch = chords[(beat // step) % len(chords)]; root, tones = CH[ch]
            acc = 8 if k % (x['bpb'] * 2) == 0 else (3 if k % 2 == 0 else 0)
            kal(tones[PAT[k % 8]], t, kv + acc)
            if mb:
                mbi(tones[(PAT[k % 8] + 2) % 4][:-1] + str(int(tones[0][-1]) + 1), t + b / 4, mb + acc // 2, 0.7)
            if bv and k % 2 == 0:
                bass(root if beat % 2 == 0 else root[:-1] + str(int(root[-1]) + 1), t, bv + acc)
            if hv and (k % (x['bpb'] * 2) in (0, 3)):
                heart(t, hv + (10 if k % (x['bpb'] * 2) == 0 else 0))
            if sv and k % 2 == 1:
                shk(t, sv)

    # A: the threat. Heartbeat and bass on D, the clock quiet
    loop('A', ['Dsus'], kv=40, bv=70, hv=86)
    swell(['D2', 'A2', 'D3', 'F3', 'A3'], 5.55, 1.4, 60)
    # B: the reveal: a hit with the card, then the whole loop
    hit(5.55, 0.8)
    loop('B', ['Dm', 'Bb', 'F', 'C'], kv=58, mb=44, bv=72, hv=78, sv=40)
    # C: the question, thinned to the clock over a D pedal (Eb rub); then the room: the groove returns, a fill
    loop('C', ['Dm', 'Eb'], kv=50, until=16.9, per='half')
    s.note(BASS, m('D2'), 14.2, 0.6, 70, bus='low', sustain=False)
    x = T['C']; t_room = T.at('C', 2, 1)
    for k in range(8):
        t = t_room + k * x['beat'] / 2; ch = ['Bb', 'Bb', 'C', 'C', 'Dm', 'Dm', 'Dm', 'Dm'][k]
        kal(CH[ch][1][PAT[k]], t, 74 + (8 if k % 4 == 0 else 0)); mbi(CH[ch][1][(PAT[k] + 2) % 4][:-1] + '5', t + x['beat'] / 4, 58, 0.7)
        if k % 2 == 0:
            bass(CH[ch][0], t, 88)
        if k in (0, 3, 4):
            heart(t, 100)
        if k % 2 == 1:
            shk(t, 54)
    for i, v in enumerate((72, 78, 86, 94)):     # a tom fill into 0:19.8
        tom(T.at('C', 2, 3) + i * x['beat'] / 2, v, semis=-2 - i)
    # D1: thinking: the clock, bass, shaker; no heartbeat
    loop('D1', ['Dm', 'Bb', 'Gm', 'A'], kv=52, bv=62, sv=34, per='half')
    # D2: strikes / surprised / relief
    hit(26.0, 0.85)
    loop('D2', ['Dm'], kv=56, mb=48, bv=74, hv=84, until=28.5)
    for i in range(4):
        tom(26.0 + T['D2']['beat'] * (1 + i * 0.5), 58 + 4 * i, semis=-3)
    for nm, v in (('F2', 60), ('C3', 54), ('A3', 52), ('F4', 50)):     # relief comes after: F major rings
        pn(nm, 28.55, v, 2.0)
    kal('A4', 28.55, 60, 1.6); kal('C5', 28.9, 54, 1.6); kal('F5', 29.25, 52, 1.6)
    # E: the build, a layer each bar; at 36.4 the voice stops and everything falls into the swell
    x = T['E']
    for bar in range(1, 6):
        t0 = T.at('E', bar, 1); ch = ['Dm', 'Bb', 'F', 'A', 'A'][bar - 1]; root, tones = CH[ch]
        for k in range(x['bpb'] * 2):
            t = t0 + k * x['beat'] / 2
            if t >= 36.35:
                break
            kal(tones[PAT[k % 8]], t, 54 + 3 * bar + (8 if k == 0 else 0))
            if bar >= 2 and k % 2 == 0:
                bass(root, t, 66 + 3 * bar)
            if bar >= 2 and k % 2 == 1:
                shk(t, 34 + 4 * bar)
            if bar >= 3 and k % 2 == 0:
                heart(t, 76 + 4 * bar)
            if bar >= 4:
                mbi(tones[(PAT[k % 8] + 2) % 4][:-1] + '5', t + x['beat'] / 4, 46 + 3 * bar, 0.6)
            if bar >= 4 and k % 2 == 1:
                tom(t, 56 + 5 * bar, semis=-4)
    swell(['D1', 'A1', 'D2', 'A2', 'D3', 'F3'], 37.6, 1.25, 74)
    # the quake: the clock stops
    hit(37.6, 1.0)
    s.note('ContrabassSusVB-Quiet.sfz', m('D1') + 12, 37.7, 4.0, 52, bus='low', expr=[(0, 1.0), (0.6, 0.7), (1, 0.0)])
    # F: grief: piano alone, low and slow; a hit on "the slap that woke the state"
    for t, ch in zip((41.73, 44.45), (('D2', 'A2', 'F3', 'A3'), ('Bb1', 'F2', 'D3', 'F3'))):
        for j, nm in enumerate(ch):
            pn(nm, t + 0.02 * j, 50 - 2 * j, 3.0)
    for t, nm in ((42.9, 'A4'), (43.8, 'F4'), (45.0, 'D4')):
        pn(nm, t, 42, 1.8)
    hit(45.57, 0.6)
    for j, nm in enumerate(('G1', 'D2', 'Bb2', 'D3')):
        pn(nm, 47.17 + 0.02 * j, 46 - 2 * j, 2.5)
    # 48.82: "managing after is no longer enough": the clock starts again, alone
    x = T['F']; k = 0; t = 48.82; b8 = x['beat'] / 2
    while t < 52.55:
        root, tones = CH['A' if t < 50.8 else 'Dsus']
        kal(tones[PAT[k % 8]], t, 44 + min(10, k)); k += 1; t += b8
    s.note('ContrabassSusVB-Quiet.sfz', m('A1') + 12, 48.82, 3.6, 40, bus='low', expr=[(0, 0.0), (0.4, 1.0), (1, 0.4)])
    # G: Nassif: the loop turns major, bass returns
    loop('G', ['Bb', 'F', 'C', 'F'], kv=54, bv=60, sv=30, per='half')
    for t, nm in ((52.95, 'F5'), (54.9, 'A5'), (56.8, 'C6'), (58.7, 'A5')):
        pn(nm, t, 40, 1.8)
    swell(['F2', 'C3', 'F3', 'A3'], 60.3, 1.0, 50)
    # H: purpose: the full groove; a lift into the platforms map
    loop('H', ['F', 'C', 'Dm', 'Bb'], kv=60, mb=50, bv=78, hv=84, sv=44, per='half')
    for t in (60.3, 63.33, 66.37):
        for j, nm in enumerate(('F3', 'A3', 'C4')):
            pn(nm, t + 0.01 * j, 44, 0.9)
    swell(['F2', 'C3', 'F3', 'A3', 'C4'], 64.85, 0.9, 48)
    # I: the floods: minor again, driving; hits drawn in by swells
    swell(['Bb1', 'F2', 'Bb2', 'D3'], 69.4, 0.9, 62)
    hit(69.4, 0.8)
    loop('I', ['Dm', 'Bb', 'Gm', 'A'], kv=62, mb=52, bv=80, hv=88, sv=46, until=77.9, per='half')
    for t in np.arange(69.4, 77.5, T['I']['beat'] * 2):
        tom(t + T['I']['beat'], 54, semis=-5)
    swell(['G1', 'D2', 'G2', 'Bb2'], 73.75, 0.8, 62)
    hit(73.75, 0.8)
    # J: the question: the clock alone over a low D, unresolved
    s.note(BASS, m('D2'), 78.3, 0.6, 74, bus='low', sustain=False)
    s.note('ContrabassSusVB-Quiet.sfz', m('D2'), 78.35, 3.4, 40, bus='low', expr=[(0, 0.0), (0.3, 1.0), (1, 0.7)])
    x = T['J']
    for k in range(x['bpb'] * 2):
        kal(CH['Dsus'][1][PAT[k]], 78.3 + k * x['beat'] / 2, 52 - k)
    return s, T


CHAINS = {
    'pluck': {'fx': Pedalboard([HighpassFilter(160), PeakFilter(2600, -3.5, 0.8), LowpassFilter(7000)]), 'hall': 0.22, 'room': 0.25},
    'pluck2': {'fx': Pedalboard([HighpassFilter(220), PeakFilter(2600, -4.0, 0.8), LowpassFilter(5500)]), 'hall': 0.30, 'room': 0.15},
    'perc': {'fx': Pedalboard([HighpassFilter(35), PeakFilter(3000, -3.0, 0.8), LowpassFilter(8000),
                               Compressor(threshold_db=-18, ratio=2.5, attack_ms=8, release_ms=120)]), 'hall': 0.10, 'room': 0.30},
    'swell': {'fx': Pedalboard([HighpassFilter(55), LowpassFilter(4500)]), 'hall': 0.12, 'room': 0.0},
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out')
    a = ap.parse_args()
    from .sampler import LIBS
    c = sorted(glob.glob(os.path.join(LIBS, 'salamander', '**', '*.sfz'), recursive=True))
    piano = 'salamander:' + os.path.relpath(c[0], os.path.join(LIBS, 'salamander'))
    s, T = compose(piano)
    print(s.render(a.out, chains=CHAINS), len(s.log), 'events')
