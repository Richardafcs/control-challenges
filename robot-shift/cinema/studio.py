"""Camera, practical geometry, luminous surfaces and film finish for Robot Shift."""

from pathlib import Path
from collections import defaultdict
from contextlib import contextmanager
from functools import lru_cache
import time
from math import sin, cos, radians, pi, tau
import numpy as np
import cv2
from . import shutter

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work/night"
WORK.mkdir(exist_ok=True, parents=True)
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)
V = np.asarray


def v(*x):
    return np.array(x, dtype=float)


def normal(x):
    a = np.asarray(x)
    return a / np.maximum(1.0e-15, np.linalg.norm(a, axis=-1, keepdims=True))


def plain(p):
    return np.asarray(p, dtype=float)


I = np.eye(4)
X, Y, Z = np.eye(3)


def T(x=0, y=0, z=0):
    a = I.copy()
    a[:3, 3] = [x, y, z] if np.ndim(x) == 0 else x
    return a


def R(axis, theta):
    a = I.copy()
    i, j = (axis + 1) % 3, (axis + 2) % 3
    a[i, i] = a[j, j] = cos(theta)
    a[j, i] = sin(theta)
    a[i, j] = -sin(theta)
    return a


def RX(a):
    return R(0, a)


def RY(a):
    return R(1, a)


def RZ(a):
    return R(2, a)


def frame(p, x, y, z):
    a = T(p)
    a[:3, :3] = np.array([x, y, z]).T
    return a


def aimed(p, fwd, up=(0, 0, 1)):
    z = normal(fwd)
    x = normal(np.cross(up, z))
    if np.dot(x, x) < 0.99:
        x = normal(np.cross(Y, z))
    return frame(p, x, np.cross(z, x), z)


def point(x, p):
    return np.dot(x[:3, :3], p) + x[:3, 3]


def eul(x):
    return np.eye(4) if x is None else x


def rgb(s):
    if isinstance(s, str):
        z = np.array([int(s[i : i + 2], 16) for i in (0, 2, 4)]) / 255.0
        return np.where(z < 0.04045, z / 12.92, ((z + 0.055) / 1.055) ** 2.4)
    return np.broadcast_to(np.array(s, float), (3,))


def imagespace(im):
    a = np.asarray(im)
    if a.dtype == "uint8":
        c = a.astype(np.float32) / 255.0
        c[:, :, :3] = np.where(
            c[:, :, :3] < 0.04045, c[:, :, :3] / 12.92, ((c[:, :, :3] + 0.055) / 1.055) ** 2.4
        )
        a = c
    if a.shape[-1] == 3:
        a = np.dstack((a, np.ones_like(a[:, :, 0])))
    return np.asarray(a, dtype=np.float32, order="C")


def age_map(size=1024):
    g = np.random.default_rng(7144)

    def roll(n):
        a = g.standard_normal((n, n), dtype=np.float32)
        return cv2.resize(np.tile(a, (3, 3)), (3 * size, 3 * size), interpolation=cv2.INTER_CUBIC)[
            size : 2 * size, size : 2 * size
        ]

    cloud = sum(
        roll(n) * a
        for n, a in [
            (8, 0.063),
            (19, 0.067),
            (33, 0.061),
            (71, 0.06),
            (180, 0.061),
            (380, 0.06),
            (1024, 0.062),
        ]
    )
    etch = np.zeros((size, size), np.float32)
    for i in range(4800):
        x, y = g.uniform(0, size, 2)
        theta = g.choice([0.15, 1.78, g.uniform(0, np.pi)]) + g.normal() * 0.11
        delta = min(185, 2 + abs(g.standard_t(df=2)) * 13)
        cv2.line(
            etch,
            (int(x), int(y)),
            (int(x + delta * cos(theta)), int(y + delta * sin(theta))),
            g.uniform(0.09, 0.88),
            1 + int(i % 166 == 0),
        )
    for i in range(840):
        cv2.circle(
            etch,
            tuple(g.integers(0, size, 2)),
            max(1, int(abs(g.normal()) ** 2 * 2)),
            g.uniform(0.03, 0.44),
            1,
        )
    etch = np.maximum(etch, g.standard_normal(etch.shape, dtype=np.float32) * 0.44 - 0.91)
    deriv = cloud * 0.44 + etch * 0.74
    a = 0.5 + np.roll(deriv, 1, axis=1) - np.roll(deriv, -1, axis=1)
    b = 0.5 + np.roll(deriv, 1, axis=0) - np.roll(deriv, -1, axis=0)
    return np.clip(np.dstack((cloud + 0.48, etch, a, b)), 0, 1)


