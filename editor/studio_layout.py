"""The user's Studio folder in Drive: what each item is for, in one place. The READ ME is generated from it.

    python -m editor.studio_layout check    # items in Drive this file does not describe (and described ones missing)
    python -m editor.studio_layout write    # regenerate the READ ME (a Google Doc in Studio/) from LAYOUT
    python -m editor.studio_layout project <slug> [--channel <channel>] [--dry-run] [item ...]
        # a new video's folders (channels/<Channel>/<slug>/: input, versions, work, final; existing ones are reused),
        # ids into projects/<slug>/project.json → drive, and the hand-over filed into input: an inbox item by name is
        # moved (no copy, no extra space), a Drive link to a file elsewhere is linked (nothing moves)

Why (2026-12-02): the READ ME was written by hand once, and `bridge/` and the "Inbox scout link" doc were added to
Studio without it. The user: "what if this behavior is present through all the repo ... does it catch it anyways in
next runs or the slips are consolidated". Now LAYOUT is the single source; the READ ME is generated from it; the doctor
compares LAYOUT with what is really in Drive at every session start; `selftest` checks that the Drive layout section
of docs/environment.md names every top-level item here. Adding something to Studio means adding it here.
Each item also names what keeps its promise (`kept_by`: a file, and text that must be in it); `selftest` checks it,
because the READ ME once promised a bridge that clears itself and a video folder filled from the inbox, and nothing
did either (lesson 52).
"""
import json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# a video's folder, Studio/channels/<Channel>/<project>/ (name, what it holds); the READ ME and `project` use it
VIDEO = [
    ('input', 'your voice take, script and transcript for this video: the agent moves them here from the inbox, or links '
     'to them where they already are'),
    ('versions', "every round's previews, all kept so we can go back"),
    ('work', "the agent's working files, and the footage and photos used, with their licences in the repo"),
    ('final', 'the finished video, ready for you to upload'),
]

# (name in Drive, kind, owner: you / shared / agent, what it is for in plain words, required, kept_by: what keeps the
# promise, as 'file' or 'file::text that must be in it')
LAYOUT = [
    ('READ ME', 'doc', 'you', 'this guide. The agent writes it from the repo, so it always lists everything here; if you ever '
     'see something in Studio that it does not mention, tell the agent: that is a slip to fix.', True,
     'editor/studio_layout.py::def write'),
    ('inbox', 'folder', 'you', 'the one place to hand anything over: your voice take, script and transcript for a new video, '
     'and anything you like or want used (videos, pictures, sounds, music, code, screen recordings, links). A note is '
     'optional and can be vague (a text file with the same name, a folder with a note.txt, or one line in chat). One word '
     'helps: reference, practice, tutorial or use, and a project name if it is for one. The inbox scout sends its '
     'packages here too. Each time the agent checks it, every item is moved (not copied) to where it belongs, and the '
     'agent tells you what each became; nothing is deleted.', True, 'docs/inbox.md::5. **Clear the inbox**'),
    ('Inbox scout link', 'doc', 'you', 'your private link to the inbox scout and how to open it. The agent rewrites it each '
     'time the link changes. Keep it to yourself.', False, 'editor/scout.py::Inbox scout link'),
    ('channels', 'folder', 'agent', 'one folder per YouTube channel, then one per video, made by the agent when a video '
     'starts. Inside a video: ' + '; '.join(f'{n} ({w})' for n, w in VIDEO) + '.', True,
     'editor/studio_layout.py::def project'),
    ('library', 'folder', 'agent', 'curated footage, photos, textures, sounds, music, fonts and models that worked, with '
     'their licences. The repo keeps the catalogue.', True, 'library/catalog.json'),
    ('references', 'folder', 'agent', 'the examples you sent, filed and measured.', True,
     '.claude/skills/add-reference/SKILL.md'),
    ('looks', 'folder', 'agent', 'the looks catalogue: stills and notes of looks we made and you chose to keep, to be '
     'inspired by later. Created with the first one.', False, 'editor/looks.py'),
    ('practice', 'folder', 'agent', 'practice drills: the moments you wanted learned and our versions of them. Created with '
     'the first drill that needs it.', False, 'practice/README.md'),
    ('bridge', 'folder', 'agent', 'the link between Claude\'s cloud sessions and your Lightning Studio (the cloud computer '
     'that works for the brain): commands and files pass through here, and each is removed once used. Safe to ignore, '
     'but please leave it alone.', True, 'editor/bridge.py::def prune'),
]


