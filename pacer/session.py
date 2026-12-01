"""Editor session package (format "pacer-session/1"): the deliverable for the editing agent.

Not a rendered file: a non-destructive project. The editing agent can change any decision (a pause, a cut, the chain,
later a music cue) and re-render with this repo. Rendered audio ships alongside as previews (Drive), always regenerable.

projects/<p>/session/
  session.json            manifest: sources (Drive ids), versions, durations, how to re-render, what each file is
  README.md               instructions for the editing agent
  voice/edits.json        the pacing decisions (copy of edits/edits_<ver>.json)
  voice/render_log.json   per-edit log + copy map (source <-> output)
  voice/clean_zones.json  silenced stretches of the source (inhales, ticks, buzz)
  voice/declick.json      repaired clicks (source times)
  voice/chain.json        voice chain parameters
  timeline/words.json     every script word: block, scene, source time, OUTPUT time (48 kHz preview timeline)
  timeline/markers.json   scenes, blocks, sentences, every pause on the output (with its role), pacing decisions,
                          music room (scene breaks built to hold music), sync points
  timeline/timemap.json   copy spans: out = src + offset inside each span
  music/ sfx/             (step 2+) cue sheet, score code/MIDI, stems refs, library sound refs
"""
import json, os, shutil, re, datetime
from .project import H
from .render import TimeMap
from .chain import CHAIN
from . import script as S
from .review import decisions_from_log, scenes_on_output

PUNCT_END = '.؟?!'
PUNCT_MID = '،,:;؛'


