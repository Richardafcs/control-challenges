"""Delayed beam feedback with staged reserve and a noise-sensitive warning."""

import argparse
import json
from collections import deque
from math import copysign, tan

from braking import BrakingPolicy
from run import simulate
from scenes import Test


class AdaptiveBrake(BrakingPolicy):
    """Track an interior setpoint while leaving room to capture weak disturbances.

    Use the previous brake when the target has more room. The tighter branch
    learns sensor jitter from past readings and needs evidence both of motion
    away from the setpoint and of a change from the recent local baseline.
    """

    fast_step = 0.062
    peak = 0.154
    entry_margin = 0.005

    def __init__(self, layout, home, masked=False):
        super().__init__(layout, home, masked)
        self.samples = deque(maxlen=16)
        self.released = False
        self.rebound = 0.0
        self.charge = 0.0
        self.probing = False
        self.reserve = 0.0
        self.squared = 0.0
        self.count = 0
        self.jitter = 0.0

    def prepare(self, x, goal, direction):
        self.samples.append(x)
        a = list(self.samples)
        if len(a) > 3 and not self.armed and not self.released:
            # A second difference removes a constant roll velocity. Its noise
            # variance is 6 sigma^2 for independent equal-variance errors.
            self.count += 1
            self.squared += (a[-1] - 2 * a[-2] + a[-3]) ** 2
            self.jitter = (self.squared / (6 * self.count)) ** 0.5
        first = self.entry_margin
        close = len(a) > 8 and abs(goal - direction * first - sum(a[-8:]) / 8) < 0.011
        self.still = self.still + 1 if close else 0
        if self.still >= 59 and not self.released:
            self.armed = True
        # Leave room for the natural settling swing first. Increase the
        # target offset only after approaching the band, then arm later.
        if self.still >= 29 and not self.released:
            self.charge = min(1.0, self.charge + 0.01 / 0.82)
        risk = max(0.0, min(1.0, (abs(goal) - 0.082) / 0.013))
        final = 0.0099 - (1.0 - risk) * 0.0029
        self.reserve = first + (final - first) * self.charge if not self.released else 0.0
        return a

    def beam(self, t, read):
        goal = self.tgt[0]
        if abs(goal) < 0.079:
            return super().beam(t, read)
        x = read if not self.masked or t < 2.30 else goal
        if self.last is not None:
            self.speed = 0.86 * self.speed + 14 * (x - self.last)
        self.last = x
        sign = copysign(1.0, goal)
        a = self.prepare(x, goal, sign)
        target = goal - sign * self.reserve
        error = target - x
        lead = 0.68 * sum(self.history) / len(self.history)
        command = 2.35 * error - 1.06 * (self.speed + lead)
        step, alpha = 0.012, 0.30
        self.phase = "steer" if not self.released else ("catch" if abs(error) > 0.012 else "hold")

        if self.armed:
            base = sum(a[:-4]) / 12
            tip = 0.62 * x + 0.30 * a[-2] + 0.08 * a[-3] - goal + sign * self.reserve
            delta = 0.5 * x + 0.3 * a[-2] + 0.2 * a[-3] - base
            # Four consistent samples permit releasing the reserve even for
            # a weak impulse. Only strong evidence starts a sustained brake.
            drift = (
                abs(error) > 0.006
                and abs(delta) > 0.005
                and (x - a[-9]) * delta > 0
                and all((target - y) * error > 0 and abs(target - y) > 0.005 for y in a[-4:])
            )
            confirmed = (
                (drift or abs(delta) > 0.0105)
                and delta * error < 0
                and self.speed * delta > 0
                and abs(error) > 0.0045
                and abs(self.speed) > 0.046
            )
            if confirmed:
                self.armed = False
                self.released = True
                if abs(self.speed) > 0.085 and abs(delta) > 0.008:
                    self.remaining = 11
                    self.brake_angle = -copysign(self.peak, delta)
            else:
                smooth = x - sum(a[-5:]) / 5
                command = 2.35 * (error + smooth * 0.4) - (0.60 * self.speed + 1.06 * lead)
                self.phase = "hold"
                threshold = 0.0024 + max(0.0, min(0.0007, (self.jitter - 0.00172) * 1.3))
                # Provisional response only towards the nearer end. If it
                # subsides, briefly counter part of the commanded tilt.
                if (
                    sign * tip > threshold
                    and tip * error < 0
                    and self.speed * sign > 0.023
                    and sign * delta > 0.0008
                ):
                    signal = (abs(tip) - threshold) / 0.0024
                    command -= copysign(min(self.peak, signal**2 * 0.086), tip)
                    step, alpha = self.fast_step, 1.0
                    self.phase = "probe"
                    predicted = self.theta + max(-step, min(step, command - self.theta))
                    self.rebound += max(0.0, -sign * predicted)
                elif self.rebound > 0:
                    correction = min(0.048, self.rebound * 0.46)
                    self.rebound = max(0.0, self.rebound - correction)
                    if self.rebound < 0.001:
                        self.rebound = 0.0
                    command += sign * correction * 0.21
                    step, alpha = self.fast_step, 0.72
                elif self.probing:
                    step, alpha = self.fast_step, 0.8
                self.probing = alpha == 1.0

        if self.remaining:
            self.remaining -= 1
            command = self.brake_angle
            step, alpha = self.fast_step, 1.0
            self.phase = "brake"
        desired = max(-self.peak, min(self.peak, command))
        self.theta += max(-step, min(step, alpha * (desired - self.theta)))
        self.history.append(self.theta)
        return [(u, v, 0.1101 - u * tan(self.theta), 0.003) for kind, u, v in self.s if kind == "pad"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("--flip", action="store_true")
    p.add_argument("--stress", action="store_true")
    p.add_argument("--shift", action="store_true", help="stress with changed delay, noise and timing")
    args = p.parse_args()
    case = Test("beam", args.seed, args.flip, args.stress or args.shift)
    if args.shift:
        from validate_guard import generator

        with generator("shift"):
            result = simulate(case, controller=AdaptiveBrake)
    else:
        result = simulate(case, controller=AdaptiveBrake)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
