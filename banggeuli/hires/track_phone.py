"""Track the phone and the pointing arm through the "phone" loop with SAM 2.

Writes masks.npz: m[frame, 0] = phone, m[frame, 1] = arm, at the 720px source size.
The click points are in source pixels on the first frame.

  python3 track_phone.py <src.mp4> <masks.npz>
"""
import sys

import numpy as np
from ultralytics.models.sam import SAM2VideoPredictor

PHONE = [[250, 400], [285, 480], [262, 440]]
ARM = [[355, 400], [420, 450], [480, 440]]

src, out = sys.argv[1:3]
predictor = SAM2VideoPredictor(overrides=dict(conf=0.25, task='segment', mode='predict', imgsz=1024,
                                              model='sam2.1_s.pt', device='cpu', verbose=False, save=False))
masks = []
for r in predictor(source=src, points=[PHONE, ARM], labels=[[1, 1, 1], [1, 1, 1]], stream=True):
    masks.append(r.masks.data.cpu().numpy().astype(np.uint8) if r.masks is not None else np.zeros((2, 720, 720), np.uint8))
np.savez_compressed(out, m=np.stack(masks))
