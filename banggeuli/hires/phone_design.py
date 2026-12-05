"""Front face of the replacement phone (iPhone 18 Pro style: thin even bezel, narrow Dynamic Island).

Drawn from scratch so it stays sharp at any size. No text on screen.
  python3 phone_design.py out.png
Layout constants are imported by retouch_phone.py to place the screen onto the tracked quad.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 3                      # supersampling
SW, SH = 560, 1216          # screen
BEZEL, FRAME = 11, 6
PAD = BEZEL + FRAME
W, H = SW + 2 * PAD, SH + 2 * PAD
R_SCREEN = 66


def wallpaper(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    sky = np.array([104, 168, 240], np.float32)
    lilac = np.array([150, 120, 232], np.float32)
    peach = np.array([255, 170, 150], np.float32)
    deep = np.array([58, 70, 190], np.float32)
    # two soft diagonal waves, like light through a curtain
    t1 = 0.5 + 0.5 * np.sin(3.0 * (v * 1.15 - u * 0.55) + 0.4 + 0.6 * np.sin(2.2 * u + 1.0))
    t2 = 0.5 + 0.5 * np.sin(4.2 * (v * 0.9 + u * 0.35) - 1.3)
    t1, t2 = t1[..., None], t2[..., None]
    img = sky * (1 - t1) + peach * t1
    img = img * (1 - 0.55 * t2) + lilac * (0.55 * t2)
    k = np.clip((v - 0.62) / 0.38, 0, 1)[..., None] ** 1.5
    img = img * (1 - 0.6 * k) + deep * (0.6 * k)
    return np.clip(img, 0, 255).astype(np.uint8)


def render():
    w, h = W * SS, H * SS
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rr = lambda box, r, fill: d.rounded_rectangle([c * SS for c in box], r * SS, fill=fill)
    rr((0, 0, W, H), R_SCREEN + PAD, (176, 172, 166, 255))                       # titanium frame
    rr((1.5, 1.5, W - 1.5, H - 1.5), R_SCREEN + PAD - 1.5, (212, 208, 202, 255)) # its lit face
    rr((FRAME, FRAME, W - FRAME, H - FRAME), R_SCREEN + BEZEL, (6, 6, 8, 255))   # black bezel
    wp = Image.fromarray(wallpaper(SW * SS, SH * SS)).convert('RGBA')
    m = Image.new('L', wp.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, wp.size[0], wp.size[1]], R_SCREEN * SS, fill=255)
    im.paste(wp, (PAD * SS, PAD * SS), m)
    d = ImageDraw.Draw(im)
    # Dynamic Island: narrow pill, about a fifth of the screen width
    iw, ih, top = 112, 40, 24
    cx = W / 2
    rr((cx - iw / 2, PAD + top, cx + iw / 2, PAD + top + ih), ih / 2, (0, 0, 0, 255))
    lx, ly = cx + iw / 2 - 20, PAD + top + ih / 2
    d.ellipse([(lx - 7) * SS, (ly - 7) * SS, (lx + 7) * SS, (ly + 7) * SS], fill=(14, 16, 30, 255))
    d.ellipse([(lx - 3) * SS, (ly - 3) * SS, (lx + 3) * SS, (ly + 3) * SS], fill=(34, 40, 70, 255))
    # home indicator
    rr((cx - 74, H - PAD - 16, cx + 74, H - PAD - 10), 3, (255, 255, 255, 235))
    im = im.resize((W, H), Image.LANCZOS)
    # glass sheen: a soft diagonal highlight over the screen
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sheen = np.clip(1 - np.abs((xx / W) * 0.9 + (yy / H) * 0.5 - 0.42) / 0.30, 0, 1) ** 2 * 15
    a = np.asarray(im).astype(np.float32)
    msk = Image.new('L', (W, H), 0)
    ImageDraw.Draw(msk).rounded_rectangle([FRAME, FRAME, W - FRAME, H - FRAME], R_SCREEN + BEZEL, fill=255)
    a[..., :3] = np.clip(a[..., :3] + sheen[..., None] * (np.asarray(msk)[..., None] / 255.0), 0, 255)
    return Image.fromarray(a.astype(np.uint8))


if __name__ == '__main__':
    render().save(sys.argv[1])
