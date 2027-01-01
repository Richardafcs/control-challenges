"""A second beam policy designed after inspecting the initial reference study."""

import argparse
import json
from collections import deque
from math import copysign, tan

from policy import Policy
from run import simulate
from scenes import Test


class BrakingPolicy(Policy):
    """Hold slightly inside the goal band, then counter a measured escape."""

    limit = 0.152
    buffer = 0.007
    fast = True

    def __init__(self, layout, home, masked=False):
        super().__init__(layout, home, masked)
        self.recent = deque(maxlen=9)
        self.still = 0
        self.armed = False
        self.remaining = 0
        self.brake_angle = 0.0
        self.has_braked = False

    def beam(self, t, read):
        goal = self.tgt[0]
        x = goal if self.masked and t >= 2.30 else read
        # Use only part of the ±12 mm tolerance when the target is near an end.
        # Return to the centre of the band once a disturbance has been detected.
        reserve = min(self.buffer, max(0.0, abs(goal) - 0.062)) if not self.has_braked else 0.0
        safe_goal = goal - copysign(reserve, goal)
        e = safe_goal - x
        if self.last is not None:
            self.speed = 0.86 * self.speed + 14 * (x - self.last)
        self.last = x
        self.recent.append(x)
        predicted = self.speed + 0.68 * sum(self.history) / len(self.history)
        # Arm only after a short quiet interval. Combining a displacement
        # and velocity test avoids triggering repeatedly on noisy reversals.
        self.still = self.still + 1 if abs(e) < 0.009 and abs(self.speed) < 0.067 else 0
        if self.still >= 21:
            self.armed = True
        if self.armed and self.fast:
            a = self.recent
            delta = 0.5 * (a[-1] + a[-2] - a[0] - a[1])
            if abs(delta) > 0.009 and delta * e < 0 and abs(self.speed) > 0.065:
                self.brake_angle = -copysign(self.limit, delta)
                self.armed = False
                self.remaining = 12
                self.has_braked = True
        if self.remaining:
            self.remaining -= 1
            desired, gain, slew = self.brake_angle, 0.75, 0.030
            self.phase = "brake"
        else:
            desired = max(-self.limit, min(self.limit, 2.35 * e - 1.06 * predicted))
            gain, slew = 0.30, 0.012
            self.phase = "steer" if t < 1.4 else ("catch" if abs(x - goal) > 0.012 else "hold")
        self.theta += max(-slew, min(slew, gain * (desired - self.theta)))
        self.history.append(self.theta)
        return [(u, v, 0.1106 - u * tan(self.theta), 0.003) for kind, u, v in self.s if kind == "pad"]


class TiltOnly(BrakingPolicy):
    buffer = 0.0
    fast = False


class WithMargin(BrakingPolicy):
    fast = False


class WithoutMargin(BrakingPolicy):
    buffer = 0.0


VIEWS = {
    "reference": Policy,
    "tilt": TiltOnly,
    "margin": WithMargin,
    "fast": WithoutMargin,
    "braking": BrakingPolicy,
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("seed", type=int)
    p.add_argument("--flip", action="store_true")
    p.add_argument("--stress", action="store_true")
    p.add_argument("--mode", choices=VIEWS, default="braking")
    a = p.parse_args()
    result = simulate(Test("beam", a.seed, a.flip, a.stress), controller=VIEWS[a.mode])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
