"""Cut 뱅글이 out of the studio backdrop at high resolution.

Inputs per clip
  src.mp4      720px original with the #F4F4F4 studio backdrop
  up_dir/      Real-ESRGAN frames of the same clip (see upscale.py)
  old.webp     the existing 512px transparent loop — used only as a rough "what is subject" hint

The old alpha says roughly where the subject is; the fine alpha around the fur is recomputed
from colour (yellow fibre vs. grey backdrop), and the grey spill is removed from the fringe.

  python3 matte.py <src.mp4 | frames_dir> <up_dir> <old.webp> <out_dir> [--size 1080] [--only 0,60] [--overlay dir] [--part 0/3]
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

WORK = 1440


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def nblur(img, w, s):
    """Normalised blur: average of img over the weight w."""
    den = blur(w, s)
    num = blur(img * w[..., None], s)
    return num / np.maximum(den, 1e-4)[..., None], den


def nblur_lo(img, w, s, f=4):
    """nblur at 1/f resolution — these are smooth fields, so nothing is lost and it is far faster."""
    h, wd = w.shape
    small = (wd // f, h // f)
    wi = cv2.resize(w, small, interpolation=cv2.INTER_AREA)
    im = cv2.resize(img * w[..., None], small, interpolation=cv2.INTER_AREA)
    den = blur(wi, s / f)
    num = blur(im, s / f) / np.maximum(den, 1e-4)[..., None]
    return cv2.resize(num, (wd, h), interpolation=cv2.INTER_LINEAR), cv2.resize(den, (wd, h), interpolation=cv2.INTER_LINEAR)


def ell(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def detail_merge(es, src):
    """ESRGAN gives clean structure; put the source's fine fibre grain back on top."""
    lz = cv2.resize(src, (WORK, WORK), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    es = es.astype(np.float32)
    out = es + 0.75 * (lz - blur(lz, 2.2))
    out = out + 0.25 * (out - blur(out, 1.2))
    return np.clip(out, 0, 255)


def plate(img, far):
    """Clean studio backdrop: a smooth quadratic surface fitted to pixels away from subject and shadow."""
    small = cv2.resize(img, (240, 240), interpolation=cv2.INTER_AREA)
    w = cv2.resize(far, (240, 240), interpolation=cv2.INTER_AREA) > 0.99
    yy, xx = np.mgrid[0:240, 0:240] / 240.0
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1).reshape(-1, 6)
    Y = small.reshape(-1, 3)
    ok = w.ravel()
    for _ in range(4):
        coef, *_ = np.linalg.lstsq(A[ok], Y[ok], rcond=None)
        res = (A @ coef - Y).mean(1)            # positive = darker than the fit = shadow
        ok = w.ravel() & (res < 2.5) & (res > -6)
    yy, xx = np.mgrid[0:WORK, 0:WORK] / float(WORK)
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1)
    return (A @ coef).astype(np.float32)


def yellow(x):
    return (x[..., 1] + x[..., 2]) * 0.5 - x[..., 0]     # BGR: (G+R)/2 - B