def text():
    head = {'you': 'YOURS', 'shared': 'SHARED (parts are yours, parts are the agent\'s)', 'agent': "THE AGENT'S (please don't delete or rename anything here)"}
    out = ['STUDIO — how this folder works', '',
           'This is the home of every video we make, grouped by YouTube channel (channels / Tarik Dante / ma-indar …). '
           'The agent (Claude or Antigravity, working from the claudeEditor repo) keeps it organised. You hand things '
           'over through the inbox; everything else is filed for you.', '']
    for owner in ('you', 'shared', 'agent'):
        items = [(name, what) for name, kind, own, what, *_ in LAYOUT if own == owner]
        if items:
            out += [head[owner]] + [f'• {name} — {what}' for name, what in items] + ['']
    out += ['ONE RULE', "Don't delete or rename anything inside Studio. If you want something gone or changed, say it in "
            'chat and the agent does it cleanly (so the repo\'s records stay correct).', '',
            'Links (shortcut icons) point to files that live elsewhere in your Drive: deleting a link does not delete the '
            'file, but please leave them, and keep the folder the file lives in.', '',
            'Your guide to working with the brain: GUIDE.md in the repo (the agent can show it to you any time).']
    return '\n'.join(out) + '\n'


def check():
    """(undocumented items in Drive, required items missing in Drive)"""
    sys.path.insert(0, REPO)
    from pacer import drive
    sid = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
    have = {k['name'] for k in drive.ls(sid)}
    known = {n for n, *_ in LAYOUT}
    return sorted(have - known), sorted(n for n, _, _, _, req, *_ in LAYOUT if req and n not in have)


def write():
    sys.path.insert(0, REPO)
    from pacer import drive
    sid = json.load(open(os.path.join(REPO, 'studio.json')))['studio']
    drive.write_doc('READ ME', sid, text())
    print('Studio/READ ME rewritten from editor/studio_layout.py')


def _channel(slug, P=None):
    """(channel slug, its folder id); a new channel's folder is made under channels/ and recorded in studio.json"""
    from pacer import drive
    stp = os.path.join(REPO, 'studio.json'); st = json.load(open(stp))
    ch = slug or (P or {}).get('channel') or '_unassigned'   # docs/environment.md → Drive layout: no channel yet
    if ch in st.get('channel_folders', {}):
        return ch, st['channel_folders'][ch]
    bible = os.path.join(REPO, 'channels', ch, 'bible.md')
    name = open(bible).readline().lstrip('# ').split(' — ')[0].strip() if os.path.exists(bible) else ch
    fid = drive.mkdir(name, st['channels'])
    st.setdefault('channel_folders', {})[ch] = fid
    json.dump(st, open(stp, 'w'), indent=1, ensure_ascii=False)
    return ch, fid


def _drive_id(item):
    """a Drive link or bare id -> the id, else None (then the item is a name in the inbox)"""
    import re
    m = re.search(r'(?:/d/|/folders/|[?&]id=)([\w-]{20,})', item) or re.fullmatch(r'([\w-]{25,})', item)
    return m.group(1) if m else None


