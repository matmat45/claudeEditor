#!/usr/bin/env python3
"""Studio bridge: lets the agent run commands on the user's own machine (a Lightning Studio) through the user's own
Google Drive. No public relay, no open port: the machine signs in to the user's Google account once (gcloud), then polls
Drive folder Studio/bridge/to-studio for command files the agent writes, runs them, and writes results to from-studio.

    python3 studio_bridge.py install     # once: config, start now, start on every Studio start
    python3 studio_bridge.py run         # the loop (started by install / on_start)
    python3 studio_bridge.py status      # is it running here
    python3 studio_bridge.py restart     # safe restart, also from a bridge command (after updating this file)
    python3 studio_bridge.py put FILE [FOLDER_ID]   # upload a file to Drive (default: bridge/transfer), prints the id
    python3 studio_bridge.py get FILE_ID DEST       # download a Drive file

Standard library only. Only the signed-in Google account (the user) can write into those folders, so only the user and
the agent working for them can send commands. Code: matmat45/claudeEditor bridge/ (docs/environment.md → Studio bridge).
"""
import fcntl, json, os, shutil, socket, subprocess, sys, threading, time, traceback, urllib.error, urllib.parse, urllib.request

API = 'https://www.googleapis.com/drive/v3/files'
UP = 'https://www.googleapis.com/upload/drive/v3/files'
HOME = os.path.expanduser('~')
# everything lives next to this script: on a Lightning Studio that is the persistent studio folder
# (/teamspace/studios/this_studio), so the Google sign-in, config and gcloud survive a stop/start
BASE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(BASE, '.studio_bridge')
CFG = os.path.join(DIR, 'config.json')
LOG = os.path.join(DIR, 'bridge.log')
GCONF = os.path.join(BASE, '.gcloud')  # CLOUDSDK_CONFIG used by the setup line's sign-in
FOLDERS = {}  # filled at install from the Drive path Studio/bridge/*
POLL = 3.0
OUT_TAIL = 30000


def gcloud():
    for p in (os.path.join(BASE, 'google-cloud-sdk', 'bin', 'gcloud'), shutil.which('gcloud'),
              os.path.join(HOME, 'google-cloud-sdk', 'bin', 'gcloud')):
        if p and os.path.exists(p):
            return p
    raise SystemExit('gcloud not found: run the setup line again')


_tok = {'t': None, 'at': 0}


def token():
    if not _tok['t'] or time.time() - _tok['at'] > 1500:
        env = dict(os.environ); env.pop('CLOUDSDK_AUTH_ACCESS_TOKEN', None)
        if os.path.isdir(GCONF) and 'CLOUDSDK_CONFIG' not in env:
            env['CLOUDSDK_CONFIG'] = GCONF
        _tok['t'] = subprocess.run([gcloud(), 'auth', 'print-access-token'], env=env, capture_output=True, text=True, check=True).stdout.strip()
        _tok['at'] = time.time()
    return _tok['t']


def req(url, data=None, method=None, headers=None, params=None, raw=False):
    if params:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode(params)
    for attempt in (0, 1):
        h = {'Authorization': 'Bearer ' + token()}
        h.update(headers or {})
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h), timeout=120)
            return r if raw else json.load(r)
        except urllib.error.HTTPError as e:
            # gcloud can hand out a token minutes before it expires and we cache it: on 401 get a fresh one and retry
            # (2026-12-01: the loop sat on 401 for 20 minutes because of this)
            if e.code != 401 or attempt:
                raise
            _tok['t'] = None


def ls(folder, extra=''):
    q = f"'{folder}' in parents and trashed=false" + extra
    return req(API, params={'q': q, 'fields': 'files(id,name,createdTime)', 'orderBy': 'createdTime', 'pageSize': 100})['files']


def find(name, parent):
    f = ls(parent, f" and name='{name}'")
    return f[0]['id'] if f else None


def create_json(name, parent, obj):
    boundary = 'bridgeboundary'
    meta = json.dumps({'name': name, 'parents': [parent], 'mimeType': 'application/json'})
    body = (f'--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n'
            f'--{boundary}\r\nContent-Type: application/json\r\n\r\n{json.dumps(obj, ensure_ascii=False)}\r\n--{boundary}--').encode()
    return req(UP + '?uploadType=multipart&fields=id', data=body, method='POST',
               headers={'Content-Type': f'multipart/related; boundary={boundary}'})['id']


def update_json(fid, obj):
    req(f'{UP}/{fid}?uploadType=media', data=json.dumps(obj).encode(), method='PATCH', headers={'Content-Type': 'application/json'})