def faces(n, m):
    j = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
    return np.column_stack((j, j + m, j + 1, j + 1, j + m, j + m + 1)).reshape(-1, 3)


@lru_cache(1)
def nets():
    from scipy.stats.qmc import Sobol

    # First 64 points of each independently scrambled 5-D digital net.
    return np.array(
        [Sobol(d=5, scramble=True, bits=32, seed=90781 + i).random_base2(6) * 2**32 for i in range(128)],
        dtype=np.uint32,
    )


class Stage:
    def __init__(self, jobs=4, cache=None, production=False):
        self.camera = shutter.Studio(jobs, production)
        self.sequence_ready = False
        self.buffers = defaultdict(list)
        self.current = "world"
        self.base = I
        self.masks = {}
        self.fast_spins = set()
        self.nodes = []
        self.coats = {}
        self.styles = []
        self.develop = []
        self.sources = []
        self.practicals = {}
        self.surfaces = {}
        self.motion = {}
        self.animated = {}
        self.tex("weather", age_map())
        self.cache = cache
        self.matte = (0.11, 0.13, 0.11)
        self.air("385870", "394755", "231b20", "4d7791", 0.08)

    @contextmanager
    def group(self, name=None, xform=I, mask=7):
        old, g = self.base, self.current
        self.base = old @ xform
        if name is not None:
            self.current = name
            self.masks[name] = mask
        try:
            yield self
        finally:
            self.current = g
            self.base = old

    def tex(self, key, im):
        if key not in self.surfaces:
            self.surfaces[key] = self.camera.image(imagespace(im))
        else:
            self.camera.overwrite(self.surfaces[key], imagespace(im))
        return self.surfaces[key]

    def coat(
        self,
        key,
        color="111318",
        glow=0,
        rough=0.39,
        metal=0.08,
        tex=None,
        kind=0,
        age=0.0,
        size=0.26,
        reflect=0.82,
        opacity=1,
        bump=0.11,
        spec=1,
    ):
        if key in self.coats:
            raise ValueError("Duplicate material " + key)
        self.coats[key] = len(self.styles)
        tx = -1 if tex is None else self.surfaces[tex]
        self.styles.append(
            np.array(
                [*rgb(color), *rgb(glow), rough, metal, tx, kind, age, size, reflect, opacity, bump, spec]
            )
        )
        return key

    def light(
        self,
        key,
        at,
        color,
        power,
        end=None,
        r=0.08,
        reach=3.7,
        shadow=0,
        target=None,
        cone=(66, 40),
        primary=0,
    ):
        a = point(self.base, at)
        b = a if end is None else point(self.base, end)
        axis = (0, 0, 0) if target is None else normal(point(self.base, target) - 0.5 * (a + b))
        cut, core = (-1.0, 0.0) if target is None else [cos(radians(e)) for e in cone]
        self.practicals[key] = len(self.sources)
        self.sources.append(
            np.array([*a, *b, *(rgb(color) * power), r, reach, shadow, *axis, cut, core, primary])
        )

    def air(self, top, side, bottom, fog, mist=0.12, ao=0.44, refl=1.0):
        self.atm = np.array(
            [*rgb(top), *rgb(side), *rgb(bottom), *rgb(fog), mist, ao, refl, self.surfaces["weather"]]
        )

    def raw(self, p, f, n, mat, uv=None, ao=1, xform=I):
        p = np.asarray(p).reshape(-1, 3)
        n = np.broadcast_to(np.asarray(n).reshape(-1, 3), p.shape)
        xf = self.base @ xform
        pts = p @ xf[:3, :3].T + xf[:3, 3]
        norm = n @ xf[:3, :3].T
        if uv is None:
            uv = np.zeros((len(p), 2))
        uv = np.asarray(uv).reshape(-1, 2)
        attrs = np.column_stack((pts, norm, uv, np.broadcast_to(ao, (len(p),)))).astype("f")
        f = np.asarray(f).reshape(-1, 3)
        j = self.coats[mat] if isinstance(mat, str) else mat
        idx = np.column_stack((f, np.broadcast_to(j, (len(f),)))).astype("I")
        self.buffers[self.current].append((attrs, idx))

    def box(self, p, d, mat, b=0, R=I, k=2):
        verts, normals, tris, uv = cube(*d, b, k)
        self.raw(verts, tris, normals, mat, uv, xform=T(p) @ R)

    def panel(self, p, d, mat, R=None, uv=(0, 0, 1, 1)):
        # By default the panel faces the front, towards negative Y.
        w, h = d[0] * 0.5, d[1] * 0.5
        a, b, c, e = uv
        self.raw(
            [(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)],
            [(0, 1, 2), (0, 2, 3)],
            Z,
            mat,
            [(a, e), (c, e), (c, b), (a, b)],
            xform=T(p) @ (RX(pi / 2) if R is None else R),
        )

    def spin(self, p, profile, mat, R=I, k=48, cap=True):
        verts, normals, f, uv = lathe(tuple(profile), k, cap)
        self.raw(verts, f, normals, mat, uv, xform=T(p) @ R)

    def cyl(self, p, r, h, mat, b=0, R=I, k=48):
        b = min(b, 0.48 * h, r * 0.48)
        if b:
            self.spin(
                p,
                [
                    (r - b, -h / 2),
                    (r - 0.29 * b, -h / 2 + 0.29 * b),
                    (r, -h / 2 + b),
                    (r, h / 2 - b),
                    (r - 0.29 * b, h / 2 - 0.29 * b),
                    (r - b, h / 2),
                ],
                mat,
                R,
                k,
            )
        else:
            self.spin(p, [(r, -h / 2), (r, h / 2)], mat, R, k)

    def rod(self, a, b, r, mat, k=14, bevel=0):
        d = plain(b) - a
        self.cyl(0.5 * (plain(a) + b), r, np.linalg.norm(d), mat, bevel, aimed((0, 0, 0), d), k=k)

    def ring(self, p, r, w, mat, R=I, k=60, j=8):
        self.spin(p, [(r + w * cos(t), w * sin(t)) for t in np.linspace(0, tau, j + 1)], mat, R, k, False)

    def ball(self, p, r, mat, k=48, R=I, stretch=(1, 1, 1)):
        c, n, f, uv = sphere(k)
        self.raw(c * r * stretch, f, normal(n / stretch), mat, uv, xform=T(p) @ R)

    def tube(self, path, r, mat, k=9):
        pts = np.asarray(path, dtype=float)
        direction = normal(np.gradient(pts, axis=0))
        ref = np.eye(3)[np.argmin(abs(direction[0]))]
        s = []
        for n in direction:
            ref = normal(ref - n * (n @ ref))
            s.append(ref)
        q = np.cross(direction, s)
        a = np.linspace(0, tau, k + 1)[None, :, None]
        n = normal(np.cos(a) * V(s)[:, None, :] + np.sin(a) * q[:, None, :])
        verts = pts[:, None, :] + n * np.broadcast_to(r, (len(pts),))[:, None, None]
        self.raw(verts, faces(len(pts), k + 1), n, mat)

    def build(self, report=True):
        total = 0
        start = time.perf_counter()
        for name, parts in self.buffers.items():
            v0 = 0
            inds = []
            for a, f in parts:
                f = f.copy()
                f[:, :3] += v0
                inds.append(f)
                v0 += len(a)
                total += len(f)
            key = self.camera.add(
                np.vstack([a for a, f in parts]),
                np.vstack(inds),
                self.masks.get(name, 7),
                name in self.fast_spins,
            )
            assert key == len(self.nodes)
            self.nodes.append(name)
        self.buffers.clear()
        self.original = np.array(self.styles)
        self.rig = np.array(self.sources).reshape(-1, 18)
        self.reset()
        if report:
            print(
                f"Set ready in {time.perf_counter() - start:.2f} s. {len(self.nodes)} parts • {total:,} triangles • {len(self.styles)} materials • {len(self.rig)} light sources.",
                flush=True,
            )

    def reset(self):
        self.paints = self.original.copy()
        self.lamps = self.rig.copy()
        self.motion = {}

    def lit(self, key, scale=1, color=None):
        i = self.coats[key]
        self.paints[i, 3:6] = scale * (self.original[i, 3:6] if color is None else rgb(color))

    def power(self, key, scale=1, color=None):
        i = self.practicals[key]
        self.lamps[i, 6:9] = scale * (self.rig[i, 6:9] if color is None else rgb(color))

    def place(self, key, a, b=None):
        self.motion[key] = (a, b if b is not None else a)

    def expose(self, camera, w, h, spp=4, quality=2, seq=0, finish=None):
        st = time.perf_counter()
        self.camera.configure(self.paints, self.lamps, self.atm)
        xf = np.array([self.motion.get(x, (I, I)) for x in self.nodes], np.float32)
        self.camera.pose(xf[:, :, :3, :].copy())
        if np.ndim(camera) == 1:
            camera = [camera, camera]
        if quality == 3 and not self.sequence_ready:
            self.camera.sequence(nets())
            self.sequence_ready = True
        picture = self.camera.shoot(w, h, spp, np.array(camera, np.float32), quality, seq)
        if finish is not None:
            picture = develop(picture, **finish)
        return picture, time.perf_counter() - st


