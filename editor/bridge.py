"""Agent side of the Studio bridge (bridge/studio_bridge.py runs on the user's Lightning Studio).

Commands go through the user's Google Drive (Studio/bridge): a JSON file in to-studio, the result in from-studio.
    python -m editor bridge status                 # is the Studio's bridge alive (heartbeat age)
    python -m editor bridge run "<shell command>" [--timeout 600] [--wait 900]
    python -m editor bridge put <local file>       # local -> Drive transfer folder -> prints a command to fetch it there
    python -m editor bridge get <studio path> <local dest>   # Studio -> Drive -> here
    python -m editor bridge prune [--hours 12]     # remove the bridge's own leftovers (also done once a session)
Large outputs: write them to a file on the Studio and `get` it. Long jobs: start them with nohup and poll a log.

The bridge clears itself (the Studio's READ ME promises it): `get` and `put` delete their transfer copy once it has
arrived, and once a session `run` removes command, result and transfer files older than 12 hours. Before 2026-12-02
nothing did, and 86 transfer copies (335 MB) and 884 command files had piled up (lesson 52).
"""
import json, os, sys, tempfile, time, uuid
from pacer import drive

BRIDGE = ['Studio', 'bridge']
PRUNE_HOURS = 12                         # commands live 15 min and run for at most an hour: older files are leftovers


def folders():
    from . import REPO
    st = json.load(open(os.path.join(REPO, 'studio.json')))
    b = st.get('bridge')
    if b:
        return b
    root = drive.find('bridge', st['studio'])['id']
    f = {'root': root}
    for n in ('to-studio', 'from-studio', 'done', 'transfer'):
        f[n] = drive.find(n, root)['id']
    return f


def _json_upload(name, parent, obj):
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as t:
        json.dump(obj, t, ensure_ascii=False)
    try:
        return drive.upload(t.name, parent, name=name, mime='application/json')['id']
    finally:
        os.unlink(t.name)


def _read(fid):
    import urllib.request
    return json.load(drive._get(f'{drive.API}/{fid}', {'alt': 'media'}))


def status():
    F = folders()
    s = drive.find('status.json', F['root'])
    if not s:
        return {'alive': False, 'why': 'the bridge has never started on the Studio'}
    st = _read(s['id'])
    age = time.time() - st.get('alive', 0)
    st['age_s'] = round(age)
    st['alive_now'] = age < 150
    return st


def _old_files(folder, hours):
    """files (not folders) in a bridge folder not modified for `hours`, all pages"""
    cutoff = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(time.time() - hours * 3600))
    q = (f"'{folder}' in parents and trashed=false and mimeType != 'application/vnd.google-apps.folder' "
         f"and modifiedTime < '{cutoff}'")
    out, tok = [], None
    while True:
        p = {'q': q, 'fields': 'nextPageToken,files(id,name,size)', 'pageSize': 1000}
        if tok:
            p['pageToken'] = tok
        r = json.load(drive._get(drive.API, p))
        out += r['files']; tok = r.get('nextPageToken')
        if not tok:
            return out


def prune(hours=PRUNE_HOURS, quiet=False):
    """remove the bridge's own leftovers: commands, results and transfer copies older than `hours`. Only the four
    plumbing folders are touched (status.json sits in the root and stays); nothing of the user's passes through here"""
    from concurrent.futures import ThreadPoolExecutor
    F = folders(); n = size = 0
    for k in ('to-studio', 'done', 'from-studio', 'transfer'):
        old = _old_files(F[k], hours)
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda f: drive.delete(f['id']), old))
        n += len(old); size += sum(int(f.get('size') or 0) for f in old)
    if not quiet or n:
        print(f'bridge: removed {n} leftover files ({size / 1e6:.0f} MB) older than {hours} h')
    return n, size


def _prune_once():
    """at most once every few hours per machine (a fresh cloud session prunes on its first command)"""
    mark = os.path.join(tempfile.gettempdir(), 'studio_bridge_pruned')
    try:
        if time.time() - os.path.getmtime(mark) < 6 * 3600:
            return
    except OSError:
        pass
    try:
        prune(quiet=True)
        open(mark, 'w').close()
    except Exception as e:             # housekeeping must never stop a command
        print('bridge: pruning skipped:', str(e)[:120])


def run(cmd, timeout=600, wait=None, cwd=None, ensure=True):
    F = folders()
    _prune_once()
    if ensure:                         # the Studio stops itself after ~10 idle minutes: start it before sending
        try:
            if not status().get('alive_now'):
                from . import studio
                studio.ensure()
        except Exception as e:
            print('studio check failed:', str(e)[:200])
    cid = time.strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:6]
    _json_upload(f'cmd-{cid}.json', F['to-studio'], {'id': cid, 'cmd': cmd, 'cwd': cwd, 'timeout': timeout, 'created': time.time(), 'ttl': 900})
    end = time.time() + (wait if wait is not None else timeout + 60); gap = 3.0
    while time.time() < end:
        try:
            r = drive.find(f'res-{cid}.json', F['from-studio'])
            if r:
                return _read(r['id'])
        except Exception as e:          # a transient Drive error (403 rate limit, 5xx) must not lose a running command
            print('bridge: Drive poll failed, retrying:', str(e)[:80], flush=True); time.sleep(10); continue
        time.sleep(gap); gap = min(15.0, gap * 1.4)     # the Drive quota is shared: poll less as a command runs longer
    return {'id': cid, 'rc': None, 'out': f'no result yet after {wait or timeout + 60} s (still running, or the bridge is down: check status)'}


def get(studio_path, dest):
    F = folders()
    r = run(f'python3 "$BRIDGE" put {json.dumps(studio_path)}', timeout=3600)
    if r.get('rc') != 0:
        raise RuntimeError(r.get('out'))
    meta = json.loads(r['out'].strip().splitlines()[-1])
    try:
        drive.download(meta['id'], dest)
    finally:
        drive.delete(meta['id'])       # the transfer copy has done its job
    return dest, meta


def put(local, studio_dest=None):
    F = folders()
    m = drive.upload(local, F['transfer'], mime='application/octet-stream')
    dest = studio_dest or f'inbox/{os.path.basename(local)}'
    r = {}
    try:
        r = run(f'python3 "$BRIDGE" get {m["id"]} {json.dumps(dest)}', timeout=3600)
    finally:
        if r.get('rc') is not None:    # arrived, or failed for good: the copy has done its job (still running: prune takes it)
            drive.delete(m['id'])
    return dest, r


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'status':
        print(json.dumps(status(), indent=1))
    elif a[0] == 'run':
        t = int(a[a.index('--timeout') + 1]) if '--timeout' in a else 600
        r = run(a[1], timeout=t)
        print(r.get('out', '')); print(f"[rc {r.get('rc')}, {r.get('seconds')} s on {r.get('host')}]")
    elif a[0] == 'get':
        print(get(a[1], a[2]))
    elif a[0] == 'put':
        print(put(a[1], a[2] if len(a) > 2 else None))
    elif a[0] == 'prune':
        prune(float(a[a.index('--hours') + 1]) if '--hours' in a else PRUNE_HOURS)