def read_json(fid):
    return json.load(req(f'{API}/{fid}', params={'alt': 'media'}, raw=True))


def move(fid, add, remove):
    req(f'{API}/{fid}', data=b'{}', method='PATCH', headers={'Content-Type': 'application/json'},
        params={'addParents': add, 'removeParents': remove, 'fields': 'id'})


def put(path, parent=None):
    parent = parent or FOLDERS['transfer']
    path = os.path.expanduser(path)
    meta = json.dumps({'name': os.path.basename(path), 'parents': [parent]}).encode()
    r = req(UP + '?uploadType=resumable&fields=id,name,size', data=meta, method='POST', raw=True,
            headers={'Content-Type': 'application/json; charset=UTF-8'})
    loc = r.headers['Location']
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        r = urllib.request.urlopen(urllib.request.Request(loc, data=f, method='PUT', headers={'Content-Length': str(size)}), timeout=3600)
    return json.load(r)


def get(fid, dest):
    dest = os.path.expanduser(dest)
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    with req(f'{API}/{fid}', params={'alt': 'media'}, raw=True) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 20)
    return dest


def log(*a):
    with open(LOG, 'a') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a) + '\n')


def load_cfg():
    global FOLDERS
    FOLDERS = json.load(open(CFG))['folders']


def execute(cmd):
    t0 = time.time()
    env = dict(os.environ, STUDIO_BRIDGE='1', BRIDGE_TRANSFER=FOLDERS['transfer'], BRIDGE=os.path.abspath(__file__), BRIDGE_BASE=BASE)
    if os.path.isdir(GCONF):
        env.setdefault('CLOUDSDK_CONFIG', GCONF)
    env['PATH'] = os.path.join(BASE, 'google-cloud-sdk', 'bin') + os.pathsep + env.get('PATH', '')
    try:
        p = subprocess.run(['bash', '-lc', cmd['cmd']], cwd=os.path.expanduser(cmd.get('cwd') or BASE), env=env,
                           capture_output=True, text=True, errors='replace', timeout=cmd.get('timeout', 3600))
        out, rc = (p.stdout + ('\n[stderr]\n' + p.stderr if p.stderr.strip() else '')), p.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = f'[timed out after {cmd.get("timeout", 3600)} s]\n' + str(e.stdout or '')[-OUT_TAIL:], 124
    except Exception:
        out, rc = traceback.format_exc(), 1
    res = {'id': cmd['id'], 'rc': rc, 'out': out[-OUT_TAIL:], 'truncated': len(out) > OUT_TAIL,
           'started': t0, 'seconds': round(time.time() - t0, 2), 'host': socket.gethostname()}
    create_json(f"res-{cmd['id']}.json", FOLDERS['from-studio'], res)
    log('done', cmd['id'], 'rc', rc)


