"""Still photos brought into motion on a Colab GPU with strong models (the user, round 8: "utilize better models for any
job, like depth flow, apple's sharp"; lesson 59: choose by the result).

    JOBDIR/photos/<stem>.jpg|png
    JOBDIR/params.json: {"sharp": [{"photo": stem, "name": move, "frames": n, "fps": 25,
                                     "eye0": [x, y, z], "eye1": [x, y, z], "ease": "inout"}],
                          "layers": [stem, ...]}
      eye x, y are fractions of SHARP's lateral unit (image diagonal x nearest depth: 0.04 = 4 % disparity on the
      nearest point), z a fraction of the nearest depth (positive = toward the scene).
    ->  JOBDIR/out/<stem>_<move>.mp4         SHARP: the photo as 3D Gaussians, rendered along the move (gsplat, CUDA)
        JOBDIR/out/<stem>_<move>_depth/NNNN.png   16-bit depth per frame at 1/4 size (mm), for a focus pull downstream
        JOBDIR/out/<stem>_mask.png           BiRefNet cut-out of the subject (8-bit alpha)
        JOBDIR/out/<stem>_fill.png           the photo with the subject removed and the room filled behind it (LaMa)
        JOBDIR/out/<stem>_depth.png          Depth Anything V2 Large on the photo (16-bit, larger = nearer)
        JOBDIR/out/<stem>_fill_depth.png     the same on the filled background

Models and licences (one line each, never a veto: the user, 2026-12-03):
- SHARP (apple/ml-sharp, pinned below): code under Apple's sample-code licence, weights under Apple's model licence
  (research use named); we make a shot with it, we do not ship the model.
- BiRefNet (ZhengPeng7/BiRefNet): MIT.  LaMa (simple-lama-inpainting, big-lama): Apache-2.0.
- Depth Anything V2 Large: CC BY-NC 4.0 on the weights (the Small one is Apache-2.0).
"""
import glob, json, os, subprocess, sys, time
JOB = sys.argv[1]; OUT = os.path.join(JOB, 'out'); os.makedirs(OUT, exist_ok=True)
P = json.load(open(os.path.join(JOB, 'params.json')))
SHARP_COMMIT = 'aed6527499ef91cba3b54c18d49a870f25947190'
BIREFNET_REV = 'e2bf8e4460fc8fa32bba5ea4d94b3233d367b0e4'   # pinned: its model code runs here (trust_remote_code)
T = {}


def sh(cmd):
    print('$', cmd, flush=True); r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-3000:], flush=True)
    if r.returncode:
        raise SystemExit(f'failed: {cmd}')


def photo(stem):
    return [p for p in glob.glob(os.path.join(JOB, 'photos', stem + '.*'))][0]


def ease(u, kind):
    u = min(1.0, max(0.0, u))
    return u if kind == 'linear' else (u * u * (3 - 2 * u) if kind == 'inout' else 1 - (1 - u) ** 2)


ERR = {}


def part(fn):
    """run one part; a failure is recorded and the job still returns what the other parts made"""
    try:
        fn()
    except BaseException as e:                       # SystemExit from sh() too
        import traceback; traceback.print_exc(); ERR[fn.__name__] = repr(e)[-500:]


# gsplat compiles its CUDA kernels on first use (782 s on a T4, 2026-12-03): the build comes back with the results
# (out/torch_extensions.tar + .json) and goes up with the next job (JOBDIR/cache/) when Python, torch and CUDA match;
# editor/still_motion.py keeps it in the user's Drive (Studio/library/tools, editor/toolcache.py)
EXT = os.path.expanduser('~/.cache/torch_extensions')


def versions():
    """what a kernel build depends on (torch's own loader rebuilds on any finer difference)"""
    import platform, torch
    return {'python': '.'.join(platform.python_version().split('.')[:2]),
            'torch': '.'.join(torch.__version__.split('+')[0].split('.')[:2]), 'cuda': torch.version.cuda}


