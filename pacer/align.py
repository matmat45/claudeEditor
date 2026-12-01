"""Forced alignment of the script to the take (Meta MMS aligner via torchaudio, CPU).

Why: the TTS whispers phrase-final syllables; whispered syllables and this voice's inhales are acoustically alike.
Only knowing where each script word really is lets the cleaner remove inhales without clipping words.
Validated on round-5/6 feedback: word end precedes every user-marked inhale (7/7) and covers all 4 whispered endings.

Output data/words_aligned.json: one record per script word
  {block, word, rom (romanised tokens, '*' = wildcard for numbers), s, e, score, s_ac, e_ac}
s_ac/e_ac trim silent stretches >= 100 ms off the edges (alignment edges and number wildcards swallow pauses;
stop closures inside words are <= 110 ms so they stay inside).
Runtime ~3 min per 10 min of audio on 4 CPU cores.
"""
import re
import numpy as np
from .project import H
from . import script as S


def align(P):
    import torch, torchaudio, uroman as ur
    from scipy.signal import resample_poly
    torch.set_num_threads(4)
    blocks = S.parse_blocks(open(P.script_path, encoding='utf-8').read())
    bt = P.load('map.json')['bt']
    y, sr = P.take()
    up, down = 16000, sr
    from math import gcd
    g = gcd(up, down)
    y16 = resample_poly(y, up // g, down // g).astype(np.float32)
    bundle = torchaudio.pipelines.MMS_FA
    model = bundle.get_model(with_star=True); model.eval()
    DICT = bundle.get_dict(star='*'); U = ur.Uroman()

    def rom(w):
        r = U.romanize_string(w).lower()
        return re.sub(r"[^a-z']", "", r)
    out = []
    for bi, (bid, k, sty, txt) in enumerate(blocks):
        words = [w for w in re.sub(r'<short pause>', ' ', txt).replace('-', ' ').replace('ـ', ' ').split()
                 if re.sub(r'[^\w]', '', w)]
        toks = []
        for w in words:
            r = rom(re.sub(r'[^\w]', '', w))
            toks.append(r if r and not re.search(r'\d', w) else '*')
        a = max(0, bt[bi][0] - 0.5); b = min(len(y) / sr, bt[bi][1] + 0.7)
        wav = torch.from_numpy(y16[int(a * 16000):int(b * 16000)]).unsqueeze(0)
        with torch.inference_mode():
            em, _ = model(wav)
        tok_ids = [[DICT[c] for c in t] if t != '*' else [DICT['*']] for t in toks]
        flat = [i for t in tok_ids for i in t]
        ali, scores = torchaudio.functional.forced_align(em, torch.tensor([flat], dtype=torch.int32), blank=0)
        ali = ali[0].tolist(); sc = scores[0].exp().tolist()
        spans = torchaudio.functional.merge_tokens(torch.tensor(ali), torch.tensor(sc))
        ratio = wav.shape[1] / em.shape[1] / 16000
        k = 0
        for w, t, ids in zip(words, toks, tok_ids):
            sp = spans[k:k + len(ids)]; k += len(ids)
            s = a + sp[0].start * ratio; e = a + sp[-1].end * ratio
            out.append(dict(block=bid, word=w, rom=t, s=round(s, 3), e=round(e, 3),
                            score=round(float(np.mean([x.score for x in sp])), 3)))
    refine(P, out)
    P.save('words_aligned.json', out)
    return out


def refine(P, A):
    db = P.db()
    for w in A:
        a, b = int(w['s'] / H), int(w['e'] / H)
        k = a
        while k < b and db[k] < -55:
            k += 1
        s_ac = k if (k - a) * H >= 0.10 else a
        m = b
        while m > s_ac and db[m - 1] < -55:
            m -= 1
        e_ac = m if (b - m) * H >= 0.10 else b
        w['s_ac'], w['e_ac'] = round(s_ac * H, 3), round(e_ac * H, 3)
    return A
