"""The desk test clip (project desk-test): 72 s at 854x480, 30 fps, seven shots made in code, each frame carrying its
frame number and time burned in (bottom right), so frame accuracy can be checked by eye and by script.

Not the user's footage: it exists to try the Review Desk (notes, sections, drawings, ratings, blind test).
"""
import json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
from . import media

W, H, FPS = 854, 480, 30
SANS = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
SANS_R = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
TARGETS = [(0.2, 0.3), (0.5, 0.3), (0.8, 0.3), (0.2, 0.55), (0.5, 0.55), (0.8, 0.55), (0.2, 0.8), (0.5, 0.8), (0.8, 0.8)]

SHOTS = [  # (kind, label, seconds, video source, why)
    ('title', 'Opening title card', 6, 'title', 'Opens the test. Fade in from black over 0.5 s, then holds.'),
    ('motion', 'Drifting colour field', 10, 'gradients', 'Stands in for a slow motion-graphics move.'),
    ('archive', 'Grainy archive look', 10, 'archive', 'Stands in for archive footage: grey, grain, vignette.'),
    ('broll', 'Pattern b-roll', 12, 'life', 'Stands in for b-roll with constant small movement.'),
    ('text', 'Lower third over a gradient', 10, 'lowerthird', 'A name/role lower third slides in at 1 s.'),
    ('reference', 'Colour bars', 10, 'bars', 'Reference picture for judging colour on your screen.'),
    ('graphic', 'Precision targets', 14, 'targets', 'Nine numbered targets and a moving square: try circling one and see where your mark lands.'),
]


def esc(t):
    return t.replace('\\', '\\\\').replace(':', '\\:').replace("'", "’").replace('%', '\\%')


def label(n, kind):
    return (f"drawtext=fontfile={SANS}:text='{esc(f'Shot {n} · {kind}')}':x=16:y=14:fontsize=17:fontcolor=white:"
            f"box=1:boxcolor=black@0.55:boxborderw=6")


def targets_png(path):
    img = Image.new('RGB', (W, H), (22, 31, 36)); d = ImageDraw.Draw(img)
    for i in range(1, 10):
        d.line([(i * W / 10, 0), (i * W / 10, H)], fill=(38, 52, 58), width=1); d.line([(0, i * H / 10), (W, i * H / 10)], fill=(38, 52, 58), width=1)
    f = ImageFont.truetype(SANS, 22); ft = ImageFont.truetype(SANS, 20)
    d.text((W / 2, 52), 'Precision test', fill=(227, 235, 237), font=ft, anchor='mm')
    for k, (u, v) in enumerate(TARGETS, 1):
        x, y = u * W, v * H
        d.ellipse([x - 26, y - 26, x + 26, y + 26], outline=(59, 179, 172), width=3)
        d.line([(x - 8, y), (x + 8, y)], fill=(59, 179, 172), width=1); d.line([(x, y - 8), (x, y + 8)], fill=(59, 179, 172), width=1)
        d.text((x + 34, y - 18), str(k), fill=(227, 235, 237), font=f)
    img.save(path)


