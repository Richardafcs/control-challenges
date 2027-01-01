"""Selective diffusion for the lamps and graduated exposure on tracking shots.

The lamp bars extend across many pixels in the close shots. On fast dollies,
they can alternate between bright and dark much faster than the subject.
Use a matte from the actual camera path, posed arms and gate. In the long
pullback, use the two edges of the frame. Work only with this exposure.
No temporal averaging, retiming or synthetic ball imagery is involved.
"""

from functools import lru_cache

import cv2
import numpy as np

from cinema import optics, telltales, air
from cinema.shoot import ready, roll, shutter_intervals
from cinema.studio import I


@lru_cache(1)
def cabinet(with_decals):
    return ready("room", threads=1, printed=with_decals)


def lamp_matte(cam, w, h, track, t, with_decals, wide=False):
    s = cabinet(with_decals)
    s.reset()
    track.place(s, t)
    if with_decals:
        telltales.animate(s, track, t, t)
    xf = np.array([s.motion.get(k, (I, I)) for k in s.nodes], dtype=np.float32)
    s.camera.pose(xf[:, :, :3, :].copy())

    # Centre rays with the lens shift and aspect ratio used by the camera.
    q = min(w, 512)
    r = round(h / w * q)
    i, j = np.indices((r, q), dtype=np.float32)
    rays = np.empty((r, q, 6), np.float32)
    rays[:, :, :3] = cam[:3]
    c = cam.astype(np.float32)
    u = (2 * (j + 0.5) / q - 1 + c[16]) * c[12]
    v = (1 - 2 * (i + 0.5) / r + c[17]) * c[12] * (h / w)
    rays[:, :, 3:] = c[9:12] + c[3:6] * u[:, :, None] + c[6:9] * v[:, :, None]
    hits = s.camera.pick(rays.reshape(-1, 6))[:, 0].reshape(r, q, -1)
    x, y, z = np.moveaxis(hits[:, :, 2:5], -1, 0)
    # Keep the cabinet frame and the foreground. In wider shots flag only
    # the repetitive bars; the service labels and fasteners can stay crisp.
    if wide:
        side = (abs(x) > 0.434) & (abs(x) < 0.51) & (y > -0.228) & (y < 0.279) & (z > 0.102) & (z < 0.52)
        rear = (y > 0.378) & (abs(x) < 0.281) & (z > 0.093) & (z < 0.552)
    else:
        side = (abs(x) > 0.419) & (y > -0.363) & (z > 0.037)
        rear = (y > 0.310) & (z > 0.075)
    matte = ((hits[:, :, 1] > 0) & (side | rear)).astype("f")
    if wide:
        # Feather artificial limits in world units. Use this only for
        # transitions within a panel. Foreground surfaces remain excluded.
        top = np.minimum.reduce([y + 0.228, 0.279 - y, z - 0.102, 0.52 - z])
        back = np.minimum.reduce([0.281 - abs(x), z - 0.093, 0.552 - z])
        width = np.where(side, top, back)
        ramp = np.clip(0.42 + width / 0.049, 0.0, 1.0)
        matte *= ramp * ramp * (3.0 - 2.0 * ramp)
    # The sample circle at the lens grows the projected holdout slightly.
    delta = track.ball(t) - cam[:3]
    dx, dy, dz = cam[3:12].reshape(3, 3) @ delta
    if dz > 0:
        reach = 0.016 + cam[14] * abs(1.0 - dz / cam[13])
        outside = (delta @ delta - reach**2) * (1.0 + u * u + v * v)
        matte[(dx * u + dy * v + dz) ** 2 >= outside] = 0.0
    if wide:
        dist = np.dot(np.array([0, 0.097, 0.312]) - cam[:3], cam[9:12])
    else:
        d = cam[9:12]
        dist = min(
            (0.46 + cam[0]) / max(0.0001, -d[0]),
            (0.46 - cam[0]) / max(0.0001, d[0]),
            (0.402 - cam[1]) / max(0.0001, d[1]),
        )
    spacing = np.clip(0.022 / (2 * cam[12] * max(0.21, dist)), 0.008, 0.054)
    return matte, float(spacing)