def run():
    os.makedirs(DIR, exist_ok=True)
    lock = open(os.path.join(DIR, 'lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print('already running'); return
    load_cfg()
    log('start', socket.gethostname())
    status_id = find('status.json', FOLDERS['root'])
    seen, last_beat = set(), 0
    while True:
        try:
            if time.time() - last_beat > 60:
                st = {'alive': time.time(), 'host': socket.gethostname(), 'studio': os.environ.get('LIGHTNING_CLOUD_SPACE_ID'),
                      'running': threading.active_count() - 1}
                if status_id:
                    update_json(status_id, st)
                else:
                    status_id = create_json('status.json', FOLDERS['root'], st)
                last_beat = time.time()
            for f in ls(FOLDERS['to-studio']):
                if f['id'] in seen:
                    continue
                seen.add(f['id'])
                cmd = read_json(f['id'])
                move(f['id'], FOLDERS['done'], FOLDERS['to-studio'])
                if time.time() - cmd.get('created', 0) > cmd.get('ttl', 900):
                    log('expired', cmd.get('id')); continue
                log('run', cmd['id'], cmd['cmd'][:200])
                threading.Thread(target=execute, args=(cmd,), daemon=True).start()
        except Exception as e:
            log('loop error', repr(e)[:300])
            time.sleep(10)
        time.sleep(POLL)


def running():
    """the run loop holds an exclusive lock on ~/.studio_bridge/lock while it lives (pgrep would match itself)"""
    os.makedirs(DIR, exist_ok=True)
    with open(os.path.join(DIR, 'lock'), 'w') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        fcntl.flock(f, fcntl.LOCK_UN)
        return False


def loops():
    """pids of the run loop, matched on the exact argv (pkill -f also matches any shell whose text mentions it)"""
    me, out = os.path.abspath(__file__), []
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            argv = open(f'/proc/{pid}/cmdline', 'rb').read().split(b'\0')
        except OSError:
            continue
        a = [x.decode(errors='replace') for x in argv if x]
        if len(a) >= 2 and a[-1] == 'run' and os.path.abspath(a[-2]) == me:
            out.append(int(pid))
    return out


def stop():
    import signal
    pids = loops()
    for pid in pids:
        os.kill(pid, signal.SIGTERM)
    for _ in range(20):
        if not running():
            break
        time.sleep(0.5)
    return pids


def ensure():
    """start the loop in the background unless it is already running"""
    if running():
        return 'already running'
    env = dict(os.environ)
    env['PATH'] = os.path.join(BASE, 'google-cloud-sdk', 'bin') + os.pathsep + env.get('PATH', '')
    subprocess.Popen([sys.executable, os.path.abspath(__file__), 'run'], cwd=BASE, env=env, start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=open(LOG, 'a'), stderr=subprocess.STDOUT)
    time.sleep(4)
    return 'started' if running() else 'failed to start, see ' + LOG


def install():
    os.makedirs(DIR, exist_ok=True)
    studio = find('Studio', 'root')
    root = find('bridge', studio) if studio else None
    if not root:
        raise SystemExit('Drive folder Studio/bridge not found: ask the agent to create it')
    folders = {'root': root}
    for n in ('to-studio', 'from-studio', 'done', 'transfer'):
        folders[n] = find(n, root)
    json.dump({'folders': folders}, open(CFG, 'w'))
    os.chmod(CFG, 0o600)
    me = os.path.abspath(__file__)
    start = f'python3 {me} ensure >/dev/null 2>&1'
    # start on every Studio start (Lightning runs .lightning_studio/on_start.sh in the studio folder), and whenever a
    # terminal opens (.bashrc), whichever comes first; `ensure` never starts a second copy
    hook = os.path.join(BASE, '.lightning_studio', 'on_start.sh')
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    text = open(hook).read() if os.path.exists(hook) else '#!/bin/bash\n'
    if 'studio_bridge.py' not in text:
        open(hook, 'w').write(text.rstrip('\n') + f'\n# studio bridge (agent access through Google Drive)\n{start}\n')
        os.chmod(hook, 0o755)
    for rc in ('.bashrc', '.zshrc'):  # Lightning's terminal is zsh
        rc = os.path.join(HOME, rc)
        text = open(rc).read() if os.path.exists(rc) else ''
        if 'studio_bridge.py' not in text:
            open(rc, 'a').write(f'\n# studio bridge (agent access through Google Drive)\n{start}\n')
    ensure()
    ok = running()
    print('\n  Bridge is running. You can close this terminal; tell the agent "ready".\n' if ok else
          f'\n  The bridge did not start; the log is {LOG}\n')


if __name__ == '__main__':
    a = sys.argv[1:] or ['status']
    if a[0] == 'install':
        install()
    elif a[0] == 'run':
        run()
    elif a[0] == 'ensure':
        print(ensure())
    elif a[0] == 'stop':
        print('stopped', stop())
    elif a[0] == 'restart':
        # safe from inside a bridge command: a detached helper stops the loop after this command has answered
        subprocess.Popen([sys.executable, os.path.abspath(__file__), '_restart'], cwd=BASE, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=open(LOG, 'a'), stderr=subprocess.STDOUT)
        print('restarting in a few seconds')
    elif a[0] == '_restart':
        time.sleep(5); log('restart: stopped', stop()); print(ensure())
    elif a[0] == 'hooks':  # (re)write the start hooks only
        me = os.path.abspath(__file__); start = f'python3 {me} ensure >/dev/null 2>&1'
        for rc in ('.bashrc', '.zshrc'):
            rc = os.path.join(HOME, rc); text = open(rc).read() if os.path.exists(rc) else ''
            if 'studio_bridge.py' not in text:
                open(rc, 'a').write(f'\n# studio bridge (agent access through Google Drive)\n{start}\n')
        print('hooks ok')
    elif a[0] == 'status':
        print('running' if running() else 'not running')
    elif a[0] == 'put':
        load_cfg(); print(json.dumps(put(a[1], a[2] if len(a) > 2 else None)))
    elif a[0] == 'get':
        load_cfg(); print(get(a[1], a[2]))
