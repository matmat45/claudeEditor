"""python -m pacer <command> <project> [options]

  fetch      download the source take from Drive into projects/<p>/.cache/source.wav (project.json: sources.take)
  transcript convert the Gemini AI Studio export (project.json: transcript) into data/words.tsv
  analyze    pause map (data/map.json)
  align      forced alignment of the script (data/words_aligned.json) ~3 min / 10 min audio
  inventory  every pause with its context words (data/inventory.json), for writing decisions
  prepare    clicks + pause cleaning + cleaned source (data/clicks.json, clean_zones.json, declick.json)
  render     --edits edits/edits_vN.json --ver vN    -> renders/paced_vN.wav + log
  chain      --ver vN [--booth]                     -> renders/voice_vN.wav (48 kHz / 24-bit)
  check      --ver vN                               word integrity, clicks, loudness
  round      --ver vN --n K --meta rounds/roundK.json  build the audio Review Desk folder (.cache/desk/)
  session    --ver vN                               export the voice session package (session/): the picture stage's input
  all        --edits ... --ver vN                   analyze..check in one go (needs words.tsv)
"""
import argparse, json, os, sys
from .project import Project


def main(argv=None):
    ap = argparse.ArgumentParser(prog='pacer')
    ap.add_argument('cmd'); ap.add_argument('project')
    ap.add_argument('--edits'); ap.add_argument('--ver'); ap.add_argument('--n', type=int); ap.add_argument('--meta')
    ap.add_argument('--booth', action='store_true')
    a = ap.parse_args(argv)
    P = Project(a.project)
    if a.cmd == 'fetch':
        from . import drive
        src = P.meta['sources']['take']
        if os.path.exists(P.source_path):
            print('source already cached'); return
        drive.download(src['drive_id'], P.source_path); print('downloaded', P.source_path)
    elif a.cmd == 'transcript':
        from . import script as S
        S.write_words_tsv(S.gemini_export_words(P.p(P.meta['transcript'])), P.data('words.tsv')); print('words.tsv written')
    elif a.cmd == 'analyze':
        from .analyze import build_map
        M = build_map(P); print(f"{len(M['gaps'])} pauses, {sum(b['gap'] is None for b in M['bounds'])} block boundaries without a pause")
    elif a.cmd == 'align':
        from .align import align
        A = align(P); print(f"{len(A)} words aligned")
    elif a.cmd == 'inventory':
        from .analyze import inventory
        rows = inventory(P)
        for r in rows:
            print(f"g{r['id']:<4}{r['t']:8.2f} {r['len']:.2f} {r.get('block') or '':>5}{' |B|' if r.get('boundary') else '    '} {r.get('before','')[-30:]:>30} ‖ {r.get('after','')[:28]}")
    elif a.cmd == 'prepare':
        from .clean import clicks, clean, prep
        c = clicks(P); z = clean(P); f = prep(P)
        print(f"{len(c)} clicks found, {len(z)} pause zones cleaned ({sum(x['e'] - x['s'] for x in z):.1f}s), {len(f)} clicks repaired next to speech")
    elif a.cmd == 'render':
        from .render import render
        render(P, P.p(a.edits), a.ver)
    elif a.cmd == 'chain':
        from .chain import chain
        chain(P.render(f'paced_{a.ver}.wav'), P.render(f'voice_{a.ver}.wav'), booth=a.booth); print('voice', a.ver)
    elif a.cmd == 'check':
        from .checks import word_integrity, clicks_in, loudness
        E = json.load(open(P.render(f'paced_{a.ver}.log.json')))
        rm = json.load(open(P.p(E['edits']), encoding='utf-8')).get('removed_blocks', [])
        print('words:', word_integrity(P, a.ver, rm))
        print('clicks in quiet context:', clicks_in(P.render(f'voice_{a.ver}.wav')))
        print('loudness:', loudness(P.render(f'voice_{a.ver}.wav')))
    elif a.cmd == 'round':
        from .review import build_round
        build_round(P, a.ver, a.n, json.load(open(P.p(a.meta), encoding='utf-8')))
    elif a.cmd == 'session':
        from .session import export
        export(P, a.ver)
    elif a.cmd == 'all':
        for c in ['analyze', 'align', 'prepare']:
            main([c, a.project])
        main(['render', a.project, '--edits', a.edits, '--ver', a.ver]); main(['chain', a.project, '--ver', a.ver])
        main(['check', a.project, '--ver', a.ver])
    else:
        print(__doc__); sys.exit(1)


if __name__ == '__main__':
    main()
