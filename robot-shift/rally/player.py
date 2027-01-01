"""Pixel-only ball and gate tracking plus a feedback interception controller.

The entry point is Player.step(view). This module does not import the
environment, the sampler or a source of private measurements.
"""

from collections import deque
from dataclasses import dataclass
from math import asin, atan2, cos, hypot, sin, sqrt

import numpy as np

from .spec import (
    CENTRE,
    DT,
    HOME,
    PPM,
    RESTITUTION,
    THICK,
    WIDTH,
    WY,
    WZ,
    Y0,
    Y_MID,
    Z0,
    Z_MID,
    G,
    H,
    R,
)

HIT = 0.134
AIM = 0.18
LINEAR = np.array((0.0, 0.0, 0.5 * G))


def peak(values, size, width):
    count = np.bincount(values, minlength=size)
    # Sliding support count rejects isolated highlights.
    hist = np.cumsum(np.pad(count, (width + 1, width)))
    hist = hist[2 * width + 1 :] - hist[: -2 * width - 1]
    best = hist.argmax()
    return best


def locate(a):
    # Dense orange blob in two projections. An isolated moving reflection
    # has a similar hue but occupies fewer than ten pixels.
    yy, xx = np.nonzero(a[:, :, 0] > 180)
    if len(xx) < 29:
        return None
    x = peak(xx, a.shape[1], 4)
    near = abs(xx - x) <= 6
    if near.sum() < 29:
        return None
    y = peak(yy[near], a.shape[0], 4)
    near &= abs(yy - y) <= 6
    if near.sum() < 29:
        return None
    x, y = xx[near], yy[near]
    return float(x.mean()), float(y.mean())


