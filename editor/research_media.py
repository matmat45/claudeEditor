"""Research footage made ready where it lands (docs/speed.md; backlog research.proxies-on-the-studio): for every clip a
research job downloads, a proxy (1280 wide, H.264, its sound kept), a contact sheet (12 moments, their times) and its
facts (length, size, frame rate, sound), made on the machine that downloaded it as each job ends. The editor fetches
the sheets first (a few MB), picks, and fetches only the proxies of the clips it picked.

Before (Ma-Indar, 2026-12-04): 1.9 GB of proxies made one at a time on the Studio after the research, moved through
Drive in tars (260 + 430 + 330 MB), and the sheets made only after the transfer: about an hour before a shot was picked.

On the machine with the footage (the Studio: copied to ~/work/ beside agy_research.py, which runs it after each job;
standard library, ffmpeg and Pillow only):
    python3 research_media.py prep DIR [--width 1280] [--jobs 2]      new clips under DIR → DIR/_ready/
    python3 research_media.py pack DIR OUT.tar [--clips a,b]          the sheets and facts; with --clips, those proxies
From the editor's machine (a Claude cloud session, through the Studio bridge):
    python -m editor.research_media deploy [STUDIO_DIR]              this script and agy_research.py (default ~/work)
    python -m editor.research_media fetch STUDIO_DIR LOCAL_DIR [--clips a,b]
"""
import argparse, json, os, subprocess, sys, tarfile
from concurrent.futures import ThreadPoolExecutor

VIDEO = ('.mp4', '.webm', '.mkv', '.mov', '.m4v')
READY = '_ready'


def facts(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,r_frame_rate',
                        '-of', 'json', path], capture_output=True, text=True)
    j = json.loads(r.stdout or '{}'); v = [s for s in j.get('streams', []) if s.get('codec_type') == 'video']
    fr = v[0].get('r_frame_rate', '0/1').split('/') if v else ['0', '1']
    return {'duration': round(float(j.get('format', {}).get('duration', 0) or 0), 2), 'width': v[0].get('width') if v else None,
            'height': v[0].get('height') if v else None, 'fps': round(float(fr[0]) / max(1.0, float(fr[1])), 3),
            'sound': any(s.get('codec_type') == 'audio' for s in j.get('streams', []))}