def file_items(items, input_id, inbox_id, dry=False):
    """the hand-over into a video's input: an inbox item (a file or a folder, by name or link) is moved, so it costs no
    extra space and keeps its id; a file elsewhere in the user's Drive gets a link (a shortcut) and stays where it is.
    Returns [(item, what happened, Drive id)]; running it again changes nothing"""
    from pacer import drive
    done, inbox, have = [], {f['name']: f for f in drive.ls(inbox_id)}, {f['name']: f for f in drive.ls(input_id)}
    for it in items:
        fid = _drive_id(it)
        if fid:
            meta = json.load(drive._get(f'{drive.API}/{fid}', {'fields': 'id,name,parents'}))
            if input_id in meta.get('parents', []) or meta['name'] in have:
                done.append((it, 'already in input', fid)); continue
            if inbox_id in meta.get('parents', []):
                dry or drive.move(fid, input_id, inbox_id); done.append((it, 'moved from the inbox', fid))
            else:
                dry or drive.shortcut(fid, input_id, meta['name'])
                done.append((it, 'linked (stays where it is)', fid))   # the file's own id: what sources record
        elif it in inbox:
            dry or drive.move(inbox[it]['id'], input_id, inbox_id); done.append((it, 'moved from the inbox', inbox[it]['id']))
        elif it in have:
            done.append((it, 'already in input', have[it]['id']))
        else:
            raise SystemExit(f'not in the inbox: {it!r}. The inbox holds: {sorted(inbox) or "nothing"}')
    return done


def project(slug, channel=None, items=(), dry=False):
    """make or find the video's folders, record their ids in projects/<slug>/project.json → drive (a new project gets a
    minimal project.json that voiceover-intake completes), and file the hand-over into input"""
    import time
    from pacer import drive
    pj = os.path.join(REPO, 'projects', slug, 'project.json')
    P = json.load(open(pj)) if os.path.exists(pj) else {'title': slug, 'channel': None, 'sources': {}, 'drive': {}, 'desks': {},
         'status': {'stage': 'intake', 'next': 'voiceover-intake: fetch, transcript, analyse', 'updated': time.strftime('%Y-%m-%d')}}
    st = json.load(open(os.path.join(REPO, 'studio.json')))
    if dry:
        ch = channel or P.get('channel') or '_unassigned'
        parent = st.get('channel_folders', {}).get(ch)
        vid = parent and drive.find(slug, parent)
        ids = {n: (vid and drive.find(n, vid['id']) or {}).get('id', '(new)') for n, _ in VIDEO}
        ids['studio_project'] = vid['id'] if vid else '(new)'
    else:
        ch, parent = _channel(channel, P)
        ids = {'studio_project': drive.mkdir(slug, parent)}
        ids.update({n: drive.mkdir(n, ids['studio_project']) for n, _ in VIDEO})
    D = P.setdefault('drive', {})
    D.update(ids, channel_folder=parent, output_folder=ids['versions'])
    P['channel'] = P.get('channel') or (None if ch == '_unassigned' else ch)
    filed = file_items(items, ids['input'], st['inbox'], dry=dry) if items and not str(ids['input']).startswith('(') else []
    if not dry:
        os.makedirs(os.path.dirname(pj), exist_ok=True)
        end = '\n' if not os.path.exists(pj) or open(pj).read().endswith('\n') else ''   # keep the file's own ending
        open(pj, 'w').write(json.dumps(P, indent=1, ensure_ascii=False) + end)
    return ch, ids, filed


if __name__ == '__main__':
    a = sys.argv[1:] or ['check']
    if a[0] == 'write':
        write()
    elif a[0] == 'project':
        import argparse
        ap = argparse.ArgumentParser(prog='python -m editor.studio_layout project')
        ap.add_argument('slug'); ap.add_argument('items', nargs='*'); ap.add_argument('--channel')
        ap.add_argument('--dry-run', action='store_true')
        o = ap.parse_args(a[1:])
        ch, ids, filed = project(o.slug, o.channel, o.items, o.dry_run)
        print(f"{'(dry run) ' if o.dry_run else ''}channel {ch}, video folder {o.slug}: " + ', '.join(f'{k} {v}' for k, v in ids.items()))
        for it, what, fid in filed:
            print(f'  {it}: {what} ({fid})')
    else:
        extra, missing = check()
        print('Studio layout:', 'matches the READ ME' if not extra and not missing else
              f"not described: {extra or '—'}; described but missing: {missing or '—'}")