def swept_region(first, last, cam0, cam1, w, h):
    """Outer polygon for one open-shutter segment, in pixel-centre indices.

    The renderer linearly interpolates the poses *within* each segment.
    Work in its actual moving camera basis, which is not generally orthogonal
    between the two exposure limits. Allow for defocus, a jittered ray
    anywhere in the pixel, and a small rasterization margin.
    """
    t = np.linspace(0.0, 1.0, 9)[:, None]
    c = (1.0 - t) * cam0 + t * cam1
    basis = c[:, 3:12].reshape(-1, 3, 3).transpose(0, 2, 1)
    rel = (1.0 - t) * first + t * last - c[:, :3]
    centre = np.linalg.solve(basis, rel[:, :, None])[:, :, 0]

    # Over a subinterval, let B and P be the local-to-world basis and
    # the linear interpolant of the endpoint centres in local coordinates.
    # BP differs from the linear world displacement by s(1-s) dB dP.
    # Enclose that term with the physical sphere before changing basis.
    delta = np.diff(basis, axis=0)
    low = np.linalg.svd((basis[1:] + basis[:-1]) * 0.5, compute_uv=False)[:, -1] - 0.5 * np.linalg.norm(
        delta, ord=2, axis=(1, 2)
    )
    if np.min(low) < 0.75:
        raise ValueError("Camera moved too far during this exposure")
    bend = 0.25 * np.linalg.norm(delta @ np.diff(centre, axis=0)[:, :, None], axis=(1, 2))
    radius = (0.016002 + bend) / low
    z = centre[:, 2]
    near = np.minimum(z[:-1], z[1:]) - radius
    far = np.maximum(z[:-1], z[1:]) + radius
    if np.all(far < 0):
        return None
    if np.min(near) <= 0:
        raise ValueError("Ball crosses the camera plane")
    # At depth z a pupil offset contributes offset*(1-z/focus).
    f0, f1 = np.minimum(c[1:, 13], c[:-1, 13]), np.maximum(c[1:, 13], c[:-1, 13])
    blur = np.maximum(abs(1.0 - near / f1), abs(1.0 - far / f0))
    radius += max(1.0, abs(cam0[15])) * np.maximum(c[1:, 14], c[:-1, 14]) * blur

    # A pinhole projection of this capsule lies in the convex hull of
    # the two end-spheres' projections. Tangent lines give outer supports.
    # Take both limits of the lens scale, including a moving focal length.
    angle = 2.0 * np.pi * np.arange(96) / 96
    xy = np.stack([np.cos(angle), np.sin(angle)], axis=1)
    axes = xy * np.array([1.0, -1.0])
    D = np.stack([centre[:-1, :2], centre[1:, :2]], axis=1) @ axes.T
    Z = np.stack([z[:-1], z[1:]], axis=1)[:, :, None]
    R = radius[:, None, None]
    if np.any(Z <= R):
        raise ValueError("Ball crosses behind lens")
    extent = (D * Z + R * np.sqrt(D * D + Z * Z - R * R)) / (Z * Z - R * R)
    slope = np.maximum(extent / c[1:, 12, None, None], extent / c[:-1, 12, None, None])
    origin = np.array([w * (1.0 - cam0[16]), h * (1.0 + cam0[17])]) * 0.5 - 0.5
    support = xy @ origin + 0.5 * w * np.max(slope, axis=(0, 1))
    support += 0.5 * np.sum(abs(xy), axis=1) + 1.52
    # Intersect adjacent tangents of the circumscribed polygon.
    pair = np.stack((xy, np.roll(xy, -1, axis=0)), axis=1)
    rhs = np.stack((support, np.roll(support, -1)), axis=1)
    return np.linalg.solve(pair, rhs[:, :, None])[:, :, 0]


def guard(w, h, track, shot, spans, camera):
    """Return the union of possible projected ball footprints and a soft border."""
    polygons = []
    for a, b, _ in spans:
        poly = swept_region(
            track.ball(shot.at(a)), track.ball(shot.at(b)), camera(shot, a), camera(shot, b), w, h
        )
        if poly is not None:
            polygons.append(poly)
    if not polygons:
        return None
    xy = np.vstack(polygons)
    pad = 0.015 * w + 6
    x, y = np.maximum(0, np.floor(xy.min(0) - pad).astype(int))
    r, b = np.minimum([w, h], np.ceil(xy.max(0) + pad).astype(int))
    if x >= r or y >= b:
        return None
    matte = np.ones((b - y, r - x), np.uint8)
    for poly in polygons:
        cv2.fillConvexPoly(matte, np.rint((poly - [x, y]) * 16).astype(np.int32), 0, shift=4)
    return np.s_[y:b, x:r], cv2.distanceTransform(matte, cv2.DIST_L2, 5)


def hold_ball(alpha, protection, width=0.0021):
    if protection is None:
        return
    region, dist = protection
    alpha[region] *= ramp(dist, 0.0, max(1.4, width * alpha.shape[1]))


