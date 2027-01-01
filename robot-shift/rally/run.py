"""Play a Window Rally episode with a controller that receives only View objects."""

import argparse
import json
from collections import deque
from importlib import import_module
from math import sqrt

import numpy as np

from .camera import Camera
from .plant import Plant
from .scene import Case, draw
from .spec import CONTROL_HZ, GATE_HALF, GOAL, SUBSTEPS, TIMEOUT, Y0, H, R, View


def policy_class(spec):
    module, sep, name = spec.partition(":")
    if not sep or not module or not name:
        raise ValueError("Use module:Class")
    return getattr(import_module(module), name)


def margin(scene, t, x, y, z, vx, vy, vz):
    """A conservative lower bound on sphere clearance throughout one step.

    At the closest approach to the slab the ball presents its largest
    circular section. Bound vertical and lateral drift over the full step.
    Here vz is the velocity after the gravity update, as in MuJoCo Euler.
    """
    cross = max(0.0, abs(x + 0.5 * H * vx) - 0.5 * H * abs(vx) - GATE_HALF)
    if cross >= R:
        return float("inf")
    radius = sqrt(R * R - cross * cross)
    gy, gz = scene.gate(t + 0.5 * H)
    dy = abs(y + 0.5 * H * vy - gy) + 0.5 * H * (abs(vy) + scene.amplitudes[0] * scene.omega[0])
    dz = abs(z + 0.5 * H * vz - gz) + 0.5 * H * (abs(vz) + scene.amplitudes[1] * scene.omega[1])
    return min(scene.window[0] - dy, scene.window[1] - dz) - radius


def simulate(case, controller, observe=None, log=None):
    scene = draw(case)
    camera = Camera(scene)
    images = deque(maxlen=scene.lag + 1)
    user = controller()
    robot = Plant(scene.start)
    m, d, p, v = robot.m, robot.d, robot.p, robot.v
    gravity_step = m.opt.gravity[2] * H
    hits = crossed = completed = 0
    issued = 0
    total = round((TIMEOUT + max(0, case.goal - GOAL) * 0.65) * CONTROL_HZ)
    least = clear = float("inf")
    worst_hit = 0.0
    max_deviation = 0.0
    expect = int(p[0] > 0)
    launch_sign = 0
    jet_steps = 0
    jet = np.zeros(3)
    wait = False
    touch_pending = None
    reason = None
    elapsed = 0.0

    def event(t, kind, **kw):
        if log is not None:
            log.append({"time": round(float(t), 5), "kind": kind, "ball": p.tolist(), **kw})

    for k in range(total):
        now = k / CONTROL_HZ
        for j in range(SUBSTEPS):
            t = now + j * H
            robot.begin()
            if j == 0:
                pose = robot.measure()
                views = camera.frame(now, (*p, *scene.gate(now)), pose)
                images.append((now, views))
                stamp, rgb = images[0]
                view = View(now, stamp, rgb, robot.ref.copy(), robot.vel.copy(), pose.copy())
                request = user.step(view)
                if observe is not None:
                    observe(now, robot, user, view, scene)
                robot.command(request)
                issued += 1
            if d.ncon:
                reason = "unintended_contact"
                break
            if jet_steps:
                d.qfrc_applied[-3:] = jet
                jet_steps -= 1
            x = float(p[0])
            if abs(x) < 0.038:
                gap = margin(
                    scene,
                    t,
                    x,
                    float(p[1]),
                    float(p[2]),
                    float(v[0]),
                    float(v[1]),
                    float(v[2]) + gravity_step,
                )
                least = min(least, gap)
                clear = min(clear, gap)
                if gap <= 0:
                    reason = "window"
                    break
                if gap < float("inf") and not wait:
                    reason = "unexpected_crossing"
                    break
                if wait and -launch_sign * x >= R + GATE_HALF:
                    wait = False
                    crossed += 1
                    event(t, "clear", index=crossed, margin=float(clear))
                    clear = float("inf")
                    # A short lateral gust begins just after the trailing edge
                    # clears. It is identical up to sign in the two twins.
                    jet_steps = 8
                    jet = np.multiply(scene.jets[crossed - 1], m.body_mass[-1] / (jet_steps * H))
                    d.qfrc_applied[-3:] = jet
                    jet_steps -= 1
                    event(t, "wind", dv=scene.jets[crossed - 1])
            if p[2] < 0.023:
                reason = "drop"
                break
            if abs(x) > 0.356 or abs(p[1] - Y0) > 0.203 or p[2] > 0.54:
                reason = "out"
                break
            if p[2] < 0.255:
                idx = int(x > 0)
                if abs(x - d.xpos[robot.face[idx], 0]) < 0.078:
                    touch = robot.touch(idx, scene.restitution[idx])
                    if touch:
                        if touch["kind"] != "hit":
                            reason = touch["kind"]
                            break
                        if wait or idx != expect:
                            reason = "double_touch"
                            break
                        touch_pending = touch

            robot.advance(j)
            elapsed = t + H
            if touch_pending:
                hit = touch_pending
                idx = hit["side"]
                launch_sign = 2 * idx - 1
                if v[2] < 0.65 or -launch_sign * v[0] < 0.25:
                    reason = "bad_return"
                    break
                hits += 1
                worst_hit = max(worst_hit, hit["radial"])
                max_deviation = max(max_deviation, abs(hit["gap"]))
                if hits > 1:
                    completed += 1
                event(elapsed, **hit, index=hits, outgoing=tuple(v))
                expect = 1 - idx
                wait = True
                touch_pending = None
                if completed == case.goal:
                    reason = "pass"
                    break
        if reason is not None:
            break
    reason = reason or "timeout"
    if not (np.all(np.isfinite(d.qpos)) and np.all(np.isfinite(d.qvel))) or any(d.warning.number):
        reason = "solver"
    event(elapsed, "end", reason=reason)
    return {
        "seed": int(case.seed),
        "mode": case.mode,
        "flip": case.flip,
        "goal": case.goal,
        "passed": reason == "pass",
        "reason": reason,
        "seconds": round(elapsed, 5),
        "frames": issued,
        "returns": hits,
        "cleared": crossed,
        "completed": completed,
        "gate_mm": None if least == float("inf") else round(float(least) * 1000, 3),
        "radial_mm": round(worst_hit * 1000, 3),
        "max_gap_mm": round(max_deviation * 1000, 3),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("--mode", choices=("standard", "stress", "shift"), default="standard")
    p.add_argument("--policy", default="rally.player:Player")
    p.add_argument("--flip", action="store_true")
    p.add_argument("--goal", type=int, default=GOAL, help="number of complete transfers (1 to 64)")
    p.add_argument("--events", action="store_true")
    a = p.parse_args()
    log = [] if a.events else None
    result = simulate(Case(a.seed, a.mode, a.flip, a.goal), policy_class(a.policy), log=log)
    if log is not None:
        result["events"] = log
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
