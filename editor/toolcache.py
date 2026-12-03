"""Heavy setups for GPU machines (Colab or any GPU provider) kept ready in the user's Drive: compiled kernels, model
weights, built wheels, whatever a fresh machine would otherwise spend minutes making or downloading. The user asked for
it (2026-12-03): "a dedicated folder or place where any tool that produced good results and is helpful as part of the
tooling we gather must be saved in drive too ... specifically for tools and heavy setups ready to run on colab or any
gpu provider".

    python -m editor.toolcache list                      what is kept, for which versions, and the time it saves
    python -m editor.toolcache put NAME FILE --what TEXT [--versions JSON] [--gain TEXT]
    python -m editor.toolcache get NAME DEST_DIR         (from this machine's copy, else from Drive)

Files: Studio/library/tools/ in Drive (studio.json → library.tools). Manifest: library/toolcache.json (git), one entry per
item: what, file name, versions it fits, size, Drive id, and its measured gain. This machine keeps a copy in
~/.cache/claude-colab/tools/. A job is handed the item and its versions, and uses it only when they match its machine.

Kept only when it saves time: fetching from Drive must beat making or downloading it again (Drive → Colab measured
48 MB/s, 2026-12-02). A tool that is only tried, or a small fast download, is not kept; the gain is written down.
"""
import argparse, json, os, shutil
from pathlib import Path
from . import REPO as _REPO

REPO = Path(_REPO)
MANIFEST = REPO / 'library' / 'toolcache.json'
LOCAL = Path.home() / '.cache' / 'claude-colab' / 'tools'


def manifest():
    return json.load(open(MANIFEST)) if MANIFEST.exists() else {}


def _save(m):
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True) + '\n')


def folder():
    """Studio/library/tools in Drive, made (and recorded in studio.json) the first time"""
    sj = REPO / 'studio.json'; s = json.load(open(sj))
    if s['library'].get('tools'):
        return s['library']['tools']
    from pacer import drive
    s['library']['tools'] = drive.mkdir('tools', s['library']['_root'])      # returns the id, made if needed
    sj.write_text(json.dumps(s, ensure_ascii=False, indent=1) + '\n')
    return s['library']['tools']


def get(name, dest_dir):
    """copy item NAME into dest_dir (its file name kept) and return (path, versions); (None, None) when it is not kept"""
    e = manifest().get(name)
    if not e:
        return None, None
    loc = LOCAL / name / e['file']
    if not loc.exists() or loc.stat().st_size != e['size']:
        from pacer import drive
        loc.parent.mkdir(parents=True, exist_ok=True)
        try:
            drive.download(e['drive_id'], str(loc))
        except Exception as x:
            print(f'toolcache: {name} not fetched from Drive: {x}'); return None, None
    Path(dest_dir).mkdir(parents=True, exist_ok=True)
    dst = Path(dest_dir) / e['file']; shutil.copy(loc, dst)
    return dst, e.get('versions')


def put(name, path, what, versions=None, gain=''):
    """keep FILE in Drive as item NAME (the older copy is replaced) and record it in the manifest"""
    from pacer import drive
    path = Path(path); m = manifest(); old = m.get(name)
    fid = drive.upload(str(path), folder(), name=f'{name}__{path.name}')['id']
    if old and old.get('drive_id') and old['drive_id'] != fid:
        try:
            drive.delete(old['drive_id'])
        except Exception:
            pass
    m[name] = {'what': what, 'file': path.name, 'versions': versions or {}, 'size': path.stat().st_size,
               'drive_id': fid, 'gain': gain or (old or {}).get('gain', '')}
    _save(m)
    loc = LOCAL / name; loc.mkdir(parents=True, exist_ok=True)
    if path.resolve() != (loc / path.name).resolve():
        shutil.copy(path, loc / path.name)
    print(f'toolcache: {name} kept in Drive (Studio/library/tools), {path.stat().st_size / 1e6:.0f} MB')
    return m[name]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'put', 'get']); ap.add_argument('name', nargs='?'); ap.add_argument('path', nargs='?')
    ap.add_argument('--what', default=''); ap.add_argument('--versions', default='{}'); ap.add_argument('--gain', default='')
    a = ap.parse_args()
    if a.cmd == 'list':
        for k, e in sorted(manifest().items()):
            print(f"{k}: {e['what']} ({e['size'] / 1e6:.0f} MB; fits {e.get('versions') or 'any'}); gain: {e.get('gain') or '?'}")
    elif a.cmd == 'put':
        put(a.name, a.path, a.what, json.loads(a.versions), a.gain)
    else:
        print(get(a.name, a.path))


if __name__ == '__main__':
    main()
