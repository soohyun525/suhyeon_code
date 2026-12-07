"""Give the phone in the "unsubscribe" still a real camera module (iPhone-style back).

The phone is seen from behind at a steep angle. The old two bare lenses are painted out and a
raised pill-shaped camera bump with two lenses, a flash and a mic hole is drawn on the phone's
back plane and projected into the picture, with side walls so it reads as raised.

  python3 phone_back.py <in_4k.png> <out.png>
Coordinates are for the 3840x2160 upscale of that image.
"""
import sys

import cv2
import numpy as np

PX = 20                                   # drawing resolution, px per mm
BACK_MM = (71.6, 147.6)                   # width, height of the back
QUAD = np.float32([[3022, 770], [3190, 845], [2933, 1765], [2765, 1695]])     # back corners: tl, tr, br, bl
ROI = (2850, 700, 3300, 1260)             # x0, y0, x1, y1 around the camera area
OLD_LENSES = [((3037, 835), (40, 56), 12), ((3020, 942), (44, 60), 14)]       # centre, half-axes, tilt
LIGHT = np.array([-0.78, -0.62])          # key light direction on the back plane (from the visible edge, above)
RISE = np.array([0.913, 0.408])           # image direction in which raised parts shift (the plane's normal)
BUMP_H, LENS_H = 6.0, 13.0                # image px the bump top / lens tops stand off the back


def blur(a, sx, sy=None):
    return cv2.GaussianBlur(a, (0, 0), sx, sigmaY=sy or sx)


def grid():
    w, h = round(BACK_MM[0] * PX), round(BACK_MM[1] * PX)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / PX, y / PX                 # mm


def cover(sdf):
    """Antialiased coverage from a signed distance in mm (negative inside)."""
    return np.clip(0.5 - sdf * PX, 0, 1)


def facing(sdf):
    """How much the shape's edge faces the light: -1..1."""
    gy, gx = np.gradient(sdf)
    n = np.sqrt(gx * gx + gy * gy) + 1e-6
    return (gx * LIGHT[0] + gy * LIGHT[1]) / n


def layer(color, alpha):
    return np.dstack([color * alpha[..., None], alpha]).astype(np.float32)      # premultiplied BGRA


def draw():
    x, y = grid()
    # camera bump: vertical pill
    cx, cy, hw, hh = 17.5, 21.8, 8.6, 17.3
    qx, qy = np.abs(x - cx), np.maximum(np.abs(y - cy) - (hh - hw), 0)
    pill = np.sqrt(qx * qx + qy * qy) - hw
    lit = facing(pill)
    chamfer = np.clip(1 + pill / 0.9, 0, 1) * (pill < 0)                        # 0 inside .. 1 at the edge
    col = np.full(x.shape + (3,), 1.0, np.float32) * np.array([30, 29, 28], np.float32)
    col += (chamfer * (95 * np.clip(lit, 0, 1) ** 1.5 - 14 * np.clip(-lit, 0, 1)))[..., None]
    bump = layer(col, cover(pill))

    # flash and mic sit flush on the back glass, beside the bump
    fx, fy = 33.5, 13.2
    fr = np.sqrt((x - fx) ** 2 + (y - fy) ** 2)
    fcol = np.where((fr < 2.2)[..., None], np.array([118, 150, 168], np.float32) * (1 - 0.25 * (fr / 2.2))[..., None],
                    np.array([52, 52, 54], np.float32))
    flush = layer(fcol, cover(fr - 2.9))
    mic = np.sqrt((x - fx) ** 2 + (y - 23.0) ** 2)
    flush = flush * (1 - cover(mic - 0.75))[..., None] + layer(np.full(x.shape + (3,), 4.0, np.float32), cover(mic - 0.75))

    # two lenses
    lens_a = np.zeros(x.shape, np.float32)
    lens_c = np.zeros(x.shape + (3,), np.float32)
    for ly in (13.2, 30.4):
        dx, dy = x - cx, y - ly
        r = np.sqrt(dx * dx + dy * dy)
        ring = facing(r)
        c = np.zeros(x.shape + (3,), np.float32) + np.array([9, 9, 10], np.float32)                 # black glass
        bezel = (r > 5.9)
        c = np.where(bezel[..., None], (40 + 135 * np.clip(ring, 0, 1) ** 2 + 30 * np.clip(-ring, 0, 1))[..., None]
                     * np.array([0.97, 0.98, 1.0], np.float32), c)
        c = np.where(((r > 3.9) & (r < 4.35))[..., None], np.array([44, 43, 46], np.float32), c)   # barrel ring
        inner = r < 3.9
        coat = (np.exp(-((dx - 0.9) ** 2 + (dy - 1.1) ** 2) / 2.4)[..., None] * np.array([92, 44, 40], np.float32)
                + np.exp(-((dx + 1.3) ** 2 + (dy + 0.5) ** 2) / 1.1)[..., None] * np.array([26, 52, 22], np.float32))
        c = np.where(inner[..., None], np.array([6, 6, 9], np.float32) + coat * np.clip(1 - r / 3.9, 0, 1)[..., None] ** 0.5, c)
        spec = (210 * np.exp(-((dx + 2.3) ** 2 + (dy + 2.7) ** 2) / 0.5) + 70 * np.exp(-((dx - 1.7) ** 2 + (dy - 2.2) ** 2) / 0.16))
        c = c + (spec * (r < 5.9))[..., None]
        a = cover(r - 6.9)
        lens_c = lens_c * (1 - a[..., None]) + c * a[..., None]
        lens_a = np.maximum(lens_a, a)
    lens = layer(lens_c, lens_a)
    return flush, bump, lens


