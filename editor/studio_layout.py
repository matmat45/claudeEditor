"""The user's Studio folder in Drive: what each item is for, in one place. The READ ME is generated from it.

    python -m editor.studio_layout check    # items in Drive this file does not describe (and described ones missing)
    python -m editor.studio_layout write    # regenerate the READ ME (a Google Doc in Studio/) from LAYOUT

Why (2026-12-02): the READ ME was written by hand once, and `bridge/` and the "Inbox scout link" doc were added to
Studio without it. The user: "what if this behavior is present through all the repo ... does it catch it anyways in
next runs or the slips are consolidated". Now LAYOUT is the single source; the READ ME is generated from it; the doctor
compares LAYOUT with what is really in Drive at every session start; `selftest` checks that the Drive layout section
of docs/environment.md names every top-level item here. Adding something to Studio means adding it here.
"""
import json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (name in Drive, kind, owner: you / shared / agent, what it is for in plain words, required)
LAYOUT = [
    ('READ ME', 'doc', 'you', 'this guide. The agent writes it from the repo, so it always lists everything here; if you ever '
     'see something in Studio that it does not mention, tell the agent: that is a slip to fix.', True),
    ('inbox', 'folder', 'you', 'drop anything you like or want used: videos, pictures, sounds, music, code, screen recordings, '
     'links. A note is optional and can be vague (a text file with the same name, a folder with a note.txt, or one line in '
     'chat). One word helps: reference, practice, tutorial or use, and a project name if it is for one. The inbox scout '
     'sends its packages here too. The agent files everything where it belongs (nothing is deleted) and tells you what '
     'each item became.', True),
    ('Inbox scout link', 'doc', 'you', 'your private link to the inbox scout and how to open it. The agent rewrites it each '
     'time the link changes. Keep it to yourself.', False),
    ('channels', 'folder', 'shared', 'one folder per YouTube channel, then one per video. Inside a video: input (yours: the '
     'script, the voice take, the transcript), final (yours: the finished video, ready to upload), versions (the agent\'s: '
     'every round\'s previews, all kept so we can go back), work (the agent\'s: working files, cleaned up when the video '
     'is done).', True),
    ('library', 'folder', 'agent', 'curated footage, photos, textures, sounds, music, fonts and models that worked, with '
     'their licences. The repo keeps the catalogue.', True),
    ('references', 'folder', 'agent', 'the examples you sent, filed and measured.', True),
    ('looks', 'folder', 'agent', 'the looks catalogue: stills and notes of looks we made and you chose to keep, to be '
     'inspired by later. Created with the first one.', False),
    ('practice', 'folder', 'agent', 'practice drills: the moments you wanted learned and our versions of them. Created with '
     'the first drill that needs it.', False),
    ('bridge', 'folder', 'agent', 'the link between Claude\'s cloud sessions and your Lightning Studio: commands and files '
     'pass through here and are cleared afterwards. Safe to ignore, but please leave it alone.', True),
]


def text():
    head = {'you': 'YOURS', 'shared': 'SHARED (parts are yours, parts are the agent\'s)', 'agent': "THE AGENT'S (please don't delete or rename anything here)"}
    out = ['STUDIO — how this folder works', '',
           'This is the home of every video we make, grouped by YouTube channel (channels / Tarik Dante / ma-indar …). '
           'The agent (Claude or Antigravity, working from the claudeEditor repo) keeps it organised. You only use a few '
           'places.', '']
    for owner in ('you', 'shared', 'agent'):
        out.append(head[owner])
        for name, kind, own, what, _ in LAYOUT:
            if own == owner:
                out.append(f'• {name}{"" if kind == "doc" else ""} — {what}')
        out.append('')
    out += ['ONE RULE', "Don't delete or rename anything inside Studio. If you want something gone or changed, say it in "
            'chat and the agent does it cleanly (so the repo\'s records stay correct).', '',
            'Links (shortcut icons) point to files that live elsewhere in your Drive; deleting a link does not delete the '
            'file, but please leave them.', '',
            'Your guide to working with the brain: GUIDE.md in the repo (the agent can show it to you any time).']
    return '\n'.join(out) + '\n'


def check():
    """(undocumented items in Drive, required items missing in Drive)"""
    sys.path.insert(0, REPO)
    from pacer import drive
    sid = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
    have = {k['name'] for k in drive.ls(sid)}
    known = {n for n, *_ in LAYOUT}
    return sorted(have - known), sorted(n for n, _, _, _, req in LAYOUT if req and n not in have)


def write():
    sys.path.insert(0, REPO)
    from pacer import drive
    sid = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
    drive.write_doc('READ ME', sid, text())
    print('Studio/READ ME rewritten from editor/studio_layout.py')


if __name__ == '__main__':
    a = sys.argv[1:] or ['check']
    if a[0] == 'write':
        write()
    else:
        extra, missing = check()
        print('Studio layout:', 'matches the READ ME' if not extra and not missing else
              f"not described: {extra or '—'}; described but missing: {missing or '—'}")