@lru_cache(3072)
def cube(x, y, z, b, k):
    half = v(x, y, z) * 0.5
    b = min(b, half.min() * 0.996)
    positions = []
    normals = []
    idx = []
    uv = []
    m = 2 * (k + 1) if b > 0 else 2
    side = np.r_[-np.ones(k + 1), np.ones(k + 1)] if b else v(-1, 1)
    split = np.r_[np.linspace(-1, 0, k + 1), np.linspace(0, 1, k + 1)] if b else side

    def strip(length):
        return (length - b) * side + b * split

    for j in range(3):
        for sign in (-1, 1):
            a = (j + 1) % 3
            c = (j + 2) % 3
            g = np.empty((m * m, 3))
            g[:, j] = sign * half[j]
            g[:, a] = np.repeat(strip(half[a]), m) * sign
            g[:, c] = np.tile(strip(half[c]), m)
            if b:
                t = np.clip(g, -half + b, half - b)
                n = normal(g - t)
                g = t + b * n
            else:
                n = np.repeat(np.eye(3)[j][None] * sign, m * m, axis=0)
            idx.append(faces(m, m) + len(positions) * m * m)
            positions.append(g)
            normals.append(n)
            uv.append(0.5 + g[:, [a, c]] / half[[a, c]] * v(0.5 * sign, -0.5))
    return np.vstack(positions), np.vstack(normals), np.vstack(idx), np.vstack(uv)


