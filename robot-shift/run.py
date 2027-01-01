"""Black box scorer and runner. A command is a pair of (x,y,z,half-gap) requests."""

import argparse
import json
import random
from collections import deque
from math import hypot, isfinite
from statistics import median

import mujoco as mj
import numpy as np

from piper import ARM, ik
from policy import Policy
from scenes import DECK, DOORHEIGHT, DURATION, TASKS, Test, trial


def round_mm(x):
    return round(float(x) * 1000, 3)


def first_reason(checks):
    return next((name for ok, name in checks if not ok), "pass")


def audit_pairs(m, l):
    """Only the intended fingers are allowed to touch the selected workpiece."""
    pad = {m.geom(p + str(j)).id: i for i, p in enumerate(ARM) for j in (7, 8)}
    links = {g for g in range(m.ngeom) if m.geom(g).name.startswith(("Llink", "Rlink"))}
    if l.task == "weigh":
        objects = ["box0", "box1"]
    if l.task == "beam":
        objects = ["pad0", "pad1"]
    if l.task == "gate":
        side = next(int(x > 0) for k, x, y in l.stations if k == "button")
        objects = ["cargo", "key"] if side else ["key", "cargo"]
    work = {m.geom(name).id: i for i, name in enumerate(objects)}
    table = {}
    for a in range(m.ngeom):
        for b in range(m.ngeom):
            pair = (a, b)
            if a in links or b in links:
                table[pair] = "arm_collision"
            elif a in pad or b in pad:
                f, g = (a, b) if a in pad else (b, a)
                if g not in work or work[g] != pad[f]:
                    table[pair] = "wrong_contact"
                else:
                    table[pair] = (pad[f], g == b)
            elif l.task == "gate" and {m.geom(a).name, m.geom(b).name} == {"cargo", "barrier"}:
                table[pair] = "jam"
            elif l.task == "beam" and (
                m.geom(a).name.startswith("end") or m.geom(b).name.startswith("end")
            ):
                table[pair] = "end_stop"
    return table


