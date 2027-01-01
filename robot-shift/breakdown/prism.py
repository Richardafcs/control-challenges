"""Object studies for the short. Metres in the world of Window Rally.

The luminous cutaway retains just the playing face, ball and aperture, with
the poses from each independent simulation. The original rig runs off camera.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from cinema.studio import Stage, T, lens, develop, v
from cinema import enamel, players, weather
from cinema.finish import polish

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "one-shot"
H = 0.002


class Take:
    def __init__(self, name):
        with np.load(WORK / "shots.npz") as file:
            self.name = name
            self.samples = file[name + "_state"]
            self.sensors = file[name + "_sensors"]
            self.timestamps = file[name + "_clocks"]
        self.meta = json.loads((WORK / "shots.json").read_text())[name]
        self.stop = self.meta["cutoff"]
        self.contact = self.meta["impulse"]
        self.pass_ok = self.meta["clear"]
        self.normal = np.asarray(self.meta["normal"])
        self.quat = Rotation.from_matrix(self.samples[:, 7:16].reshape(-1, 3, 3)).as_quat()
        self.xy = self.at(self.contact)[0:2]
        self.impact = self.xy[1][:3, :3].T @ (self.xy[0] - self.xy[1][:3, 3])

    def at(self, t):
        if t < -0.0000001 or t > self.stop + 0.0000001:
            raise ValueError((self.name, t))
        k = np.clip(t / H, 0.0, len(self.samples) - 1.0)
        i = min(len(self.samples) - 2, int(k))
        x = k - i
        p, q = self.quat[i : i + 2]
        sgn = -1 if p @ q < 0 else 1
        a = self.samples[i] * (1.0 - x) + self.samples[i + 1] * x
        f = T(a[4:7])
        f[:3, :3] = Rotation.from_quat(p * (1.0 - x) + sgn * x * q).as_matrix()
        return a[1:4], f, a[16:]

    def sample(self, t):
        return self.at(np.clip(t, 0.0, self.stop))

    def place(self, s, a, b):
        p0, m0, g0 = self.at(a)
        p1, m1, g1 = self.at(b)
        s.place("Lface", m0, m1)
        s.place("gate", T(0, *g0), T(0, *g1))
        s.place("ball", T(p0), T(p1))
        lamp = s.lamps[s.practicals["orb"]]
        lamp[0:3] = lamp[3:6] = 0.5 * (p0 + p1)
        t = 0.5 * (a + b)
        if self.meta["hit"] <= t < self.meta["hit"] + 0.079:
            s.paints[s.coats["Lrubber"], 3:6] = [*self.impact[:2], (t - self.meta["hit"]) * 1000 + 0.3]


@lru_cache(12)
def take(name):
    return Take(name)


@lru_cache(1)
def bench(threads=1):
    s = Stage(jobs=threads, production=True)
    players.palette(s)
    players.head(s, "L")
    players.window(s)
    # Strip the wrist, carriage and room for a clear view of the angles.
    for name in tuple(s.buffers):
        if name not in ("Lface", "gate"):
            del s.buffers[name]
    with s.group("ball"):
        s.ball((0, 0, 0), 0.016, "ball", 192)
    s.styles[s.coats["ball"]][9] = 13
    ix = s.tex("Lvarnish", enamel.bat_stamp(0))
    s.styles[s.coats["Lrubber"]][8:10] = ix, 11
    s.light(
        "main",
        (-0.043, -0.266, 0.472),
        "ffe3c2",
        0.125,
        (-0.37, -0.275, 0.437),
        0.055,
        reach=1.04,
        shadow=0.83,
    )
    s.light(
        "fill", (0.122, 0.17, 0.26), "66beee", 0.054, (-0.27, 0.134, 0.467), 0.08, reach=0.91, shadow=0.32
    )
    s.light("orb", (0, 0, 0.1), "fb7332", 0.00022, r=0.016, reach=0.133)
    s.light(
        "edge",
        (-0.376, -0.046, 0.163),
        "87f3ed",
        0.035,
        (-0.29, 0.068, 0.159),
        0.037,
        reach=0.8,
        shadow=0.51,
    )
    s.light(
        "rim", (0.074, -0.21, 0.212), "ec8e52", 0.019, (0.082, 0.017, 0.032), 0.051, reach=0.63, shadow=0.53
    )
    s.air("303341", "102738", "0a181d", "07161b", 0.034, 0.62, 1.0)
    weather.sky(s)
    s.build(report=False)
    return s


def place(s, q, a, b):
    s.reset()
    weather.ambient(s, 0.16, 0.36)
    q.place(s, a, b)
    s.lit("ball", 0.54)
    s.lit("Lrim", 0.31)
    s.lit("gatetube", 0.416)
    s.lit("gateflank", 0.50)


def frame(name, camera, a, b=None, w=856, h=650, quality=3, spp=4, threads=1, seed=42, with_gate=True):
    q = take(name)
    if b is None:
        b = a
    if b < a or a < q.contact - 1.0e-10 and q.contact + 1.0e-10 < b:
        raise ValueError("Split exposures at the contact")
    cam = np.asarray(camera)
    if cam.ndim == 1:
        cam = np.stack([cam, cam])
    s = bench(threads)
    place(s, q, a, b)
    if not with_gate:
        s.place("gate", T(0, 0, -8))
    raw, _ = s.expose(cam, w, h, spp, quality, seq=seed)
    pic = polish(raw, 0.8415) if quality >= 2 else raw
    img = develop(
        pic, exposure=0.157, glow=1.26, vign=0.273, grain=0.0046, streaks=0.018, seed=seed, sat=1.066
    )
    return img, raw[:, :, 3]


def radial(angle=24.0, width=0.183, focal=68.0, z=0.117, y=-0.074, x=-0.182, stop=12):
    an = np.deg2rad(angle)
    view = v(np.sin(an), 0.0, np.cos(an))
    target = v(x, y, z)
    return lens(
        target + view * (width * focal / 36.0), target, focal, stop, up=(-np.cos(an), 0, np.sin(an))
    )


def pane(t, angle=0.0, y=-0.106, z=0.379, width=0.232, focal=62.0, elev=0.0):
    an, e = np.deg2rad([angle, elev])
    axis = v(np.cos(an) * np.cos(e), np.sin(an) * np.cos(e), np.sin(e))
    target = v(0.0, y, z)
    return lens(target + axis * (width * focal / 36.0), target, focal, 19)


def project(cam, p, w, h):
    c = np.asarray(cam)
    x, y, d = (np.asarray(p) - c[:3]) @ c[3:12].reshape(3, 3).T
    return np.array([0.5 * (1.0 - c[16]) * w, 0.5 * (1.0 + c[17]) * h]) + v(x, -y) * (0.5 * w / (d * c[12]))
