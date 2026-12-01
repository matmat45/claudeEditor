"""Paceout renderer: applies a decision list (edits/edits_vN.json) to the cleaned source, non-destructively.

Speech is copied sample-for-sample from the cleaned source; only pauses change. Inserted time is digital silence (the
voice chain lays one continuous room tone under everything).

Decision list:
  "edits": [
     {"gap": id, "target": s, "where": "...", "why": "..."}       lengthen/shorten analysed pause `id` (data/map.json)
     {"at": t, "target": s, "confirmed": true}                    insert at an exact source time (a verified dip)
     {"at": t, "target": s, "fade": 0.03, "confirmed": true}      no dip between the words: fade out/in around t
  ]
  "cut":     [{"from_gap": a, "to_gap": b, "target": s}]           remove everything between two pauses (incl. speech)
  "stretch": {"5.4": 1.08}                                        slow a block by PSOLA, phrase by phrase

Guards (the render fails rather than produce a damaged word):
  - WORD GUARD: no edit boundary inside an aligned word. Inside a reliable word span an edit needs >= 150 ms of silence
    (stop closures inside words measured <= 110 ms); in number wildcards / low-confidence spans >= 100 ms and an analysed
    pause; points marked "confirmed" by the user are exempt.
  - edits never overlap; copied audio is verified identical to the cleaned source.
  - PSOLA is seeded per phrase (Praat's overlap-add is otherwise random in unvoiced parts): renders are reproducible.
Output: renders/paced_<ver>.wav (+ .log.json: per-edit log and the source<->output copy map).
"""
import json
from collections import Counter
import numpy as np, soundfile as sf
from .project import H

SIL = -58