def simulate(case, masked=False, permuted=False, observe=None, controller=Policy):
    layout, h, m, d, home = trial(case)
    task = case.task
    if permuted:
        layout = type(layout)(task, layout.stations[::-1], layout.target)
    ctrl = controller(layout, home, masked)
    randomizer = random.Random(case.seed ^ 0xC0A0C0A)
    noise = h["noise"]
    bias = [randomizer.uniform(-noise, noise) for _ in ARM]
    signals = [0.0, 0.0]
    maxz = [0.0, 0.0]
    touched = [False, False]
    lifted = [False, False]
    failures = {}
    lookup = audit_pairs(m, layout)
    force = np.empty(6)
    q = d.qpos
    v = d.qvel
    actuators = d.ctrl.reshape(2, 7)
    history = deque(maxlen=h.get("lag", 0) + 1)
    steps = round(DURATION[task] * 100)
    if task == "gate":
        ped = next(int(x > 0) for k, x, y in layout.stations if k == "button")
        gate_y = next(y for k, x, y in layout.stations if k == "gate")
        crossing = 0
        held = 0
        peak = 0.0
        gate_min = 999.0
        first_open = None
        first_pass = None
        droph = 0.0
    if task == "weigh":
        sources = sorted([(x, y) for _, x, y in layout.stations])
        load_log = [[], []]
        zeros = [[], []]
        lost = False
        shared = 0
    if task == "beam":
        ball_id = m.body("ball").id
        kick_tick = h["kick_tick"]
        peak = 0.0
        pre = 0
        post = 0
        stable = None
        steady = 0.0
        maxangle = 0.0

    def fault(tag, t):
        if tag not in failures:
            failures[tag] = round(t, 4)

    # No object poses or attachments are overwritten during a rollout.
    for k in range(steps):
        t = k / 100
        if task == "weigh":
            read = tuple(
                (s, round(float(signals[i] + bias[i] + randomizer.gauss(0, noise)), 2))
                for i, s in enumerate(ARM)
            )
            if permuted:
                read = read[::-1]
            if k < 40:
                for i, s in enumerate(ARM):
                    zeros[i].append(dict(read)[s])
            if 155 <= k < 183:
                for i, s in enumerate(ARM):
                    load_log[i].append(dict(read)[s])
        elif task == "gate":
            read = round(float(DOORHEIGHT - q[17] + randomizer.gauss(0, noise)), 3)
        else:
            history.append(round(float(q[17] + randomizer.gauss(0, noise)), 3))
            read = history[0]
            d.xfrc_applied[ball_id, 0] = (
                h["mass"] * h["kick"] / 0.06 if kick_tick <= k < kick_tick + 6 else 0.0
            )
        command = ctrl.step(t, read)
        if len(command) != 2:
            raise ValueError("two arms required")
        for i, c in enumerate(command):
            if (
                len(c) != 4
                or not all(map(isfinite, c))
                or not 0 <= c[3] <= 0.035
                or not 0.012 <= c[2] <= 0.23
            ):
                raise ValueError(f"bad command {c}")
            actuators[i] = ik(i, c)
        if observe is not None:
            mj.mj_fwdPosition(m, d)
            observe(k, layout, m, d, ctrl, read, h)
        touch = [False, False]
        signals = [0.0, 0.0]
        for micro in range(5):
            mj.mj_step(m, d)
            pairs = d.contact.geom
            for ci in range(d.ncon):
                a, b = pairs[ci]
                contact = lookup.get((a, b))
                if contact is None:
                    continue
                if isinstance(contact, str):
                    fault(contact, t + micro * 0.002)
                    continue
                i, positive = contact
                touch[i] = touched[i] = True
                if task == "weigh":
                    mj.mj_contactForce(m, d, ci, force)
                    fz = float(d.contact[ci].frame[2::3] @ force[:3])
                    signals[i] += fz * (0.2 if positive else -0.2)
            if task == "gate":
                if DOORHEIGHT - q[17] < 0.004:
                    fault("overtravel", t + micro * 0.002)
                gate_min = min(gate_min, DOORHEIGHT - q[17])
                droph = max(droph, abs(q[20] - (DECK + 0.021)))
            elif task == "beam" and q[19] < 0.063:
                fault("fall", t + micro * 0.002)
        if task == "weigh":
            for i in (0, 1):
                z = q[18 + 7 * i]
                maxz[i] = max(maxz[i], z)
                if z > 0.076 and touch[i]:
                    lifted[i] = True
                if lifted[i] and z > 0.033 and not touch[i]:
                    lost = True
            if 155 <= k < 183 and all(touch) and min(q[18], q[25]) > 0.076:
                shared += 1
        elif task == "gate":
            depth = DOORHEIGHT - q[17]
            peak = max(peak, q[16])
            if first_open is None and depth < DECK:
                first_open = (k + 1) / 100
            if abs(q[19] - gate_y) < 0.023:
                if first_pass is None:
                    first_pass = (k + 1) / 100
                crossing += 1
                if touch[ped] and depth <= DECK:
                    held += 1
        else:
            error = abs(q[17] - layout.target[0])
            speed = abs(v[17])
            maxangle = max(maxangle, abs(q[16]))
            ok = error <= 0.012 and speed < 0.035
            if k < kick_tick:
                pre = pre + 1 if ok else 0
            else:
                post = post + 1 if ok else 0
                if stable is None and post >= 40:
                    stable = (k + 1 - kick_tick) / 100
                peak = max(peak, error)
            if k >= steps - 50:
                steady = max(steady, error)
        # A hard contact fault ends the episode at this 10 ms boundary.
        if failures:
            break
    elapsed = (k + 1) / 100
    checks = [(all(touched), "no_contact")]
    if task == "weigh":
        heavy = h["heavy"]
        errors = []
        for i in (0, 1):
            desired = layout.target if i == heavy else sources[i]
            errors.append(hypot(q[16 + 7 * i] - desired[0], q[17 + 7 * i] - desired[1]))
        loads = [
            (round(median(x) - median(z), 3) if x and z else None) for x, z in zip(load_log, zeros)
        ]
        # Identify what actually reached the target, independent of the policy's labels.
        placed = min(
            (0, 1),
            key=lambda i: hypot(q[16 + 7 * i] - layout.target[0], q[17 + 7 * i] - layout.target[1]),
        )
        upright = min(q[j] ** 2 + q[j + 3] ** 2 for j in [19, 26]) > 0.985
        checks.extend(
            [
                (all(lifted), "no_lift"),
                (not lost, "dropped"),
                (shared >= 22, "brief_lift"),
                (placed == heavy, "wrong_box"),
                (max(errors) <= 0.009, "placement"),
                (upright, "tipped"),
                (all(abs(q[j] - 0.023) < 0.0015 for j in (18, 25)), "height"),
                (not any(touch) and np.max(abs(v[16:])) < 0.04, "unsettled"),
            ]
        )
        products = {
            "mass_gap_g": round(h["delta"] * 1000, 3),
            "heavier": ARM[heavy],
            "nearer": ARM[placed],
            "shared_ms": shared * 10,
            "loads_N": loads,
            "lift_mm": [round_mm(z - 0.023) for z in maxz],
            "error_mm": list(map(round_mm, errors)),
        }
    elif task == "gate":
        error = hypot(q[18] - layout.target[0], q[19] - layout.target[1])
        checks.extend(
            [
                (crossing >= 5 and held == crossing, "interlock"),
                (droph < 0.006, "lifted_cargo"),
                (error <= 0.009, "placement"),
                (q[21] ** 2 + q[24] ** 2 > 0.985, "tipped"),
                (abs(q[17]) < 0.0015 and not any(touch), "not_reset"),
                (np.max(abs(v[16:])) < 0.04, "unsettled"),
            ]
        )
        products = {
            "ratio": round(h["lever"], 5),
            "stiffness": round(h["spring"], 3),
            "pedal": ARM[ped],
            "gate_min_mm": round_mm(gate_min),
            "stroke_mm": round_mm(peak),
            "crossing_ms": 10 * crossing,
            "held_ms": 10 * held,
            "open_s": first_open,
            "enter_s": first_pass,
            "error_mm": round_mm(error),
            "rise_mm": round_mm(droph),
        }
    else:
        checks.extend(
            [
                (pre >= 35, "early_drift"),
                (post >= 50, "unstable"),
                (peak < 0.118, "excursion"),
                (abs(q[18] - layout.target[1]) < 0.012, "derailed"),
            ]
        )
        products = {
            "goal_mm": round_mm(layout.target[0]),
            "kick_s": kick_tick / 100,
            "nominal_dv_mm_s": round_mm(h["kick"]),
            "pre_ms": 10 * pre,
            "post_ms": 10 * post,
            "settled_s": round(stable, 2) if stable else None,
            "peak_mm": round_mm(peak),
            "final_max_mm": round_mm(steady) if k == steps - 1 else None,
            "tilt_deg": round(float(np.degrees(maxangle)), 3),
        }
    if not np.all(np.isfinite(q)) or any(d.warning.number):
        fault("unstable_solver", d.time)
    reason = next(iter(failures), first_reason(checks))
    if observe is not None:
        mj.mj_fwdPosition(m, d)
        observe(k + 1, layout, m, d, ctrl, read, h)
    return dict(
        task=task,
        seed=case.seed,
        flip=case.flip,
        stress=case.stress,
        masked=masked,
        passed=reason == "pass",
        reason=reason,
        seconds=elapsed,
        events=failures,
        **products,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=TASKS)
    p.add_argument("seed", type=int)
    for name in ("stress", "flip", "masked", "permuted"):
        p.add_argument("--" + name, action="store_true")
    a = p.parse_args()
    result = simulate(Test(a.task, a.seed, a.flip, a.stress), a.masked, a.permuted)
    print(json.dumps(result, indent=2, default=float))


if __name__ == "__main__":
    main()
