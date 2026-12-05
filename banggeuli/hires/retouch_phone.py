"""Retouch the "phone" loop.

  paw      close the gap between the pointing finger and the fist, so the arm ends in one
           stubby mitten instead of a split hand (done on the 720px source, before upscaling)
  overlay  render the replacement phone front, warped onto the tracked phone, as a 1440px layer
           that matte.py composites before cutting out (--overlay)

Both use masks.npz: per-frame SAM2 masks, shape (frames, 2, 720, 720) = [phone, pointing arm].

  python3 retouch_phone.py paw     <frames_dir> <masks.npz> <out_dir>
  python3 retouch_phone.py overlay <frames_dir> <masks.npz> <out_dir>
"""
import os
import sys

import cv2
import numpy as np

import phone_design as PD


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def ell(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def load(frames_dir):
    names = sorted(n for n in os.listdir(frames_dir) if n.endswith('.png'))
    return [cv2.imread(os.path.join(frames_dir, n)) for n in names]


# ------------------------------------------------------------------ paw
def poly_basis(x, y):
    return np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1)


def fix_paw(img, arm):
    """img uint8 BGR 720, arm uint8 mask. Returns retouched uint8 image."""
    f = img.astype(np.float32)
    h, w = arm.shape
    cs, _ = cv2.findContours(arm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    arm = np.zeros_like(arm)
    cv2.drawContours(arm, [c], -1, 1, -1)
    hull = np.zeros_like(arm)
    cv2.fillConvexPoly(hull, cv2.convexHull(c), 1)
    x0, _, bw, _ = cv2.boundingRect(c)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # the hand is the left end of the arm; fade the retouch out towards the forearm
    wx = np.clip((x0 + 0.52 * bw - xx) / (0.14 * bw), 0, 1)
    notch = ((hull > 0) & (arm == 0)).astype(np.float32) * (xx < x0 + 0.45 * bw)

    # smooth shading of the hand: quadratic surface through its own felt colours,
    # refitted while rejecting the dark crease between finger and fist
    inner = (cv2.erode(arm, ell(3)) > 0) & (xx < x0 + 0.62 * bw)
    u, v = (xx - x0) / bw, (yy - yy[inner].mean()) / bw
    A = poly_basis(u[inner], v[inner])
    Y = f[inner]
    ok = np.ones(len(Y), bool)
    for _ in range(4):
        coef, *_ = np.linalg.lstsq(A[ok], Y[ok], rcond=None)
        res = (A @ coef - Y).mean(1)
        ok = res < 5
    guide = poly_basis(u, v) @ coef
    # local felt colour: average of nearby hand pixels that are not crease, extended into the gap
    wgt = ((cv2.erode(arm, ell(2)) > 0) & ((guide - f).mean(2) < 5)).astype(np.float32)
    den = blur(wgt, 9)
    shade = blur(f * wgt[..., None], 9) / np.maximum(den, 1e-3)[..., None]
    shade = np.where((den > 0.01)[..., None], shade, guide)

    # soft roundness towards the new outline
    dist = cv2.distanceTransform(hull, cv2.DIST_L2, 5)
    shade = shade * (1 - 0.14 * np.exp(-dist / 5.0))[..., None]

    # inside the old hand: lift only what is darker than the smooth shading (the crease)
    deficit = (shade - f).mean(2)
    zone = (hull > 0) & ((arm > 0) | (cv2.dilate(notch.astype(np.uint8), ell(4)) > 0))
    lift = np.clip((deficit - 3) / 9, 0, 1) * zone * wx
    lift = blur(lift.astype(np.float32), 1.2)
    out = f + (shade - f) * lift[..., None]

    # in the gap: felt shading plus real felt grain borrowed from the forearm
    grain = f - blur(f, 3.2)
    shift = int(0.30 * bw)
    grain = np.roll(grain, -shift, axis=1)
    fill_a = np.clip(blur(notch, 1.3) * 1.6 - 0.25, 0, 1) * (hull > 0)
    fill_a = np.maximum(fill_a, notch * (dist > 1.5))
    out = out * (1 - fill_a[..., None]) + np.clip(shade + grain, 0, 255) * fill_a[..., None]

    # even out the whole hand tip: keep its large shading and fine felt grain, drop the
    # mid-scale edges that still drew the outline of a separate finger
    hf = hull.astype(np.float32)
    smooth = blur(out * hf[..., None], 6.5) / np.maximum(blur(hf, 6.5), 1e-3)[..., None]
    smooth = smooth * (1 - 0.16 * np.exp(-dist / 4.5))[..., None]
    even = smooth + 0.85 * (out - blur(out, 2.2))
    tip = np.clip((x0 + 0.40 * bw - xx) / (0.12 * bw), 0, 1) * np.clip(blur(hf, 1.0) * 2 - 1, 0, 1) * 0.9
    out = out + (even - out) * tip[..., None]

    # faint contact shadow on the body just outside the new edge
    edge = cv2.dilate(notch.astype(np.uint8), ell(7)).astype(np.float32) * (hull == 0)
    edge = blur(edge, 3.0) * (hull == 0)
    out = out * (1 - 0.10 * edge)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def cmd_paw(frames_dir, masks, out):
    os.makedirs(out, exist_ok=True)
    m = np.load(masks)['m']
    for i, img in enumerate(load(frames_dir)):
        cv2.imwrite(os.path.join(out, f'{i:04d}.png'), fix_paw(img, m[i, 1]))


# ------------------------------------------------------------------ phone
def fit_line(pts):
    vx, vy, x, y = cv2.fitLine(pts.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
    return np.array([x, y]), np.array([vx, vy])


def intersect(l1, l2):
    (p, d), (q, e) = l1, l2
    t = np.linalg.solve(np.stack([d, -e], 1), q - p)
    return p + d * t[0]


def screen_quad(img, phone):
    """Corners (tl, tr, br, bl) of the lit screen inside the phone mask, from its visible straight edges."""
    f = img.astype(np.float32)
    bright = (f.max(2) > 125) & (phone > 0)
    bright = cv2.morphologyEx(bright.astype(np.uint8), cv2.MORPH_OPEN, ell(2))
    cs, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
    if rw > rh:
        rw, rh, ang = rh, rw, ang + 90
    a = np.deg2rad(ang)
    ex, ey = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])   # short axis, long axis
    if ey[1] < 0:
        ey = -ey
    if ex[0] < 0:
        ex = -ex
    rel = c - [cx, cy]
    px, py = rel @ ex, rel @ ey
    # keep only contour points that border the dark bezel (true screen edge), not the hand covering it
    dark = ((f.max(2) < 110) & (phone > 0)).astype(np.uint8)
    near_bezel = cv2.dilate(dark, ell(4))[c[:, 1].astype(int), c[:, 0].astype(int)] > 0
    sides = {}
    for name, sel in (('l', (px < -0.42 * rw) & (np.abs(py) < 0.36 * rh)), ('r', (px > 0.42 * rw) & (np.abs(py) < 0.36 * rh)),
                      ('t', (py < -0.44 * rh) & (np.abs(px) < 0.30 * rw)), ('b', (py > 0.44 * rh) & (np.abs(px) < 0.30 * rw))):
        pts = c[sel & near_bezel]
        sides[name] = fit_line(pts) if len(pts) >= 12 else None
    # a side hidden by the hand: take it parallel to the opposite one, at the rectangle's width
    for a_, b_, axis, size in (('l', 'r', ex, rw), ('r', 'l', ex, rw), ('t', 'b', ey, rh), ('b', 't', ey, rh)):
        if sides[a_] is None:
            p, d = sides[b_]
            sign = -1 if a_ in 'lt' else 1
            sides[a_] = (p + sign * axis * size, d)
    q = [intersect(sides['t'], sides['l']), intersect(sides['t'], sides['r']),
         intersect(sides['b'], sides['r']), intersect(sides['b'], sides['l'])]
    return np.array(q, np.float32)