def render(P, edits_path, ver):
    import parselmouth
    from parselmouth.praat import call
    E = json.load(open(edits_path, encoding='utf-8'))
    M = P.load('map.json'); gaps = M['gaps']; blocks = [b[0] for b in M['blocks']]
    bmap = {(b['after'], b['before']): b['gap'] for b in M['bounds']}
    y0, sr = P.take()
    y, _ = sf.read(P.cache('source_clean.wav')); y = y.astype(np.float64); N = len(y); hop = int(sr * H)
    db = P.db()
    XF = int(0.015 * sr)
    Z = P.load('clean_zones.json')
    silence = lambda n: np.zeros(max(0, n))

    def xfade(a, b):
        if len(a) < XF or len(b) < XF:
            return np.concatenate([a, b])
        w = np.sin(np.linspace(0, np.pi / 2, XF)) ** 2
        return np.concatenate([a[:-XF], a[-XF:] * (1 - w) + b[:XF] * w, b[XF:]])

    def runs(i, j, cond):
        r = []; k = i
        while k < j:
            if cond(k):
                m = k
                while m < j and cond(m):
                    m += 1
                r.append((k, m)); k = m
            else:
                k += 1
        return r

    def zone_in(i, j):
        c = [z for z in Z if z['s'] < j * H and z['e'] > i * H]
        return max(c, key=lambda z: z['e'] - z['s']) if c else None
    ops = []; log = []; CONF_FADE = []; LABEL = {}

    def add(pos, kind, payload, rec, label=None):
        ops.append((pos, kind, payload)); rec['src_pos'] = round(pos / sr, 4); log.append(rec)
        LABEL[pos] = label or {'ins': 'insert', 'del': 'delete', 'rep': 'replace'}[kind]
    for e in E['edits']:
        rec = dict(e)
        if 'at' in e:
            c = int(e['at'] / H); i = c
            while db[i - 1] < -50:
                i -= 1
            j = c
            while db[j] < -50:
                j += 1
            cur = (j - i) * H; d = e['target'] - cur
            rec.update(cur=round(cur, 2), at=round(i * H, 3), method='insert at verified dip')
            if e.get('fade'):
                p = int(e['at'] * sr); f = int(e['fade'] * sr)
                seg = np.concatenate([y[p - f:p] * np.cos(np.linspace(0, np.pi / 2, f)) ** 2, silence(int(e['target'] * sr)),
                                      y[p:p + f] * np.sin(np.linspace(0, np.pi / 2, f)) ** 2])
                rec.update(cur=0.0, method=f"pause with {int(e['fade'] * 1000)} ms fades (no dip)")
                add(p - f, 'rep', (p + f, seg), rec, 'fade'); CONF_FADE.append((p - f, p + f)); continue
            add(int(e['at'] * sr), 'ins', d + 2 * XF / sr, rec); continue
        i, j = gaps[e['gap']]; cur = (j - i) * H; d = e['target'] - cur
        rec.update(cur=round(cur, 2), at=round(i * H, 3))
        if abs(d) < 0.02:
            rec['method'] = 'unchanged'; log.append(rec); continue
        z = zone_in(i, j)
        lo = int(z['s'] / H) + 4 if z else i; hi = int(z['e'] / H) - 4 if z else j
        rr = [r for r in runs(lo, hi, lambda k: db[k] < SIL or (z is not None)) if (r[1] - r[0]) * H >= 0.04] or [(lo, hi)]
        r = max(rr, key=lambda r: r[1] - r[0])
        if d < 0:
            avail = (r[1] - r[0]) * hop - 2 * int(0.03 * sr); n = min(int(-d * sr) - XF, avail)
            if n <= 0:
                rec['method'] = 'too short to tighten'; log.append(rec); continue
            pos = (r[0] + r[1]) // 2 * hop - n // 2; rec['method'] = 'tighten'; add(pos, 'del', n, rec)
        else:
            rec['method'] = 'lengthen'; add((r[0] + r[1]) // 2 * hop, 'ins', d + 2 * XF / sr, rec)
    for c in E.get('cut', []):
        i1, j1 = gaps[c['from_gap']]; i2, j2 = gaps[c['to_gap']]
        z1 = zone_in(i1, j1); z2 = zone_in(i2, j2)
        s0 = int((z1['s'] + 0.025) * sr) if z1 else int((i1 * H + 0.15) * sr)
        e0 = int((z2['e'] - 0.025) * sr) if z2 else int((j2 * H - 0.10) * sr)
        kept = (s0 / sr - i1 * H) + (j2 * H - e0 / sr); fill = int((c['target'] - kept) * sr) + 2 * XF
        rec = dict(c, method='cut', removed_s=round((e0 - s0) / sr, 2), cur=round((j2 - i1) * H, 2), at=round(i1 * H, 3))
        add(s0, 'rep', (e0, silence(fill)), rec, 'cut')
    for bid, f in E.get('stretch', {}).items():
        bi = blocks.index(bid); g0 = gaps[bmap[(blocks[bi - 1], bid)]]; g1 = gaps[bmap[(bid, blocks[bi + 1])]]
        inner = [g for g in gaps if g[0] > g0[1] and g[1] < g1[0]]; edges = [g0] + inner + [g1]
        for ga, gb in zip(edges[:-1], edges[1:]):
            s_ = (ga[1] * hop) - int(.03 * sr); e_ = (gb[0] * hop) + int(.03 * sr)
            # Praat's PSOLA draws random pitch marks in unvoiced stretches: seed it per phrase so renders are reproducible
            parselmouth.praat.run(f'random_initializeWithSeedUnsafelyButPredictably ({int(s_)})')
            st = call(parselmouth.Sound(y[s_:e_], sr), 'Lengthen (overlap-add)', 70, 300, f).values[0].astype(np.float64)
            fi, fo = int(.005 * sr), int(.015 * sr); st[:fi] *= np.linspace(0, 1, fi); st[-fo:] *= np.linspace(1, 0, fo)
            ops.append((s_, 'rep', (e_, st))); LABEL[s_] = 'stretch'
        log.append(dict(where=f'block {bid}', method=f'PSOLA x{f} on {len(edges) - 1} phrase(s)', cur=0, target=0,
                        at=round(g0[1] * H, 3), src_pos=round(g0[1] * H, 3), why=E.get('stretch_why', {}).get(bid, '')))
    ops.sort(key=lambda o: o[0])
    # ---- word guard ----
    AW = P.load('words_aligned.json')
    GAPS = [(i * H, j * H) for i, j in gaps]

    def silent_stretch(q):
        k = int(q / sr / H)
        if db[k] >= -55:
            return 0.0
        a = k
        while a > 0 and db[a - 1] < -55:
            a -= 1
        b = k
        while b < len(db) and db[b] < -55:
            b += 1
        return (b - a) * H

    def inside_word(q):
        t = q / sr
        hits = [w for w in AW if w.get('s_ac', w['s']) + 0.01 < t < w.get('e_ac', w['e']) - 0.01]
        if not hits:
            return []
        st = silent_stretch(q)
        reliable = [w for w in hits if w['rom'] != '*' and w['score'] >= 0.5]
        if reliable:
            return [w['word'] for w in reliable] if st < 0.15 else []
        in_gap = any(a <= t <= b for a, b in GAPS)
        return [] if (st >= 0.10 and in_gap) else [w['word'] for w in hits]
    CONF = [int(e['at'] * sr) for e in E['edits'] if e.get('confirmed')]
    bad = []
    for p, k, x in ops:
        if p in CONF or any(p == a for a, b in CONF_FADE):
            continue
        for q in ([p] if k == 'ins' else [p, p + x if k == 'del' else x[0]]):
            if k == 'rep' and not isinstance(x[1], np.ndarray):
                continue
            hit = inside_word(q)
            if hit and not (k == 'rep' and len(x[1]) > 0 and q not in (p, x[0])):
                bad.append((round(q / sr, 3), hit))
    stretch_spans = [(p, x[0]) for p, k, x in ops if k == 'rep' and len(x[1]) > int(0.3 * sr) and np.any(x[1])]
    bad = [b for b in bad if not any(a <= b[0] * sr <= e for a, e in stretch_spans)]
    assert not bad, f"edit points inside words: {bad}"
    for (p1, k1, x1), (p2, k2, x2) in zip(ops[:-1], ops[1:]):
        end1 = p1 if k1 == 'ins' else (p1 + x1 if k1 == 'del' else x1[0])
        assert end1 + XF <= p2, f"overlapping edits at {p1 / sr:.2f}s / {p2 / sr:.2f}s"
    # ---- assemble ----
    pieces = []; cur = 0
    for pos, kind, p in ops:
        pieces.append(('COPY', cur, y[cur:pos], pos, 'copy'))
        if kind == 'ins':
            pieces.append(('NEW', pos, silence(int(p * sr)), pos, 'insert')); cur = pos
        elif kind == 'del':
            pieces.append(('NEW', pos, silence(0), pos + p, 'delete')); cur = pos + p
        else:
            pieces.append(('NEW', pos, p[1], p[0], LABEL.get(pos, 'replace'))); cur = p[0]
    pieces.append(('COPY', cur, y[cur:], N, 'copy'))
    outa = np.zeros(0); ver_ = []; plog = []
    for tag, src, pc, src_end, label in pieces:
        if len(pc) == 0:
            plog.append(dict(kind=label, src=[round(src / sr, 4), round(src_end / sr, 4)], out=[round(len(outa) / sr, 4)] * 2)); continue
        start = len(outa) - XF if len(outa) >= XF and len(pc) >= XF else len(outa)
        outa = xfade(outa, pc) if len(outa) else pc.copy()
        plog.append(dict(kind=label, src=[round(src / sr, 4), round(src_end / sr, 4)], out=[round(start / sr, 4), round((start + len(pc)) / sr, 4)]))
        if tag == 'COPY':
            a_ = outa[start + XF:start + len(pc) - XF]; b_ = y[src + XF:src + len(pc) - XF]
            ver_.append(dict(src_samp=int(src), out_samp=int(start), src=round(src / sr, 4), out=round(start / sr, 4),
                             dur=round(len(pc) / sr, 3), maxdiff=float(np.max(np.abs(a_ - b_))) if len(a_) else 0.))
    out = P.render(f'paced_{ver}.wav')
    sf.write(out, np.clip(outa, -1, 1), sr, subtype='PCM_24')
    import os
    L = dict(version=ver, edits=os.path.relpath(edits_path, P.root), verify=ver_, pieces=plog, log=log, src_len=N / sr, out_len=len(outa) / sr)
    json.dump(L, open(P.render(f'paced_{ver}.log.json'), 'w'), ensure_ascii=False, indent=1)
    print(f"rendered paced_{ver}: {N / sr:.2f}s -> {len(outa) / sr:.2f}s | ops {len(ops)} | copied audio vs cleaned source: "
          f"max diff {max(v['maxdiff'] for v in ver_):.1e}")
    print(dict(Counter(l['method'] for l in log)))
    return out, L


class TimeMap:
    """source time <-> output time, from a render log.
    copy spans map exactly; stretched (PSOLA) and faded pieces map proportionally; inserted silence has no source;
    cut/deleted source has no output (src_to_out returns None; use src_to_out_near)."""
    def __init__(self, L):
        self.V = L['verify']
        self.pieces = L.get('pieces')

    def src_to_out(self, s):
        for x in self.V:
            if x['src'] <= s <= x['src'] + x['dur']:
                return x['out'] + (s - x['src'])
        for p in self.pieces or []:
            if p['kind'] in ('stretch', 'fade') and p['src'][0] <= s <= p['src'][1] and p['src'][1] > p['src'][0]:
                f = (s - p['src'][0]) / (p['src'][1] - p['src'][0])
                return p['out'][0] + f * (p['out'][1] - p['out'][0])
        return None

    def out_to_src(self, t):
        for x in self.V:
            if x['out'] <= t <= x['out'] + x['dur']:
                return x['src'] + (t - x['out'])
        for p in self.pieces or []:
            if p['kind'] in ('stretch', 'fade') and p['out'][0] <= t <= p['out'][1] and p['out'][1] > p['out'][0]:
                f = (t - p['out'][0]) / (p['out'][1] - p['out'][0])
                return p['src'][0] + f * (p['src'][1] - p['src'][0])
        return None

    def src_to_out_near(self, s):
        """for source points with no output (cut, deleted): the output point where that source would have been"""
        o = self.src_to_out(s)
        if o is not None:
            return o
        prev = [x for x in self.V if x['src'] <= s]
        if prev:
            x = prev[-1]; return x['out'] + x['dur']
        return 0.0
