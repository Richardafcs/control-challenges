"""100 Hz reference policies. Inputs are a public layout, time and sensor data.
The low-level PiPER model converts world-space requests to joint motor targets.
"""

import itertools
from bisect import bisect_right
from collections import deque
from math import tan
from statistics import median


def mix(a, b, r):
    r = max(0.0, min(1.0, r))
    v = r * r * (3 - 2 * r)
    return tuple(x + (y - x) * v for x, y in zip(a, b))


def keyframes(t, frames):
    for (t0, c0), (t1, c1) in itertools.pairwise(frames):
        if t < t1:
            return mix(c0, c1, (t - t0) / (t1 - t0))
    return frames[-1][1]


class Policy:
    def __init__(self, layout, home, masked=False):
        self.s = sorted(layout.stations, key=lambda item: item[1])
        self.tgt = layout.target
        self.home = home
        self.masked = masked
        self.step = getattr(self, layout.task)
        self.loads = [[], []]
        self.zero = [[], []]
        self.chosen = None
        self.history = deque([0.0] * 16, maxlen=16)
        self.stroke = 0.0
        self.theta = 0.0
        self.speed = 0.0
        self.last = None
        self.phase = "ready"

    def weigh(self, t, read):
        if t < 0.40:
            for i, side in enumerate("LR"):
                self.zero[i].append(dict(read)[side])
        if 1.55 <= t < 1.83:
            for i, side in enumerate("LR"):
                self.loads[i].append(dict(read)[side])
        if self.chosen is None and t >= 1.83:
            weight = [median(a) - median(b) for a, b in zip(self.loads, self.zero)]
            self.chosen = 0 if self.masked else int(weight[1] > weight[0])
        phases = ("align", "lower", "grip", "lift", "weigh", "sort", "place", "release", "retreat")
        self.phase = phases[bisect_right((0.45, 0.87, 1.11, 1.55, 1.83, 2.73, 3.25, 3.55), t)]
        out = []
        for i, (_, x, y) in enumerate(self.s):
            X, Y = self.tgt if i == self.chosen else (x, y)

            def at(z, g=0.0, xy=(x, y)):
                return *xy, z, g

            def to(z, g=0.0, xy=(X, Y)):
                return *xy, z, g

            out.append(
                keyframes(
                    t,
                    [
                        (0, self.home[i]),
                        (0.45, at(0.112, 0.032)),
                        (0.87, at(0.018, 0.032)),
                        (1.04, at(0.018)),
                        (1.11, at(0.018)),
                        (1.53, at(0.113)),
                        (1.84, at(0.113)),
                        (2.73, to(0.113)),
                        (3.18, to(0.019)),
                        (3.25, to(0.019)),
                        (3.45, to(0.019, 0.033)),
                        (3.55, to(0.019, 0.033)),
                        (4.09, to(0.138, 0.033)),
                    ],
                )
            )
        return out

    def gate(self, t, read):
        objects = {kind: (x, y) for kind, x, y in self.s}
        u, v = objects["button"]
        x, y = objects["parcel"]
        i = int(u > 0)
        if 0.46 <= t < 2.94:
            dz = 0.058 - self.stroke if self.masked else read - 0.014
            self.stroke = max(0.0, min(0.098, self.stroke + max(-0.00122, min(0.00122, 0.092 * dz))))
        press = (u, v, 0.1331 - self.stroke, 0.003)
        button = keyframes(
            t, [(0, self.home[i]), (0.46, press), (2.94, press), (3.6, (u, v, 0.167, 0.014))]
        )
        a = (x, y + 0.045, 0.038, 0.002)
        b = (x, self.tgt[1] + 0.0267, 0.038, 0.002)
        hand = keyframes(
            t,
            [
                (0, self.home[1 - i]),
                (0.53, (a[0], a[1], 0.106, 0.002)),
                (1.04, a),
                (1.53, a),
                (2.66, b),
                (2.78, b),
                (3.37, (*b[:2], 0.135, 0.002)),
                (3.88, self.home[1 - i]),
            ],
        )
        phases = ("align", "press", "push", "clear", "reset")
        self.phase = phases[bisect_right((0.46, 1.53, 2.78, 2.94), t)]
        return [hand, button] if i else [button, hand]

    def beam(self, t, read):
        x = read
        if self.masked and t >= 2.30:
            x = self.tgt[0]
        if self.last is not None:
            self.speed = 0.86 * self.speed + 14 * (x - self.last)
        self.last = x
        # A rolling sphere accelerates at about 7*theta m/s² on a small slope.
        # Tilt history predicts the portion of velocity not yet seen in delayed x.
        predicted = self.speed + 0.68 * sum(self.history) / len(self.history)
        desired = max(-0.125, min(0.125, 2.35 * (self.tgt[0] - x) - 1.06 * predicted))
        self.theta += max(-0.012, min(0.012, 0.30 * (desired - self.theta)))
        self.history.append(self.theta)
        self.phase = "steer" if t < 1.4 else ("catch" if abs(x - self.tgt[0]) > 0.012 else "hold")
        return [(u, v, 0.1106 - u * tan(self.theta), 0.003) for kind, u, v in self.s if kind == "pad"]
