"""Staged hand percussion between rallies. Never used by the evaluator.

A separate world runs the same PiPER servo. Here we omit the ball from the
photograph and park it far outside the set. A scripted velocity curve places
each face over a light rubber-tipped spring. The tip's compression is
kinematic, with a one-way compliant force on the wrist. This is animation,
not a task the controller solved.
"""

import argparse
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from rally.plant import Plant
from rally.spec import H, DT, HOME, SUBSTEPS, FACE

CENTRES = np.array([[-0.182, -0.242, 0.084], [0.182, -0.242, 0.084]])
TIP = 0.006
BACK = 0.0050
TRAVEL = 0.013
REST = np.array(HOME)
ABOVE = REST.copy()
ABOVE[:, 1:] = (-0.2, 0.108, 0, 0)
LOW = REST.copy()
LOW[:, 1:] = (-0.2, 0.079, 0, 0)


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * t * (10.0 + t * (-15.0 + t * 6.0))


def spring(plant, j):
    body = plant.face[j]
    m, d = plant.m, plant.d
    normal = d.xmat[body, 2::3]
    if normal[2] < 0.6:
        raise ValueError("Tip points away")
    centre = d.xpos[body]
    tip = CENTRES[j] - np.array([0, 0, TIP])
    compression = (np.dot(normal, tip - centre) + TIP + BACK) / normal[2]
    point = tip - [0, 0, max(compression, 0)] + TIP * normal
    dist = np.linalg.norm((point - centre) - np.dot(point - centre, normal) * normal)
    if compression <= 0 or dist > FACE:
        return 0.0
    if dist > FACE - 0.0005 or compression > TRAVEL:
        raise RuntimeError([j, compression, dist])
    mj.mj_applyFT(m, d, normal * (compression * 54.0), np.zeros(3), point, body, d.qfrc_applied)
    return float(compression)


def perform(block):
    duration, notes = block["time"], block["beats"]
    robot = Plant((3.0, 0.0, -0.8, 0.0, 0.0, 0.0))
    trace = []
    springs = []
    for i in range(round(duration / H) + 1):
        t = i * H
        robot.begin()
        if i % SUBSTEPS == 0:
            goal = performance(t + DT, block)
            robot.command((goal - robot.ref) / DT)
        if robot.d.ncon:
            raise ValueError("Unplanned contact")
        trace.append(np.column_stack((robot.d.xpos, robot.d.xquat)))
        springs.append([spring(robot, j) for j in range(2)])
        robot.advance(i % SUBSTEPS)
    switches = np.array(springs)
    clicks = []
    for j in range(2):
        active = (switches[:, j] > 0.00002).astype(int)
        starts = np.where(np.diff(active) == 1)[0] + 1
        ends = np.where(np.diff(active) == -1)[0] + 1
        for a, b in zip(starts, ends, strict=True):
            clicks.append(
                [int(j), round(a * H, 5), round(b * H, 5), round(float(switches[a:b, j].max()), 6)]
            )
    clicks.sort(key=lambda x: x[1])
    if [x[0] for x in clicks] != [n[0] for n in notes]:
        raise ValueError(f"Extra or missed taps {clicks}")
    return np.stack(trace), switches, clicks