def matte(img, hint):
    """img: float BGR 0..255 at WORK size. hint: old alpha 0..1 at WORK size. Returns BGRA float."""
    m0 = (hint > 0.5).astype(np.uint8)
    far = 1 - cv2.dilate(m0, ell(48)).astype(np.float32)
    bg = plate(img, far)
    lum = img.mean(2) / np.maximum(bg.mean(2), 1)
    y_i, y_b = yellow(img), yellow(bg)

    # the old cut-out has pinholes in dark glossy parts (eyes): close every enclosed hole that
    # does not actually show the backdrop
    n, lab, stats, _ = cv2.connectedComponentsWithStats(1 - m0, 4)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if x == 0 or y == 0 or x + w == WORK or y + h == WORK or area > 0.02 * WORK * WORK:
            continue
        sel = lab[y:y + h, x:x + w] == i
        if np.median(lum[y:y + h, x:x + w][sel]) < 0.8 or np.median(np.abs((y_i - y_b)[y:y + h, x:x + w][sel])) > 25:
            hint[y:y + h, x:x + w][sel] = 1
    m0 = (hint > 0.5).astype(np.uint8)

    # loose pieces flying around the body (confetti): the old cut-out is unreliable for them
    # (missing, hollow or a few frames off), so find them here. A shadow only scales the
    # backdrop; anything whose colour cannot be reached that way is an object.
    scale = (img * bg).sum(2) / np.maximum((bg * bg).sum(2), 1)
    res = np.linalg.norm(img - scale[..., None] * bg, axis=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m0, 8)
    body = (lab == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    zone = cv2.dilate(body, ell(12))
    ys = np.where(body.any(1))[0]
    floor_y = ys.max() - 0.16 * (ys.max() - ys.min())
    loose = ((res > 11) & (zone == 0)).astype(np.uint8)
    loose = cv2.morphologyEx(loose, cv2.MORPH_CLOSE, ell(5))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(loose, 8)
    keep = np.zeros(n, bool)
    near = cv2.dilate(body, ell(45))
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        sel = lab[y:y + h, x:x + w] == i
        strong = np.count_nonzero(res[y:y + h, x:x + w][sel] > 24)
        on_floor = cent[i][1] > floor_y and near[y:y + h, x:x + w][sel].any()
        keep[i] = area > 250 and strong > 120 and not on_floor
    loose = keep[lab].astype(np.uint8)
    cs, _ = cv2.findContours(loose, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(loose, cs, -1, 1, -1)                 # solid pieces, no holes
    hint = np.maximum(hint * zone, blur(loose.astype(np.float32), 1.0))
    m0 = (hint > 0.5).astype(np.uint8)

    # the old cut-out kept bits of floor: shadow and yellow bounce light under the feet. They are
    # flat patches, darker than the backdrop, grey or faintly yellow, down at floor level.
    flat = img / np.maximum(lum, 0.3)[..., None] - bg
    warm = flat[..., 2] - flat[..., 1]                     # R - G once shading is divided out
    band = np.arange(WORK, dtype=np.float32)[:, None] > floor_y
    floorish = (band & (m0 > 0) & (lum > 0.22) & (lum < 1.04) & (warm > -14) & (warm < 90)
                & (flat[..., 0] > -110) & (flat[..., 0] < 14))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(floorish.astype(np.uint8), 8)
    junk = np.zeros(n, bool)
    for i in range(1, n):
        junk[i] = stats[i, cv2.CC_STAT_AREA] < 0.07 * WORK * WORK
    junk = cv2.dilate(junk[lab].astype(np.uint8), ell(4))
    hint = hint * (1 - junk)
    m = (hint > 0.5).astype(np.uint8)
    core0 = cv2.erode(m0, ell(13))
    core = cv2.erode(m, ell(13)).astype(np.float32)
    reach = cv2.dilate(m, ell(34)).astype(np.float32)

    # local foreground colour from the solid, clearly coloured interior
    solid = cv2.erode(m, ell(5)).astype(np.float32)
    fg, fden = nblur_lo(img, solid, 14)
    fg_wide, _ = nblur_lo(img, solid, 60, 8)
    fg = np.where((fden > 0.02)[..., None], fg, fg_wide)

    # fur alpha: how yellow the pixel is between backdrop (neutral) and local fur colour.
    # Shadows are neutral, so they drop out by themselves.
    dy = yellow(fg) - y_b
    a_col = np.clip((y_i - y_b) / np.maximum(dy, 1.0), 0, 1)
    a_col = np.clip((a_col - 0.16) / 0.70, 0, 1)
    # floor lit by yellow bounce light is faintly yellow too, but far darker than a fur wisp of
    # that strength would be: that is shadow, not fur
    excess = (1 - lum) - (0.30 * a_col + 0.03)
    a_col = a_col * (1 - np.clip(excess / 0.07, 0, 1) * np.clip((0.5 - a_col) / 0.2, 0, 1))

    # at floor level the same goes for anything in shadow: only clearly yellow pixels count as fur
    rows = np.arange(WORK, dtype=np.float32)[:, None]
    low = (rows > floor_y) & (lum < 0.97)
    a_col = np.where(low, np.clip((a_col - 0.5) / 0.4, 0, 1), a_col)

    # where the local foreground is not yellow (cup, laptop, phone) keep the hint's edge
    conf = np.clip((dy - 40) / 50, 0, 1)
    a_hint = np.clip(blur(hint.astype(np.float32), 2.0), 0, 1)
    a = (conf * a_col + (1 - conf) * a_hint) * blur(reach, 3)

    # solid interior: anything enclosed by the subject is opaque (eyes, mouth, steam over fur)
    shadowish = (np.abs(y_i - y_b) < 14) & (lum > 0.45) & (lum < 0.985) & (conf > 0.5)
    a = np.maximum(a, core * (~shadowish))
    opaque = (a > 0.5).astype(np.uint8)
    ff = np.zeros((WORK + 2, WORK + 2), np.uint8)
    outside = (1 - opaque).copy()
    cv2.floodFill(outside, ff, (0, 0), 2)
    reached = cv2.dilate((outside == 2).astype(np.uint8), ell(3))
    a = np.where((core0 > 0) & (reached == 0), 1.0, a)
    a = np.where(a < 0.03, 0, a)

    # at floor level nothing is thinner than a foot: thin leftovers there are shadow outlines
    opened = cv2.dilate(cv2.erode(a, ell(7)), ell(9))
    a = np.where(rows > floor_y, np.clip((np.minimum(a, opened) - 0.3) / 0.7, 0, 1), a)

    # drop specks that are not attached to anything solid
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.08).astype(np.uint8), 8)
    strong = np.bincount(lab.ravel(), weights=(a > 0.9).ravel(), minlength=n)
    keep = (stats[:, cv2.CC_STAT_AREA] > 80) & (strong >= 30)
    keep[0] = False
    a = a * keep[lab]

    # loose pieces are plain solid shapes: none of the fur and floor rules above apply to them
    a = np.maximum(a, np.clip(blur(loose.astype(np.float32), 1.2) * 1.3 - 0.15, 0, 1))

    # contact shadow as its own soft black layer, measured from the backdrop darkening
    meas = ((a < 0.02) & (cv2.dilate(loose, ell(7)) == 0)).astype(np.float32)
    s_raw = np.clip(1 - lum - 0.02, 0, 0.75) * meas
    sden = blur(meas, 5)
    sh = blur(s_raw, 5) / np.maximum(sden, 1e-4) * np.clip(sden * 4, 0, 1)
    near = blur(cv2.dilate(m, ell(150)).astype(np.float32), 40)
    sh = np.where(sh < 0.012, 0, sh) * near

    # remove grey spill from the fringe: recover the true fibre colour
    af = a[..., None]
    back = bg * (1 - sh[..., None])
    unmix = (img - (1 - af) * back) / np.maximum(af, 0.05)
    t = np.clip((af - 0.15) / 0.5, 0, 1)
    col = np.where(af >= 0.999, img, t * unmix + (1 - t) * fg)
    # the source has a pale bloom around the fur; on a dark slide that reads as a white halo.
    # Keep the fringe no paler than the fur it belongs to.
    depth = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
    rim = np.clip(1 - (depth - 2) / 9, 0, 1)[..., None]
    wf = np.maximum(np.clip((0.97 - af) / 0.25, 0, 1), rim) * np.clip(conf * 2, 0, 1)[..., None]
    wf = wf * (cv2.dilate(loose, ell(6)) == 0)[..., None]
    deep, dden = nblur_lo(img, cv2.erode(m, ell(21)).astype(np.float32), 40, 8)   # fur colour well inside
    deep = np.where((dden > 0.02)[..., None], deep, fg)
    lim = np.minimum(fg, deep) + np.array([10, 8, 6], np.float32)
    col = col + (np.minimum(col, lim) - col) * wf
    col = np.clip(col, 0, 255)

    # subject over shadow
    total = a + (1 - a) * sh
    col = col * (a / np.maximum(total, 1e-4))[..., None]
    col = np.where((total > 0)[..., None], col, fg)
    return np.dstack([col, total * 255])


