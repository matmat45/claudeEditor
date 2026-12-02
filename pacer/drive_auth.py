"""Google Drive with the user's own OAuth client: their own quota instead of gcloud's shared one.

Why (2026-12-02): the gcloud sign-in uses Google's shared OAuth client, so Drive's "Queries per minute" quota is
shared with every gcloud user. At busy moments every call fails with 403 "Quota exceeded" for minutes; it stopped a
bridge command and an inbox-scout upload. The user agreed to the fix ("yes sure").

The user's part (about 5 minutes, once): `docs/environment.md` → Google Drive → own client. In short: create a Google
Cloud project, enable the Drive API, set up the Google Auth Platform (audience **Personal** if offered, otherwise
External and **Publish app**), create a **Desktop app** client, download its JSON, drop it in the Drive inbox.

    python -m pacer.drive_auth start --client client.json   # prints the sign-in link (PKCE; nothing secret in it)
    python -m pacer.drive_auth finish "<the address the browser landed on>"   # the page itself fails to load: fine
    python -m pacer.drive_auth status                       # which sign-in Drive calls use, and a test call

Files (never in git): `~/.config/claude-drive/client.json` (the client; desktop clients are public, but it stays
private anyway), `token.json` (the refresh token), mode 600. `pacer/drive.py` uses this when it exists, else gcloud.
"""
import base64, hashlib, json, os, secrets, sys, time, urllib.parse, urllib.request

DIR = os.path.expanduser('~/.config/claude-drive')
CLIENT, TOKEN, PENDING = (os.path.join(DIR, f) for f in ('client.json', 'token.json', 'pending.json'))
SCOPES = 'https://www.googleapis.com/auth/drive'
REDIRECT = 'http://127.0.0.1:8599'          # a desktop client accepts any loopback port; nothing needs to listen there
_CACHE = {'v': None, 'exp': 0.0}


def _write(path, obj):
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(obj, f)
    os.chmod(tmp, 0o600); os.replace(tmp, path)


def _post(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), method='POST',
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return json.load(urllib.request.urlopen(req, timeout=60))


def start(client_path):
    c = json.load(open(client_path)); c = c.get('installed') or c.get('web') or c
    client = {k: c.get(k) for k in ('client_id', 'client_secret', 'auth_uri', 'token_uri')}
    client['auth_uri'] = client['auth_uri'] or 'https://accounts.google.com/o/oauth2/auth'
    client['token_uri'] = client['token_uri'] or 'https://oauth2.googleapis.com/token'
    if not client['client_id']:
        raise SystemExit('that file has no client_id: download the JSON of a "Desktop app" client')
    _write(CLIENT, client)
    verifier = secrets.token_urlsafe(72)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    state = secrets.token_urlsafe(16)
    _write(PENDING, {'verifier': verifier, 'state': state, 'created': time.time()})
    url = client['auth_uri'] + '?' + urllib.parse.urlencode(dict(
        client_id=client['client_id'], redirect_uri=REDIRECT, response_type='code', scope=SCOPES, access_type='offline',
        prompt='consent', code_challenge=challenge, code_challenge_method='S256', state=state))
    print(url)
    return url


def finish(pasted):
    p = json.load(open(PENDING)); client = json.load(open(CLIENT))
    q = urllib.parse.parse_qs(urllib.parse.urlparse(pasted.strip()).query)
    code = (q.get('code') or [pasted.strip()])[0]
    if q.get('state') and q['state'][0] != p['state']:
        raise SystemExit('this address belongs to another sign-in attempt: start again')
    t = _post(client['token_uri'], dict(code=code, client_id=client['client_id'], client_secret=client.get('client_secret') or '',
                                        redirect_uri=REDIRECT, grant_type='authorization_code', code_verifier=p['verifier']))
    if not t.get('refresh_token'):
        raise SystemExit('Google gave no refresh token: start again (the link asks for offline access)')
    _write(TOKEN, dict(refresh_token=t['refresh_token'], scope=t.get('scope'), created=time.time()))
    os.remove(PENDING)
    print('signed in with your own client:', 'Drive answers' if test() else 'but the test call failed')


def access_token():
    """a fresh access token from the user's own client, or None when there is no own sign-in on this machine"""
    if not os.path.exists(TOKEN):
        return None
    if _CACHE['v'] and time.time() < _CACHE['exp'] - 120:
        return _CACHE['v']
    client = json.load(open(CLIENT)); tok = json.load(open(TOKEN))
    t = _post(client['token_uri'], dict(refresh_token=tok['refresh_token'], client_id=client['client_id'],
                                        client_secret=client.get('client_secret') or '', grant_type='refresh_token'))
    _CACHE.update(v=t['access_token'], exp=time.time() + int(t.get('expires_in', 3600)))
    return _CACHE['v']


def reset():
    _CACHE.update(v=None, exp=0.0)


def test():
    try:
        req = urllib.request.Request('https://www.googleapis.com/drive/v3/about?fields=kind',
                                     headers={'Authorization': 'Bearer ' + access_token()})
        return json.load(urllib.request.urlopen(req, timeout=60)).get('kind') == 'drive#about'
    except Exception:
        return False


def status():
    if os.path.exists(TOKEN):
        print('Drive: your own client (own quota)', '— works' if test() else '— the test call failed (sign in again)')
    else:
        print('Drive: gcloud (shared quota); set up your own client: docs/environment.md → Google Drive → own client')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['start'] and '--client' in a:
        start(a[a.index('--client') + 1])
    elif a[:1] == ['finish'] and len(a) > 1:
        finish(a[1])
    else:
        status()
