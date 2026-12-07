"""Upscale still images with Real-ESRGAN (same network as upscale.py), keeping the source's fine grain.

  python3 upscale_image.py <weights.pth> <out_dir> <scale> <image> [image ...]
scale is the final factor (e.g. 3 turns 1280x720 into 3840x2160); the network always runs at 4x.
"""
import os
import sys

import cv2
import numpy as np
import torch

from upscale import SRVGG


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def upscale(net, bgr, scale, tile=480, pad=16):
    h, w = bgr.shape[:2]
    big = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, tile):                      # tiles keep memory flat on large stills
        for x in range(0, w, tile):
            y0, x0, y1, x1 = max(y - pad, 0), max(x - pad, 0), min(y + tile + pad, h), min(x + tile + pad, w)
            t = torch.from_numpy(bgr[y0:y1, x0:x1, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
            with torch.no_grad():
                o = net(t.to(memory_format=torch.channels_last))[0].permute(1, 2, 0).numpy()[..., ::-1]
            ty, tx = min(y + tile, h), min(x + tile, w)
            big[y * 4:ty * 4, x * 4:tx * 4] = o[(y - y0) * 4:(ty - y0) * 4, (x - x0) * 4:(tx - x0) * 4] * 255
    size = (round(w * scale), round(h * scale))
    es = cv2.resize(big, size, interpolation=cv2.INTER_AREA)
    lz = cv2.resize(bgr, size, interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    out = es + 0.6 * (lz - blur(lz, 0.75 * scale))   # the network smooths fur; put the real fibre grain back
    return np.clip(out, 0, 255).round().astype(np.uint8)


def main():
    weights, out_dir, scale = sys.argv[1], sys.argv[2], float(sys.argv[3])
    os.makedirs(out_dir, exist_ok=True)
    net = SRVGG()
    net.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True)['params'])
    net.eval().to(memory_format=torch.channels_last)
    for path in sys.argv[4:]:
        img = cv2.imread(path)
        res = upscale(net, img, scale)
        name = os.path.splitext(os.path.basename(path))[0] + '.png'
        cv2.imwrite(os.path.join(out_dir, name), res)
        print(name, img.shape[1::-1], '->', res.shape[1::-1], flush=True)


if __name__ == '__main__':
    main()
