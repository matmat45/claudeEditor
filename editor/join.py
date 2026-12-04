"""Join builds of consecutive parts into one video: picture concatenated, sound levelled once over the whole.

    python -m editor.join OUT.mp4 PART.mp4 [PART.mp4 ...] [--lufs -15]

Made for Ma-Indar's whole-video draft (plan_full_video.md, step 4): each scene is its own plates spec, built on its own
(only the scenes with notes are rebuilt), then joined here. The parts must share size, frame rate and codecs (every
plates build does: H.264 + AAC). The picture is copied, never re-encoded; the sound is re-levelled once over the whole
(loudnorm), so a quiet scene keeps its place against a loud one instead of each part being pushed to the same level.
Each part's length is checked against its frames, so a part with a short audio track cannot shift the parts after it.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path


def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_frames:format=duration',
                        '-of', 'json', str(p)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def join(out, parts, lufs=-15.0):
    out = Path(out); parts = [Path(p) for p in parts]
    shapes = set()
    for p in parts:
        v = [s for s in probe(p)['streams'] if s['codec_type'] == 'video'][0]
        shapes.add((v['width'], v['height'], v['r_frame_rate']))
    if len(shapes) != 1:
        sys.exit(f'parts differ in size or frame rate: {shapes}')
    with tempfile.TemporaryDirectory() as td:
        lst = Path(td) / 'parts.txt'
        lst.write_text(''.join(f"file '{p.resolve()}'\n" for p in parts))
        vid = Path(td) / 'v.mp4'; aud = Path(td) / 'a.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-map', '0:v', '-c', 'copy', str(vid)], check=True)
        # the sound: each part's audio cut to its picture's length, concatenated, then levelled once
        ins, flt = [], []
        for i, p in enumerate(parts):
            d = float(probe(p)['format']['duration'])
            v = [s for s in probe(p)['streams'] if s['codec_type'] == 'video'][0]
            num, den = map(int, v['r_frame_rate'].split('/')); n = int(v.get('nb_frames') or round(d * num / den))
            ins += ['-i', str(p)]; flt.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=0:{n * den / num}[a{i}]')
        flt.append(''.join(f'[a{i}]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=0:a=1,loudnorm=I={lufs}:TP=-1.5:LRA=11[m]')
        subprocess.run(['ffmpeg', '-v', 'error', '-y'] + ins + ['-filter_complex', ';'.join(flt), '-map', '[m]', '-ar', '48000', str(aud)], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(vid), '-i', str(aud), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', str(out)], check=True)
    print(out, round(float(probe(out)['format']['duration']), 2), 's')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('parts', nargs='+'); ap.add_argument('--lufs', type=float, default=-15.0)
    a = ap.parse_args(); join(a.out, a.parts, a.lufs)