def resize_rgba(x, size):
    a = x[..., 3:4] / 255
    pm = cv2.resize(x[..., :3] * a, (size, size), interpolation=cv2.INTER_AREA)
    al = cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    flat = cv2.resize(x[..., :3], (size, size), interpolation=cv2.INTER_AREA)
    col = np.where(al[..., None] > 0.004, pm / np.maximum(al[..., None], 0.004), flat)
    return np.dstack([np.clip(col, 0, 255), al * 255]).round().astype(np.uint8)


def frames(src):
    if os.path.isdir(src):
        for name in sorted(os.listdir(src)):
            if name.endswith('.png'):
                yield cv2.imread(os.path.join(src, name))
        return
    cap = cv2.VideoCapture(src)
    while True:
        ok, frame = cap.read()
        if not ok:
            return
        yield frame


def hint_frames(src, old, n=96):
    """Old-webp frame to use as hint for each source frame.

    Three of the old loops were assembled with their frames out of order, so the n-th webp frame
    is not always the n-th source frame: match them by content."""
    small = np.stack([cv2.resize(f, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) for f in frames(src)])
    webp = Image.open(old)
    err = np.zeros((webp.n_frames, len(small)), np.float32)
    for j in range(webp.n_frames):
        webp.seek(j)
        w = np.asarray(webp.convert('RGBA').resize((n, n), Image.BOX)).astype(np.float32)
        a = (w[..., 3:4] > 250).astype(np.float32)
        err[j] = (np.abs(small - w[None, ..., 2::-1]) * a[None]).sum((1, 2, 3)) / max(a.sum(), 1)
    return err.argmin(0)


