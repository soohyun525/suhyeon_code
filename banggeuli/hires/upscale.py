"""Upscale video frames with Real-ESRGAN (realesr-general-x4v3, SRVGG compact) on CPU.

  python3 upscale.py <weights.pth> <in.mp4 | frames_dir> <out_dir> [--size 1440] [--crop x0,y0,x1,y1]
--crop limits the network to the subject's box (source pixels); the rest is plain Lanczos.
Frames are written as PNG; frames that already exist are skipped, so it can resume.
"""
import os
import subprocess
import sys

import cv2
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


class SRVGG(nn.Module):
    def __init__(self, feat=64, convs=32, scale=4):
        super().__init__()
        self.scale = scale
        body = [nn.Conv2d(3, feat, 3, 1, 1), nn.PReLU(feat)]
        for _ in range(convs):
            body += [nn.Conv2d(feat, feat, 3, 1, 1), nn.PReLU(feat)]
        body.append(nn.Conv2d(feat, 3 * scale * scale, 3, 1, 1))
        self.body = nn.ModuleList(body)

    def forward(self, x):
        y = x
        for layer in self.body:
            y = layer(y)
        return F.pixel_shuffle(y, self.scale) + F.interpolate(x, scale_factor=self.scale, mode='nearest')


def frames(src):
    """Yield BGR frames from a video file or from a directory of numbered PNGs."""
    if os.path.isdir(src):
        for name in sorted(os.listdir(src)):
            if name.endswith('.png'):
                yield cv2.imread(os.path.join(src, name))
        return
    cap = cv2.VideoCapture(src)
    while True:
        ok, bgr = cap.read()
        if not ok:
            return
        yield bgr


def main():
    weights, src, out = sys.argv[1:4]
    size = int(sys.argv[sys.argv.index('--size') + 1]) if '--size' in sys.argv else 1440
    crop = [int(v) for v in sys.argv[sys.argv.index('--crop') + 1].split(',')] if '--crop' in sys.argv else None
    os.makedirs(out, exist_ok=True)
    net = SRVGG()
    net.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True)['params'])
    net.eval().to(memory_format=torch.channels_last)
    i = 0
    for bgr in frames(src):
        path = os.path.join(out, f'{i:04d}.png')
        i += 1
        if os.path.exists(path):
            continue
        h, w = bgr.shape[:2]
        x0, y0, x1, y1 = crop or (0, 0, w, h)
        x = torch.from_numpy(bgr[y0:y1, x0:x1, ::-1].copy()).permute(2, 0, 1).float().div(255)[None]
        with torch.inference_mode():
            y = net(x.contiguous(memory_format=torch.channels_last)).clamp(0, 1)[0].permute(1, 2, 0).mul(255).round().byte().numpy()
        k = size / w
        y = cv2.resize(y[:, :, ::-1], (round((x1 - x0) * k), round((y1 - y0) * k)), interpolation=cv2.INTER_AREA)
        if crop:
            full = cv2.resize(bgr, (size, size), interpolation=cv2.INTER_LANCZOS4)
            full[round(y0 * k):round(y0 * k) + y.shape[0], round(x0 * k):round(x0 * k) + y.shape[1]] = y
            y = full
        cv2.imwrite(path + '.tmp.png', y)
        os.replace(path + '.tmp.png', path)
        print(os.path.basename(src), i, flush=True)


if __name__ == '__main__':
    main()
