"""Independent acting under the cabinet light, between physics runs."""

import json
import numpy as np
from .studio import T, WORK
from .players import Track


class Cast(Track):
    def __init__(self, scene):
        q = Track("a")
        self.name = scene
        self.record = json.loads((WORK / (scene + ".json")).read_text())
        self.end = self.record["duration"]
        self.dt = 0.002
        self.beats = self.record["notes"]
        self.src = np.load(WORK / (scene + ".npz"))
        self.pose = self.src["poses"]
        self.k = self.src["springs"]
        self.gate = np.tile(q.gate[0], (len(self.pose), 1))
        self.bodies = q.bodies
        self.hits = []
        self.gusts = []

    def place(self, s, t0, t1=None, ball=False):
        if t1 is None:
            t1 = t0
        super().place(s, t0, t1, ball=False)
        for j, k in enumerate("LR"):

            def pose(t):
                p = np.clip(t / 0.002, 0, len(self.k) - 1)
                a = min(int(p), len(self.k) - 2)
                return T(z=-self.k[a, j] - (p - a) * (self.k[a + 1, j] - self.k[a, j]))

            s.place("key" + k, pose(t0), pose(t1))

    def power(self, t, side):
        values = [0.0]
        for j, a, b, height in self.beats:
            if j == side and t >= a:
                values.append(np.exp(-max(0.0, t - a - 0.036) * 10.7))
        return max(values)


def install(s):
    for i, k in enumerate("LR"):
        x = (-0.182, 0.182)[i]
        s.light(
            "foot" + k,
            (x - 0.025, -0.244, 0.054),
            ("2ac2e9", "ff5f1c")[i],
            0.00069,
            (x + 0.025, -0.244, 0.054),
            r=0.023,
            reach=0.155,
            shadow=0.23,
        )
        s.light(
            "wing" + k,
            (x - 0.041, -0.369, 0.093),
            ("67b2e9", "ff8059")[i],
            0.0024,
            (x + 0.044, -0.39, 0.084),
            r=0.045,
            reach=0.47,
            shadow=0.57,
            target=(x, -0.145, 0.136),
            cone=(65, 28),
        )


def space(s):
    s.air("15203a", "101120", "180d10", "132740", 0.063, 0.738)
    s.power("fill", 0.0078, "a8b3c8")
    s.power("blue", 0.017, "326dae")
    s.power("alley", 0.018, "903043")
    s.power("rail", 0.052, "548ce6")
    s.power("rim1", 0.054, "378585")
    s.power("rim2", 0.036, "e6340f")
    s.power("vermillion", 0.006, "ce280d")
    s.power("topfill", 0.003, "a96f46")
    s.power("key", 0)
    s.power("feet", 0.0019, "ef6b33")
    s.lit("Lpilot", 0.063)
    s.lit("Rpilot", 0.074)
    s.lit("gatetube", 0.002)
    s.lit("Lrim", 0.043)
    s.lit("Rrim", 0.052)
    s.lit("greenLED", 0.05)
    s.lit("dream", 0.0057)
    s.lit("juice", 0.051)
    s.lit("cold", 0.048)


def hand_light(s, q=None, t=0.0, scene=None):
    # Copper plungers carry little incandescent bulbs, with a softer afterglow
    # on the enamel at each contact. No light travels down a measured path.
    for j, k in enumerate("LR"):
        a = q.power(t, j) if q is not None else 0.0
        ready = 0.72 if scene == "pact" and (t >= 1.285 and j == 0 or t >= 4.02) else 0.0
        warmth = 0.12 + 0.032 * j
        s.lit("strike" + k, 0.12 + 2.46 * a + ready)
        s.lit(k + "rim", warmth + 0.343 * a)
        s.lit(k + "pilot", 0.043 + 0.167 * a)
        s.power("wing" + k, 0.201 + 0.249 * a + 0.131 * ready)
        s.power("foot" + k, 0.13 + 1.93 * a + ready * 0.33)


def hush(s):
    for j, k in enumerate("LR"):
        s.power("wing" + k, 0.0)
        s.power("foot" + k, 0.0)
