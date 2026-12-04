"""python -m editor <command> <project> [options]

  testclip <p>                         make the desk test clip (project desk-test)
  round <p> --n K --meta rounds/video/roundK.json   build a Video Desk round in projects/<p>/.cache/video_desk/
  marks <p> --notes rounds/video/notes_rK.json [--round rK] [--preview]   draw the user's marks on the exact frames
  frame <p> --video renders/x.mp4 --frame N --out file.png          one exact frame
  doctor [--online]                    what this machine can do, what is missing, how to provide it
  shot <url> --out page.png            full-page screenshot with Playwright (references, layouts)
  status                               every project: channel, stage, next step, desks
  cache [<p>] [--clean]                local working files per project; --clean <p> frees its regenerable cache
  kit <p> [--keep]                     fonts, map data, textures, assets and voice for the picture stage (fresh machine);
                                       --keep puts the files we made (assets.json made_by) into the project's Drive
  improve [ledger|scoreboard|all] [--for word]    the improvement loop (docs/improve.md): better methods, time per job, the trend
  desk serve|notes|reply <p> ...       the Review Desks without Claude's artifacts (editor/desk_local.py)
  practice new|study|compare|list ...  practice drills: learn a technique by imitating it (practice/README.md)
  ready [<p>] [--code drive=..|colab=..]   first command of a working chat: sign-in links, the project's files
  brain brief <words>|hook ...|check   the brain consulted for a task; what both agents' hooks run (editor/brain.py)
  claim [<p>] [--release|--take-over]  who holds which project: one agent per project (editor/claims.py)
  inbox                                what waits in the Drive inbox, what each is, in what order to learn (editor/inbox.py)
  review [list|add|recur|verify|canaries|report]  the deep review's memory: findings and the proof that guards fire (editor/review.py)
  storage [--clean|--free <id>|--drive <p>]  what the Studio, this machine and Drive hold; what may go (editor/storage.py)
  close <p> [--trash-drive]            a finished project: retro, learning, claim, storage; Drive only on the user's yes
  keep <p> <video> --round N           the round's full-quality render into Drive versions/ (editor round does it by itself)
  qc <video> [--project p] [--spec s] [--changed a-b,..]   the check before a desk round: automatic, one contact sheet
  tells <video> [--from s --to s]      where a default shows (plain dissolves, nothing moving, no ease, soft zooms, flicker): editor/tells.py
  moves check                          the editor's motion vocabulary for any engine (eases, a camera with depth, blur, transitions): editor/moves.py
  borrow fetch|screen|adopt|list|check|retire|validate ...   ready-made skills and tools, pinned and read before use (skill borrow)
  selftest [--quick] [--shape]         repo health: stale docs, broken paths, skills, privacy, shape (docs/health.md)
  checkpoint [--base origin/main]      the gate before every merge: selftest, docs to confirm, the closeout questions
  checklist [--json]                   what this machine and agent need before work, in plain words (skill setup)

The user's Lightning Studio (unblocked network, extra machine): python -m editor.bridge status | run "<cmd>" | put | get
(editor/bridge.py; the Studio side is bridge/studio_bridge.py; docs/environment.md → Studio bridge).
"""
import argparse, json, os
from . import Project, REPO


def main():
    import sys
    sub = sys.argv[1] if len(sys.argv) > 1 else ''
    if sub == 'desk':                                   # the desks without Claude's artifacts (editor/desk_local.py)
        from . import desk_local
        return desk_local.main(sys.argv[2:])
    if sub == 'practice':                               # practice drills (editor/practice.py, practice/README.md)
        from . import practice
        return practice.main(sys.argv[2:])
    if sub == 'qc':                                     # the cheap check before a desk round (editor/qc.py)
        from . import qc
        return sys.exit(qc.main(sys.argv[2:]))
    if sub == 'tells':                                  # stock tells: where a default is probably showing (editor/tells.py)
        from . import tells
        return sys.exit(tells.main(sys.argv[2:]))
    if sub == 'moves':                                  # the motion vocabulary's self-check (editor/moves.py)
        from . import moves
        return sys.exit(moves.main(sys.argv[2:]))
    if sub == 'ready':                                  # the first command of a working chat (editor/ready.py)
        from . import ready
        return sys.exit(ready.main(sys.argv[2:]))
    if sub == 'brain':                                  # the brain loads itself: brief, hooks (editor/brain.py)
        from . import brain
        return sys.exit(brain.main(sys.argv[2:]))
    if sub in ('storage', 'close', 'keep'):             # what the Studio and Drive hold; a finished project; a kept render (editor/storage.py)
        from . import storage
        return sys.exit({'close': storage.close, 'keep': storage.keep}.get(sub, storage.main)(sys.argv[2:]))
    if sub == 'review':                                 # the deep review's memory: findings, canaries (editor/review.py)
        from . import review
        return sys.exit(review.main(sys.argv[2:]))
    if sub == 'inbox':                                  # what waits in the Drive inbox, in what order to learn (editor/inbox.py)
        from . import inbox
        return sys.exit(inbox.main(sys.argv[2:]))
    if sub == 'claim':                                  # who works on which project (editor/claims.py)
        from . import claims
        return sys.exit(claims.main(sys.argv[2:]))
    if sub == 'borrow':                                 # borrow before building (editor/borrow.py, skill borrow)
        from . import borrow
        return sys.exit(borrow.main(sys.argv[2:]))
    if sub == 'checklist':                              # the setup checklist (editor/checklist.py, skill setup)
        from . import checklist
        return checklist.main(sys.argv[2:])
    if sub == 'selftest':                               # repo health (editor/selftest.py, docs/health.md)
        from . import selftest
        return sys.exit(selftest.main(sys.argv[2:]))
    if sub == 'checkpoint':                             # the gate before every merge (editor/checkpoint.py)
        from . import checkpoint
        return sys.exit(checkpoint.main(sys.argv[2:]))
    ap = argparse.ArgumentParser(prog='python -m editor')
    ap.add_argument('cmd', choices=['testclip', 'round', 'marks', 'frame', 'doctor', 'status', 'shot', 'cache', 'kit', 'improve'])
    ap.add_argument('project', nargs='?')
    ap.add_argument('--online', action='store_true'); ap.add_argument('--clean', action='store_true')
    ap.add_argument('--n', type=int); ap.add_argument('--meta'); ap.add_argument('--notes'); ap.add_argument('--round')
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--video'); ap.add_argument('--frame', type=int); ap.add_argument('--out')
    ap.add_argument('--keep', action='store_true', help='kit: put the files we made into the project\'s Drive work folder')
    ap.add_argument('--for', dest='for_', metavar='WORD')
    a = ap.parse_args()
    if a.cmd == 'shot':
        from .media import screenshot
        return print(screenshot(a.project, a.out or 'shot.png'))
    if a.cmd == 'improve':
        from . import improve
        if a.project == 'ledger':
            return improve.ledger(a.for_)
        if a.project == 'scoreboard':
            return improve.scoreboard() and None
        return improve.show(a.for_, every=a.project == 'all')
    if a.cmd == 'cache':
        from .doctor import cache
        return cache(a.project, a.clean)
    if a.cmd in ('doctor', 'status'):
        from .doctor import doctor, status
        return doctor(a.online) if a.cmd == 'doctor' else status()
    if a.cmd == 'kit':
        from . import kit
        return kit.keep(os.path.join(REPO, 'projects', a.project)) if a.keep else kit.ensure(a.project)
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