def gauze(img, matte, spacing, amount, transmission, breadth=1.0, lock=None):
    # Work on the coarser matte grid; the diffusion radius is several pixels.
    # Convolve premultiplied colour and alpha with one elliptical kernel.
    # Normalise so highlights on the ball cannot tint the background.
    h, w = img.shape[:2]
    r, q = matte.shape
    if not matte.any() or amount == 0:
        return img
    m = cv2.erode(matte, np.ones((3, 3), np.float32))
    # A hard edge on the matte would print a staircase along the ball.
    blend = cv2.GaussianBlur(matte, (0, 0), 0.90)
    low = cv2.resize(img, (q, r), interpolation=cv2.INTER_AREA).astype("f") / 255.0
    src = np.dstack([np.power(low, 1.61) * m[:, :, None], m])
    sy = spacing * 0.308 * q * breadth
    smeared = cv2.GaussianBlur(src, (0, 0), 0.731 * sy, sigmaY=sy, borderType=cv2.BORDER_REPLICATE)
    bg = smeared[:, :, :3] / np.maximum(smeared[:, :, 3:4], 0.0001)
    soft = cv2.resize(np.power(np.maximum(bg, 0.0), 1 / 1.61) * 255.0, (w, h))
    # Retain fine grain already present in the camera original.
    base = img.astype("f")
    fine = base - cv2.GaussianBlur(img, (3, 3), 0.68)
    soft += np.clip(fine, -2.7, 2.7) * 0.67
    a = cv2.resize(blend, (w, h), interpolation=cv2.INTER_CUBIC)
    np.clip((a - 0.44) / 0.50, 0.0, 1.0, out=a)
    a *= a * (3.0 - 2.0 * a)
    hold_ball(a, lock)
    a = a[:, :, None]
    res = base * (1.0 - a * (1.0 - (1.0 - amount) * transmission)) + soft * (a * (amount * transmission))
    return np.clip(res + 0.5, 0, 255).astype("uint8")


def ramp(t, x, y):
    r = np.clip((t - x) / (y - x), 0.0, 1.0)
    return r * r * (3.0 - 2.0 * r)


def graduate(image, sh, j, lock):
    # Keep the rim from pulling the gaze off the ball. All three macro
    # shots use exactly the same graduation, including its density.
    h, w = image.shape[:2]
    u = ((np.arange(w, dtype="f") + 0.5) / w)[None, :]
    v = ((np.arange(h, dtype="f") + 0.5) / h)[:, None]
    wide = sh.name in ("across", "job")
    if wide:
        # A high flag over the fast truck past the gate. Let in more light
        # over the first second of the slower shot as we come face on.
        overhead = ramp(v, 0.64, 0.09) * (0.31 + 0.69 * ramp(u, 0.33, 0.505))
        overhead = np.maximum(overhead, ramp(v, 0.225, -0.018) * 0.89)
        sides = ramp(np.abs(u - 0.5), 0.22, 0.46)
        level = 1.0 if sh.name == "across" else 1.0 - 0.73 * ramp(j - sh.offset, 0.0, 23.0)
        amount = (0.36 * level) * (sides * 0.89 + overhead * (1.0 - sides))
    else:
        lower = ramp(v, 0.406, 0.952)
        base = lower * (0.49 + 0.51 * ramp(u, 0.4, 0.76))
        amount = 0.255 * np.maximum(base, 0.69 * ramp(u, 0.245, -0.032))
    y = cv2.transform(image, np.array([[0.2126, 0.7152, 0.0722]], "f")).astype("f")
    amount *= 1.0 - (0.37 if wide else 0.535) * ramp(y, 173.0, 31.0)
    a = image.astype("f")
    if wide:
        # Spare the blue-green tubes so the aperture stays readable.
        lamp = ramp(a[:, :, 1] - a[:, :, 0], 21.0, 77.0) * ramp(a[:, :, 1], 153.0, 216.0)
        amount *= (1.0 - 0.72 * lamp) * (1.0 - 0.15 * ramp(y, 195.0, 255.0))
    hold_ball(amount, lock, width=0.013)
    return np.clip(a * (1.0 - amount[:, :, None]) + 0.5, 0.0, 255.0).astype("uint8")


