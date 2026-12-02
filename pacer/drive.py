"""Google Drive access through gcloud (the user's files live in Drive: inputs, archive, final deliverables).

Sign-in (once per container):  gcloud auth login --enable-gdrive-access --no-launch-browser
  -> the user opens the printed URL and pastes the code back. See docs/environment.md for the non-interactive trick.
QUIRK: this cloud environment presets CLOUDSDK_AUTH_ACCESS_TOKEN to a proxy placeholder that Drive rejects (401);
the real token is printed with that variable removed (done here).
"""
import json, os, random, shutil, subprocess, time, urllib.error, urllib.parse, urllib.request

API = 'https://www.googleapis.com/drive/v3/files'
UP = 'https://www.googleapis.com/upload/drive/v3/files'
_TOK = {'v': None, 't': 0.0}


def token():
    """an access token: the user's own OAuth client when this machine has signed in with it (their own quota,
    pacer/drive_auth.py), else gcloud's, reused for 20 min (tokens last an hour; spawning gcloud per call was slow)"""
    from . import drive_auth
    own = drive_auth.access_token()
    if own:
        return own
    if _TOK['v'] and time.time() - _TOK['t'] < 1200:
        return _TOK['v']
    env = dict(os.environ); env.pop('CLOUDSDK_AUTH_ACCESS_TOKEN', None)
    exe = shutil.which('gcloud') or os.path.expanduser('~/google-cloud-sdk/bin/gcloud')   # the Studio keeps its own install
    if not os.environ.get('CLOUDSDK_CONFIG') and os.path.isdir(os.path.expanduser('~/.gcloud')):
        env['CLOUDSDK_CONFIG'] = os.path.expanduser('~/.gcloud')                          # ... and its own sign-in
    _TOK['v'] = subprocess.run([exe, 'auth', 'print-access-token'], env=env, capture_output=True, text=True, check=True).stdout.strip()
    _TOK['t'] = time.time()
    return _TOK['v']


def _urlopen(req, tries=8):
    """urlopen with back-off. gcloud's sign-in uses Google's shared OAuth client, whose Drive quota ("Queries per
    minute") is shared and runs out at busy moments (403 "Quota exceeded", seen 2026-12-02); 429 and 5xx are transient
    too. Waits 2, 4, 8, 16, 32, 60, 60 s (with jitter), about 3 minutes, before giving up."""
    for k in range(tries):
        try:
            return urllib.request.urlopen(req)
        except urllib.error.HTTPError as e:
            body = ''
            try:
                body = e.read().decode('utf-8', 'replace')
            except Exception:
                pass
            quota = e.code == 403 and any(w in body for w in ('Quota exceeded', 'rateLimitExceeded', 'userRateLimitExceeded'))
            if e.code == 401 and k == 0:             # an expired cached token: fetch a fresh one once
                _TOK['v'] = None
                from . import drive_auth
                drive_auth.reset()
                if req.has_header('Authorization'):
                    req.add_header('Authorization', 'Bearer ' + token())
                continue
            if not (quota or e.code in (429, 500, 502, 503, 504)) or k == tries - 1:
                raise urllib.error.HTTPError(e.url, e.code, f'{e.msg}: {body[:300]}', e.headers, None) from None
            time.sleep(min(60, 2 ** (k + 1)) * (0.8 + 0.4 * random.random()))   # 2, 4 … 60 s: about 3 min in all


def _get(url, params=None):
    if params:
        url += '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token()})
    return _urlopen(req)


def ls(folder_id):
    q = {'q': f"'{folder_id}' in parents and trashed=false", 'fields': 'files(id,name,mimeType,size,modifiedTime)', 'pageSize': 200, 'orderBy': 'name'}
    return json.load(_get(API, q))['files']


def find(name, parent='root'):
    q = {'q': f"name='{name}' and '{parent}' in parents and trashed=false", 'fields': 'files(id,name,mimeType)'}
    f = json.load(_get(API, q))['files']
    return f[0] if f else None