def smooth_loop(q, k=2):
    """Circular moving average over the loop to steady the corners."""
    acc = np.zeros_like(q)
    wsum = 0
    for d in range(-k, k + 1):
        wt = k + 1 - abs(d)
        acc += np.roll(q, d, axis=0) * wt
        wsum += wt
    return acc / wsum


def cmd_overlay(frames_dir, masks, out, size=1440):
    os.makedirs(out, exist_ok=True)
    m = np.load(masks)['m']
    frames = load(frames_dir)
    quads = smooth_loop(np.stack([screen_quad(f, m[i, 0]) for i, f in enumerate(frames)]))
    design = cv2.cvtColor(np.asarray(PD.render()), cv2.COLOR_RGBA2BGRA).astype(np.float32)
    p = PD.PAD
    src = np.array([[p, p], [p + PD.SW, p], [p + PD.SW, p + PD.SH], [p, p + PD.SH]], np.float32)
    k = size / frames[0].shape[0]
    for i, f in enumerate(frames):
        H = cv2.getPerspectiveTransform(src, quads[i] * k)
        layer = cv2.warpPerspective(design, H, (size, size), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        layer[..., :3] = blur(layer[..., :3], 0.6)
        # the hand stays in front: only draw where the tracked phone is actually visible
        vis = cv2.resize(m[i, 0].astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)
        vis = np.clip(blur(vis, 1.5) * 1.25 - 0.125, 0, 1)
        fur = cv2.resize(f, (size, size), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        yellow = (fur[..., 1] + fur[..., 2]) * 0.5 - fur[..., 0]
        vis = vis * (1 - np.clip((yellow - 95) / 40, 0, 1) * (cv2.erode((vis > 0.9).astype(np.uint8), ell(9)) == 0))
        layer[..., 3] = layer[..., 3] * vis
        cv2.imwrite(os.path.join(out, f'{i:04d}.png'), np.clip(layer, 0, 255).astype(np.uint8))
    np.save(os.path.join(out, 'quads.npy'), quads)


if __name__ == '__main__':
    cmd, frames_dir, masks, out = sys.argv[1:5]
    (cmd_paw if cmd == 'paw' else cmd_overlay)(frames_dir, masks, out)