def export(P, ver, previews=None, music_brief=True):
    L = json.load(open(P.render(f'paced_{ver}.log.json')))
    tm = TimeMap(L)
    E = json.load(open(P.p(L['edits']), encoding='utf-8'))
    removed = set(E.get('removed_blocks', []))
    A = P.load('words_aligned.json')
    md = open(P.script_path, encoding='utf-8').read()
    blocks = S.parse_blocks(md); bstyle = {b[0]: dict(family=b[1], style=b[2]) for b in blocks}
    scene_names = dict(S.scenes_from_md(md))
    out = P.p('session')
    for d in ['voice', 'timeline', 'music', 'sfx']:
        os.makedirs(os.path.join(out, d), exist_ok=True)
    # ---- words on the output timeline ----
    words = []
    for i, w in enumerate(A):
        if w['block'] in removed:
            continue
        s, e = w.get('s_ac', w['s']), w.get('e_ac', w['e'])
        so, eo = tm.src_to_out(s), tm.src_to_out(e)
        if so is None:
            so = tm.src_to_out_near(s)
        if eo is None:
            eo = tm.src_to_out_near(e)
        words.append(dict(i=i, word=w['word'], block=w['block'], scene=int(w['block'].split('.')[0]),
                          src=[s, e], out=[round(so, 3) if so is not None else None, round(eo, 3) if eo is not None else None],
                          punct=(w['word'][-1] if w['word'][-1] in PUNCT_END + PUNCT_MID else ''), align_score=w['score'],
                          note='stretched block: output time approximate' if w['block'] in E.get('stretch', {}) else None))
    # ---- markers ----
    scenes = scenes_on_output(P, L)
    blk = []
    for bid, fam, sty, txt in blocks:
        ws = [w for w in words if w['block'] == bid and w['out'][0] is not None]
        if ws:
            blk.append(dict(block=bid, scene=int(bid.split('.')[0]), start=ws[0]['out'][0], end=ws[-1]['out'][1], family=fam, direction=sty))
    sentences = []; cur = []
    for w in words:
        cur.append(w)
        if w['punct'] and w['punct'] in PUNCT_END:
            sentences.append(dict(start=cur[0]['out'][0], end=w['out'][1], block=cur[0]['block'], text=' '.join(x['word'] for x in cur))); cur = []
    pauses = []
    for a, b in zip(words[:-1], words[1:]):
        if a['out'][1] is None or b['out'][0] is None:
            continue
        ln = b['out'][0] - a['out'][1]
        if ln >= 0.25:
            role = 'scene_break' if a['scene'] != b['scene'] else ('block_break' if a['block'] != b['block'] else
                    ('sentence' if a['punct'] and a['punct'] in PUNCT_END else ('comma' if a['punct'] and a['punct'] in PUNCT_MID else 'phrase')))
            pauses.append(dict(start=a['out'][1], end=b['out'][0], len=round(ln, 3), role=role, after=a['word'], before=b['word'], block=a['block']))
    decisions = decisions_from_log(L)
    markers = dict(timeline='output', unit='s', sample_rate=48000, duration=round(L['out_len'], 3),
                   scenes=scenes, blocks=blk, sentences=sentences, pauses=pauses, decisions=decisions,
                   music_room=[p for p in pauses if p['role'] == 'scene_break'],
                   note="music_room = scene breaks deliberately left long (2.5-4 s) for the score to carry; "
                        "decisions = the pacing choices with their reasons (see voice/edits.json)")
    json.dump(dict(words=words), open(os.path.join(out, 'timeline', 'words.json'), 'w'), ensure_ascii=False, indent=0)
    json.dump(markers, open(os.path.join(out, 'timeline', 'markers.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump(dict(note="out = out_start + (src - src_start) inside each span; outside spans the audio is inserted/stretched",
                   spans=[dict(src=x['src'], out=x['out'], dur=x['dur']) for x in L['verify']]),
              open(os.path.join(out, 'timeline', 'timemap.json'), 'w'), indent=0)
    # ---- voice processing record ----
    shutil.copy(P.p(L['edits']), os.path.join(out, 'voice', 'edits.json'))
    json.dump(dict(log=L['log'], verify=L['verify'], src_len=L['src_len'], out_len=L['out_len']),
              open(os.path.join(out, 'voice', 'render_log.json'), 'w'), ensure_ascii=False, indent=0)
    for f in ['clean_zones.json', 'declick.json']:
        shutil.copy(P.data(f), os.path.join(out, 'voice', f))
    json.dump(CHAIN, open(os.path.join(out, 'voice', 'chain.json'), 'w'), indent=1)
    man = dict(format='pacer-session/1', project=P.name, title=P.meta.get('title'), version=ver,
               exported=datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
               duration_s=round(L['out_len'], 3), sample_rate=48000,
               sources=P.meta.get('sources', {}), previews=previews or P.meta.get('previews', {}),
               rerender=[f"python -m pacer fetch {P.name}", f"python -m pacer prepare {P.name}",
                         f"python -m pacer render {P.name} --edits edits/edits_{ver}.json --ver <new>",
                         f"python -m pacer chain {P.name} --ver <new>", f"python -m pacer check {P.name} --ver <new>",
                         f"python -m pacer session {P.name} --ver <new>"],
               files={'voice/edits.json': 'pacing decisions (edit and re-render)', 'voice/render_log.json': 'per-edit log + copy map',
                      'voice/clean_zones.json': 'silenced source stretches', 'voice/declick.json': 'repaired clicks',
                      'voice/chain.json': 'voice chain parameters', 'timeline/words.json': 'words on the output timeline',
                      'timeline/markers.json': 'scenes, blocks, sentences, pauses, decisions, music room',
                      'timeline/timemap.json': 'source <-> output mapping',
                      'music/BRIEF.md': 'no score in this package: spotting map, rejected directions, mix numbers for the editing agent',
                      'sfx/': 'step 2+: library sound references'},
               music=None, sfx=[])
    json.dump(man, open(os.path.join(out, 'session.json'), 'w'), ensure_ascii=False, indent=1)
    shutil.copy(os.path.join(os.path.dirname(__file__), 'templates', 'session_README.md'), os.path.join(out, 'README.md'))
    if music_brief:   # no score in this package: hand the editing agent what the score rounds taught
        shutil.copy(os.path.join(os.path.dirname(__file__), 'templates', 'music_brief.md'), os.path.join(out, 'music', 'BRIEF.md'))
    print(f"session {ver}: {len(words)} words, {len(blk)} blocks, {len(sentences)} sentences, {len(pauses)} pauses, "
          f"{len(markers['music_room'])} music-room breaks -> {out}")
    return out
