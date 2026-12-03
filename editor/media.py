"""Media helpers built on ffmpeg: probing, the review preview (streamed: `stream`), thumbnail sprites, waveform peaks,
exact frames.

Frame convention used everywhere (desk, notes, marks): frame n of a constant-frame-rate render starts at n / fps
seconds from the first video frame. The desk parks a paused video at (n + 0.5) / fps so browsers show frame n.
"""
import base64, json, math, os, re, shutil, subprocess, tempfile
from fractions import Fraction
import numpy as np

FF = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error']


def probe(path):
    """Video facts: w, h, fps (float) and fps_str (exact fraction), duration, frames, start, has_audio."""
    out = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path],
                                    capture_output=True, text=True, check=True).stdout)
    v = next(s for s in out['streams'] if s['codec_type'] == 'video')
    fps = Fraction(v.get('avg_frame_rate') or v['r_frame_rate'])
    if fps == 0:
        fps = Fraction(v['r_frame_rate'])
    dur = float(v.get('duration') or out['format']['duration'])
    frames = int(v['nb_frames']) if v.get('nb_frames', '').isdigit() else round(dur * fps)
    return dict(w=int(v['width']), h=int(v['height']), fps=float(fps), fps_str=f'{fps.numerator}/{fps.denominator}',
                duration=dur, frames=frames, start=float(v.get('start_time') or 0),
                has_audio=any(s['codec_type'] == 'audio' for s in out['streams']))


def preview(src, dst, height=480, crf=23):
    """The desk preview: H.264 high, 1 s keyframes (snappy frame-accurate scrubbing), AAC 128k, faststart.
    Keeps the source frame rate and frame count; never upscales."""
    info = probe(src)
    vf = [f'scale=-2:{height}:flags=lanczos'] if info['h'] > height else ['scale=trunc(iw/2)*2:trunc(ih/2)*2']
    g = max(1, round(info['fps']))
    cmd = FF + ['-i', src, '-map', '0:v:0', '-vf', ','.join(vf) + ',format=yuv420p',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-profile:v', 'high',
                '-g', str(g), '-keyint_min', str(g), '-sc_threshold', '0', '-fps_mode', 'passthrough']
    if info['has_audio']:
        cmd += ['-map', '0:a:0', '-c:a', 'aac', '-b:a', '128k', '-ac', '2', '-ar', '48000']
    subprocess.run(cmd + ['-movflags', '+faststart', dst], check=True)
    out = probe(dst)
    if abs(out['frames'] - info['frames']) > 1:
        raise RuntimeError(f'preview frame count {out["frames"]} != source {info["frames"]}')
    return out


def stream(src, out_dir, stem, height=480, crf=23, seg_s=4, max_bytes=None):
    """The desk's streamed preview (2026-12-03: the user waited for all 72.7 MB of round 8 before it could start):
    fragmented MP4 cut in seg_s-second segments (<stem>_NNN.mp4) and an init segment, so the desk plays at once and
    seeks without loading the rest. H.264 high WITHOUT B-frames: in a browser's Media Source a B-frame offset is not
    undone by an edit list, so every frame would sit two frames late; without them frame n starts at n / fps exactly.
    1 s keyframes (frame-accurate scrubbing), AAC 128k. `max_bytes` caps the bitrate so a whole round fits the
    artifact (256 MB a version). Returns {mime, init, segs: [[file, t0, dur]], bytes, playlist}."""
    info = probe(src)
    vf = [f'scale=-2:{height}:flags=lanczos'] if info['h'] > height else ['scale=trunc(iw/2)*2:trunc(ih/2)*2']
    g = max(1, round(info['fps']))
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):                  # this track's earlier segments (and the old byte parts)
        if re.fullmatch(re.escape(stem) + r'(_init\.mp4|_\d{3}\.(mp4|m4s)|\.m3u8|\.p\d+\.mp4)', f):
            os.remove(os.path.join(out_dir, f))
    rate = []
    if max_bytes:
        kbps = int(max_bytes * 8 / max(1.0, info['duration']) / 1000) - 160
        rate = ['-maxrate', f'{max(600, kbps)}k', '-bufsize', f'{2 * max(600, kbps)}k']
    # AAC's 1024-sample priming would make the segmenter start everything 21.3 ms late (measured: first video frame at
    # 0.021 s, so a paused desk showed the frame before). The audio input is shifted by that much instead: video frame
    # n starts at exactly n / fps, the sound plays 21 ms late (inaudible).
    cmd = FF + ['-i', src] + (['-itsoffset', '0.021333', '-i', src] if info['has_audio'] else []) + [
                '-map', '0:v:0', '-vf', ','.join(vf) + ',format=yuv420p',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-profile:v', 'high', '-bf', '0', *rate,
                '-g', str(g), '-keyint_min', str(g), '-sc_threshold', '0', '-fps_mode', 'passthrough']
    if info['has_audio']:
        cmd += ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '128k', '-ac', '2', '-ar', '48000']
    pl = os.path.join(out_dir, stem + '.m3u8')
    subprocess.run(cmd + ['-f', 'hls', '-hls_time', str(seg_s), '-hls_playlist_type', 'vod', '-hls_segment_type', 'fmp4',
                          '-hls_fmp4_init_filename', f'{stem}_init.mp4',
                          '-hls_segment_filename', os.path.join(out_dir, f'{stem}_%03d.mp4'), pl], check=True)
    # .mp4, not .m4s: artifacts (and the viewer) serve files by their extension, and .m4s is not one they serve
    segs, t0, dur = [], 0.0, None
    for line in open(pl).read().splitlines():
        if line.startswith('#EXTINF:'):
            dur = float(line[8:].split(',')[0])
        elif line and not line.startswith('#') and dur is not None:
            segs.append([line, round(t0, 4), round(dur, 4)]); t0 += dur; dur = None
    head = os.path.join(out_dir, f'.{stem}_head.mp4')               # the init segment alone carries no level: probe init + seg 0
    with open(head, 'wb') as o:
        for f in (f'{stem}_init.mp4', segs[0][0]):
            o.write(open(os.path.join(out_dir, f), 'rb').read())
    v = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=profile,level',
                                   '-of', 'json', head], capture_output=True, text=True, check=True).stdout)['streams'][0]
    os.remove(head)
    prof = {'High': 0x64, 'Main': 0x4d, 'Baseline': 0x42, 'Constrained Baseline': 0x42}.get(v.get('profile'), 0x64)
    mime = f'video/mp4; codecs="avc1.{prof:02x}00{int(v.get("level", 30)):02x}' + (', mp4a.40.2"' if info['has_audio'] else '"')
    size = os.path.getsize(os.path.join(out_dir, f'{stem}_init.mp4')) + sum(os.path.getsize(os.path.join(out_dir, s[0])) for s in segs)
    return dict(mime=mime, init=f'{stem}_init.mp4', segs=segs, bytes=size, playlist=f'{stem}.m3u8')


