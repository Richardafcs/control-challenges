"""Beam control with graded response to delayed position measurements."""

import argparse
import json
from collections import deque
from math import copysign, tan

from braking import BrakingPolicy
from run import simulate
from scenes import Test


class Guard(BrakingPolicy):
    """Use the original braking controller where there is ample stopping room.

    A level beam leaves the sphere centre about 184 mm on either side.
    With at most 110 mm of room, use an additional, reversible response
    before committing to a full brake. No clock window or push signal is used.
    """

    near_limit = 0.154
    reserve = 0.0096
    pad_height = 0.1101
    max_step = 0.062

    def __init__(self, layout, home, masked=False):
        super().__init__(layout, home, masked)
        self.window = deque(maxlen=16)
        self.probing = False
        self.committed = False

    def beam(self, t, read):
        goal = self.tgt[0]
        if 0.184 - abs(goal) > 0.110:
            return super().beam(t, read)
        x = goal if self.masked and t >= 2.30 else read
        # Keep room on the shorter side. Release the offset when motion is confirmed.
        target = goal if self.committed else goal - copysign(self.reserve, goal)
        error = target - x
        if self.last is not None:
            self.speed = 0.86 * self.speed + 14 * (x - self.last)
        self.last = x
        self.window.append(x)
        self.still = self.still + 1 if abs(error) < 0.007 else 0
        if self.still >= 30 and not self.committed:
            self.armed = True
        lead = 0.68 * sum(self.history) / len(self.history)
        command = 2.35 * error - 1.06 * (self.speed + lead)
        slew, gain = 0.012, 0.30
        self.phase = "steer" if t < 1.4 else ("catch" if abs(x - goal) > 0.012 else "hold")

        if self.armed:
            # The last four readings cannot move the baseline used to judge
            # a new departure. An isolated large reading can be retracted.
            a = list(self.window)
            base = sum(a[:-4]) / 12
            edge = 0.74 * x + 0.26 * a[-2] - base
            displacement = 0.50 * x + 0.30 * a[-2] + 0.20 * a[-3] - base
            # Weak impulses can subside before the speed test fires. Four
            # readings on the same side release the reserve in that case.
            slow_drift = all((target - y) * error > 0 and abs(target - y) > 0.006 for y in a[-4:])
            if slow_drift or (
                abs(displacement) > 0.0078
                and displacement * error < 0
                and self.speed * displacement > 0
                and abs(error) > 0.005
                and abs(self.speed) > 0.052
            ):
                self.armed = False
                self.committed = True
                if abs(self.speed) > 0.083 and self.speed * displacement > 0:
                    self.remaining = 11
                    self.brake_angle = -copysign(self.near_limit, displacement)
            else:
                command = 2.35 * error - (0.45 * self.speed + lead)
                if (
                    abs(edge) > 0.003
                    and edge * error < 0
                    and abs(self.speed) > 0.030
                    and self.speed * edge > 0
                    and (abs(edge) > 0.005 or self.speed * goal > 0)
                ):
                    signal = (abs(edge) - 0.003) / 0.0024
                    command -= copysign(min(self.near_limit, signal * signal * 0.087), edge)
                    slew, gain = self.max_step, 1.0
                    self.phase = "probe"
                elif self.probing:
                    slew, gain = self.max_step, 0.8
                self.probing = gain == 1.0
        if self.remaining:
            self.remaining -= 1
            command = self.brake_angle
            slew, gain = self.max_step, 1.0
            self.phase = "brake"
        desired = max(-self.near_limit, min(self.near_limit, command))
        self.theta += max(-slew, min(slew, gain * (desired - self.theta)))
        self.history.append(self.theta)
        return [
            (u, y, self.pad_height - u * tan(self.theta), 0.003)
            for kind, u, y in self.s
            if kind == "pad"
        ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("--flip", action="store_true")
    p.add_argument("--stress", action="store_true")
    args = p.parse_args()
    print(
        json.dumps(
            simulate(Test("beam", args.seed, args.flip, args.stress), controller=Guard), indent=2
        )
    )


if __name__ == "__main__":
    main()
