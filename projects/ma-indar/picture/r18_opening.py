"""Ma-Indar round 18: the opening minute (0:00-1:21.72) with every join chosen, no dissolve (direction.md).

    python -m editor.engine projects/ma-indar/picture/r18_opening.py sweep opening
    python -m editor.engine projects/ma-indar/picture/r18_opening.py render opening --here

Round 17's shots (picture/r17_s1.json) are kept: the user criticised how they join and move, not what they show.
Each shot is cut once with half a second of picture on each side (a handle), so a join can show both: a cut, a whip
or a push-through, chosen by what the story does at that moment (JOINS: the reason on each line). The platforms
(1:00.3-1:13.75) are the treatment the user picked blind (practice/2026-12-04_treatment-map-to-footage: B).
Sound for each move is designed in r18_s1.json (editor/sfx.py), at the same times as JOINS.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from editor import moves as M, plates as PL, parallax as PX  # noqa: E402

FPS = 25
P = REPO / 'projects' / 'ma-indar'
OUT = P / '.cache' / 'r18'
SHOTS_DIR = OUT / 'shots'
H_S = 0.5                                     # handle, seconds each side
REEL_B = REPO / 'practice' / '.cache' / 'treatment-map-to-footage' / 'good.mp4'
DUR = 81.72

# (time of the join, kind, length s, params, why) — kinds: cut | whip | push
JOINS = [
    (2.90, 'cut', 0, {}, 'Polisario footage to more of it: a plain cut on the movement'),
    (5.55, 'cut', 0, {}, '"Morocco announces": the alert appears on a cut, a rise leads into it (sound)'),
    (14.20, 'cut', 0, {}, '"coincidence, or something they hide?": a hard cut to the tanks, the question lands on a hit'),
    (19.65, 'whip', 0.5, {'angle': 0}, 'a new chapter, "Morocco was always slow": the camera whips away from the war to the floods'),
    (26.30, 'cut', 0, {}, '"the disaster strikes": a cut to the Safi flood'),
    (27.48, 'cut', 0, {}, '"people are surprised": Tata, a cut on the word'),
    (28.57, 'cut', 0, {}, '"then relief comes after": the Red Crescent'),
    (30.59, 'push', 0.6, {'pb': (0.55, 0.45), 'zoom': 2.6}, '"even when the met office warned": we push into the TV bulletin'),
    (34.55, 'whip', 0.45, {'angle': 180}, '"it never reaches the road or the villages": we whip out of the TV, to the road'),
    (37.60, 'cut', 0, {}, 'the Haouz quake: a hard cut to the CCTV, on a low hit'),
    (42.77, 'cut', 0, {}, '"that tragedy took 2960 martyrs": Talat, a cut on the number'),
    (45.57, 'cut', 0, {}, 'Talat to the rescue footage'),
    (48.82, 'whip', 0.5, {'angle': 90}, 'from the rubble the camera lifts: a whip upward into the aerial'),
    (52.60, 'cut', 0, {}, 'the aerial to Nassif, who said it: a cut, on the breath before his line'),
    (60.30, 'cut', 0, {}, 'into the platforms (the picked treatment opens on the tents)'),
    (73.75, 'cut', 0, {}, 'the souk to Ksar El Kebir: a cut on motion'),
    (78.30, 'push', 0.7, {'pa': (0.5, 0.5), 'zoom': 3.0}, '"how does the alert reach every citizen in seconds?": we push out of the flood into the alert over Morocco'),
]

_S = {}


def _shots():
    """round 17's plates as shots on the output timeline, the boundaries moved onto JOINS"""
    spec = json.load(open(P / 'picture' / 'r17_s1.json'))
    shots = []
    for pl in spec['plates']:
        d = dict(pl)
        if pl['id'] == 'world_s1b':
            d = {'id': 'platforms', 'src': str(REEL_B.relative_to(P)) if REEL_B.is_relative_to(P) else str(REEL_B), 'from': 0,
                 'start': pl['start'], 'end': pl['end'], 'made': True}
        shots.append(d)
    shots[3]['end'] = 19.65                                       # the 0.3 s gap of round 17 (a fade) becomes the whip
    # 0:19.65-0:48.82 re-cut on the voice's beats (round 18's screen: 9 shots of 3.1 +- 0.7 s, a metronome): a hold on
    # "always slow ... reaction only", a run of three on "it strikes / people are surprised / relief comes after", the
    # bulletin, the road, a hold on the quake, then Talat on "2960 martyrs"
    RECUT = {'guelmim': (19.65, 26.30), 'safi_flood': (26.30, 27.48), 'tata': (27.48, 28.57), 'crescent': (28.57, 30.59),
             'bulletin': (30.59, 34.55), 'ourika': (34.55, 37.60), 'cctv': (37.60, 42.77), 'talat': (42.77, 45.57)}
    for sh in shots:
        if sh['id'] in RECUT:
            sh['start'], sh['end'] = RECUT[sh['id']]
    shots.sort(key=lambda sh: sh['start'])
    return shots