def resolve(path):
    """'rvc_project/output/gemini_20261130_0907/v2' -> folder record"""
    cur = {'id': 'root'}
    for part in [p for p in path.split('/') if p]:
        cur = find(part, cur['id'])
        if cur is None:
            raise FileNotFoundError(path)
    return cur


def download(file_id, dest):
    with _get(f'{API}/{file_id}', {'alt': 'media'}) as r, open(dest, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    return dest


def mkdir(name, parent):
    """returns the folder id (str), creating the folder if needed"""
    ex = find(name, parent)
    if ex:
        return ex if isinstance(ex, str) else ex['id']
    body = json.dumps({'name': name, 'mimeType': 'application/vnd.google-apps.folder', 'parents': [parent]}).encode()
    req = urllib.request.Request(API, data=body, headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json'})
    return json.load(_urlopen(req))['id']


def upload(path, parent, name=None, mime='application/octet-stream'):
    if not isinstance(parent, str):   # a dict here once sent files to My Drive's root instead of the output folder
        raise TypeError('upload parent must be a folder id string')
    name = name or os.path.basename(path)
    body = json.dumps({'name': name, 'parents': [parent]}).encode()
    req = urllib.request.Request(UP + '?uploadType=resumable&fields=id,name,size', data=body, method='POST',
                                 headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json; charset=UTF-8',
                                          'X-Upload-Content-Type': mime})
    loc = _urlopen(req).headers['Location']
    with open(path, 'rb') as f:
        req = urllib.request.Request(loc, data=f.read(), method='PUT', headers={'Content-Type': mime})
        return json.load(_urlopen(req))


def _post_json(url, meta):
    req = urllib.request.Request(url, data=json.dumps(meta).encode(), method='POST',
                                 headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json'})
    return json.load(_urlopen(req))


def mkpath(path, parent='root'):
    """'Studio/projects/x/input' -> id of the last folder, creating any missing ones"""
    for part in [p for p in path.split('/') if p]:
        parent = mkdir(part, parent)
    return parent


def shortcut(target_id, parent, name):
    """a Drive shortcut (a link, not a copy: nothing moves, nothing is duplicated); returns its id"""
    ex = find(name, parent)
    if ex:
        return ex['id']
    return _post_json(API + '?fields=id', {'name': name, 'mimeType': 'application/vnd.google-apps.shortcut', 'parents': [parent],
                                           'shortcutDetails': {'targetId': target_id}})['id']


def write_doc(name, parent, text):
    """create or replace a Google Doc from plain text; returns its id"""
    ex = find(name, parent)
    meta = {'name': name, 'mimeType': 'application/vnd.google-apps.document'}
    if ex:
        url, method = f'{UP}/{ex["id"]}?uploadType=multipart&fields=id', 'PATCH'
    else:
        url, method = UP + '?uploadType=multipart&fields=id', 'POST'; meta['parents'] = [parent]
    b = 'studio-boundary'
    body = (f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n'
            f'--{b}\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\n{text}\r\n--{b}--').encode('utf-8')
    req = urllib.request.Request(url, data=body, method=method, headers={'Authorization': 'Bearer ' + token(),
                                 'Content-Type': f'multipart/related; boundary={b}'})
    return json.load(_urlopen(req))['id']


def _patch(file_id, meta, params=''):
    req = urllib.request.Request(f'{API}/{file_id}?fields=id,name,parents{params}', data=json.dumps(meta).encode(), method='PATCH',
                                 headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json'})
    return json.load(_urlopen(req))


def rename(file_id, name):
    return _patch(file_id, {'name': name})


def move(file_id, new_parent, old_parent):
    """move a file or folder (its id, contents and any links to it stay valid)"""
    return _patch(file_id, {}, f'&addParents={new_parent}&removeParents={old_parent}')


def delete(file_id):
    """permanently remove a file the agent created itself (bridge transfer copies); never the user's files"""
    req = urllib.request.Request(f'{API}/{file_id}', method='DELETE', headers={'Authorization': 'Bearer ' + token()})
    _urlopen(req).close()


def trash(file_id):
    """move a file or folder the agent created to the Drive trash (recoverable for 30 days); used only when the user
    asks for something of ours to go (a look, a drill)"""
    return _patch(file_id, {'trashed': True})
