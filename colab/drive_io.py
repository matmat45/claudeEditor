"""Google Drive from a Colab machine without a sign-in link: the agent passes a short-lived access token (about an
hour) from the machine that drives the job (`run_job(..., drive=True)` in editor/colab_gpu.py writes it to
/content/.drive_token, outside the job folder; the machine is stopped after the job). `colab drivemount` would need
the user's browser consent on every new machine, so it is not used.

    from drive_io import get, put, ls
    get(file_id, '/content/in/clip.mp4'); fid = put('/content/job/out/result.mp4', folder_id); ls(folder_id)
Rules as everywhere: read from the project's input folder, write only to its output folder (docs/environment.md).
"""
import json, os, urllib.parse, urllib.request

API = 'https://www.googleapis.com/drive/v3/files'
UP = 'https://www.googleapis.com/upload/drive/v3/files'
TOKEN_FILE = '/content/.drive_token'


def _tok():
    return open(TOKEN_FILE).read().strip()


def _req(url, data=None, method=None, headers=None):
    h = {'Authorization': 'Bearer ' + _tok()}; h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h))


def ls(folder_id):
    q = urllib.parse.urlencode({'q': f"'{folder_id}' in parents and trashed=false", 'fields': 'files(id,name,mimeType,size)', 'pageSize': 1000})
    return json.load(_req(f'{API}?{q}'))['files']


def get(file_id, dest):
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    with _req(f'{API}/{file_id}?alt=media') as r, open(dest, 'wb') as f:
        while True:
            b = r.read(8 << 20)
            if not b:
                break
            f.write(b)
    return dest


def put(path, folder_id, name=None, mime='application/octet-stream'):
    body = json.dumps({'name': name or os.path.basename(path), 'parents': [folder_id]}).encode()
    loc = _req(UP + '?uploadType=resumable&fields=id,name,size', data=body, method='POST',
               headers={'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': mime}).headers['Location']
    size = os.path.getsize(path); chunk = 64 << 20; res = None
    with open(path, 'rb') as f:
        for off in range(0, max(size, 1), chunk):
            b = f.read(chunk); end = off + len(b) - 1
            req = urllib.request.Request(loc, data=b, method='PUT', headers={'Content-Range': f'bytes {off}-{end}/{size}' if size else 'bytes */0'})
            try:
                res = urllib.request.urlopen(req)
            except urllib.error.HTTPError as e:
                if e.code != 308:      # 308 = chunk accepted, more to come
                    raise
    return json.load(res)['id']
