"""Ma-Indar round 18: 1:21.72-2:54.83 (machinery: r15_world.py; WORLD_BEATS=r18_beats).

Round 17's beats (r17_beats.py) kept, every cross-fade between two pictures replaced by a chosen join (direction.md):
a cut where the story turns hard, a push-through where we go into a thing, a whip where we leave a place for another;
never the same move twice in a row. r15_world.frame draws the outgoing and incoming elements apart inside a join.
"""
import copy
import r17_beats as R17

CLIP, IMG, PL, PLATFORMS = R17.CLIP, R17.IMG, R17.PL, R17.PLATFORMS
SCENES = {'s2b': R17.SCENES['s2b'], 's3': R17.SCENES['s3']}
MADE = []
CAMERA = R17.CAMERA
ELEMENTS = copy.deepcopy(R17.ELEMENTS)
for e in ELEMENTS:
    e['id'] = f"{e['kind']}@{e['t0']}"


def el(kind, t0):
    return next(e for e in ELEMENTS if e['kind'] == kind and abs(e['t0'] - t0) < 1e-6)


def hard(e, t0=None, t1=None):
    """a hard edge: no fade in or out (the join does the work)"""
    if t0 is not None:
        e['t0'] = t0; e['fin'] = 0.01; e['open'] = 0.01
    if t1 is not None:
        e['t1'] = t1; e['fout'] = 0.01; e['close'] = 0.01


baraka, room, room2, hist = el('clip', 92.6), el('parallax', 104.3), el('parallax', 107.0), el('photo', 112.2)
ribbon, pol, isr, kyiv = el('ribbon', 117.4), el('clip', 133.54), el('clip', 136.5), el('clip', 141.1)
radar, chain, icons, sms = el('clip', 153.9), el('chain', 157.2), el('icons', 161.4), el('clip', 167.7)

# (time, kind, length, outgoing ids, incoming ids, params) — why on each line
JOINS = []
hard(baraka, t1=104.75); hard(room, t0=104.15)
JOINS.append((104.45, 'push', 0.6, [baraka['id']], [room['id']], {'zoom': 2.6}))      # "and a proof that ends the talk": into the photos
hard(room, t1=107.15); hard(room2, t0=107.15)                                           # photo to photo: a cut on the drift
hard(room2, t1=112.35); hard(hist, t0=112.35)                                           # to the dated photo: a cut on "and the date on them?"
hard(hist, t1=118.55); hard(ribbon, t0=117.40)
JOINS.append((118.20, 'push', 0.7, [hist['id']], [ribbon['id']], {'zoom': 2.4, 'pb': (0.70, 0.42)}))     # the dated photo becomes a card on the timeline
hard(pol, t1=136.90); hard(isr, t0=136.40)
JOINS.append((136.65, 'whip', 0.5, [pol['id']], [isr['id']], {'angle': 0}))           # "any situation": from the Sahara to Israel, sideways
hard(isr, t1=141.25); hard(kyiv, t0=141.25)                                             # Israel to Kyiv: a cut on the sirens
hard(radar, t0=153.65)
JOINS.append((153.95, 'push', 0.6, [], [radar['id']], {'zoom': 2.8}))                  # "it doesn't see missiles": into the radar
hard(radar, t1=157.30); hard(chain, t0=157.30)                                          # radar to the chain diagram: a cut
hard(chain, t1=161.60); hard(icons, t0=161.10)
JOINS.append((161.35, 'whip', 0.5, [chain['id']], [icons['id']], {'angle': 270}))     # "its main reason is natural disasters": down onto Morocco
hard(icons, t1=167.70); hard(sms, t0=167.70)                                            # "but why all this complexity?": a hard cut, a hit
# the SMS footage: its source dissolves at 65.6-66.0 (round 18's screen: a 0.5 s flash at 2:52); two clean pieces instead
_cr = sms['segs'][0][3]
sms['segs'] = [(167.7, CLIP['sms'], 61.8, _cr), (171.3, CLIP['sms'], 68.5, _cr)]
