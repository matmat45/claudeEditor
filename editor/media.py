"""Media helpers built on ffmpeg: probing, the 480p review preview, thumbnail sprites, waveform peaks, exact frames.

Frame convention used everywhere (desk, notes, marks): frame n of a constant-frame-rate render starts at n / fps
seconds from the first video frame. The desk parks a paused video at (n + 0.5) / fps so browsers show frame n.
"""
import base64, json, math, os, shutil, subprocess, tempfile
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


def split(path, out_dir, stem, max_bytes=14_000_000):
    """Byte-split a file into parts the artifact server accepts (≤ 15 MB per file). The desk fetches the parts in
    order and joins them into one blob, so the split points need no alignment."""
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.startswith(stem + '.p') and f.endswith('.mp4'):
            os.remove(os.path.join(out_dir, f))
    data = open(path, 'rb').read(); names = []
    for i in range(0, len(data), max_bytes):
        name = f'{stem}.p{i // max_bytes}.mp4'
        open(os.path.join(out_dir, name), 'wb').write(data[i:i + max_bytes]); names.append(name)
    return names, len(data)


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