def _file(sh):
    return SHOTS_DIR / f"{sh['id']}.mp4"


def _pre(sh):
    """the handle before the shot that its source can give (a made plate starting at 0 has none)"""
    if 'photo' in sh:
        return H_S
    if sh.get('made'):
        return 0.0
    return min(H_S, sh.get('from', 0) / sh.get('speed', 1.0))


def prep(W=960, H=540):
    """each shot once, with its handles, at the draft size, no finish (the spec's final 'clean' finish applies once)"""
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    for sh in _shots():
        f = _file(sh)
        if f.exists():
            continue
        pre = _pre(sh); n = int(round((sh['end'] - sh['start'] + pre + H_S) * FPS))
        if 'photo' in sh:
            px = sh.get('parallax', {})
            PX.render(str(P / sh['photo']), str(P / sh['depth']), str(f), dur=n / FPS, fps=FPS, W=W, H=H,
                      zoom=px.get('zoom', [1.03, 1.10]), shift=px.get('shift', [-8, 2]), focus=px.get('focus', 0.5), dof=px.get('dof', 7),
                      center=px.get('center', [0.5, 0.6]), zc=px.get('zc', [0.5, 0.5]), preset='none', finish_over=None)
        elif sh.get('made'):
            src = Path(sh['src']) if Path(sh['src']).is_absolute() else P / sh['src']
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf', f'scale={W}:{H},fps={FPS}', '-frames:v', str(n),
                            '-an', '-c:v', 'libx264', '-crf', '12', '-g', '25', '-pix_fmt', 'yuv420p', str(f)], check=True)
        else:
            d = dict(sh, **{'from': sh.get('from', 0) - pre * sh.get('speed', 1.0)})
            PL.segment(d, P, f, FPS, n, W, H)
        print('shot', sh['id'], n, 'frames')


class Reader:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path)); self.next = 0; self.last = None
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def get(self, i):
        i = max(0, min(self.n - 1, i))
        if self.last is not None and i == self.next - 1:
            return self.last
        if i != self.next:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, fr = self.cap.read()
        if not ok:
            return self.last
        self.next = i + 1; self.last = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        return self.last


def shot_frame(k, T):
    sh = _S['shots'][k]
    if k not in _S['readers']:
        _S['readers'][k] = Reader(_file(sh))
    return _S['readers'][k].get(int(round((T - sh['start'] + _pre(sh)) * FPS)))


def scenes():
    return {'opening': (0.0, DUR)}


def warm(T, W):
    if 'shots' not in _S:
        prep()
        _S['shots'] = _shots(); _S['readers'] = {}


def inputs(t0, t1):
    return dict(v=2, joins=[j[:4] for j in JOINS if t0 - 1 < j[0] < t1 + 1],
                shots=[{k: v for k, v in s.items() if k not in ('why',)} for s in _shots() if s['end'] > t0 and s['start'] < t1])


def frame(T, W=960):
    Hh = W * 9 // 16
    warm(T, W)
    shots = _S['shots']
    k = max(i for i, s in enumerate(shots) if s['start'] <= T + 1e-6) if T >= shots[0]['start'] else 0
    for tc, kind, d, prm, _ in JOINS:
        if kind != 'cut' and abs(T - tc) < d / 2:
            i = max(j for j, s in enumerate(shots) if s['start'] <= tc + 1e-6)      # the incoming shot
            a, b = shot_frame(i - 1, T), shot_frame(i, T); u = (T - (tc - d / 2)) / d
            if kind == 'whip':
                img = M.whip(a, b, u, angle=prm.get('angle', 0), frames=int(d * FPS))
            else:
                pa = prm.get('pa', (0.5, 0.5)); pb = prm.get('pb', (0.5, 0.5))
                img = M.push_through(a, b, u, pa=(pa[0] * W, pa[1] * Hh), pb=(pb[0] * W, pb[1] * Hh), zoom=prm.get('zoom', 3.0))
            return M.to_u8(img)
    return M.to_u8(shot_frame(k, T))


def final(scene):
    return OUT / f'{scene}.mp4'
