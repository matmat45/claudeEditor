"""The inbox scout: prepare what goes into the inbox, with notes the brain can use at once.

The user (2026-12-02): "a tool where I can paste a youtube link, play the video, select sections, note what I like,
annotate on a frame or multiple frames in a video to show a specific movement I like, rate sections ... to communicate
useful information for the brain, and make the process faster without wasting much tokens ... not just for youtube
links, but also for importing a downloaded videos to annotate, images, sound tracks. works in any ratios ... facebook
reels ... youtube shorts".

A small web app, normally on the user's Studio (it starts with the Studio). In it the user can:
- paste a link (YouTube, Shorts, Facebook reels and the other sites yt-dlp knows), or upload a video, picture or sound;
- mark it on the same desk as the reviews: notes on moments or sections, drawings on one or several frames, quick
  ratings of every shot, tags;
- say what it is for (reference / practice / use / tutorial), then press Send to inbox.

The package that lands in Drive `Studio/inbox/<date>_<title>/` is small and ready to read:
- `note.json` (structured) and `note.md` (readable): source, intent, project, each note with time and frames;
- `clips/`: only the marked sections, cut from the best quality the source has, with 1 s handles, plus their motion
  and sound curves;
- `frames/`: each marked frame, clean and with the drawing.
No one has to watch a whole long video again.

    python -m editor.scout serve [--port 8770] [--host 0.0.0.0] [--root ~/work/scout] [--no-drive]
    python -m editor.scout deploy        # from a Claude cloud session: install or update it on the Studio (bridge)

Privacy: Lightning's port links can be public, so every request needs the private key
(`~/.config/claude-scout/key`, created on first start). The user's link carries it once (`?k=…`), then a cookie does.
The key never goes into git, chat or logs; deploy writes the link into the user's own Drive (Studio/Inbox scout link).
Downloads use no cookies, no logins and no bot-check workarounds: when a site refuses, the user uploads the file.
"""
import argparse, datetime, html, http.cookies, http.server, json, os, re, secrets, shutil, subprocess, sys, threading, time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONF = os.path.expanduser('~/.config/claude-scout')
ROOT = os.path.expanduser(os.environ.get('SCOUT_ROOT', '~/work/scout'))
FF = ['ffmpeg', '-v', 'error', '-y']
SITES = ('youtube.com', 'youtu.be', 'facebook.com', 'fb.watch', 'instagram.com', 'tiktok.com', 'vimeo.com', 'x.com',
         'twitter.com', 'dailymotion.com', 'reddit.com', 'streamable.com', 'archive.org', 'twitch.tv', 'soundcloud.com',
         'bandcamp.com', 'bilibili.com', 'linkedin.com')
INTENTS = ['reference', 'practice', 'look', 'use', 'tutorial', 'sharing']
TAGS = ['Love it', 'How did they do this?', 'Practice this', 'Use this', 'Transition', 'Motion', 'Look', 'Type', 'Pacing',
        'Sound', 'Music', 'Story']
VERDICTS = [['love', 'Love it'], ['like', 'Like'], ['skip', 'Not for us']]
MAX_UPLOAD = 4 * 1024 ** 3
POOL = ThreadPoolExecutor(2)
LOCK = threading.Lock()
NO_DRIVE = False
# a listening server keeps a Lightning Studio awake (measured 2026-12-02: the Studio stayed up 25+ min with the scout
# running), so the scout leaves after this many idle minutes; it starts again with the Studio (on_start.sh)
IDLE_EXIT_MIN = float(os.environ.get('SCOUT_IDLE_EXIT_MIN', '15'))
ACTIVE = {'jobs': 0, 'last': time.time()}


def job(fn):
    def run_job(*a):
        ACTIVE['jobs'] += 1
        try:
            return fn(*a)
        finally:
            ACTIVE['jobs'] -= 1; ACTIVE['last'] = time.time()
    return run_job


# ---------- items ----------
def idir(iid, *p):
    return os.path.join(ROOT, 'items', iid, *p)


def load(iid):
    return json.load(open(idir(iid, 'item.json'), encoding='utf-8'))


def save(it):
    with LOCK:
        p = idir(it['id'], 'item.json'); tmp = p + '.tmp'
        json.dump(it, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, p)


def status(it, st, msg=''):
    it['status'] = st; it['message'] = msg; it['updated'] = time.time(); save(it)


def new_item(kind_in, **k):
    iid = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-') + secrets.token_hex(2)
    os.makedirs(idir(iid, 'desk'), exist_ok=True)
    title = k.pop('title', '') or ''
    it = dict(id=iid, kind_in=kind_in, created=time.time(), status='queued', message='', intent=None, project=None,
              note='', title=title, **k)
    save(it); return it


def items():
    out = []
    for f in sorted(os.listdir(os.path.join(ROOT, 'items')), reverse=True) if os.path.isdir(os.path.join(ROOT, 'items')) else []:
        try:
            it = load(f); it['counts'] = counts(f); out.append(it)
        except Exception:
            pass
    return out


def store(iid):
    from .desk_local import Store
    return Store(idir(iid, 'desk_db.json'))


def counts(iid):
    p = idir(iid, 'desk_db.json')
    if not os.path.exists(p):
        return dict(notes=0, sections=0, moments=0, drawn_frames=0, ratings=0)
    c = json.load(open(p, encoding='utf-8'))['c']; ns = list(c.get('notes', {}).values())
    return dict(notes=len(ns), sections=sum(1 for n in ns if n.get('t2') is not None),
                moments=sum(1 for n in ns if n.get('t2') is None),
                drawn_frames=sum(len([d for d in (n.get('draws') or []) if d.get('shapes')]) for n in ns),
                ratings=len(c.get('verdicts', {})))


# ---------- media ----------
def run(cmd, timeout=3600, **k):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **k)


def ffprobe(path):
    r = run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], timeout=120)
    return json.loads(r.stdout or '{}')


STILLS = ('png', 'mjpeg', 'jpeg2000', 'webp', 'bmp', 'tiff', 'gif', 'heic', 'hevc_image', 'avif')


