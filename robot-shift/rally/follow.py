"""An optional refinement of the frozen Window Rally reference policy.

Both switches use only the same time-stamped RGB and servo observations as
Player. The paired ablations keep one change at a time. No episode state
is kept when a new player is constructed.
"""

from dataclasses import replace
from math import atan2, hypot

import numpy as np

from .player import AIM, Player, line
from .spec import GATE_HALF, WZ, Y0, Z0, G, R


class Follow(Player):
    """Retain several height estimates on serve, then update only the late roll."""

    refine_serve = True
    refine_roll = True

    def __init__(self):
        super().__init__()
        self.envelope = None

    def fit_gate(self):
        super().fit_gate()
        self.envelope = None
        if not self.refine_serve or self.stamp > 0.29 or len(self.gates) < 6 or not self.waves:
            return
        # Very little of a period is visible at serve. Instead of betting
        # everything on a single extrapolation, retain several plausible
        # sinusoids with soft priors on amplitude and frequency.
        history = np.asarray(self.gates)
        rates = WZ * np.linspace(0.70, 1.30, 31)
        phase = rates[:, None] * (history[:, 0] - history[-1, 0])
        s, c = np.sin(phase), np.cos(phase)
        ss, cc, sc = (s * s).sum(axis=1), (c * c).sum(axis=1), (s * c).sum(axis=1)
        det = ss * cc - sc**2
        z = history[:, 2] - Z0
        u, v = s @ z, c @ z
        m, n = (cc * u - sc * v) / det, (ss * v - sc * u) / det
        loss = (z @ z - m * u - n * v) / 0.00155**2
        prior = ((rates / WZ - 1) / 0.24) ** 2 + ((np.hypot(m, n) - 0.065) / 0.008) ** 2
        cost = loss + prior
        weights = np.exp(-0.5 * (cost - cost.min()))
        self.envelope = (rates, m, n, weights / weights.sum(), self.stamp)

    def gate_at(self, future):
        y, z = super().gate_at(future)
        if self.envelope is not None:
            w, m, n, weights, stamp = self.envelope
            angle = w * (future - stamp)
            z = Z0 + float(weights @ (m * np.sin(angle) + n * np.cos(angle)))
        return y, z

    def predict(self, now):
        # Trigger a fresh fit for every observation of the initial serve.
        if now < 0.30 and self.refine_serve:
            self.fitted = -1.0
        super().predict(now)
        st = self.plan
        if st is None:
            return
        remaining = st.time - now
        if now < 0.30:
            if self.refine_serve and 0.033 < remaining < 0.060:
                self.fitted = -1.0
                self.fit_gate()
                t, y, z = st.crossing
                gz = self.gate_at(t)[1]
                # Adjust speed, without moving the scheduled point of contact.
                correction = np.clip(0.60 * (gz - z) / (t - st.time), -0.045, 0.045)
                self.plan = replace(st, crossing=(t, y, gz), lift=float(st.lift + correction))
        elif self.refine_roll and 0.026 < remaining < 0.067 and len(self.flight) >= 12:
            self.trim(st)

    def trim(self, st):
        a = np.asarray(self.flight)
        p, v = line(a[-14:])
        if abs(v[0]) < 0.52 or p[0] * v[0] <= 0:
            return
        # Estimate when the trailing edge cleared, then add the 8 ms to
        # the middle of a gust. All times below are relative to the last image.
        knot = (GATE_HALF + R - abs(p[0])) / abs(v[0]) + 0.008
        t = a[:, 0] - a[-1, 0]
        if not t[0] + 0.04 < knot < -0.034:
            return
        design = np.column_stack((np.ones(len(t)), t, np.minimum(0, t - knot)))
        gram = design.T @ design
        gram[2, 2] += 0.014**2
        yc, vy, jump = np.linalg.solve(gram, design.T @ a[:, 2])
        # If a noisy segment suggests an excessive velocity change, refit
        # position and post-gust velocity conditional on a bounded change.
        if abs(jump) > 0.138:
            cap = np.clip(jump, -0.138, 0.138)
            residual = a[:, 2] - design[:, 2] * cap
            yc, vy = np.linalg.solve(gram[:2, :2], design[:, :2].T @ residual)
        dt = st.time - a[-1, 0]
        y = yc + vy * dt
        x = st.landing[0]
        f = abs(x) / (abs(x) + AIM)
        flight = (st.crossing[0] - st.time) / f
        # Aim through this window while leaving a playable angle for
        # the return. 220 ms approximates half of the following flight.
        ahead = self.gate_at(st.time + flight + 0.220)[0]
        desired = 0.62 * (y - Y0 + (st.crossing[1] - y) / f) + 0.34 * (ahead - Y0)
        ty = Y0 + max(-0.050, min(0.050, desired))
        dy = (ty - y) / flight - vy
        dx = abs(v[0]) + (abs(x) + AIM) / flight
        dz = 0.5 * G * flight + G * dt - v[2]
        roll = -atan2(dy, hypot(dx, dz))
        target = st.target.copy()
        target[4] += max(-0.032, min(0.032, roll - target[4]))
        self.plan = replace(st, target=target)


class ServeOnly(Follow):
    """Only refine the height estimate and launch speed at serve."""

    refine_roll = False


class RollOnly(Follow):
    """Only trim the roll after the opening serve."""

    refine_serve = False
