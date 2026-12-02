"""python -m editor <command> <project> [options]

  testclip <p>                         make the desk test clip (project desk-test)
  round <p> --n K --meta rounds/video/roundK.json   build a Video Desk round in projects/<p>/.cache/video_desk/
  marks <p> --notes rounds/video/notes_rK.json [--round rK] [--preview]   draw the user's marks on the exact frames
  frame <p> --video renders/x.mp4 --frame N --out file.png          one exact frame
  doctor [--online]                    what this machine can do, what is missing, how to provide it
  shot <url> --out page.png            full-page screenshot with Playwright (references, layouts)
  status                               every project: channel, stage, next step, desks
  cache [<p>] [--clean]                local working files per project; --clean <p> frees its regenerable cache
  cut <p> --ver vN [--scale 0.6667] [--frames a-b] [--still 12.5,40]   render a picture cut (motion engine + sound + mux)
  kit <p>                              fonts, map data, textures, assets and voice for the picture stage (fresh machine)
  checkmarks <p> --ver vN              draw every highlight/circle box on its crop, before rendering
  improve [ledger|all] [--for word]    the improvement loop (docs/improve.md): better methods to try, time per job
  desk serve|notes|reply <p> ...       the Review Desks without Claude's artifacts (editor/desk_local.py)
  practice new|study|compare|list ...  practice drills: learn a technique by imitating it (practice/README.md)
  selftest [--quick]                   repo health: stale docs, broken paths, skills, privacy (docs/health.md)
  checklist [--json]                   what this machine and agent need before work, in plain words (skill setup)

The user's Lightning Studio (unblocked network, extra machine): python -m editor.bridge status | run "<cmd>" | put | get
(editor/bridge.py; the Studio side is bridge/studio_bridge.py; docs/environment.md → Studio bridge).
"""
import argparse, json
from . import Project


def main():
    import sys
    sub = sys.argv[1] if len(sys.argv) > 1 else ''
    if sub == 'desk':                                   # the desks without Claude's artifacts (editor/desk_local.py)
        from . import desk_local
        return desk_local.main(sys.argv[2:])
    if sub == 'practice':                               # practice drills (editor/practice.py, practice/README.md)
        from . import practice
        return practice.main(sys.argv[2:])
    if sub == 'checklist':                              # the setup checklist (editor/checklist.py, skill setup)
        from . import checklist
        return checklist.main(sys.argv[2:])
    if sub == 'selftest':                               # repo health (editor/selftest.py, docs/health.md)
        from . import selftest
        return sys.exit(selftest.main(sys.argv[2:]))
    ap = argparse.ArgumentParser(prog='python -m editor')
    ap.add_argument('cmd', choices=['testclip', 'round', 'marks', 'frame', 'doctor', 'status', 'shot', 'cache', 'cut', 'checkmarks', 'kit', 'improve'])
    ap.add_argument('project', nargs='?')
    ap.add_argument('--online', action='store_true'); ap.add_argument('--clean', action='store_true')
    ap.add_argument('--n', type=int); ap.add_argument('--meta'); ap.add_argument('--notes'); ap.add_argument('--round')
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--video'); ap.add_argument('--frame', type=int); ap.add_argument('--out')
    ap.add_argument('--ver'); ap.add_argument('--scale', type=float, default=2 / 3); ap.add_argument('--frames'); ap.add_argument('--still')
    ap.add_argument('--for', dest='for_', metavar='WORD')
    a = ap.parse_args()
    if a.cmd == 'shot':
        from .media import screenshot
        return print(screenshot(a.project, a.out or 'shot.png'))
    if a.cmd == 'improve':
        from . import improve
        if a.project == 'ledger':
            return improve.ledger(a.for_)
        return improve.show(a.for_, every=a.project == 'all')
    if a.cmd == 'cache':
        from .doctor import cache
        return cache(a.project, a.clean)
    if a.cmd in ('doctor', 'status'):
        from .doctor import doctor, status
        return doctor(a.online) if a.cmd == 'doctor' else status()
    if a.cmd == 'cut':
        from . import cut
        if a.still:
            return print(cut.render_video(a.project, a.ver, stills=[float(x) for x in a.still.split(',')]))
        return print(cut.build(a.project, a.ver, a.scale, a.frames))
    if a.cmd == 'kit':
        from . import kit
        return kit.ensure(a.project)
    if a.cmd == 'checkmarks':
        from . import cut
        return print(cut.check_marks(a.project, a.ver))
    P = Project(a.project)
    if a.cmd == 'testclip':
        from .testclip import make; make(P)
    elif a.cmd == 'round':
        from .desk import build_round; build_round(P, a.n, json.load(open(P.p(a.meta), encoding='utf-8')))
    elif a.cmd == 'marks':
        from .marks import render_marks; render_marks(P, a.notes, a.round, 'preview' if a.preview else 'master')
    elif a.cmd == 'frame':
        from .media import frame; print(frame(P.p(a.video), a.frame, a.out))


if __name__ == '__main__':
    main()