# Times are peak depressions, the soundtrack uses the earlier touch instants.
# In the dark, they borrow the last five strokes of this specific run.
# Neither the sound nor the gestures feed back into the measured rally.
REMEMBER = [(1, 3.520), (0, 4.026), (1, 4.490), (0, 4.880), (1, 5.378)]
LATE = (
    [(0, 1.22), (0, 1.50), (1, 2.81)]
    + REMEMBER
    + [(0, 5.718), (0, 5.998), (1, 6.19), (1, 6.47), (0, 6.76), (1, 6.80)]
)
# Off the clock the two performers share an abbreviation. A offers two
# quick taps. B's leading tilt and retreat are long on the first exchange.
# Times are SI seconds. These beats are separate from all scored motion.
ANIMATED = {
    "pact": {
        "time": 4.94,
        "beats": [(0, 1.06), (0, 1.34), (1, 4.07)],
        "pose": [
            [
                (0, *HOME[0]),
                (0.18, *HOME[0]),
                (0.57, -0.166, -0.128, 0.135, 0.41, 0.077),
                (0.87, *ABOVE[0]),
                (1.58, *ABOVE[0]),
                (1.99, -0.174, -0.186, 0.128, 0.26, 0.114),
                (2.29, -0.152, -0.176, 0.139, 0.478, 0.036),
                (2.715, -0.155, -0.175, 0.139, 0.464, 0.02),
                (3.144, -0.168, -0.18, 0.103, 0.245, 0.03),
                (3.448, -0.168, -0.18, 0.103, 0.24, 0.025),
                (3.91, -0.159, -0.15, 0.123, 0.441, 0.0),
                (4.374, -0.159, -0.15, 0.123, 0.441, 0.0),
                (4.872, *HOME[0]),
            ],
            [
                (0, *HOME[1]),
                (1.452, *HOME[1]),
                (1.86, 0.168, -0.108, 0.116, -0.481, 0.048),
                (2.21, 0.162, -0.11, 0.123, -0.49, 0.044),
                (2.72, 0.184, -0.171, 0.106, -0.03, -0.023),
                (3.065, 0.182, -0.188, 0.101, -0.038, -0.048),
                (3.365, 0.202, -0.145, 0.124, -0.15, -0.088),
                (3.495, 0.202, -0.145, 0.124, -0.15, -0.088),
                (3.899, *ABOVE[1]),
                (4.26, *ABOVE[1]),
                (4.811, *HOME[1]),
            ],
        ],
    },
    "outro": {
        "time": 9.58,
        "beats": LATE,
        "pose": [
            [
                (0, *HOME[0]),
                (0.398, *HOME[0]),
                (0.754, -0.156, -0.129, 0.125, 0.43, 0.0),
                (0.999, *ABOVE[0]),
                (1.73, *ABOVE[0]),
                (2.108, -0.162, -0.187, 0.126, 0.362, 0.117),
                (2.504, -0.16, -0.183, 0.131, 0.476, 0.074),
                (2.909, -0.16, -0.182, 0.133, 0.48, 0.068),
                (3.456, -0.177, -0.195, 0.12, 0.077, 0.017),
                (3.76, *ABOVE[0]),
                (4.167, *ABOVE[0]),
                (4.407, -0.158, -0.179, 0.128, 0.319, -0.103),
                (4.705, *ABOVE[0]),
                (5.019, *ABOVE[0]),
                (5.28, -0.187, -0.138, 0.124, 0.404, 0.146),
                (5.555, *ABOVE[0]),
                (6.131, *ABOVE[0]),
                (6.36, -0.166, -0.177, 0.129, 0.304, 0.025),
                (6.592, *ABOVE[0]),
                (6.944, *ABOVE[0]),
                (7.326, -0.153, -0.183, 0.146, 0.482, 0.025),
                (7.655, -0.142, -0.154, 0.148, 0.499, 0.045),
                (8.076, -0.141, -0.141, 0.136, 0.509, 0.039),
                (8.53, -0.137, -0.149, 0.139, 0.526, 0.039),
                (9.58, -0.138, -0.146, 0.137, 0.519, 0.026),
            ],
            [
                (0, *HOME[1]),
                (1.614, *HOME[1]),
                (2.036, 0.159, -0.132, 0.136, -0.507, 0.086),
                (2.276, 0.158, -0.134, 0.139, -0.518, 0.081),
                (2.655, *ABOVE[1]),
                (2.951, *ABOVE[1]),
                (3.15, 0.174, -0.182, 0.127, -0.219, 0.107),
                (3.371, *ABOVE[1]),
                (3.668, *ABOVE[1]),
                (3.964, 0.137, -0.157, 0.131, -0.407, 0.062),
                (4.318, *ABOVE[1]),
                (4.635, *ABOVE[1]),
                (4.922, 0.16, -0.167, 0.132, -0.404, -0.152),
                (5.218, *ABOVE[1]),
                (5.517, *ABOVE[1]),
                (5.784, 0.159, -0.166, 0.148, -0.096, 0.083),
                (6.018, *ABOVE[1]),
                (6.988, *ABOVE[1]),
                (7.436, 0.166, -0.189, 0.094, -0.142, -0.044),
                (7.993, 0.134, -0.135, 0.137, -0.516, -0.022),
                (8.3, 0.131, -0.125, 0.152, -0.536, 0.022),
                (8.874, 0.137, -0.138, 0.129, -0.501, 0.02),
                (9.58, 0.136, -0.14, 0.133, -0.511, 0.024),
            ],
        ],
    },
}


def performance(t, block):
    settings = []
    for actor, keys in enumerate(block["pose"]):
        knots = np.asarray(keys)
        j = np.clip(np.searchsorted(knots[:, 0], t), 1, len(knots) - 1)
        a, b = knots[j - 1], knots[j]
        setting = a[1:] + (b[1:] - a[1:]) * smooth((t - a[0]) / (b[0] - a[0]))
        for player, strike in block["beats"]:
            if actor == player and abs(t - strike) < 0.131:
                setting += (LOW[actor] - ABOVE[actor]) * smooth(1.0 - abs(t - strike) / 0.131)
        settings.append(setting)
    return np.array(settings)


def check_prop_space(folder):
    # A conservative radial envelope of a 52 mm disc tilted at any angle,
    # including a 6 mm deep retaining ring. Plunger housing radius = 10 mm.
    low = float("inf")
    for file in ("a", "b", "tape"):
        stream = np.load(folder / (file + ".npz"))["poses"]
        for j in range(2):
            low = min(
                low,
                np.min(np.linalg.norm(stream[:, 10 + 10 * j, :2] - CENTRES[j, :2], axis=1))
                - np.hypot(FACE, 0.006)
                - 0.010,
            )
    if low < 0.001:
        raise ValueError("Paddle too close to a prop")
    print(f"Minimum clearance to switch shafts {low * 1000:.3f} mm (bounding discs at recorded steps).")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.out:
        check_prop_space(a.out)
    for name, block in ANIMATED.items():
        duration = block["time"]
        trace, springs, clicks = perform(block)
        if a.out:
            if name == "outro":
                # The scored event file counts the serve as contact 1.
                b = json.loads((a.out / "b.json").read_text())
                hits = [(int(e["ball"][0] > 0), e["time"]) for e in b["events"] if e["kind"] == "hit"][-5:]

                def phrase(data):
                    return [(row[0], round((row[1] - data[0][1]) * 1000)) for row in data]

                if phrase(hits) != phrase(clicks[3:8]):
                    raise ValueError(f"Improper echo {phrase(hits)} vs {phrase(clicks[3:8])}")
            np.savez_compressed(a.out / (name + ".npz"), poses=trace, springs=springs)
            (a.out / (name + ".json")).write_text(
                json.dumps(dict(duration=duration, notes=clicks), indent=2) + "\n"
            )
        print(name, clicks)


if __name__ == "__main__":
    main()
