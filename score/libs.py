"""Install the score's recorded-instrument libraries on this machine, or check them.

    python -m score.libs [--dir DIR] [--check]

Where they go: `$SCORE_LIBS`, default `~/work/score/libs` (the layout `score/sampler.py` reads: `vsco2ce/`,
`salamander/`). Any persistent machine (the user's computer with Antigravity, the Studio) installs them once. A Claude
cloud session does not: its network blocks these hosts and the files are large, so it renders scores on the Studio,
where they are already installed (docs/sound/scoring-in-code.md → where it runs).

- **VSCO 2 Community Edition** (Versilian Studios: Sam Gossner, Ivy Audio: Simon Dalzell). CC0, credit requested. A
  partial git checkout of github.com/sgossner/VSCO-2-CE, branch SFZ, with only the folders the scores use (~4.5 GB).
- **Salamander Grand Piano V3** (Alexander Holm). CC BY 3.0: credit in the video description. The SFZ edition from
  freepats.zenvoid.org (~1.9 GB unpacked).
- **VCSL** (Versilian Community Sample Library, Sam Gossner). CC0. A sparse git checkout of github.com/sgossner/VCSL
  with only the folders the scores use: kalimba, mbira, hand drums, bass drum, shaker, toms, cymbal, wine glasses,
  bowed psaltery, vibraphone (bowed), ocean drum, gong. Its
  instruments are folders of named one-shots, played by `sampler.folder` (added for round 12, 2026-12-03).
These are the commands that installed them on the Studio on 2026-12-02, made repeatable.
"""
import argparse, glob, os, re, shutil, subprocess, sys, tarfile, urllib.request

LIBS = os.environ.get('SCORE_LIBS', os.path.expanduser('~/work/score/libs'))
VSCO_URL = 'https://github.com/sgossner/VSCO-2-CE'
VSCO_PATHS = ['*.sfz', 'LICENSE', 'Readme.txt', 'Strings/Cello Section', 'Strings/Viola Section', 'Strings/Violin Section',
              'Strings/Solo Contrabass', 'Strings/Harp', 'Keys/Upright Piano', 'Percussion', 'Miscellania Raw',
              'VSCO 1 Percussion', 'Brass', 'Woodwinds']
VCSL_URL = 'https://github.com/sgossner/VCSL'
VCSL_PATHS = ['Idiophones/Plucked Idiophones/Kalimba, Kenya',
              'Idiophones/Plucked Idiophones/Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B',
              'Membranophones/Struck Membranophones/Frame Drum', 'Membranophones/Struck Membranophones/Bass Drum 1',
              'Idiophones/Struck Idiophones/Shaker, Small', 'Idiophones/Struck Idiophones/Suspended Cymbal 1',
              'Membranophones/Struck Membranophones/Tom 1', 'Idiophones/Friction Idiophones/Wine Glasses',
              'Chordophones/Zithers/Psaltery, Bowed and Plucked', 'Idiophones/Struck Idiophones/Vibraphone',
              'Membranophones/Other Membranophones/Ocean Drum', 'Idiophones/Struck Idiophones/Gong 1']
SALAMANDER_PAGE = 'https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html'
# files the current cues need: a check fails loudly instead of a cue failing halfway through a render
NEEDED = {'vsco2ce': ['CelloEnsSusVib-Quiet.sfz', 'ViolinEnsSusVib-Quiet.sfz', 'ViolaEnsSusVib-Quiet.sfz',
                      'ContrabassSusVB-Quiet.sfz', 'CelloEnsSpic.sfz', 'ViolinEnsSpic.sfz', 'ContrabassSpic.sfz',
                      'ViolinEnsTrem.sfz', 'CelloEnsTrem.sfz', 'UprightPiano.sfz'],
          'salamander': ['**/SalamanderGrandPianoV3.sfz'],
          'vcsl': [p + '/**/*.wav' for p in VCSL_PATHS]}


