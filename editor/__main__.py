"""python -m editor <command> <project> [options]

  testclip <p>                         make the desk test clip (project desk-test)
  round <p> --n K --meta rounds/roundK.json   build a Review Desk round in projects/<p>/.cache/desk/
  marks <p> --notes rounds/notes_rK.json [--round rK] [--preview]   draw the user's marks on the exact frames
  frame <p> --video renders/x.mp4 --frame N --out file.png          one exact frame
"""
import argparse, json
from . import Project


def main():
    ap = argparse.ArgumentParser(prog='python -m editor')
    ap.add_argument('cmd', choices=['testclip', 'round', 'marks', 'frame'])
    ap.add_argument('project')
    ap.add_argument('--n', type=int); ap.add_argument('--meta'); ap.add_argument('--notes'); ap.add_argument('--round')
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--video'); ap.add_argument('--frame', type=int); ap.add_argument('--out')
    a = ap.parse_args(); P = Project(a.project)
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