def main():
    src, up_dir, old, out = sys.argv[1:5]
    opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    size = int(opt('--size', 1080))
    only = opt('--only', '')
    only = {int(x) for x in only.split(',')} if only else None
    draft = '--draft' in sys.argv
    part, parts = (int(v) for v in opt('--part', '0/1').split('/'))     # split the work over processes
    os.makedirs(out, exist_ok=True)
    overlay = opt('--overlay', '')
    webp = Image.open(old)
    which = hint_frames(src, old)
    for idx, frame in enumerate(frames(src)):
        path = os.path.join(out, f'{idx:04d}.png')
        up = os.path.join(up_dir, f'{idx:04d}.png')
        if idx % parts != part or (only is not None and idx not in only) or os.path.exists(path) or not (draft or os.path.exists(up)):
            continue
        webp.seek(int(which[idx]))
        hint = np.asarray(webp.convert('RGBA'))[..., 3].astype(np.float32) / 255
        hint = cv2.resize(hint, (WORK, WORK), interpolation=cv2.INTER_CUBIC)
        es = cv2.imread(up) if os.path.exists(up) else cv2.resize(frame, (WORK, WORK), interpolation=cv2.INTER_CUBIC)
        img = detail_merge(es, frame)
        if overlay:                          # pre-warped BGRA layer (e.g. the replacement phone)
            ov = cv2.imread(os.path.join(overlay, f'{idx:04d}.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
            oa = ov[..., 3:4] / 255
            img = img * (1 - oa) + ov[..., :3] * oa
        rgba = resize_rgba(matte(img, hint), size)
        cv2.imwrite(path + '.tmp.png', rgba)
        os.replace(path + '.tmp.png', path)
        print(os.path.basename(out), idx, flush=True)


if __name__ == '__main__':
    main()
