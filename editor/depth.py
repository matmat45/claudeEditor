"""Depth map of one photo on the CPU (Depth Anything V2 Small, Apache-2.0, through transformers): seconds per photo,
so a single parallax shot needs no Colab machine. Many photos at once: `colab/depth_job.py` on a GPU.

    python -m editor.depth PHOTO.jpg OUT_depth.png      # 16-bit PNG, larger = nearer (what editor/parallax.py reads)

First use downloads the model (~100 MB) from the Hugging Face hub.
"""
import sys
import numpy as np
import cv2
from PIL import Image

MODEL = 'depth-anything/Depth-Anything-V2-Small-hf'


def depth(photo, out):
    from transformers import pipeline                     # requirements.txt; imported here so the rest stays light
    im = Image.open(photo).convert('RGB')
    d = np.asarray(pipeline('depth-estimation', model=MODEL, device='cpu')(im)['predicted_depth'].squeeze().numpy(), np.float32)
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    cv2.imwrite(out, (cv2.resize(d, im.size, interpolation=cv2.INTER_CUBIC) * 65535).astype(np.uint16))
    return out


if __name__ == '__main__':
    print(depth(sys.argv[1], sys.argv[2]))
