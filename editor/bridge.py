"""Agent side of the Studio bridge (bridge/studio_bridge.py runs on the user's Lightning Studio).

Commands go through the user's Google Drive (Studio/bridge): a JSON file in to-studio, the result in from-studio.
    python -m editor bridge status                 # is the Studio's bridge alive (heartbeat age)
    python -m editor bridge run "<shell command>" [--timeout 600] [--wait 900]
    python -m editor bridge put <local file>       # local -> Drive transfer folder -> prints a command to fetch it there
    python -m editor bridge get <studio path> <local dest>   # Studio -> Drive -> here
Large outputs: write them to a file on the Studio and `get` it. Long jobs: start them with nohup and poll a log.
"""
import json, os, sys, time, uuid
from pacer import drive

BRIDGE = ['Studio', 'bridge']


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


def run(cmd, timeout=600, wait=None, cwd=None, ensure=True):
    F = folders()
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
    drive.download(meta['id'], dest)
    return dest, meta


def put(local, studio_dest=None):
    F = folders()
    m = drive.upload(local, F['transfer'], mime='application/octet-stream')
    dest = studio_dest or f'inbox/{os.path.basename(local)}'
    r = run(f'python3 "$BRIDGE" get {m["id"]} {json.dumps(dest)}', timeout=3600)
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