def sheet(path, out_jpg, dur, n=12, w=320):
    """n moments of the clip on one sheet, each with its time"""
    from PIL import Image, ImageDraw
    import io
    cells = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', path, '-frames:v', '1', '-vf', f'scale={w}:-2',
                            '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'], capture_output=True)
        if r.stdout:
            cells.append((t, Image.open(io.BytesIO(r.stdout)).convert('RGB')))
    if not cells:
        return False
    cw, ch = cells[0][1].size; cols = 4; rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * cw, rows * (ch + 16)), (14, 14, 14)); d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(cells):
        x, y = (i % cols) * cw, (i // cols) * (ch + 16); im.paste(c, (x, y)); d.text((x + 4, y + ch + 2), f'{int(t // 60)}:{t % 60:04.1f}', fill=(225, 225, 225))
    im.save(out_jpg, quality=82)
    return True


def one(path, ready, width):
    stem = os.path.splitext(os.path.basename(path))[0]; js = os.path.join(ready, stem + '.json')
    if os.path.exists(js):
        return stem, 'ready'
    f = facts(path); f['source'] = os.path.relpath(path, os.path.dirname(ready))
    if f['duration'] <= 0:
        return stem, 'not a video'
    f['sheet'] = stem + '_sheet.jpg' if sheet(path, os.path.join(ready, stem + '_sheet.jpg'), f['duration']) else None
    proxy = os.path.join(ready, stem + '_proxy.mp4')
    nice = ['nice', '-n', '10'] if hasattr(os, 'nice') else []        # research jobs on the same machine keep the CPU
    r = subprocess.run(nice + ['ffmpeg', '-v', 'error', '-y', '-i', path, '-vf', f"scale='min({width},iw)':-2", '-c:v', 'libx264',
                               '-preset', 'veryfast', '-crf', '22', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', proxy])
    f['proxy'] = stem + '_proxy.mp4' if r.returncode == 0 else None
    json.dump(f, open(js, 'w'), indent=1)
    return stem, 'made'


def prep(folder, width=1280, jobs=2):
    """every clip under the folder not yet ready: facts, sheet, proxy (the jobs side by side, nice'd)"""
    folder = os.path.abspath(os.path.expanduser(folder)); ready = os.path.join(folder, READY); os.makedirs(ready, exist_ok=True)
    clips = [os.path.join(r, f) for r, ds, fs in os.walk(folder) if READY not in r.split(os.sep) for f in fs
             if f.lower().endswith(VIDEO) and not f.endswith('.part')]
    with ThreadPoolExecutor(max(1, jobs)) as ex:
        res = list(ex.map(lambda p: one(p, ready, width), sorted(clips)))
    index = {}
    for f in sorted(os.listdir(ready)):
        if f.endswith('.json') and f != 'index.json':
            index[f[:-5]] = json.load(open(os.path.join(ready, f)))
    json.dump(index, open(os.path.join(ready, 'index.json'), 'w'), indent=1)
    print(json.dumps({'made': sum(1 for _, s in res if s == 'made'), 'ready': len(index)}), flush=True)
    return index


def pack(folder, out_tar, clips=()):
    """the sheets and facts (and the named clips' proxies) in one tar for the editor's machine"""
    ready = os.path.join(os.path.abspath(os.path.expanduser(folder)), READY)
    with tarfile.open(out_tar, 'w') as t:
        for f in sorted(os.listdir(ready)):
            stem = f.rsplit('_', 1)[0] if f.endswith(('_sheet.jpg', '_proxy.mp4')) else f[:-5]
            if f.endswith(('.json', '_sheet.jpg')) or (f.endswith('_proxy.mp4') and stem in clips):
                t.add(os.path.join(ready, f), arcname=f)
    print(out_tar, os.path.getsize(out_tar), flush=True)


# ---- from the editor's machine, through the Studio bridge (docs/environment.md → which machine am I on) ----
def deploy(where='~/work'):
    """this script and agy_research.py, side by side in the Studio folder research runs from"""
    from editor import bridge
    from pacer import drive
    F = bridge.folders()
    for f in ('research_media.py', 'agy_research.py'):
        m = drive.upload(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), F['transfer'], name=f)
        try:
            r = bridge.run(f'mkdir -p {where} && python3 "$BRIDGE" get {m["id"]} {where}/{f} && echo DEPLOYED', timeout=180)
        finally:
            drive.delete(m['id'])
        print(f, 'deployed to', where if 'DEPLOYED' in (r.get('out') or '') else r)


def fetch(studio_dir, local_dir, clips=()):
    """make what is missing on the Studio, then bring back the sheets and facts (and the picked proxies)"""
    from editor import bridge
    from pacer import drive
    sel = f' --clips {",".join(clips)}' if clips else ''
    tar = f'/tmp/research_{abs(hash((studio_dir, tuple(clips)))) % 10 ** 8}.tar'
    rm = f'$(ls ~/work/research_media.py ~/work/*/research_media.py 2>/dev/null | head -1)'
    r = bridge.run(f'python3 {rm} prep {studio_dir} && python3 {rm} pack {studio_dir} {tar}{sel} && python3 "$BRIDGE" put {tar}', timeout=3600)
    if r.get('rc') != 0:
        raise RuntimeError(str(r.get('out'))[-800:])
    meta = json.loads(r['out'].strip().splitlines()[-1]); os.makedirs(local_dir, exist_ok=True)
    local = os.path.join(local_dir, os.path.basename(tar))
    try:
        drive.download(meta['id'], local)
    finally:
        drive.delete(meta['id'])
    with tarfile.open(local) as t:
        t.extractall(local_dir, filter='data')
    os.unlink(local)
    print(local_dir, len([f for f in os.listdir(local_dir) if f.endswith('_sheet.jpg')]), 'sheets')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=['prep', 'pack', 'deploy', 'fetch']); ap.add_argument('args', nargs='*')
    ap.add_argument('--width', type=int, default=1280); ap.add_argument('--jobs', type=int, default=2); ap.add_argument('--clips', default='')
    a = ap.parse_args(); clips = [c for c in a.clips.split(',') if c]
    if a.cmd == 'prep':
        prep(a.args[0], a.width, a.jobs)
    elif a.cmd == 'pack':
        pack(a.args[0], a.args[1], clips)
    elif a.cmd == 'deploy':
        deploy(*a.args[:1])
    else:
        fetch(a.args[0], a.args[1], clips)


if __name__ == '__main__':
    main()
