"""Pause map: speech/non-speech gaps of the take and which gap separates each pair of script blocks.

gaps   = runs of frames below -40 dB lasting >= 150 ms (frame indices, 5 ms hop). Gap ids are the indices into this
         list and are referenced by decision lists ("gap": id). They are deterministic for a given take.
bounds = for every block boundary, the gap nearest to the transcript's estimate (None if no gap >= 150 ms).
bt     = per block (start, end) from the transcript (coarse, used to window the forced aligner).
"""
import difflib, json
import numpy as np
from .project import H
from . import script as S

SPEECH = -40


def build_map(P):
    db = P.db()
    ns = db < SPEECH
    gaps = []
    i = 0
    while i < len(ns):
        if ns[i]:
            j = i
            while j < len(ns) and ns[j]:
                j += 1
            if (j - i) * H >= 0.15:
                gaps.append([i, j])
            i = j
        else:
            i += 1
    blocks = S.parse_blocks(open(P.script_path, encoding='utf-8').read())
    sw, sb = [], []
    for bi, b in enumerate(blocks):
        for w in S.toks(b[3]):
            sw.append(w); sb.append(bi)
    tw, tt = [], []
    for a, b_, w in P.transcript_words():
        for x in S.toks(w):
            tw.append(x); tt.append((a, b_))
    sm = difflib.SequenceMatcher(None, sw, tw, autojunk=False)
    m = [None] * len(sw)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                m[i1 + k] = j1 + k
    bt = []
    for bi in range(len(blocks)):
        idx = [m[i] for i in range(len(sw)) if sb[i] == bi and m[i] is not None]
        bt.append((tt[min(idx)][0], tt[max(idx)][1]))
    gmid = np.array([(g[0] + g[1]) / 2 * H for g in gaps])

    def find_gap(tm, tol=0.6):
        k = int(np.argmin(np.abs(gmid - tm)))
        return k if abs(gmid[k] - tm) <= tol else None
    bounds = []
    for bi in range(len(blocks) - 1):
        est = (bt[bi][1] + bt[bi + 1][0]) / 2
        bounds.append(dict(after=blocks[bi][0], before=blocks[bi + 1][0], est=round(est, 2), gap=find_gap(est),
                           scene=blocks[bi][0].split('.')[0] != blocks[bi + 1][0].split('.')[0]))
    M = dict(gaps=gaps, bounds=bounds, bt=bt, blocks=[b[:2] for b in blocks])
    P.save('map.json', M)
    return M


def inventory(P):
    """Every pause with block, punctuation and the script words around it: the table used to write pacing decisions.
    (Word context comes from the forced alignment when available, else from the transcript.)"""
    M = P.load('map.json')
    try:
        A = P.load('words_aligned.json')
    except FileNotFoundError:
        A = None
    rows = []
    for k, (i, j) in enumerate(M['gaps']):
        t0, t1 = i * H, j * H
        if A:
            before = [w for w in A if w['e'] <= t0 + 0.12]
            after = [w for w in A if w['s'] >= t1 - 0.12]
            b = before[-1] if before else None
            a = after[0] if after else None
            rows.append(dict(id=k, t=round(t0, 2), len=round(t1 - t0, 2), block=b['block'] if b else None,
                             boundary=bool(b and a and b['block'] != a['block']),
                             before=' '.join(w['word'] for w in before[-3:]), after=' '.join(w['word'] for w in after[:3])))
        else:
            rows.append(dict(id=k, t=round(t0, 2), len=round(t1 - t0, 2)))
    P.save('inventory.json', rows)
    return rows