def aperture(a):
    roi = a[:, WIDTH // 2 - 5 : WIDTH // 2 + 5]
    rows = np.nonzero(((roi[:, :, 1] > 200) & (roi[:, :, 0] < 150)).sum(axis=1) >= 3)[0]
    if len(rows) < 4 or rows[-1] - rows[0] < 22:
        return None
    return 0.5 * (int(rows[0]) + int(rows[-1]))


def see(images):
    u, v = CENTRE
    b1, b2 = map(locate, images)
    ball = None
    if b1 and b2 and abs(b1[0] - b2[0]) < 4.5:
        ball = ((0.5 * (b1[0] + b2[0]) - u) / PPM, Y_MID + (v - b2[1]) / PPM, Z_MID + (v - b1[1]) / PPM)
    front, top = map(aperture, images)
    gate = (
        None if front is None or top is None else (Y_MID + (v - top) / PPM, Z_MID + (v - front) / PPM)
    )
    return ball, gate


@dataclass
class Strike:
    side: int
    time: float
    target: np.ndarray
    lift: float
    landing: tuple
    crossing: tuple


def line(a):
    t = a[:, 0] - a[-1, 0]
    avg = t.mean()
    centred = t - avg
    p = a[:, 1:] + t[:, None] ** 2 * LINEAR
    velocity = centred @ p / (centred @ centred)
    return p.mean(axis=0) - avg * velocity, velocity


class Player:
    """Fit short ball flights and the two oscillators in the moving window."""

    segment_flight = True
    adapt_period = True
    track_window = True
    use_later_images = True

    def __init__(self):
        self.gates = deque(maxlen=72)
        self.flight = deque(maxlen=28)
        self.plan = None
        self.stamp = -1.0
        self.ball = None
        self.gate = None
        self.waves = None
        self.fitted = -1.0

    def update(self, view):
        if view.stamp <= self.stamp:
            return
        self.stamp = view.stamp
        self.ball, self.gate = see(view.images)
        if self.gate is not None:
            self.gates.append((self.stamp, *self.gate))
        if self.ball is None:
            return
        if len(self.flight) > 1:
            prev = self.flight[-1]
            # Reinitialise on a visible bounce, without a contact bit.
            if (
                prev[3] < 0.19
                and self.ball[2] > prev[3] + 0.008
                and (
                    self.flight[-2][3] > prev[3]
                    or self.flight[-2][3] > self.ball[2]
                    or (len(self.flight) > 3 and self.flight[-4][3] > prev[3])
                )
            ):
                self.flight.clear()
        self.flight.append((self.stamp, *self.ball))

    def fit_gate(self):
        if not self.track_window or len(self.gates) < 4:
            self.waves = None
            return
        if self.stamp - self.fitted < 0.039:
            return
        self.fitted = self.stamp
        a = np.array(self.gates)
        self.waves = []
        for index, rate, centre, scale in ((1, WY, Y0, 0.025), (2, WZ, Z0, 0.065)):
            # At each candidate frequency, fit phase and magnitude linearly.
            # A weak prior stabilises the fit when only the serve is visible.
            freqs = rate * np.linspace(0.66, 1.34, 35) if self.adapt_period else np.asarray([rate])
            angle = freqs[:, None] * a[:, 0]
            sn, cs = np.sin(angle), np.cos(angle)
            ss, cc, sc = (sn * sn).sum(axis=1), (cs * cs).sum(axis=1), (sn * cs).sum(axis=1)
            det = ss * cc - sc**2
            z = a[:, index] - centre
            u, v = sn @ z, cs @ z
            m, n = (cc * u - sc * v) / det, (ss * v - sc * u) / det
            loss = np.sum(z**2) - m * u - n * v
            prior = ((freqs / rate - 1) / 0.19) ** 2 + ((np.hypot(m, n) - scale) / 0.010) ** 2
            best = np.argmin(loss + 0.00145**2 * prior)
            self.waves.append((float(freqs[best]), float(m[best]), float(n[best])))

    def gate_at(self, future):
        if self.waves is None:
            return Y0, Z0
        return tuple(
            c + a * sin(w * future) + b * cos(w * future) for c, (w, a, b) in zip((Y0, Z0), self.waves)
        )

    def predict(self, now):
        if len(self.flight) < 6:
            return
        a = np.array(self.flight)
        p, v = line(a[-14:])
        # Fit a change in lateral velocity as the ball leaves the gate.
        # The knot is estimated from the two images near x=0. Regularising
        # the slope change resists spurious velocity from camera wobble.
        if self.segment_flight and len(a) >= 12 and abs(v[0]) > 0.52:
            depart = a[-1, 0] - p[0] / v[0] + 0.032
            past = a[:, 0] - a[-1, 0]
            knot = depart - a[-1, 0]
            if past[0] + 0.04 < knot < -0.035:
                design = np.column_stack([np.ones(len(a)), past, np.minimum(0.0, past - knot)])
                lhs = design.T @ design
                lhs[2, 2] += 0.014**2
                p[1], v[1], _ = np.linalg.solve(lhs, design.T @ a[:, 2])
        x, y, z = p
        vx, vy, vz = v
        fall = vz * vz + 2 * G * (z - HIT)
        if fall <= 0:
            return
        down = sqrt(fall)
        duration = (vz + down) / G
        t = float(a[-1, 0] + duration)
        if not 0.060 < t - now < 0.52:
            return
        x += vx * duration
        y += vy * duration
        if not 0.09 < abs(x) < 0.29 or abs(y - Y0) > 0.103 or vx * x < 0.008:
            return
        side = int(x > 0)
        if self.plan and side == self.plan.side and now > self.plan.time - 0.066:
            return
        # Iterate travel time because the height at crossing depends on
        # the crossing time. f is the fraction of a flight to the gate.
        f = abs(x) / (abs(x) + AIM)
        travel = 0.445
        self.fit_gate()
        for _ in range(4):
            gy, gz = self.gate_at(t + travel * f)
            travel = sqrt(2 * (max(0.264, gz) - HIT) / (G * f * (1 - f)))
        tx = AIM if side == 0 else -AIM
        ty = Y0 + max(-0.043, min(0.043, 0.62 * (y - Y0 + (gy - y) / f)))
        vx2 = (tx - x) / travel
        vy2 = (ty - y) / travel
        vz2 = 0.5 * G * travel
        # On a frictionless face the velocity change is normal to the face.
        dx, dy, dz = vx2 - vx, vy2 - vy, vz2 + down
        norm = hypot(dx, dy, dz)
        nx, ny, nz = dx / norm, dy / norm, dz / norm
        pitch, roll = atan2(nx, nz), -asin(ny)
        # Account for Euler gravity and the small effective mass of the arm.
        e = RESTITUTION - 0.004
        rise = (norm / (1 + e) + vx * nx + vy * ny + (-down + 0.5 * G * H) * nz) / nz
        target = np.array(
            (x - (R + THICK) * nx, y - (R + THICK) * ny, HIT - (R + THICK) * nz, pitch, roll)
        )
        self.plan = Strike(
            side, t, target, float(max(-0.30, min(0.72, rise))), (x, y, HIT), (t + travel * f, gy, gz)
        )

    @staticmethod
    def move(q, v, goal, speed, remain):
        # One step of a cubic Hermite trajectory with prescribed end velocity.
        remain = max(0.032, remain)
        u = DT / remain
        return (
            v
            + (3 * (goal - q) / remain - 2 * v - speed) * u
            + (v + speed - 2 * (goal - q) / remain) * u**2
        )

    def action(self, view):
        result = []
        for i, (q, v) in enumerate(zip(view.reference, view.velocity)):
            strike = self.plan
            delta = strike.time - view.time if strike else None
            if strike is None or i != strike.side or delta < -0.043:
                result.append(self.move(q, v, np.asarray(HOME[i]), 0.0, 0.135))
                continue
            goal = strike.target
            lift = strike.lift
            cmd = self.move(q, v, goal, 0.0, delta - 0.080)
            horizon = max(0.038, delta - 0.052)
            cmd[2] = self.move(q[2], v[2], goal[2] + (horizon - delta) * lift, lift, horizon)
            result.append(cmd)
        return result

    def step(self, view):
        if self.use_later_images or view.time < 0.32:
            self.update(view)
            self.predict(view.time)
        return self.action(view)


class UniformFlight(Player):
    """Use one lateral slope across the gust, with all other visual feedback."""

    segment_flight = False


class FixedPeriod(Player):
    """Track phase and amplitude, but extrapolate at the nominal rates."""

    adapt_period = False


class FixedWindow(Player):
    """Uses ball feedback throughout but always aims at the mean gate position."""

    track_window = False


class OpeningOnly(Player):
    """Lose both cameras after the initial serve."""

    use_later_images = False