def restore_cache():
    tar = os.path.join(JOB, 'cache', 'torch_extensions.tar'); meta = os.path.join(JOB, 'cache', 'torch_extensions.json')
    if not (os.path.exists(tar) and os.path.exists(meta)) or os.path.isdir(EXT):
        return
    if json.load(open(meta)) != versions():              # another Colab image: build afresh (and send that one back)
        T['ext_cache'] = 'versions differ'; return
    os.makedirs(os.path.dirname(EXT), exist_ok=True); sh(f'tar -xf {tar} -C {os.path.dirname(EXT)}'); T['ext_cache'] = 'restored'


# ---- SHARP: one photo -> 3D Gaussians -> our own camera path ---------------------------------------------------------
def sharp():
    t = time.time()
    if not os.path.isdir('/content/ml-sharp'):
        sh('git clone -q https://github.com/apple/ml-sharp /content/ml-sharp && cd /content/ml-sharp && git checkout -q ' + SHARP_COMMIT)
    sh('cd /content/ml-sharp && pip install -q -e . 2>&1 | tail -2')
    T['sharp_install'] = round(time.time() - t, 1); sys.path.insert(0, '/content/ml-sharp/src')
    import numpy as np, torch, imageio, cv2
    from sharp.cli.predict import predict_image, DEFAULT_MODEL_URL
    from sharp.models import PredictorParams, create_predictor
    from sharp.utils import io, camera, gsplat
    from sharp.utils.gaussians import SceneMetaData
    dev = torch.device('cuda')
    t = time.time()
    model = create_predictor(PredictorParams()); model.load_state_dict(torch.hub.load_state_dict_from_url(DEFAULT_MODEL_URL, progress=False))
    model.eval().to(dev); T['sharp_load'] = round(time.time() - t, 1)
    scenes = {}
    for mv in P['sharp']:
        stem = mv['photo']
        if stem not in scenes:
            t = time.time()
            image, _, f_px = io.load_rgb(__import__('pathlib').Path(photo(stem)))
            h, w = image.shape[:2]
            g = predict_image(model, image, f_px, dev)
            scenes[stem] = (g, f_px, w, h); T['sharp_predict_' + stem] = round(time.time() - t, 1)
            print('gaussians', stem, (w, h), 'f_px', round(f_px, 1), flush=True)
        g, f_px, w, h = scenes[stem]
        t = time.time()
        intr = torch.tensor([[f_px, 0, (w - 1) / 2.0, 0], [0, f_px, (h - 1) / 2.0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
                            device=dev, dtype=torch.float32)
        cam = camera.create_camera_model(g, intr, resolution_px=(w, h))
        pts = g.mean_vectors[0] if g.mean_vectors.ndim == 3 else g.mean_vectors
        zs = pts[:, 2]; near = float(torch.quantile(zs[zs > 0].float().cpu()[::7], 0.001))
        lat = ((w / f_px) ** 2 + (h / f_px) ** 2) ** 0.5 * near
        print('near depth', round(near, 3), 'lateral unit', round(lat, 3), 'focus', cam.depth_quantiles, flush=True)
        ren = gsplat.GSplatRenderer(color_space='linearRGB')
        name = f"{stem}_{mv['name']}"; ddir = os.path.join(OUT, name + '_depth'); os.makedirs(ddir, exist_ok=True)
        wr = imageio.get_writer(os.path.join(OUT, name + '.mp4'), fps=mv.get('fps', 25), codec='libx264', quality=None,
                                ffmpeg_params=['-crf', '12', '-preset', 'slow'], macro_block_size=2)
        n = mv['frames']; e0 = np.array(mv['eye0'], float); e1 = np.array(mv['eye1'], float)
        for k in range(n):
            u = ease(k / max(1, n - 1), mv.get('ease', 'inout')); e = e0 + (e1 - e0) * u
            eye = torch.tensor([e[0] * lat, e[1] * lat, e[2] * near], dtype=torch.float32)
            ci = cam.compute(eye)
            o = ren(g.to(dev), extrinsics=ci.extrinsics[None].to(dev), intrinsics=ci.intrinsics[None].to(dev),
                    image_width=ci.width, image_height=ci.height)
            wr.append_data((o.color[0].permute(1, 2, 0).clamp(0, 1) * 255).to(torch.uint8).cpu().numpy())
            d = o.depth[0].squeeze().float().cpu().numpy()
            d = cv2.resize(d, (ci.width // 4, ci.height // 4), interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(ddir, f'{k:04d}.png'), np.clip(d * 1000, 0, 65535).astype(np.uint16))
        wr.close(); T['sharp_render_' + name] = round(time.time() - t, 1); print('rendered', name, n, 'frames', flush=True)
    del model; torch.cuda.empty_cache()
    if T.get('ext_cache') != 'restored' and os.path.isdir(EXT):
        sh(f'tar -cf {OUT}/torch_extensions.tar -C {os.path.dirname(EXT)} torch_extensions')
        json.dump(versions(), open(os.path.join(OUT, 'torch_extensions.json'), 'w'))


# ---- layers: subject cut out, the room filled behind it, strong depth for both ----------------------------------------
def layers():
    t = time.time()
    # simple-lama-inpainting pins an old pillow that does not build on Colab's Python 3.13: its own code needs nothing
    # beyond what Colab has (torch, numpy, pillow, opencv)
    sh('pip install -q kornia timm einops 2>&1 | tail -2; pip install -q --no-deps simple-lama-inpainting 2>&1 | tail -2')
    T['layers_install'] = round(time.time() - t, 1)
    import numpy as np, torch, cv2
    from PIL import Image
    from transformers import AutoModelForImageSegmentation, pipeline
    from torchvision import transforms
    t = time.time()
    seg = AutoModelForImageSegmentation.from_pretrained('ZhengPeng7/BiRefNet', trust_remote_code=True, revision=BIREFNET_REV).eval().cuda().half()
    dep = pipeline('depth-estimation', model='depth-anything/Depth-Anything-V2-Large-hf', device=0)
    from simple_lama_inpainting import SimpleLama
    lama = SimpleLama(); T['layers_load'] = round(time.time() - t, 1)
    tf = transforms.Compose([transforms.Resize((1024, 1024)), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

    def depth16(im, path):
        d = dep(im)['predicted_depth'].squeeze().float().cpu().numpy()
        d = cv2.resize(d, im.size, interpolation=cv2.INTER_CUBIC); d = (d - d.min()) / max(1e-6, d.max() - d.min())
        cv2.imwrite(path, (d * 65535).astype(np.uint16))

    for stem in P['layers']:
        t = time.time(); im = Image.open(photo(stem)).convert('RGB')
        with torch.no_grad():
            m = seg(tf(im)[None].cuda().half())[-1].sigmoid()[0, 0].float().cpu().numpy()
        m = cv2.resize(m, im.size, interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(os.path.join(OUT, stem + '_mask.png'), (np.clip(m, 0, 1) * 255).astype(np.uint8))
        hole = cv2.dilate((m > 0.12).astype(np.uint8) * 255, np.ones((41, 41), np.uint8))   # generous: no halo of him left
        fill = lama(im, Image.fromarray(hole))
        fill = fill.crop((0, 0) + im.size)                     # LaMa pads to a multiple of 8
        fill.save(os.path.join(OUT, stem + '_fill.png'))
        depth16(im, os.path.join(OUT, stem + '_depth.png'))
        depth16(fill, os.path.join(OUT, stem + '_fill_depth.png'))
        T['layers_' + stem] = round(time.time() - t, 1); print('layers', stem, im.size, flush=True)

restore_cache()
if P.get('sharp'):
    part(sharp)
if P.get('layers'):
    part(layers)
T['errors'] = ERR
json.dump(T, open(os.path.join(OUT, 'timing.json'), 'w')); print('JOB_DONE', T)