def project(lay, H, size):
    """Rectified layer -> picture. Pre-filtered because the plane is seen steeply foreshortened."""
    return cv2.warpPerspective(blur(lay, 3.2, 1.3), H, size, flags=cv2.INTER_LINEAR)


def shift(img, d):
    M = np.float32([[1, 0, d[0]], [0, 1, d[1]]])
    return cv2.warpAffine(img, M, img.shape[1::-1], flags=cv2.INTER_LINEAR)


def over(base, lay):
    return base * (1 - lay[..., 3:4]) + lay[..., :3]


def extrude(lay, h0, h1, wall):
    """Side wall of a raised shape: its outline swept from height h0 to h1."""
    a = np.zeros(lay.shape[:2], np.float32)
    for t in np.arange(h0, h1 + 0.01, 0.5):
        a = np.maximum(a, shift(lay[..., 3], RISE * t))
    return layer(np.zeros(lay.shape[:2] + (3,), np.float32) + np.array(wall, np.float32), a)


def main():
    src, out = sys.argv[1:3]
    full = cv2.imread(src)
    x0, y0, x1, y1 = ROI
    img = full[y0:y1, x0:x1].astype(np.float32)
    orig = img.copy()

    # paint out the old lenses with the surrounding back colour
    old = np.zeros(img.shape[:2], np.uint8)
    for (cx, cy), (ax, ay), ang in OLD_LENSES:
        cv2.ellipse(old, (cx - x0, cy - y0), (ax + 10, ay + 10), ang, 0, 360, 255, -1)
    img = cv2.inpaint(img.astype(np.uint8), old, 9, cv2.INPAINT_TELEA).astype(np.float32)
    soft = blur(old.astype(np.float32) / 255, 4)[..., None]
    img = img * (1 - soft) + blur(img, 6) * soft

    w, h = round(BACK_MM[0] * PX), round(BACK_MM[1] * PX)
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), QUAD - np.float32([x0, y0]))
    size = (x1 - x0, y1 - y0)
    flush, bump, lens = (project(l, H, size) for l in draw())

    img = over(img, flush)
    shadow = blur(shift(bump[..., 3], RISE * (BUMP_H + 9)), 5) * (1 - shift(bump[..., 3], RISE * BUMP_H))
    img = img * (1 - 0.55 * shadow[..., None])
    img = over(img, extrude(bump, 0, BUMP_H, (44, 43, 42)))
    img = over(img, shift(bump, RISE * BUMP_H))
    img = over(img, extrude(lens, BUMP_H, LENS_H, (64, 63, 61)))
    img = over(img, shift(lens, RISE * LENS_H))

    # sit it in the photo: same softness and grain as the rest, hand fur stays in front
    changed = np.clip(blur((np.abs(img - orig).sum(2) > 2).astype(np.float32), 3) * 2, 0, 1)[..., None]
    img = img * (1 - changed) + blur(img, 0.8) * changed
    img += np.random.default_rng(3).normal(0, 1.4, img.shape[:2])[..., None].astype(np.float32) * changed
    yellow = (orig[..., 1] + orig[..., 2]) * 0.5 - orig[..., 0]
    fur = np.clip((yellow - 28) / 36, 0, 1)[..., None]
    img = img * (1 - fur) + orig * fur

    full[y0:y1, x0:x1] = np.clip(img, 0, 255).round().astype(np.uint8)
    cv2.imwrite(out, full)


if __name__ == '__main__':
    main()