def media_kind(path):
    """video, image or audio (cover art inside a sound file does not make it a video)"""
    d = ffprobe(path); st = d.get('streams', [])
    v = [s for s in st if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic', 0)]
    a = [s for s in st if s.get('codec_type') == 'audio']
    dur = float(d.get('format', {}).get('duration') or 0)
    if v:
        still = v[0].get('codec_name') in STILLS and (dur <= 0.6 or int(v[0].get('nb_frames') or 1) <= 1)
        return 'image' if still or dur <= 0.6 else 'video'
    if a:
        return 'audio'
    raise ValueError('not a video, a picture or a sound file')


def site_ok(url):
    try:
        u = urllib.parse.urlparse(url)
    except Exception:
        return False
    host = (u.hostname or '').lower()
    return u.scheme in ('http', 'https') and any(host == s or host.endswith('.' + s) for s in SITES)


def ytdlp(*args, timeout=3600):
    exe = shutil.which('yt-dlp') or os.path.expanduser('~/.local/bin/yt-dlp')
    return run([exe, '--no-warnings', '--no-playlist', '--no-cookies-from-browser', *args], timeout=timeout)


def refused(err):
    e = err.lower()
    if 'sign in to confirm' in e or 'not a bot' in e:
        return 'YouTube asked to confirm we are not a bot. Download the video yourself and upload the file here.'
    if 'login' in e or 'log in' in e or 'cookies' in e or 'private' in e:
        return 'This site wants a login for that video. Download it yourself and upload the file here.'
    return 'The download did not work: ' + err.strip().splitlines()[-1][:200] if err.strip() else 'The download did not work.'


def fetch_url(it):
    status(it, 'fetching', 'reading the link')
    r = ytdlp('-J', it['url'], timeout=180)
    if r.returncode != 0:
        raise RuntimeError(refused(r.stderr))
    m = json.loads(r.stdout)
    it['source'] = {k: m.get(k) for k in ('id', 'title', 'uploader', 'channel', 'duration', 'upload_date', 'webpage_url',
                                          'license', 'extractor_key', 'width', 'height', 'description')}
    it['source']['description'] = (it['source'].get('description') or '')[:1500]
    it['title'] = it['source'].get('title') or it['url']
    long = (m.get('duration') or 0) > 900
    fmt = ('bv*[height<=480]+ba/b[height<=480]/bv*+ba/b' if long else 'bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b')
    status(it, 'fetching', f"downloading {'a light copy of ' if long else ''}the video")
    r = ytdlp('-f', fmt, '--merge-output-format', 'mp4', '-o', idir(it['id'], 'src.%(ext)s'), it['url'])
    if r.returncode != 0:
        raise RuntimeError(refused(r.stderr))
    got = [f for f in os.listdir(idir(it['id'])) if f.startswith('src.') and not f.endswith('.part')]
    if not got:
        raise RuntimeError('the download left no file')
    it['src'] = got[0]
    if 'youtube' in (m.get('extractor_key') or '').lower():          # words with times, when the video has captions
        ytdlp('--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'en,en-orig,ar,fr', '--sub-format', 'json3',
              '-o', idir(it['id'], 'subs'), it['url'], timeout=180)


def captions(iid):
    fs = sorted(f for f in os.listdir(idir(iid)) if f.startswith('subs') and f.endswith('.json3'))
    if not fs:
        return []
    pick = next((f for f in fs if '.en' in f), fs[0])
    words = []
    for ev in json.load(open(idir(iid, pick), encoding='utf-8')).get('events', []):
        t0 = ev.get('tStartMs', 0) / 1000
        for sg in ev.get('segs') or []:
            w = (sg.get('utf8') or '').strip()
            if w:
                words.append(dict(w=w, t=round(t0 + sg.get('tOffsetMs', 0) / 1000, 3)))
    for i, w in enumerate(words):
        w['t2'] = round(min(words[i + 1]['t'] if i + 1 < len(words) else w['t'] + 0.6, w['t'] + 1.2), 3)
    return words


def work_video(it):
    """the desk copy: H.264 with a keyframe every second, constant frame rate, any aspect (long side ≤ 1280, short
    side ≤ 720); a picture becomes a 6 s still, a sound gets its spectrogram as the picture"""
    src = idir(it['id'], it['src']); out = idir(it['id'], 'desk', 'video'); os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, 'preview.mp4'); kind = media_kind(src); it['kind'] = kind
    fit = "scale='if(gte(iw,ih),min(1280,iw),-2)':'if(gte(iw,ih),-2,min(1280,ih))',scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p"
    if kind == 'video':
        d = ffprobe(src); v = next(s for s in d['streams'] if s['codec_type'] == 'video')
        num, den = (v.get('avg_frame_rate') or v.get('r_frame_rate') or '25/1').split('/')
        fps = float(num) / float(den or 1) if float(den or 1) else 25.0
        fps_s = f'{num}/{den}' if 5 <= fps <= 120 else '25/1'
        g = str(max(1, round(fps if 5 <= fps <= 120 else 25)))
        has_a = any(s['codec_type'] == 'audio' for s in d['streams'])
        cmd = FF + ['-i', src] + ([] if has_a else ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']) + \
            ['-map', '0:v:0', '-map', '0:a:0' if has_a else '1:a:0', '-vf', fit, '-r', fps_s, '-fps_mode', 'cfr',
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-g', g, '-keyint_min', g, '-sc_threshold', '0',
             '-c:a', 'aac', '-b:a', '128k', '-ac', '2', '-ar', '48000', '-shortest', '-movflags', '+faststart', dst]
    elif kind == 'image':
        cmd = FF + ['-loop', '1', '-framerate', '25', '-i', src, '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', '6',
                    '-vf', fit, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-g', '25', '-c:a', 'aac', '-shortest',
                    '-movflags', '+faststart', dst]
    else:
        pic = idir(it['id'], 'spectrum.png')
        run(FF + ['-i', src, '-lavfi', 'showspectrumpic=s=1280x540:legend=1:color=intensity:scale=log', pic], timeout=600)
        cmd = FF + ['-loop', '1', '-framerate', '25', '-i', pic, '-i', src, '-map', '0:v', '-map', '1:a', '-vf', fit,
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-g', '25', '-tune', 'stillimage',
                    '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '48000', '-shortest', '-movflags', '+faststart', dst]
    r = run(cmd, timeout=7200)
    if r.returncode != 0:
        raise RuntimeError('making the preview failed: ' + r.stderr[-300:])
    return dst


def shots(path, dur, kind):
    if kind != 'video':
        return [dict(id='s01', n=1, t=0, t2=round(dur, 3), label='the whole ' + ('picture' if kind == 'image' else 'track'), kind='shot')]
    r = run(['ffmpeg', '-v', 'info', '-i', path, '-an', '-vf', "select='gt(scene,0.32)',showinfo", '-f', 'null', '-'], timeout=7200)
    cuts = [float(x) for x in re.findall(r'pts_time:([0-9.]+)', r.stderr)]
    b = [0.0] + [c for c in cuts if 0.4 < c < dur - 0.4] + [dur]; keep = [b[0]]
    for c in b[1:-1]:
        if c - keep[-1] >= 0.5:
            keep.append(c)
    keep.append(dur)
    return [dict(id=f's{i + 1:02d}', n=i + 1, t=round(a, 3), t2=round(z, 3), kind='shot',
                 label=f'{int(a // 60)}:{a % 60:04.1f} – {int(z // 60)}:{z % 60:04.1f}') for i, (a, z) in enumerate(zip(keep, keep[1:]))]


def prepare(iid):
    it = load(iid)
    try:
        if it['kind_in'] == 'url':
            fetch_url(it)
        status(it, 'preparing', 'making the preview')
        from . import media
        dst = work_video(it); info = media.probe(dst); save(it)
        status(it, 'preparing', 'filmstrip, waveform and shots')
        D = idir(iid, 'desk'); os.makedirs(os.path.join(D, 'thumbs'), exist_ok=True); os.makedirs(os.path.join(D, 'peaks'), exist_ok=True)
        th = media.thumbs(dst, os.path.join(D, 'thumbs', 'src.jpg'), info)
        run(FF + ['-ss', f"{min(info['duration'] * 0.1, 5):.2f}", '-i', dst, '-frames:v', '1', '-vf', 'scale=-2:240', '-q:v', '4',
                  os.path.join(D, 'poster.jpg')], timeout=120)
        y, sr = media.audio_mono(dst, 16000 if info['duration'] > 1200 else 48000); lo, hi = media.peaks(y, sr)
        json.dump(lo, open(os.path.join(D, 'peaks', 'src.json'), 'w')); json.dump(hi, open(os.path.join(D, 'peaks', 'src_hi.json'), 'w'))
        sh = shots(dst, info['duration'], it['kind'])
        title = it.get('title') or it.get('filename') or 'Untitled'
        cfg = dict(project=title, projectLatin=(it.get('source') or {}).get('uploader') or it.get('kind', ''), eyebrow='Inbox scout',
                   round=dict(id='scout', n=1, label='Scout', title='What do you like here?',
                              asks=['Play it. Mark what you like: a moment (+ Note here) or a section (switch the zoom strip to Select and drag).',
                                    'Point at a movement: pick Box, Arrow, Pen or Pin and draw. Draw again on later frames to show how it moves.',
                                    'Rate shots fast in the Shots tab (Love it / Like / Not for us). Then go back and press Send to inbox.'],
                              locked=[]),
                   tracks=[dict(id='src', label=title, short='source', fps=round(info['fps'], 6), fps_str=info['fps_str'], w=info['w'], h=info['h'],
                                duration=round(info['frames'] / info['fps'], 4), frames=info['frames'],
                                video=dict(stream='video/preview.mp4', bytes=os.path.getsize(dst), type='video/mp4'),
                                thumbs=dict(src='thumbs/src.jpg', **th), peaks='peaks/src.json', hi='peaks/src_hi.json', hiRate=1000)],
                   shots=sh, scenes=[], words=captions(iid), tests=[], tags=TAGS, verdicts=VERDICTS,
                   links=[dict(label='← All items', href='../../'), dict(label='Send to inbox', href=f'../../#send={iid}')])
        json.dump(cfg, open(os.path.join(D, 'review.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        it.update(duration=round(info['duration'], 2), w=info['w'], h=info['h'], fps=round(info['fps'], 3), shots=len(sh),
                  words=len(cfg['words']))
        status(it, 'ready', '')
    except Exception as e:                                   # noqa: BLE001
        status(it, 'error', str(e)[:400])


# ---------- the package ----------
def slug(s):
    s = re.sub(r'[^\w\s-]', '', s or '', flags=re.U).strip().lower()
    return re.sub(r'[\s_-]+', '-', s)[:48] or 'item'


def tc(t):
    return f'{int(t // 60)}m{t % 60:04.1f}s'.replace('.', '_')


def cut(it, a, b, dst):
    """a section at the best quality: the source again for a link (only that part), else the original file"""
    src = idir(it['id'], it['src'])
    if it['kind_in'] == 'url':
        tmp = dst[:-4] + '.dl.%(ext)s'
        r = ytdlp('-f', 'bv*+ba/b', '--download-sections', f'*{a:.2f}-{b:.2f}', '--force-keyframes-at-cuts',
                  '--merge-output-format', 'mp4', '-o', tmp, it['url'], timeout=1800)
        got = [f for f in os.listdir(os.path.dirname(dst)) if f.startswith(os.path.basename(dst)[:-4] + '.dl.')]
        if r.returncode == 0 and got:
            os.replace(os.path.join(os.path.dirname(dst), got[0]), dst); return 'source, best quality'
    r = run(FF + ['-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', src, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                  '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', dst], timeout=1800)
    if r.returncode != 0:
        raise RuntimeError('cutting a section failed: ' + r.stderr[-200:])
    return 'the downloaded copy' if it['kind_in'] == 'url' else 'the original file'


def grab(path, t, dst):
    run(FF + ['-ss', f'{max(0, t):.3f}', '-i', path, '-frames:v', '1', '-q:v', '2', dst], timeout=120)
    return os.path.exists(dst)


def curves_of(clip, png):
    try:
        from . import practice as PR
        arr, info = PR.frames(clip, 0, None, 320); C = PR.curves(arr); lev, ons = PR.audio_env(clip, 0, None, info['fps'], len(arr))
        PR.plot(C, lev, ons, info['fps'], png, os.path.basename(clip))
        ev = PR.phases(C['motion'], info['fps'])
        return dict(fps=round(info['fps'], 3), motion_events=[{k: e[k] for k in ('start', 'peak', 'end', 'seconds', 'ease_in_frames', 'ease_out_frames', 'shape')} for e in ev],
                    cuts=[int(i) for i in (C['cut'] > 0.35).nonzero()[0]])
    except Exception as e:                                   # noqa: BLE001
        return dict(error=str(e)[:120])


def upload(it, out, name, tries=4):
    """to the Drive inbox; files already there are skipped, so a retry finishes an interrupted upload. Drive can be busy
    for minutes (the shared gcloud quota): retry every minute, then say so and keep the package for Send again."""
    sys.path.insert(0, REPO)
    from pacer import drive
    dest = (json.load(open(os.path.join(CONF, 'config.json'))) if os.path.exists(os.path.join(CONF, 'config.json')) else {}).get('inbox') \
        or json.load(open(os.path.join(REPO, 'studio.json')))['inbox']
    for k in range(1, tries + 1):
        try:
            status(it, 'sending', 'uploading to the Drive inbox' + (f' (try {k} of {tries})' if k > 1 else ''))
            fid = drive.mkdir(name, dest); fid = fid if isinstance(fid, str) else fid['id']
            for sub in ('clips', 'frames'):
                files = sorted(os.listdir(os.path.join(out, sub)))
                if files:
                    sid = drive.mkdir(sub, fid); sid = sid if isinstance(sid, str) else sid['id']
                    for f in files:
                        if not drive.find(f, sid):
                            drive.upload(os.path.join(out, sub, f), sid)
            for f in ('note.md', 'note.json'):                  # note.json last: its presence means the package is complete
                if not drive.find(f, fid):
                    drive.upload(os.path.join(out, f), fid, mime='application/json' if f.endswith('json') else 'text/markdown')
            it['sent'] = dict(folder=f'Studio/inbox/{name}', drive_id=fid, when=time.time()); status(it, 'sent', '')
            return
        except Exception as e:                              # noqa: BLE001
            if k == tries:
                status(it, 'error', 'Google Drive is busy (its shared quota). Your package is ready: press Send again in a few '
                                    'minutes. ' + str(e)[:120])
                return
            status(it, 'sending', f'Google Drive is busy; trying again in a minute ({k} of {tries})'); time.sleep(60)


def package(iid):
    it = load(iid)
    db_rev = store(iid).data.get('rev')
    prev = it.get('built') or {}
    if prev.get('rev') == db_rev and prev.get('meta') == [it.get('intent'), it.get('project'), it.get('note')] \
            and os.path.exists(os.path.join(prev.get('out', ''), 'note.json')):
        if NO_DRIVE:
            it['sent'] = dict(local=prev['out'], when=time.time()); return status(it, 'sent', 'packed (Drive upload off)')
        return upload(it, prev['out'], prev['name'])           # nothing changed since the last build: only the upload is left
    try:
        status(it, 'sending', 'gathering your notes')
        db = store(iid).data['c']; notes = sorted((dict(id=k, **v) for k, v in db['notes'].items()), key=lambda n: (n.get('t', 0), n.get('created', 0)))
        cfg = json.load(open(idir(iid, 'desk', 'review.json'), encoding='utf-8')); fps = cfg['tracks'][0]['fps']; dur = cfg['tracks'][0]['duration']
        name = f"{datetime.date.today().isoformat()}_{slug(it.get('title'))}_{iid[-4:]}"
        out = idir(iid, 'out', name); shutil.rmtree(idir(iid, 'out'), ignore_errors=True)
        os.makedirs(os.path.join(out, 'clips')); os.makedirs(os.path.join(out, 'frames'))
        preview = idir(iid, 'desk', 'video', 'preview.mp4')
        best = idir(iid, it['src']) if it.get('kind') in ('video', 'image') else preview     # frames from the best copy we hold
        from PIL import Image
        from .marks import draw
        rows = []
        for k, n in enumerate(notes, 1):
            status(it, 'sending', f'note {k} of {len(notes)}')
            row = dict(n=k, t=n.get('t'), t2=n.get('t2'), frame=n.get('frame'), tags=n.get('tags') or [], text=n.get('text') or '',
                       shot=n.get('shotLabel'))
            if n.get('t2') is not None:
                a, b = max(0.0, n['t'] - 1.0), min(dur, n['t2'] + 1.0)
                f = os.path.join(out, 'clips', f"n{k:02d}_{tc(n['t'])}-{tc(n['t2'])}.mp4"); src_q = cut(it, a, b, f)
                row['clip'] = dict(file='clips/' + os.path.basename(f), from_s=round(a, 3), to_s=round(b, 3), handles_s=1.0, quality=src_q)
                if it.get('kind') == 'video':
                    row['clip']['curves'] = curves_of(f, f[:-4] + '_curves.png'); row['clip']['curves_png'] = 'clips/' + os.path.basename(f)[:-4] + '_curves.png'
            draws = [d for d in (n.get('draws') or ([n['draw']] if n.get('draw') else [])) if d and d.get('shapes')]
            row['frames'] = []
            for d in draws or ([dict(frame=n.get('frame'), shapes=[])] if n.get('t2') is None else []):
                fr = d.get('frame') if d.get('frame') is not None else round((n.get('t') or 0) * fps)
                clean = os.path.join(out, 'frames', f'n{k:02d}_f{fr}.jpg')
                if grab(best, 0 if it.get('kind') == 'image' else fr / fps, clean):
                    e = dict(frame=fr, t=round(fr / fps, 3), file='frames/' + os.path.basename(clean))
                    if d.get('shapes'):
                        im = Image.open(clean).convert('RGB'); draw(im, d['shapes']); mk = clean[:-4] + '_marked.jpg'
                        im.save(mk, quality=90); e['marked'] = 'frames/' + os.path.basename(mk); e['shapes'] = d['shapes']
                    row['frames'].append(e)
            rows.append(row)
        ratings = sorted([dict(shot=v.get('shot'), label=v.get('label'), t=v.get('t'), t2=v.get('t2'), verdict=v.get('verdict'))
                          for v in db.get('verdicts', {}).values()], key=lambda r: r.get('t') or 0)
        src = it.get('source') or {}
        note = dict(tool='inbox scout', version=1, created=datetime.datetime.now().isoformat(timespec='seconds'),
                    intent=it.get('intent'), project=it.get('project'), note=it.get('note') or '',
                    source=dict(kind=it['kind_in'], url=it.get('url'), file=it.get('filename'), title=it.get('title'),
                                uploader=src.get('uploader'), channel=src.get('channel'), uploaded=src.get('upload_date'),
                                licence=src.get('license'), duration_s=it.get('duration'), size=[it.get('w'), it.get('h')],
                                fps=it.get('fps'), media=it.get('kind')),
                    notes=rows, shot_ratings=ratings,
                    how_to_read='Start here. Each note has its time (seconds), tags and words; sections come with a clip (1 s handles) and '
                                'motion/sound curves; drawn frames come clean and marked. Shot ratings: love / like / skip.')
        json.dump(note, open(os.path.join(out, 'note.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        md = [f"# {it.get('title')}", f"- source: {it.get('url') or it.get('filename')} ({it.get('kind')}, {it.get('duration')} s, {it.get('w')}×{it.get('h')})",
              f"- for: {it.get('intent') or 'not said'}" + (f" · project {it.get('project')}" if it.get('project') else ''),
              f"- the user's note: {it.get('note') or '—'}", '', '## Notes']
        for r in rows:
            when = f"{r['t']:.2f}s" + (f"–{r['t2']:.2f}s" if r.get('t2') is not None else '')
            md.append(f"{r['n']}. **{when}** {' · '.join(r['tags'])} — {r['text'] or '(no words)'}" + (f" → `{r['clip']['file']}`" if r.get('clip') else '')
                      + ''.join(f" · frame {f['frame']}" + (' (drawn)' if f.get('marked') else '') for f in r['frames']))
        if ratings:
            md += ['', '## Shot ratings'] + [f"- {r['label']}: {r['verdict']}" for r in ratings]
        open(os.path.join(out, 'note.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
        it['built'] = dict(rev=db_rev, meta=[it.get('intent'), it.get('project'), it.get('note')], out=out, name=name); save(it)
        if NO_DRIVE:
            it['sent'] = dict(local=out, when=time.time()); status(it, 'sent', 'packed (Drive upload off)'); return
        upload(it, out, name)
    except Exception as e:                                   # noqa: BLE001
        status(it, 'error', 'sending failed: ' + str(e)[:300])


# ---------- the web app ----------
def key():
    os.makedirs(CONF, exist_ok=True); p = os.path.join(CONF, 'key')
    if not os.path.exists(p):
        open(p, 'w').write(secrets.token_urlsafe(24)); os.chmod(p, 0o600)
    return open(p).read().strip()


class H(http.server.BaseHTTPRequestHandler):
    server_version = 'scout'

    def log_message(self, *a):
        pass

    def _send(self, code, body=b'', ctype='application/json', headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def _touch(self):
        """the user did something: the idle clock restarts. Not for strangers (no key: scanners find public links), and
        not for the pages' own polling (an open desk asks for new notes every 1.5 s; the item list while jobs run), so
        a forgotten tab or a bot never keeps the Studio awake (2026-12-02: it stayed up an hour)."""
        p = urllib.parse.urlparse(self.path).path
        polling = self.command == 'GET' and (p == '/api/items' or re.match(r'^/api/item/[\w-]+$', p) or p.endswith('/__db'))
        if not polling:
            ACTIVE['last'] = time.time()

    def _authed(self):
        if self.server.local_only:                         # bound to 127.0.0.1: only this computer can reach it
            self._touch(); return True
        k = self.server.key; u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if q.get('k', [''])[0] and secrets.compare_digest(q['k'][0], k):
            secure = '; Secure' if self.headers.get('X-Forwarded-Proto', '') == 'https' else ''
            # a relative redirect, so the scout also works behind a path-based port proxy (VS Code's, Jupyter's: /proxy/8770/)
            self._send(302, '', 'text/plain', {'Location': './' if u.path.endswith('/') else (u.path.rsplit('/', 1)[-1] or './'),
                                               'Set-Cookie': f'scout={k}; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000{secure}'})
            return None
        c = http.cookies.SimpleCookie(self.headers.get('Cookie', ''))
        if 'scout' in c and secrets.compare_digest(c['scout'].value, k):
            self._touch(); return True
        time.sleep(1)                                        # slow down guessing
        self._send(403, '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                   '<title>Inbox scout</title><body style="font:16px/1.5 system-ui;padding:24px;max-width:560px;margin:auto">'
                   '<h1>Private tool</h1><p>Open it with your private link, or paste your key: both are in your Google Drive, '
                   '<b>Studio → Inbox scout link</b>.</p><form method="get" action=""><input name="k" type="password" '
                   'autocomplete="current-password" placeholder="Your key" style="font:inherit;padding:10px;width:100%;margin:8px 0">'
                   '<button style="font:inherit;padding:10px 16px">Open</button></form>', 'text/html; charset=utf-8')
        return False

    def _file(self, path, ctype=None):
        if not os.path.isfile(path):
            return self._send(404, {'error': 'not found'})
        size = os.path.getsize(path); ctype = ctype or {'.mp4': 'video/mp4', '.json': 'application/json', '.jpg': 'image/jpeg',
                                                         '.png': 'image/png', '.html': 'text/html; charset=utf-8'}.get(os.path.splitext(path)[1], 'application/octet-stream')
        rng = self.headers.get('Range'); a, b = 0, size - 1; code = 200
        m = re.match(r'bytes=(\d*)-(\d*)', rng or '')
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else size - 1
            else:
                a = max(0, size - int(m.group(2)))
            b = min(b, size - 1); code = 206
            if a > b:
                return self._send(416, b'', 'text/plain', {'Content-Range': f'bytes */{size}'})
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(b - a + 1)); self.send_header('Cache-Control', 'no-store')
        if code == 206:
            self.send_header('Content-Range', f'bytes {a}-{b}/{size}')
        self.end_headers()
        if self.command == 'HEAD':
            return
        with open(path, 'rb') as f:
            f.seek(a); left = b - a + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def _body(self, limit=2_000_000):
        n = int(self.headers.get('Content-Length') or 0)
        if n > limit:
            raise ValueError('too large')
        return json.loads(self.rfile.read(n) or b'{}')

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        ok = self._authed()
        if not ok:
            return
        p = urllib.parse.urlparse(self.path).path
        if p in ('/', '/index.html'):
            return self._file(os.path.join(REPO, 'review-desk', 'scout.html'))
        if p == '/api/items':
            return self._send(200, items())
        if p == '/api/projects':
            ps = sorted(os.path.basename(os.path.dirname(f)) for f in __import__('glob').glob(os.path.join(REPO, 'projects', '*', 'project.json')))
            return self._send(200, [x for x in ps if x != 'desk-test'])
        m = re.match(r'^/item/([\w-]+)/(.*)$', p)
        if m and os.path.isdir(idir(m.group(1))):
            iid, rest = m.group(1), m.group(2)
            if rest in ('', 'index.html'):
                from .desk_local import SHIM
                page = open(os.path.join(REPO, 'review-desk', 'video.html'), encoding='utf-8').read()
                page = re.sub(r'<title>.*?</title>', f'<title>{html.escape(load(iid).get("title") or "Inbox scout")} · Inbox scout</title>', page, count=1)
                head = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                        '<script>' + SHIM + '</script>')
                return self._send(200, head + page, 'text/html; charset=utf-8')
            if rest.startswith('__db'):
                return self._send(200, store(iid).data)
            path = os.path.normpath(idir(iid, 'desk', rest))
            if not path.startswith(idir(iid, 'desk') + os.sep):
                return self._send(403, {'error': 'no'})
            return self._file(path)
        m = re.match(r'^/api/item/([\w-]+)$', p)
        if m and os.path.isdir(idir(m.group(1))):
            it = load(m.group(1)); it['counts'] = counts(m.group(1)); return self._send(200, it)
        return self._send(404, {'error': 'not found'})

    def do_POST(self):
        ok = self._authed()
        if not ok:
            return
        p = urllib.parse.urlparse(self.path); path = p.path
        try:
            if path == '/api/add':
                url = (self._body().get('url') or '').strip()
                if not site_ok(url):
                    return self._send(400, {'error': 'Paste a link from YouTube, Facebook, Instagram, TikTok, Vimeo or a similar video site, or upload the file.'})
                it = new_item('url', url=url, title=url); POOL.submit(job(prepare), it['id']); return self._send(200, it)
            if path == '/api/upload':
                name = os.path.basename(urllib.parse.parse_qs(p.query).get('name', ['upload'])[0])[:120] or 'upload'
                n = int(self.headers.get('Content-Length') or 0)
                if n <= 0 or n > MAX_UPLOAD:
                    return self._send(400, {'error': 'empty or larger than 4 GB'})
                ext = os.path.splitext(name)[1].lower()[:8] or '.bin'
                it = new_item('file', filename=name, title=os.path.splitext(name)[0]); dst = idir(it['id'], 'src' + ext)
                with open(dst, 'wb') as f:
                    left = n
                    while left > 0:
                        chunk = self.rfile.read(min(1 << 20, left))
                        if not chunk:
                            break
                        f.write(chunk); left -= len(chunk)
                it['src'] = 'src' + ext; save(it); POOL.submit(job(prepare), it['id']); return self._send(200, it)
            # uploads in pieces: a public link through Cloudflare refuses request bodies over 100 MB
            if path == '/api/upload/start':
                q = urllib.parse.parse_qs(p.query)
                name = os.path.basename(q.get('name', ['upload'])[0])[:120] or 'upload'; size = int(q.get('size', ['0'])[0])
                if size <= 0 or size > MAX_UPLOAD:
                    return self._send(400, {'error': 'empty or larger than 4 GB'})
                ext = os.path.splitext(name)[1].lower()[:8] or '.bin'
                it = new_item('file', filename=name, title=os.path.splitext(name)[0], size=size, src='src' + ext)
                open(idir(it['id'], it['src']), 'wb').close(); status(it, 'uploading', '0 %'); return self._send(200, it)
            m = re.match(r'^/api/upload/([\w-]+)/(chunk|done)$', path)
            if m and os.path.isdir(idir(m.group(1))):
                it = load(m.group(1)); dst = idir(it['id'], it['src'])
                if it.get('status') != 'uploading':
                    return self._send(409, {'error': 'this upload is closed'})
                if m.group(2) == 'chunk':
                    off = int(urllib.parse.parse_qs(p.query).get('offset', ['0'])[0]); n = int(self.headers.get('Content-Length') or 0)
                    if n <= 0 or n > 64 * 1024 ** 2 or off > os.path.getsize(dst) or off + n > it['size']:
                        return self._send(400, {'error': 'bad piece'})
                    with open(dst, 'r+b') as f:                  # a piece sent again after a failure overwrites from its offset
                        f.truncate(off); f.seek(off); left = n
                        while left > 0:
                            chunk = self.rfile.read(min(1 << 20, left))
                            if not chunk:
                                break
                            f.write(chunk); left -= len(chunk)
                    got = os.path.getsize(dst); it['message'] = f"{100 * got // it['size']} %"; save(it)
                    return self._send(200, {'ok': True, 'received': got})
                if os.path.getsize(dst) != it['size']:
                    return self._send(400, {'error': f"incomplete: {os.path.getsize(dst)} of {it['size']} bytes"})
                status(it, 'queued', ''); POOL.submit(job(prepare), it['id']); return self._send(200, it)
            m = re.match(r'^/item/([\w-]+)/__db$', path)
            if m and os.path.isdir(idir(m.group(1))):
                ids = store(m.group(1)).apply(self._body(20_000_000)); return self._send(200, {'ok': True, 'ids': ids})
            m = re.match(r'^/api/item/([\w-]+)/(meta|send|delete)$', path)
            if m and os.path.isdir(idir(m.group(1))):
                iid, act = m.groups(); it = load(iid)
                if act == 'meta':
                    b = self._body()
                    if b.get('intent') in INTENTS + [None]:
                        it['intent'] = b.get('intent')
                    it['project'] = (b.get('project') or None) and re.sub(r'[^\w-]', '', b['project'])[:60]
                    it['note'] = (b.get('note') or '')[:4000]; save(it); return self._send(200, it)
                if act == 'send':
                    if it['status'] not in ('ready', 'sent', 'error') or not it.get('src'):
                        return self._send(409, {'error': 'not ready yet'})
                    status(it, 'sending', 'starting'); POOL.submit(job(package), iid); return self._send(200, it)
                if act == 'delete':
                    shutil.rmtree(idir(iid), ignore_errors=True); return self._send(200, {'ok': True})
            return self._send(404, {'error': 'not found'})
        except Exception as e:                                # noqa: BLE001
            return self._send(400, {'error': str(e)[:300]})


def serve(port=8770, host='0.0.0.0', root=None, no_drive=False, no_key=False):
    global ROOT, NO_DRIVE
    if no_key and host not in ('127.0.0.1', 'localhost'):
        raise SystemExit('--no-key only on 127.0.0.1 (this computer alone can reach it)')
    ROOT = os.path.expanduser(root or ROOT); NO_DRIVE = no_drive
    os.makedirs(os.path.join(ROOT, 'items'), exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, 'items')):            # a restart interrupts jobs: say so instead of spinning forever
        try:
            it = load(f)
            if it['status'] in ('queued', 'fetching', 'preparing', 'sending', 'uploading'):
                status(it, 'error', 'interrupted: press Send again' if it['status'] == 'sending' else 'interrupted by a restart: remove it and add it again')
        except Exception:
            pass
    srv = http.server.ThreadingHTTPServer((host, port), H); srv.key = key(); srv.daemon_threads = True
    srv.local_only = bool(no_key)                      # only by explicit choice, and only on 127.0.0.1
    marker = os.path.join(CONF, 'nokey')               # `tunnel` refuses to give a keyless scout a public address
    if no_key:
        os.makedirs(CONF, exist_ok=True); open(marker, 'w').write('1')
    elif os.path.exists(marker):
        os.remove(marker)
    print(f'inbox scout on {host}:{port}, items in {ROOT}', flush=True)

    def idle_exit():
        while IDLE_EXIT_MIN > 0:
            time.sleep(30)
            if ACTIVE['jobs'] == 0 and time.time() - ACTIVE['last'] > IDLE_EXIT_MIN * 60:
                print(f'idle for {IDLE_EXIT_MIN:g} min: leaving so the Studio can sleep (it starts again with the Studio)', flush=True)
                tunnel(stop=True, quiet=True)                     # the public link goes with it
                os._exit(0)
    threading.Thread(target=idle_exit, daemon=True).start()
    srv.serve_forever()


def deploy():
    """install or update the scout on the Studio, from a Claude cloud session (through the bridge); writes the private
    link into the user's Drive (Studio/Inbox scout link)"""
    import tarfile, tempfile
    from . import bridge
    tmp = tempfile.mkdtemp(); tgz = os.path.join(tmp, 'scout_app.tgz')
    subprocess.run(['git', '-C', REPO, 'archive', '--format=tar.gz', '-o', tgz, 'HEAD'], check=True)
    dest, r = bridge.put(tgz, 'work/scout/app.tgz')
    inbox = json.load(open(os.path.join(REPO, 'studio.json')))['inbox']
    cmd = r'''set -e
H=/teamspace/studios/this_studio; [ -d $H ] || H=$HOME; cd $H/work/scout
rm -rf app.new && mkdir app.new && tar xzf app.tgz -C app.new && rm -rf app && mv app.new app && rm -f app.tgz
echo ''' + version() + r''' > $H/work/scout/VERSION
mkdir -p $HOME/.config/claude-scout && chmod 700 $HOME/.config/claude-scout
echo '{"inbox": "''' + inbox + r'''"}' > $HOME/.config/claude-scout/config.json
cat > $H/work/scout/start.sh <<'S'
#!/bin/bash
# the inbox scout: started on every Studio start (on_start.sh) and by deploy
H=/teamspace/studios/this_studio; [ -d $H ] || H=$HOME
cd $H/work/scout/app
[ -x $H/google-cloud-sdk/bin/gcloud ] && export PATH=$H/google-cloud-sdk/bin:$PATH && export CLOUDSDK_CONFIG=$H/.gcloud
if [ -f $H/work/scout/server.pid ] && kill -0 "$(cat $H/work/scout/server.pid)" 2>/dev/null; then kill "$(cat $H/work/scout/server.pid)"; sleep 1; fi
# anything else still on the port (an older copy whose pid was not recorded) goes too
P=$(ss -ltnpH 'sport = :8770' 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); [ -n "$P" ] && kill $P && sleep 1
setsid nohup python3 -m editor.scout serve --port 8770 --host 0.0.0.0 > $H/work/scout/server.log 2>&1 < /dev/null &
echo $! > $H/work/scout/server.pid
S
chmod +x $H/work/scout/start.sh
cat > $H/work/scout/link.sh <<'S'
#!/bin/bash
# your private link to the inbox scout: a Cloudflare quick tunnel, a new address each time; the key still guards it
H=/teamspace/studios/this_studio; [ -d $H ] || H=$HOME
cd $H/work/scout/app
[ -x $H/google-cloud-sdk/bin/gcloud ] && export PATH=$H/google-cloud-sdk/bin:$PATH && export CLOUDSDK_CONFIG=$H/.gcloud
python3 -m editor.scout tunnel "$@"
S
chmod +x $H/work/scout/link.sh
OS=$H/.lightning_studio/on_start.sh
if [ -f $OS ] && ! grep -q 'work/scout/start.sh' $OS; then printf '\n# inbox scout (claudeEditor)\n[ -x %s/work/scout/start.sh ] && %s/work/scout/start.sh\n' $H $H >> $OS; fi
$H/work/scout/start.sh; sleep 4
tail -3 $H/work/scout/server.log; curl -s -o /dev/null -w "local check: HTTP %{http_code}\n" http://127.0.0.1:8770/
echo "listening: $(ss -ltnpH 'sport = :8770' 2>/dev/null | grep -o 'pid=[0-9]*' | tr '\n' ' ') recorded: $(cat $H/work/scout/server.pid)"
[ -x $H/google-cloud-sdk/bin/gcloud ] && export PATH=$H/google-cloud-sdk/bin:$PATH && export CLOUDSDK_CONFIG=$H/.gcloud
cd $H/work/scout/app && python3 -m editor.scout link
'''
    r = bridge.run(cmd, timeout=600)
    out = r.get('out') or ''
    print(out[-1500:])
    return out


FILES = ['editor/scout.py', 'review-desk/scout.html', 'review-desk/video.html', 'editor/desk_local.py', 'editor/media.py',
         'editor/marks.py', 'editor/practice.py', 'pacer/drive.py', 'pacer/drive_auth.py']


def version():
    """a hash of the scout's files as committed (HEAD): the deployed copy carries it, the doctor compares"""
    import hashlib
    h = hashlib.sha1()
    for f in FILES:
        r = subprocess.run(['git', '-C', REPO, 'show', f'HEAD:{f}'], capture_output=True)
        h.update(f.encode()); h.update(r.stdout if r.returncode == 0 else open(os.path.join(REPO, f), 'rb').read())
    return h.hexdigest()[:12]


def check_studio():
    """Claude cloud: is the Studio's copy current? Never wakes the Studio (reads only when its bridge is alive)"""
    from . import bridge
    if not bridge.status().get('alive_now'):
        return 'not checked (the Studio is asleep; `python -m editor.scout deploy` updates it when needed)'
    r = bridge.run('cat /teamspace/studios/this_studio/work/scout/VERSION 2>/dev/null || echo none', timeout=60, ensure=False)
    there = (r.get('out') or '').strip().splitlines()[-1:] or ['none']
    return 'current' if there[0] == version() else f'out of date (Studio {there[0]}, repo {version()}) → python -m editor.scout deploy'


def install(port=8770):
    """a persistent machine runs the scout from this clone. On a Lightning Studio it starts with the Studio (on_start.sh);
    on the user's own computer it listens on localhost (no key needed) and is started when wanted"""
    studio = os.path.isdir('/teamspace/studios/this_studio')
    H = '/teamspace/studios/this_studio' if studio else os.path.expanduser('~')
    os.makedirs(os.path.join(H, 'work', 'scout'), exist_ok=True)
    host = '0.0.0.0' if studio else '127.0.0.1'
    start = os.path.join(H, 'work', 'scout', 'start.sh')
    open(start, 'w').write(f'''#!/bin/bash
# the inbox scout, from the repo clone {REPO} (written by `python -m editor.scout install`)
H={H}; cd {REPO}
[ -x $H/google-cloud-sdk/bin/gcloud ] && export PATH=$H/google-cloud-sdk/bin:$PATH && export CLOUDSDK_CONFIG=$H/.gcloud
if [ -f $H/work/scout/server.pid ] && kill -0 "$(cat $H/work/scout/server.pid)" 2>/dev/null; then kill "$(cat $H/work/scout/server.pid)"; sleep 1; fi
P=$(ss -ltnpH 'sport = :{port}' 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); [ -n "$P" ] && kill $P && sleep 1
setsid nohup {sys.executable} -m editor.scout serve --port {port} --host {host}{'' if studio else ' --no-key'} > $H/work/scout/server.log 2>&1 < /dev/null &
echo $! > $H/work/scout/server.pid
''')
    os.chmod(start, 0o755)
    if studio:                                               # the link command (a quick tunnel), while Lightning's port plugin is unavailable
        link = os.path.join(H, 'work', 'scout', 'link.sh')
        open(link, 'w').write(f'''#!/bin/bash
# your private link to the inbox scout: a Cloudflare quick tunnel, a new address each time; the key still guards it
H={H}; cd {REPO}
[ -x $H/google-cloud-sdk/bin/gcloud ] && export PATH=$H/google-cloud-sdk/bin:$PATH && export CLOUDSDK_CONFIG=$H/.gcloud
{sys.executable} -m editor.scout tunnel "$@"
''')
        os.chmod(link, 0o755)
    hook = os.path.join(H, '.lightning_studio', 'on_start.sh')
    if studio and os.path.exists(hook) and 'work/scout/start.sh' not in open(hook).read():
        open(hook, 'a').write(f'\n# inbox scout (claudeEditor)\n[ -x {start} ] && {start}\n')
    open(os.path.join(H, 'work', 'scout', 'VERSION'), 'w').write(version())
    subprocess.run(['bash', start], check=True); time.sleep(2)
    if studio:
        write_link(port)
    print('inbox scout running:', f'open port {port} on the Studio (docs/environment.md → the inbox scout)' if studio
          else f'http://localhost:{port}/ (on this computer only)')


def home():
    return '/teamspace/studios/this_studio' if os.path.isdir('/teamspace/studios/this_studio') else os.path.expanduser('~')


def tunnel(port=8770, stop=False, quiet=False):
    """a link for the scout through Cloudflare's free quick tunnel. Lightning's port plugin was unavailable (its + menu
    said "temporarily unavailable", its API refuses ports, its own port view stayed blank), and the user chose this
    route (2026-12-02: "I plainly allow you to setup for me the one-command link"). The address is random and changes
    each time; every request still needs the private key. `bash ~/work/scout/link.sh` in the Studio's terminal prints the
    full link there; it also goes into the user's Drive (Studio/Inbox scout link). It stops with the scout after 15 idle
    minutes. Uploads go in pieces (Cloudflare refuses request bodies over 100 MB)."""
    d = os.path.join(home(), 'work', 'scout'); os.makedirs(d, exist_ok=True)
    pidf, logf = os.path.join(d, 'tunnel.pid'), os.path.join(d, 'tunnel.log')
    if os.path.exists(pidf):
        try:
            os.killpg(int(open(pidf).read().strip()), 15)
        except Exception:
            pass
        os.remove(pidf)
    if stop:
        return None if quiet else print('link stopped')
    if os.path.exists(os.path.join(CONF, 'nokey')):
        raise SystemExit('this scout runs without a key (--no-key): it must never get a public address')
    if not running(port):
        st = os.path.join(d, 'start.sh')
        if not os.path.exists(st):
            raise SystemExit('the scout is not installed here: python -m editor.scout install')
        subprocess.run(['bash', st], check=True); time.sleep(4)
    exe = shutil.which('cloudflared') or os.path.join(d, 'bin', 'cloudflared')
    if not os.path.exists(exe):
        import platform, urllib.request
        arch = {'x86_64': 'amd64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(platform.machine(), 'amd64')
        os.makedirs(os.path.dirname(exe), exist_ok=True)
        urllib.request.urlretrieve(f'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-{arch}', exe)
        os.chmod(exe, 0o755)
    p = subprocess.Popen([exe, 'tunnel', '--no-autoupdate', '--url', f'http://127.0.0.1:{port}'], stdout=open(logf, 'w'),
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    open(pidf, 'w').write(str(p.pid))
    url = None
    for _ in range(60):
        time.sleep(1)
        m = re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', open(logf).read())
        if m:
            url = m.group(0); break
    if not url:
        raise SystemExit('the link did not start: ' + open(logf).read()[-400:])
    write_link(port, url=url)
    if sys.stdout.isatty():                                  # the user's own terminal: the link to copy
        print('\nYour private link (it changes each time you run this):\n\n  ' + url + '/?k=' + key() + '\n')
    else:                                                    # an agent's log: never the key
        print('link up at', url, '(the full private link is in Drive: Studio/Inbox scout link)')
    return url


def running(port=8770):
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=1):
            return True
    except OSError:
        return False


def write_link(port=8770, url=None):
    """on the Studio: the private link goes into the user's own Drive (Studio/Inbox scout link), never into chat or logs"""
    k = key(); urls, why = ([url] if url else []), ''
    d = os.path.join(home(), 'work', 'scout')
    if not urls and os.path.exists(os.path.join(d, 'tunnel.pid')):     # a link already open stays in the doc
        try:
            os.kill(int(open(os.path.join(d, 'tunnel.pid')).read().strip()), 0)
            m = re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', open(os.path.join(d, 'tunnel.log')).read())
            urls = [m.group(0)] if m else []
        except Exception:
            pass
    if not urls:
        try:
            from lightning_sdk import Studio
            urls = [u for e in Studio().add_ports(port) for u in (getattr(e, 'urls', None) or [])]
        except Exception as e:                               # noqa: BLE001
            why = type(e).__name__
    full = [u.rstrip('/') + '/?k=' + k for u in urls]
    text = ('Inbox scout: your private link (keep it to yourself)\n\n'
            + (('Open (works until the scout has been unused for 15 minutes):\n' + '\n'.join(full) + '\n\n') if full else '')
            + 'Each time you want the scout (the address changes every time), say "start the scout" in any chat:\n'
            + 'the new link appears here, above. Without a chat open:\n'
            + '1. Open your Studio on lightning.ai (start it if it is asleep).\n'
            + '2. In its terminal run:   bash ~/work/scout/link.sh\n'
            + '3. Open the link it prints (it is also written here, above).\n\n'
            + f'When Lightning\'s plugins work again, port {port} can also be opened there; the page then asks for this key:\n' + k + '\n\n'
            + 'The browser remembers the key for a year. The scout switches off after 15 unused minutes so the Studio can sleep.\n'
            + 'Once you have the link you can close the Studio\'s tab: an open VS Code tab keeps the Studio awake.\n')
    sys.path.insert(0, REPO)
    from pacer import drive
    drive.write_doc('Inbox scout link', json.load(open(os.path.join(REPO, 'studio.json')))['studio'], text)
    print('the private link is in your Drive: Studio/Inbox scout link' + (' (full address included)' if full else f' (port address unknown: {why or "none returned"})'))


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m editor.scout')
    ap.add_argument('action', choices=['serve', 'deploy', 'link', 'install', 'check', 'tunnel']); ap.add_argument('--port', type=int, default=8770)
    ap.add_argument('--no-key', action='store_true', help='127.0.0.1 only: no key (the user\'s own computer)')
    ap.add_argument('--stop', action='store_true', help='tunnel: close the public link')
    ap.add_argument('--host', default='0.0.0.0'); ap.add_argument('--root'); ap.add_argument('--no-drive', action='store_true')
    a = ap.parse_args(argv)
    if a.action == 'serve':
        return serve(a.port, a.host, a.root, a.no_drive, a.no_key)
    if a.action == 'tunnel':
        return tunnel(a.port, a.stop)
    if a.action == 'link':
        return write_link(a.port)
    if a.action == 'install':
        return install(a.port)
    if a.action == 'check':
        return print('inbox scout on the Studio:', check_studio())
    deploy()


if __name__ == '__main__':
    main()