def _size_gb(d):
    total = 0
    for root, _, files in os.walk(d):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total / 1e9


def check(libs=LIBS):
    ok = True
    for lib, files in NEEDED.items():
        d = os.path.join(libs, lib)
        if not os.path.isdir(d):
            print(f'  MISS {lib}: not installed ({d})'); ok = False; continue
        missing = [f for f in files if not glob.glob(os.path.join(d, f), recursive=True)]
        print(f"  {'ok  ' if not missing else 'MISS'} {lib}: {_size_gb(d):.1f} GB" + (f'; missing {missing}' if missing else ''))
        ok &= not missing
    return ok


def vsco(libs):
    d = os.path.join(libs, 'vsco2ce')
    if os.path.isdir(os.path.join(d, '.git')):
        print('vsco2ce: already there'); return
    if not shutil.which('git'):
        raise SystemExit('git is needed for VSCO 2 CE')
    subprocess.run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', '--branch', 'SFZ', VSCO_URL, d], check=True)
    subprocess.run(['git', '-C', d, 'config', 'gc.auto', '0'], check=True)
    print('vsco2ce: checking out the folders the scores use (several GB, a few minutes)...', flush=True)
    subprocess.run(['git', '-C', d, 'checkout', '-q', 'HEAD', '--', *VSCO_PATHS], check=True)


def vcsl(libs):
    d = os.path.join(libs, 'vcsl')
    if not os.path.isdir(os.path.join(d, '.git')):
        if not shutil.which('git'):
            raise SystemExit('git is needed for VCSL')
        subprocess.run(['git', 'clone', '-q', '--depth', '1', '--filter=blob:none', '--sparse', VCSL_URL, d], check=True)
    subprocess.run(['git', '-C', d, 'sparse-checkout', 'set', *VCSL_PATHS], check=True)


def salamander_url():
    html = urllib.request.urlopen(SALAMANDER_PAGE, timeout=60).read().decode('utf-8', 'replace')
    m = (re.findall(r'https?://[^"\']*SalamanderGrandPiano[^"\']*SFZ[^"\']*\.tar\.xz', html)
         or re.findall(r'[^"\']*SalamanderGrandPiano[^"\']*\.tar\.xz', html))
    if not m:
        raise SystemExit('no Salamander download link found on ' + SALAMANDER_PAGE + ' (the page changed: look at it)')
    u = m[0]
    return u if u.startswith('http') else 'https://freepats.zenvoid.org/Piano/' + u.lstrip('/')


def salamander(libs):
    d = os.path.join(libs, 'salamander')
    if glob.glob(os.path.join(d, '**', '*.sfz'), recursive=True):
        print('salamander: already there'); return
    u = salamander_url(); os.makedirs(d, exist_ok=True); tmp = os.path.join(d, 'download.tar.xz')
    print('salamander:', u, flush=True)
    with urllib.request.urlopen(u, timeout=120) as r, open(tmp, 'wb') as f:
        shutil.copyfileobj(r, f, 8 << 20)
    with tarfile.open(tmp) as t:
        t.extractall(d, filter='data')
    os.remove(tmp)


def main():
    ap = argparse.ArgumentParser(prog='python -m score.libs')
    ap.add_argument('--dir', default=LIBS); ap.add_argument('--check', action='store_true')
    ap.add_argument('--url-only', action='store_true', help='resolve the download links and stop (a dry run)')
    a = ap.parse_args()
    if a.url_only:
        print('vsco2ce:', VSCO_URL, '(branch SFZ)'); print('vcsl:', VCSL_URL); print('salamander:', salamander_url()); return
    if not a.check:
        os.makedirs(a.dir, exist_ok=True); vsco(a.dir); salamander(a.dir); vcsl(a.dir)
    print('score libraries in', a.dir)
    sys.exit(0 if check(a.dir) else 1)


if __name__ == '__main__':
    main()