@lru_cache(2048)
def lathe(profile, k, cap):
    p = V(profile)
    ang = np.linspace(0, tau, k + 1)
    q = np.column_stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)])
    v0 = p[:, None, 0:1] * q + p[:, None, 1:] * Z
    d = normal(np.diff(p, axis=0))
    tangent = normal(np.vstack((d[:1], d[1:] + d[:-1], d[-1:])))
    n = tangent[:, None, 1:2] * q - tangent[:, None, :1] * Z
    m = len(p)
    uv = np.stack(np.meshgrid(ang / tau, np.linspace(1, 0, m)), axis=-1).reshape(-1, 2)
    f = faces(m, k + 1)[:, ::-1]
    v0 = v0.reshape(-1, 3)
    n = n.reshape(-1, 3)
    if cap:
        for row, sign in [(0, -1), (-1, 1)]:
            i = len(v0)
            face = V([(i, i + j, i + j + 1) for j in range(1, k - 1)])
            f = np.vstack((f, face if sign == 1 else face[:, ::-1]))
            v0 = np.vstack((v0, q[:k] * p[row, 0] + p[row, 1] * Z))
            n = np.vstack((n, np.tile(sign * Z, (k, 1))))
            uv = np.vstack((uv, 0.5 + 0.5 * q[:k, :2] * v(1, -1)))
    return v0, n, f, uv


