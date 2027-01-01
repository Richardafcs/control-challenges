"""Reproducible environment draws. No policy is imported here."""

import random
from dataclasses import dataclass
from math import sin, tau

from .spec import GOAL, RESTITUTION, WY, WZ, Y0, Z0, G, H


@dataclass(frozen=True)
class Case:
    seed: int
    mode: str = "standard"
    flip: bool = False
    goal: int = GOAL


@dataclass(frozen=True)
class Scene:
    start: tuple
    restitution: tuple
    phase: tuple
    amplitudes: tuple
    omega: tuple
    window: tuple
    jets: tuple
    lag: int
    image_noise: float
    lost: float
    camera_seed: int

    def gate(self, t):
        return (
            Y0 + self.amplitudes[0] * sin(self.phase[0] + t * self.omega[0]),
            Z0 + self.amplitudes[1] * sin(self.phase[1] + t * self.omega[1]),
        )


def draw(case):
    if case.mode not in ("standard", "stress", "shift"):
        raise ValueError("Unknown rally mode")
    if not isinstance(case.goal, int) or not 1 <= case.goal <= 64:
        raise ValueError("Request 1 to 64 consecutive transfers")
    rng = random.Random(int(case.seed))
    hard = case.mode != "standard"
    shifted = case.mode == "shift"
    u = rng.uniform
    sign = 1 if rng.getrandbits(1) else -1
    z = u(0.395, 0.501)
    vz = u(-0.45, -0.10)
    vx = sign * u(0.29, 0.49)
    vy = u(-0.09, 0.09)
    t = (vz - G * H / 2 + ((vz - G * H / 2) ** 2 + 2 * G * (z - 0.134)) ** 0.5) / G
    x = sign * u(0.163, 0.201) - vx * t
    y = Y0 + u(-0.026, 0.026) - vy * t
    variation = 0.012 if not hard else 0.027
    rest = tuple(RESTITUTION + u(-variation, variation) for _ in range(2))
    phase = u(0, tau), u(0, tau)
    amp = u(0.018, 0.032), u(0.055, 0.076)
    excursion = 0.04 if not hard else 0.10
    omega = tuple(c * (1 + u(-excursion, excursion)) for c in (WY, WZ))
    if shifted:
        omega = tuple(c * rng.choice([u(0.74, 0.86), u(1.14, 1.26)]) for c in (WY, WZ))
    window = (0.065, 0.071) if not hard else (0.057, 0.061)
    jets = []
    # Longer episodes have the same serve and observation sequence as short ones.
    for i in range(max(case.goal, GOAL)):
        side = (-1 if rng.getrandbits(1) else 1) * (-1 if case.flip else 1)
        speed = u(0.045, 0.087) if not hard else u(0.08, 0.135)
        jets.append((side * u(-0.035, 0.035), side * speed, side * u(-0.036, 0.036)))
        if i + 1 == GOAL:
            camera_seed = rng.getrandbits(64)
    lag = 1 if not hard else (3 if shifted else 2)
    return Scene(
        (x, y, z, vx, vy, vz),
        rest,
        phase,
        amp,
        omega,
        window,
        tuple(jets),
        lag,
        0.15 if not hard else (0.41 if shifted else 0.30),
        0.012 if not hard else (0.075 if shifted else 0.045),
        camera_seed,
    )