def shot_cmd(i, kind, dur, src, tmp, out):
    n = i + 1; L = label(n, kind); d = dur
    freqs = [220, 247, 262, 294, 330, 349, 392]
    if kind == 'text':
        aud = f"aevalsrc='0.22*(random(0)*2-1)*gt(sin(2*PI*3.1*t)\\,0.2)*(0.6+0.4*sin(2*PI*0.37*t))':s=48000:d={d}"
    else:
        aud = (f"aevalsrc='0.10*sin(2*PI*{freqs[i]}*t)*(0.55+0.45*sin(2*PI*0.7*t))"
               f"+if(lt(t\\,0.015)\\,0.7*sin(2*PI*1800*t)\\,0)':s=48000:d={d}")
    if src == 'title':
        vin = (f"color=c=0x10181b:s={W}x{H}:r={FPS}:d={d},"
               f"drawtext=fontfile={SANS}:text='Review desk test':x=(w-tw)/2:y=h/2-40:fontsize=46:fontcolor=white,"
               f"drawtext=fontfile={SANS_R}:text='{esc('Round 0 · a 72-second test clip, not your footage')}':x=(w-tw)/2:y=h/2+24:fontsize=19:fontcolor=0xa0b3b9,"
               f"fade=t=in:st=0:d=0.5,{L}")
    elif src == 'gradients':
        vin = f"gradients=s={W}x{H}:r={FPS}:d={d}:c0=0x0c676c:c1=0x1d1b4f:c2=0x3b0f2a:x0=0:y0=0:x1={W}:y1={H}:speed=0.015:n=3,{L}"
    elif src == 'archive':
        vin = f"testsrc2=s={W}x{H}:r={FPS}:d={d},hue=s=0,eq=contrast=1.25:brightness=-0.04,noise=alls=22:allf=t+u,vignette=PI/4,{L}"
    elif src == 'life':
        vin = (f"life=s=214x120:r={FPS}:mold=10:ratio=0.12:death_color=0x162226:life_color=0x3bb3ac:mold_color=0x4a46b5,"
               f"trim=duration={d},scale={W}:{H}:flags=neighbor,setsar=1,{L}")
    elif src == 'lowerthird':
        vin = (f"gradients=s={W}x{H}:r={FPS}:d={d}:c0=0x1d3b45:c1=0x0e1416:x0=0:y0=0:x1={W}:y1={H}:speed=0.01,"
               f"drawbox=x='-600+min(1\\,max(0\\,(t-1)/0.4))*640':y=350:w=520:h=74:color=black@0.6:t=fill,"
               f"drawtext=fontfile={SANS}:text='Firstname Lastname':x='-580+min(1\\,max(0\\,(t-1)/0.4))*640':y=360:fontsize=26:fontcolor=white,"
               f"drawtext=fontfile={SANS_R}:text='{esc('Role · Place, 2026')}':x='-580+min(1\\,max(0\\,(t-1)/0.4))*640':y=394:fontsize=17:fontcolor=0xa0b3b9,{L}")
    elif src == 'bars':
        vin = f"smptehdbars=s={W}x{H}:r={FPS}:d={d},{L}"
    else:
        png = os.path.join(tmp, 'targets.png'); targets_png(png)
        return (media.FF + ['-loop', '1', '-framerate', str(FPS), '-t', str(d), '-i', png,
                            '-f', 'lavfi', '-i', f'color=c=0xff9f0a:s=34x34:r={FPS}:d={d}', '-f', 'lavfi', '-i', aud,
                            '-filter_complex', f"[0:v][1:v]overlay=x='40+t*52':y='430-17-t*6':shortest=1,format=yuv420p,{L}[v]",
                            '-map', '[v]', '-map', '2:a', '-t', str(d), '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast',
                            '-c:a', 'pcm_s16le', out])
    return media.FF + ['-f', 'lavfi', '-i', vin, '-f', 'lavfi', '-i', aud, '-t', str(d), '-pix_fmt', 'yuv420p',
                       '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-c:a', 'pcm_s16le', out]


def make(P):
    os.makedirs(P.p('renders'), exist_ok=True); tmp = tempfile.mkdtemp(); parts = []
    for i, (kind, lab, dur, src, why) in enumerate(SHOTS):
        out = os.path.join(tmp, f's{i + 1}.mkv'); subprocess.run(shot_cmd(i, kind, dur, src, tmp, out), check=True); parts.append(out)
    ins = sum((['-i', p] for p in parts), [])
    cat = ''.join(f'[{i}:v][{i}:a]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=1:a=1[v0][a]'
    burn = (f"[v0]drawtext=fontfile={MONO}:text='f %{{n}}  %{{pts\\:hms}}':x=w-tw-14:y=h-th-14:fontsize=18:fontcolor=white:"
            f"box=1:boxcolor=black@0.7:boxborderw=6[v]")
    master = P.p('renders', 'test_v1.mp4')
    subprocess.run(media.FF + ins + ['-filter_complex', cat + ';' + burn, '-map', '[v]', '-map', '[a]',
                                     '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                                     '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', master], check=True)
    shots, t = [], 0
    for i, (kind, lab, dur, src, why) in enumerate(SHOTS):
        shots.append(dict(id=f's{i + 1}', n=i + 1, t=t, t2=t + dur, label=lab, kind=kind, source='code (ffmpeg, test pattern)', why=why)); t += dur
    os.makedirs(P.p('data'), exist_ok=True); json.dump(shots, open(P.p('data', 'shots_v1.json'), 'w'), indent=1)
    # blind test: two openings
    for lab, extra in (('A', "fade=t=in:st=0:d=1.0"), ('B', None)):
        y = "h/2-40" if extra else "h/2-40+36*max(0\\,1-t/0.35)"
        vin = (f"color=c=0x10181b:s={W}x{H}:r={FPS}:d=5,drawtext=fontfile={SANS}:text='Review desk test':x=(w-tw)/2:y={y}:fontsize=46:fontcolor=white"
               + (f",{extra}" if extra else ''))
        subprocess.run(media.FF + ['-f', 'lavfi', '-i', vin, '-f', 'lavfi', '-i', "aevalsrc='0.08*sin(2*PI*220*t)':s=48000:d=5",
                                   '-t', '5', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac', '-movflags', '+faststart',
                                   P.p('renders', f'opening_{lab}.mp4')], check=True)
    info = media.probe(master)
    print(f"test clip: {master} {info['w']}x{info['h']} {info['fps_str']} fps {info['frames']} frames {info['duration']:.2f} s")
    return master