@lru_cache(24)
def sphere(k):
    t = np.linspace(-pi / 2, pi / 2, k // 2 + 1)
    c, n, f, uv = lathe(tuple(zip(np.cos(t), np.sin(t))), k, False)
    return c, c.copy(), f, uv


def lens(eye, target, f=49, aperture=0, focus=None, bank=0, up=(0, 0, 1), offset=(0, 0), squeeze=0.72):
    eye = V(eye)
    look = normal(V(target) - eye)
    right = normal(np.cross(look, up))
    high = np.cross(right, look)
    x = right * cos(bank) + high * sin(bank)
    y = -right * sin(bank) + high * cos(bank)
    if focus is None:
        focus = target
    if np.ndim(focus):
        focus = (V(focus) - eye) @ look
    if focus <= 0:
        raise ValueError("Focus behind camera")
    pupil = 0.0005 * f / aperture if aperture else 0.0
    return np.array([*eye, *x, *y, *look, 18.0 / f, focus, pupil, squeeze, *offset])


def glow_gauss(a, sx, sy=None):
    if sy is None:
        sy = sx
    h, w = a.shape[:2]
    ratio = max(1, int(min(sx, sy) / 2.5))
    if ratio > 1:
        a = cv2.resize(a, (max(2, w // ratio), max(2, h // ratio)), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(a, (0, 0), max(0.32, sx / ratio), sigmaY=max(0.32, sy / ratio))
    return cv2.resize(b, (w, h)) if ratio > 1 else b


def gfilm(a):
    x = np.maximum(a - 0.006, 0)
    return np.clip(x * (1.68 * x + 0.24) / (x * (1.58 * x + 0.71) + 0.176), 0, 1)


@lru_cache(5)
def radial(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return ((2 * x / w - 1) ** 2 + (2 * y / h - 1) ** 2 * 0.72)[:, :, None]


def develop(
    img,
    exposure=0.0,
    glow=1.0,
    grain=0.004,
    seed=1,
    vign=0.22,
    streaks=0.22,
    gain=(1.0, 1.0, 1.0),
    sat=1,
    curve=1,
):
    work = img[:, :, :3].copy()
    h, w = work.shape[:2]
    work *= np.array(gain, np.float32) * 2.0**exposure
    work *= np.maximum(0.35, 1.0 - vign * radial(w, h))
    if glow > 0:
        mx = np.max(work, axis=2, keepdims=True)
        spill = work * (np.minimum(mx * 0.44, 1.0) * np.minimum(1.0, 18.0 / (mx + 0.001)))
        bloom = np.zeros_like(work)
        for rr, weight in ((0.0016, 0.061), (0.005, 0.044), (0.016, 0.037), (0.046, 0.031)):
            blur = glow_gauss(spill, w * rr)
            bloom += weight * blur
        if streaks > 0:
            z = cv2.resize(
                spill * np.minimum(1.0, mx * 0.25), (max(32, w // 18), h // 3), interpolation=cv2.INTER_AREA
            )
            blur = cv2.GaussianBlur(z, (0, 0), w * 0.052 / 18, sigmaY=max(0.55, h * 0.0009))
            bloom += cv2.resize(blur, (w, h)) * np.array([0.16, 0.25, 0.39], np.float32) * streaks
        work = work * 0.965 + bloom * glow
    grey = np.sum(work * np.array((0.2126, 0.7152, 0.0722), np.float32), axis=2, keepdims=True)
    work += (grey - work) * (1 - sat)
    work = gfilm(work)
    work = np.power(work, 0.455 * curve)
    if grain > 0:
        noise = np.random.default_rng(seed).standard_normal((h, w, 1), dtype=np.float32)
        work += noise * grain
    return np.clip(work * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


def save(name, img):
    path = WORK / name
    path.parent.mkdir(exist_ok=True, parents=True)
    if not cv2.imwrite(str(path), img[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 96]):
        raise IOError(path)