def wings(image, frame, lock):
    """Shade the passing banks of slats, releasing as we withdraw into the iris."""
    level = float(ramp(frame, 2.0, 27.0) * ramp(frame, 149.0, 117.0))
    if level <= 0:
        return image
    h, w = image.shape[:2]
    u = np.abs(((np.arange(w, dtype="f") + 0.5) / w) - 0.5)
    v = ((np.arange(h, dtype="f") + 0.5) / h)[:, None]
    weight = ramp(u, 0.198, 0.393)[None, :] * (1.0 - 0.34 * ramp(v, 0.33, 0.98))
    weight *= level
    hold_ball(weight, lock, width=0.006)
    # No central pixels in the convolution, even as sources. If the ball
    # approaches an edge of the frame at a different working resolution,
    # further restrict the strip and soften the new boundary.
    lo, hi = int(0.307 * w), w - int(0.307 * w)
    if lock is not None:
        reg, dist = lock
        x = np.flatnonzero((dist == 0).any(axis=0)) + reg[1].start
        if x.size:
            lo = min(lo, int(x[0]))
            hi = max(hi, int(x[-1]) + 1)
    out = image.copy()
    for side in (np.s_[:, :lo], np.s_[:, hi:]):
        base = image[side]
        cols = base.shape[1]
        if cols < 2:
            continue
        falloff = ramp(u[side[1]], 0.5 - cols / w, 0.505 - cols / w)
        alpha = (weight[side] * falloff)[:, :, None]
        y = cv2.transform(base, np.array([[0.2126, 0.7152, 0.0722]], "f")).astype("f")
        gain = 1.0 - 0.145 * alpha * (0.55 + 0.45 * ramp(y, 27.0, 136.0))[:, :, None]
        radius = 0.0047 * w
        soft = cv2.GaussianBlur(base, (0, 0), radius * 0.862, sigmaY=radius)
        b = base.astype("f") + (soft.astype("f") - base) * (0.317 * alpha)
        out[side] = np.clip(gain * b + 0.5, 0, 255).astype("uint8")
    return out


CLOSE = (
    "middle",
    "edge",
    "adapt",
    "depart",
    "ascend",
    "margin",
    "safety",
    "slit",
    "gust",
    "oppose",
    "same",
)
WIDE = ("serve", "company", "across", "job", "again", "reflex", "toss", "arena", "dance")


def process(img, sh, j, camera=optics.take):
    key = sh.name
    if key not in CLOSE and key not in WIDE:
        return img
    w, h = img.shape[1::-1]
    x = j + 0.5
    wide = key in WIDE
    q = roll(sh.action)
    spans = shutter_intervals(sh, j)
    lock = guard(w, h, q, sh, spans, camera)
    if key == "dance":
        return wings(img, x - sh.offset, lock)
    if key == "serve":
        # Keep the travelling gate post in the periphery from outshining
        # the serve. The ball remains inside the protected image area.
        u = ((np.arange(w, dtype="f") + 0.5) / w)[None, :]
        v = ((np.arange(h, dtype="f") + 0.5) / h)[:, None]
        a = np.clip((0.344 - u) / 0.34, 0.0, 1.0) + 0.69 * np.clip((u - 0.706) / 0.31, 0.0, 1.0)
        a = a * a * (3.0 - 2.0 * a) * (1.0 + 0.055 * (1.0 - v) ** 2)
        hold_ball(a, lock)
        return np.clip(img * (1.0 - 0.315 * a[:, :, None]) + 0.5, 0, 255).astype(np.uint8)
    # An exposure can straddle a bounce. Also hold out objects and the jets
    # from both sides of it instead of looking only at the middle of the frame.
    centres = {x} | {t for a, b, _ in spans for t in (a, b)}
    matte, spacing = lamp_matte(camera(sh, x), w, h, q, sh.at(x), True, wide)
    for t in sorted(centres - {x}):
        end, _ = lamp_matte(camera(sh, t), w, h, q, sh.at(t), True, wide)
        np.minimum(matte, end, out=matte)
    # Vapour is rendered outside the ray tracer. Recover the effect on black.
    for a, b, _ in spans:
        c0, c1 = camera(sh, a), camera(sh, b)
        layer = np.zeros(matte.shape + (4,), dtype=np.float32)
        layer[:, :, 3] = 10.0
        cam = np.stack((c0, c1))
        layer = air.vapour(cabinet(True), layer, cam, q, sh.at(a), sh.at(b), 0.91)
        density = layer[:, :, 1]
        matte *= 1.0 - np.minimum(1.0, density * 2.5)
    if wide:
        print_frame = gauze(img, matte, spacing, 0.61, 0.91, 0.94, lock=lock)
    else:
        print_frame = gauze(img, matte, spacing, 0.83, 0.718, 1.15, lock=lock)
    if key in ("middle", "edge", "adapt", "across", "job"):
        return graduate(print_frame, sh, j, lock)
    return print_frame