def joined(out_dir, st, dst):
    """the streamed preview as one file (init + segments): a valid MP4 for thumbnails, peaks and the frame-count check"""
    with open(dst, 'wb') as o:
        for f in [st['init']] + [s[0] for s in st['segs']]:
            o.write(open(os.path.join(out_dir, f), 'rb').read())
    return dst


def thumbs(src, out_jpg, info, th=90, cols=20, quality=4):
    """Filmstrip sprite: one tile every E frames (E ≈ 1 s, 2 s past 20 min), tiles row-major, th px tall."""
    every_s = 1 if info['duration'] <= 1200 else 2
    E = max(1, round(every_s * info['fps']))
    tw = int(round(th * info['w'] / info['h'] / 2) * 2)
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(FF + ['-i', src, '-vf', f"select='not(mod(n\\,{E}))',scale={tw}:{th}:flags=area",
                             '-fps_mode', 'vfr', '-q:v', '2', os.path.join(tmp, '%05d.png')], check=True)
        files = sorted(os.listdir(tmp)); n = len(files); rows = math.ceil(n / cols)
        from PIL import Image
        sheet = Image.new('RGB', (cols * tw, rows * th), (10, 14, 16))
        for k, f in enumerate(files):
            sheet.paste(Image.open(os.path.join(tmp, f)).convert('RGB'), ((k % cols) * tw, (k // cols) * th))
        sheet.save(out_jpg, quality=78, optimize=True, progressive=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dict(everyFrames=E, every=E / info['fps'], tw=tw, th=th, cols=cols, count=n)


def audio_mono(src, sr=48000):
    r = subprocess.run(FF + ['-i', src, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32), sr


def peaks(y, sr):
    """Same format as the audio Review Desk: 100 Hz dB peaks (uint8) + 1 ms min/max (int8, sqrt-compressed)."""
    if len(y) < sr // 100:
        y = np.zeros(sr, np.float32)
    hop = sr // 100; n = len(y) // hop; pk = np.abs(y[:n * hop]).reshape(n, hop).max(1)
    lo = {"rate": 100, "data": base64.b64encode(np.clip((20 * np.log10(pk + 1e-9) + 60) / 60 * 255, 0, 255).astype(np.uint8).tobytes()).decode()}
    h = sr // 1000; m = len(y) // h; seg = y[:m * h].reshape(m, h); comp = lambda v: np.sign(v) * np.sqrt(np.abs(v))
    arr = np.empty(2 * m, np.int8)
    arr[0::2] = np.clip(np.round(comp(seg.min(1)) * 127), -127, 127); arr[1::2] = np.clip(np.round(comp(seg.max(1)) * 127), -127, 127)
    hi = {"rate": 1000, "format": "int8 min,max interleaved, sqrt-compressed", "data": base64.b64encode(arr.tobytes()).decode()}
    return lo, hi


def frame(src, n, out_png, info=None):
    """Exact frame n as PNG (input seek a few seconds early, then select by timestamp: frame n is the first frame at
    or after (n - 0.5) / fps from the stream start)."""
    info = info or probe(src)
    t = n / info['fps']; t0 = max(0.0, t - 3.0); thr = info['start'] + (n - 0.5) / info['fps']
    subprocess.run(FF + ['-ss', f'{t0:.6f}', '-copyts', '-i', src, '-vf', f"select='gte(t\\,{thr:.6f})'",
                         '-frames:v', '1', '-update', '1', out_png], check=True)
    return out_png


def frame_slow(src, n, out_png):
    """Reference implementation for checks: decode from the start and keep frame index n."""
    subprocess.run(FF + ['-i', src, '-vf', f"select='eq(n\\,{n})'", '-frames:v', '1', '-fps_mode', 'vfr', out_png], check=True)
    return out_png


def chromium():
    """the preinstalled headless Chromium (Remotion's --browser-executable); '' lets Remotion fetch its own"""
    import glob
    c = sorted(glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-*/chrome-headless-shell')) + \
        sorted(glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome'))
    return c[0] if c else ''


def screenshot(url, out, width=1440, height=900):
    """Full-page screenshot of a web page with Playwright (Node). Returns the output path."""
    js = ("const { chromium } = require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage({viewport:{width:%d,height:%d}});await p.goto(process.argv[1],{waitUntil:'networkidle',timeout:60000});"
          "await p.screenshot({path:process.argv[2],fullPage:true});await b.close();})().catch(e=>{console.error(String(e));process.exit(1)});") % (width, height)
    subprocess.run(['node', '-e', js, url, os.path.abspath(out)], check=True)
    return os.path.abspath(out)
