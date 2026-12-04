"""Runs on a Colab GPU (driven by editor/colab_gpu.py through editor/plates.py --gpu). Builds the whole picture of a plates
spec in one pass: each plate finished on the GPU (video segments already cut and cover-fitted locally; photos moved
with depth parallax), placed on the timeline, the type layer (Remotion PNG sequence with alpha) laid over, the final
finish over everything, encoded with NVENC.

    python render_job.py JOBDIR [--cpu] [--out DIR]
        # JOBDIR/job.json, inputs beside it; writes DIR (default JOBDIR/out)/finished.mp4 + timing.json.
        # --cpu: the same job on a machine without a GPU (libx264), as editor/plates.py races it against the GPU.
Prints PLATES k/n and FINAL i/N as it goes, so the driver can show progress and see a stall.
"""
import argparse, glob, json, os, subprocess, sys, time
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument('job'); ap.add_argument('--cpu', action='store_true'); ap.add_argument('--out')
A = ap.parse_args()
JOB = os.path.abspath(A.job)
OUT = os.path.abspath(A.out) if A.out else os.path.join(JOB, 'out')
sys.path.insert(0, JOB)                       # the packed `editor` package (finish, parallax, gpu_finish)
import torch
from editor import gpu_finish as G
import cv2

job = json.load(open(os.path.join(JOB, 'job.json')))
W, H, fps, N = job['width'], job['height'], job['fps'], job['frames']
os.makedirs(OUT, exist_ok=True)
if A.cpu:                                     # no NVENC here: x264, the quality the draft path has always had on a CPU
    job['encoder'] = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18']
T = {}; t_all = time.time()
timeline = np.zeros((N, H, W, 3), np.uint8)


def read_frames(path, n):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3); yield last
    p.stdout.close(); p.wait()


with torch.no_grad():
    for pl in job['plates']:
        t0 = time.time(); f0, f1 = pl['f0'], pl['f1']; n = f1 - f0; P = pl['finish']; seed = pl.get('seed', 7); k = 0
        if pl['kind'] == 'video':
            for fr in read_frames(os.path.join(JOB, pl['file']), n):
                timeline[f0 + k] = G.to_uint8(G.finish(G.to_tensor(fr), P, t=k / fps, frame=k, seed=seed)); k += 1
        else:
            px = pl['parallax']; total = pl.get('frames_total', n)
            for x in G.parallax_frames(os.path.join(JOB, pl['photo']), os.path.join(JOB, pl['depth']), total, W, H,
                                       zoom=px.get('zoom', [1.03, 1.10]), shift=px.get('shift', [-8, 2]), focus=px.get('focus', 0.5),
                                       dof=px.get('dof', 7), center=px.get('center', [0.5, 0.6]), zc=px.get('zc', [0.5, 0.5])):
                if k >= n:
                    break
                timeline[f0 + k] = G.to_uint8(G.finish(x, P, t=k / fps, frame=k, seed=pl.get('seed', 11))); k += 1
        while 0 < k < n:                               # a short source holds its last frame
            timeline[f0 + k] = timeline[f0 + k - 1]; k += 1
        pu, fi, fo = pl.get('push'), pl.get('fade_in', 0), pl.get('fade_out', 0)
        if pu or fi or fo:                             # camera push (eased zoom) and fades, on the finished plate
            for j in range(n):
                x = G.to_tensor(timeline[f0 + j]); u = j / max(1, n - 1)
                if pu:
                    e = u * u * (3 - 2 * u); z = pu[0] + (pu[1] - pu[0]) * e
                    tr = pl.get('push_track')            # [[x0, y0], [x1, y1]]: the frame centre travels from one point to the other
                    if tr:
                        cx = (tr[0][0] + (tr[1][0] - tr[0][0]) * e) * W; cy = (tr[0][1] + (tr[1][1] - tr[0][1]) * e) * H
                        x = G.warp(x, z * (W / 2 - cx), z * (H / 2 - cy), z)
                    else:                                # zoom about a fixed point of the frame
                        c = pl.get('push_center') or [0.5, 0.5]
                        x = G.warp(x, (c[0] - 0.5) * W * (1 - z), (c[1] - 0.5) * H * (1 - z), z)
                a = 1.0
                if fi: a = min(a, (j + 1) / (fi * fps))
                if fo: a = min(a, (n - j) / (fo * fps))
                timeline[f0 + j] = G.to_uint8(x * max(0.0, min(1.0, a)))
        (torch.cuda.synchronize() if torch.cuda.is_available() else None); T['plate_' + pl['id']] = round(time.time() - t0, 2)
        print(f"PLATES {len([k for k in T if k.startswith('plate_')])}/{len(job['plates'])}", flush=True)

    # type layer (RGBA PNGs, one per frame) + final finish, streamed to NVENC
    t0 = time.time()
    import re                                   # only frames that carry type are sent; the index is in the name
    over = {int(re.findall(r'(\d+)\.(?:png|webp)$', f)[0]): f for f in glob.glob(os.path.join(JOB, 'overlay', '*.*'))}
    enc = job.get('encoder', ['-c:v', 'h264_nvenc', '-preset', 'p5', '-tune', 'hq', '-rc', 'vbr', '-cq', '18', '-b:v', '0'])
    out = os.path.join(OUT, 'finished.mp4')
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-']
                          + enc + ['-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    FP = job['final']
    pre = None                                  # the picture before the final finish, kept so that a change of finish
    if job.get('prefinal', True):               # alone never rebuilds the plates (editor/plates.py → finish_only)
        penc = (['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12'] if A.cpu else
                ['-c:v', 'h264_nvenc', '-preset', 'p5', '-tune', 'hq', '-rc', 'vbr', '-cq', '14', '-b:v', '0'])
        pre = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps),
                                '-i', '-'] + penc + ['-pix_fmt', 'yuv420p', os.path.join(OUT, 'prefinal.mp4')], stdin=subprocess.PIPE)
    for i in range(N):
        x = G.to_tensor(timeline[i])
        if i in over:
            o = cv2.imread(over[i], cv2.IMREAD_UNCHANGED)
            if o is not None and o.shape[2] == 4 and o[..., 3].any():
                o = torch.from_numpy(cv2.cvtColor(o, cv2.COLOR_BGRA2RGBA)).to(x.device).float() / 255.0
                if o.shape[0] != H or o.shape[1] != W:
                    o = torch.nn.functional.interpolate(o.permute(2, 0, 1)[None], size=(H, W), mode='bilinear', align_corners=False)[0].permute(1, 2, 0)
                a = o[..., 3:]; x = o[..., :3] * a + x * (1 - a)
        if pre:
            pre.stdin.write(G.to_uint8(x).tobytes())
        wr.stdin.write(G.to_uint8(G.finish(x, FP, t=i / fps, frame=i, seed=job.get('final_seed', 3))).tobytes())
        if i % 100 == 99:
            print(f'FINAL {i + 1}/{N}', flush=True)
    wr.stdin.close(); wr.wait()
    if pre:
        pre.stdin.close(); pre.wait()
    T['type_and_final'] = round(time.time() - t0, 2)
T['total'] = round(time.time() - t_all, 2); T['gpu'] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu'
json.dump(T, open(os.path.join(OUT, 'timing.json'), 'w'))
print('JOB_DONE', json.dumps(T))
