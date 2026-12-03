"""Still photos into motion with strong models on Colab GPUs: the driver of colab/still_motion_job.py.

    python -m editor.still_motion <project> <params.json>
    params.json (paths relative to the project):
      {"name": "nassif_r9", "photos": {"nassif": ".cache/assets/nassif_map_2026-11-23.jpg"},
       "sharp": [{"photo": "nassif", "name": "slide_m", "frames": 193, "eye0": [-0.045, 0, 0], "eye1": [0.045, -0.006, 0.08]}],
       "layers": ["nassif"]}
    -> projects/<p>/.cache/jobs/<name>_sharp/out/ and <name>_layers/out/ (what each part makes: colab/still_motion_job.py)

SHARP and the layers run on separate machines at the same time (the layers take about a minute, SHARP longer). gsplat,
which renders SHARP's Gaussians, compiles its CUDA kernels on a fresh machine (782 s on a T4, round 9): the build comes
back with the results, stays on this machine (~/.cache/claude-colab/gsplat/) and in the user's Drive
(Studio/library/models/gsplat_torch_extensions.tar + .json), and goes up with every later SHARP job, which uses it when
Python, torch and CUDA match the Colab image.
"""
import argparse, json, shutil, sys, threading, time
from pathlib import Path
from . import REPO as _REPO
from . import colab_gpu as CG
REPO = Path(_REPO)

LOCAL = Path.home() / '.cache' / 'claude-colab' / 'gsplat'
DRIVE_NAME = 'gsplat_torch_extensions'


def _models_folder():
    return json.load(open(REPO / 'studio.json'))['library']['models']


def cache_in(jobdir):
    """put the kept gsplat build into jobdir/cache/ (from this machine, else from Drive); False when there is none"""
    c = Path(jobdir) / 'cache'; c.mkdir(parents=True, exist_ok=True)
    if not (LOCAL / 'torch_extensions.tar').exists() or not (LOCAL / 'torch_extensions.json').exists():
        try:
            from pacer import drive
            LOCAL.mkdir(parents=True, exist_ok=True)
            for ext in ('json', 'tar'):
                f = drive.find(f'{DRIVE_NAME}.{ext}', _models_folder())
                if not f:
                    return False
                drive.download(f['id'], str(LOCAL / f'torch_extensions.{ext}'))
        except Exception as e:
            print('gsplat build: none from Drive', e); return False
    for ext in ('json', 'tar'):
        shutil.copy(LOCAL / f'torch_extensions.{ext}', c / f'torch_extensions.{ext}')
    return True


def cache_out(jobdir):
    """a fresh gsplat build came back: keep it here and in Drive (the older copy in Drive is replaced)"""
    out = Path(jobdir) / 'out'
    if not (out / 'torch_extensions.tar').exists():
        return
    LOCAL.mkdir(parents=True, exist_ok=True)
    for ext in ('json', 'tar'):
        shutil.copy(out / f'torch_extensions.{ext}', LOCAL / f'torch_extensions.{ext}')
    try:
        from pacer import drive
        folder = _models_folder()
        for ext in ('json', 'tar'):
            old = drive.find(f'{DRIVE_NAME}.{ext}', folder)
            drive.upload(str(LOCAL / f'torch_extensions.{ext}'), folder, name=f'{DRIVE_NAME}.{ext}')
            if old:
                drive.delete(old['id'])
        print('gsplat build kept in Drive (Studio/library/models)')
    except Exception as e:
        print('gsplat build: not kept in Drive', e)


def run(project, params):
    pdir = REPO / 'projects' / project; name = params['name']; T = {}
    parts = {k: {'photos': params['photos'], k: params[k]} for k in ('sharp', 'layers') if params.get(k)}

    def one(part):
        jd = pdir / '.cache' / 'jobs' / f'{name}_{part}'
        shutil.rmtree(jd, ignore_errors=True); (jd / 'photos').mkdir(parents=True)
        used = {m['photo'] for m in parts[part]['sharp']} if part == 'sharp' else set(parts[part]['layers'])
        for stem in used:
            src = pdir / params['photos'][stem]; shutil.copy(src, jd / 'photos' / (stem + src.suffix))
        shutil.copy(REPO / 'colab' / 'still_motion_job.py', jd)
        (jd / 'params.json').write_text(json.dumps({part: parts[part][part]}))
        if part == 'sharp':
            T['gsplat_cache_sent'] = cache_in(jd)
        t = time.time()
        try:
            with CG.gpu('model') as (machine, kind):
                T[part] = {'gpu': kind, **CG.run_job(machine, jd, 'still_motion_job.py', timeout_s=3000)}
            T[part]['job'] = json.load(open(jd / 'out' / 'timing.json'))
            if part == 'sharp':
                cache_out(jd)
        except Exception as e:
            T[part] = {'failed': str(e)[-1500:]}
        T[part]['wall'] = round(time.time() - t)
        print(part, json.dumps(T[part])[:600], flush=True)

    th = [threading.Thread(target=one, args=(p,)) for p in parts]
    [x.start() for x in th]; [x.join() for x in th]
    return T


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('params')
    a = ap.parse_args()
    pp = Path(a.params); pp = pp if pp.is_absolute() else REPO / 'projects' / a.project / pp
    T = run(a.project, json.load(open(pp)))
    print('timing', json.dumps(T))
    sys.exit(1 if any('failed' in v for v in T.values() if isinstance(v, dict)) else 0)


if __name__ == '__main__':
    main()
