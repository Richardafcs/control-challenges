"""Reproduce the two clocks and the stop-reading intervention in one scene.

This is a post-hoc check of an individual film take. It changes no study.
The controller receives the original observations. Plotting uses independent
copies of the simulator state, taken before every integration step.
"""

import argparse
import base64
import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np

from cinema.capture import SEED, TRIALS
from rally import run
from rally.look import Cutoff, require
from rally.scene import Case, draw
from rally.spec import CONTROL_HZ, FACE, THICK, H, R
from rally.study import Recorded
from viewer.look import image

PAGE = Path(__file__).with_suffix(".in")
ROOT = PAGE.resolve().parents[1]
OUT = ROOT / "media/delay.html"
SCENE = Case(SEED, "stress", True, 24)
STEP, TICK, LAG = 2, 10, 20
FIRST, LAST = 520, 660
STRIKE = 596
STOP = 1436
PHOTOS = range(FIRST - LAG, LAST + 1, STEP)
NEG = '<script type="application/json" id="reel">'
CODE = '<script type="application/json" id="record">'


def capture(policy):
    trace, poses, eyes, clocks, plans, lengths, actions, events = ([] for _ in range(8))

    class Observer(run.Plant):
        def begin(self):
            super().begin()
            if len(trace) <= STOP // STEP:
                trace.append(self.p.copy())
                poses.append(self.measure().copy())

    def witness(now, rig, player, view, scene):
        if now > 1.44:
            return
        clocks.append((now, view.stamp))
        plans.append(player.plan)
        lengths.append(len(player.flight))
        actions.append(
            (player.tape if isinstance(player, Recorded) else player.record)[-1]
        )
        if now <= 0.7:
            eyes.append(view.images.copy())

    with patch.object(run, "Plant", Observer):
        score = run.simulate(SCENE, lambda: policy, observe=witness, log=events)
    require(len(trace) == STOP // STEP + 1, "Unexpected physics track length")
    for event in events:
        if event["time"] <= STOP / 1000:
            i = round(event["time"] / H)
            require(
                np.allclose(trace[i], event["ball"], rtol=0, atol=1e-11), event["kind"]
            )
    return {
        "trace": np.array(trace),
        "poses": np.array(poses),
        "actions": np.array(actions),
        "eyes": np.array(eyes),
        "clocks": np.array(clocks),
        "plans": plans,
        "lengths": lengths,
        "events": events,
        "score": score,
    }


def check_captures(folder, take):
    with np.load(folder / "b.npz") as film:
        for field, ref in (
            ("eyes", "eyes"),
            ("clocks", "clocks"),
            ("commands", "actions"),
        ):
            a = take[ref]
            require(np.array_equal(a, film[field][: len(a)]), field)
        k = take["trace"]
        require(
            np.allclose(k, film["poses"][: len(k), -1, :3], rtol=0, atol=1e-11),
            "Ball centres",
        )
        require(np.array_equal(k, film["kinematics"][: len(k), 0]), "Kinematics")
        require(
            np.allclose(
                take["poses"][:, :, :3],
                film["poses"][: len(k), [10, 20], :3],
                rtol=0,
                atol=1e-11,
            ),
            "Bat centres",
        )
        # MuJoCo writes w,x,y,z. The outward normal of the bat is its local +Z.
        w, x, y, z = film["poses"][: len(k), [10, 20], 3:].transpose(2, 0, 1)
        normals = np.stack(
            [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)], axis=-1
        )
        require(
            np.allclose(take["poses"][:, :, 3:], normals, rtol=0, atol=1e-11),
            "Bat orientations",
        )
        # Both first-return photos in the booklet have exactly the same
        # incoming position and velocity, despite the different commands.
        with np.load(folder / "tape.npz") as tape:
            i = STRIKE // STEP
            require(
                np.array_equal(film["kinematics"][i], tape["kinematics"][i]),
                "Matched incoming ball",
            )
            require(
                not np.array_equal(film["poses"][i, 10], tape["poses"][i, 10]),
                "Changed swing",
            )
            require(
                not np.array_equal(film["commands"][:60], tape["commands"][:60]),
                "Changed commands",
            )


def reading(captures=None):
    scene = draw(SCENE)
    require(
        H * 1000 == STEP and CONTROL_HZ * TICK == 1000 and scene.lag * TICK == LAG,
        "Changed camera or integration intervals",
    )
    require(R == 0.016, "Unexpected ball radius")
    full = capture(Recorded())
    if captures:
        check_captures(captures, full)
    require(
        any(
            json.loads(row) == dict(control="player", **full["score"])
            for row in TRIALS.read_bytes().splitlines()
        ),
        "Missing film take",
    )
    plan = json.loads((ROOT / "docs/first-aim.json").read_bytes())
    require(plan["seed"] == SEED and plan["command_index"] == 52, "Unexpected take")
    h = full["plans"]
    require(
        h[51] is not h[52] and all(x is h[52] for x in h[53:68]), "Last plan change"
    )
    require(
        h[52].side == 0 and h[68].side == 1 and h[52].landing == tuple(plan["landing"]),
        "Unexpected side or landing",
    )
    require(full["lengths"][62:69] == [28, 1, 2, 3, 4, 5, 6], "Flight history reset")
    require(len(np.unique(full["actions"][52:60, 0], axis=0)) == 8, "Motor steps")
    for tick in range(52, 69):
        require(
            tuple(full["clocks"][tick]) == (tick / 100, (tick - 2) / 100),
            "Image delivery",
        )
    seq = [(e["kind"], round(e["time"] * 1000)) for e in full["events"][:8]]
    expected = [
        ("hit", 214),
        ("clear", 424),
        ("wind", 424),
        ("hit", 598),
        ("clear", 838),
        ("wind", 838),
        ("hit", 1078),
        ("clear", 1364),
    ]
    require(seq == expected and full["score"]["completed"] == 24, "Event clock")
    require(expected[3][1] - STEP == STRIKE, "Impulse step")
    # The last image the player uses to change its plan arrived at .520 s.
    # The gust was already known to the experimenter from the full log.
    agent = Cutoff(seq[2][1], 8)
    stopped = capture(agent)
    require(agent.used == 53 and agent.stamp == 0.500, "Cutoff sample")
    require(
        np.array_equal(stopped["actions"][:68], full["actions"][:68]),
        "Early divergence",
    )
    require(
        not np.array_equal(stopped["actions"][68], full["actions"][68]),
        "Late divergence",
    )
    require(
        np.array_equal(stopped["trace"][:539], full["trace"][:539]),
        "Incoming ball changed",
    )
    require(stopped["events"][:6] == full["events"][:6], "First return changed")
    require(
        stopped["score"]["completed"] == 2 and stopped["score"]["reason"] == "window",
        "Unexpected outcome",
    )
    require(
        [(e["kind"], e["time"]) for e in stopped["events"][6:]]
        == [("hit", 1.078), ("end", STOP / 1000)],
        "Unexpected stop",
    )
    q = full["trace"]
    age = STRIKE - round(1000 * full["clocks"][STRIKE // TICK, 1])
    dz = 1000 * (q[570 // 2, 2] - q[596 // 2, 2])
    require(age == 26 and round(dz) == 46 and dz > R * 2e3, "Contact moment")

    # A difference in centre heights does not measure the space above a moving,
    # tilted bat. Check the normal separation separately on both exposures.
    def normal_gap_mm(ms):
        i = ms // STEP
        pose = full["poses"][i, 0]
        rel = q[i] - pose[:3]
        height = rel @ pose[3:]
        require(np.linalg.norm(rel - height * pose[3:]) + R < FACE, "Near rim")
        return 1000 * (height - THICK - R)

    earlier = normal_gap_mm(STRIKE - age)
    require(earlier > 2000 * R and round(earlier, 3) == 60.604, "Space above bat")
    require(round(normal_gap_mm(STRIKE), 6) == -2.454834, "Discrete overlap")
    require(
        q[610 // 2, 2] > q[600 // 2, 2] > q[596 // 2, 2]
        and q[570 // 2, 2] > q[580 // 2, 2] > q[590 // 2, 2],
        "Opposing motion",
    )
    require(
        stopped["trace"][-1, 2] < scene.gate(STOP / 1000)[1] - scene.window[1],
        "Miss relative to the window",
    )

    sensors = []
    for tick in range(FIRST // TICK, LAST // TICK + 1):
        sensors.append(
            {
                "now": round(full["clocks"][tick, 0] * 1000),
                "exposed": round(full["clocks"][tick, 1] * 1000),
                "stills": [image(frame) for frame in full["eyes"][tick]],
            }
        )

    # Millimetres in the front projection. The record contains all times
    # including the stopped path's last boundary. No path is extrapolated.
    marks = list(range(FIRST, STOP + 1, STEP))

    def diagram(take):
        rows = []
        for t in marks:
            i = t // STEP
            x, _, z = take["trace"][i]
            row = [round(x * 1000, 4), round(z * 1000, 4)]
            for a, _, c, nx, ny, nz in take["poses"][i]:
                row.extend(
                    [
                        round(a * 1000, 4),
                        round(c * 1000, 4),
                        round(nx, 7),
                        round(ny, 7),
                        round(nz, 7),
                    ]
                )
            rows.append(row)
        return rows

    return {
        "seed": SEED,
        "first": FIRST,
        "last": LAST,
        "stop": STOP,
        "hit": STRIKE,
        "tick": TICK,
        "photos": list(PHOTOS),
        "step": STEP,
        "delay": LAG,
        "age": age,
        "dz": round(dz, 3),
        "radius": R * 1000,
        "face": FACE * 1000,
        "thick": THICK * 1000,
        "height": round(scene.window[1] * 2000, 4),
        "gate": [round(scene.gate(t / 1000)[1] * 1000, 4) for t in marks],
        "full": diagram(full),
        "closed": diagram(stopped),
        "sensors": sensors,
    }


def pack(plates):
    from viewer.knock import RATE, archive

    tap = archive()["clips"][0]
    raw = [(plates / f"{t}.webp").read_bytes() for t in PHOTOS]
    require(len(set(raw)) == len(PHOTOS), "Repeated photographs")
    return {
        "hz": RATE,
        "sound": tap,
        "pictures": [
            [ms, sha256(data).hexdigest(), base64.b64encode(data).decode()]
            for ms, data in zip(PHOTOS, raw, strict=True)
        ],
    }


def validate(data):
    from viewer.knock import RATE, archive

    require(
        data["hz"] == RATE and data["sound"] == archive()["clips"][0],
        "Sound has changed",
    )
    require(len({p[1] for p in data["pictures"]}) == len(PHOTOS), "Duplicate checksums")
    for t, (ms, digest, text) in zip(PHOTOS, data["pictures"], strict=True):
        blob = base64.b64decode(text, validate=True)
        require(
            ms == t and blob[:4] == b"RIFF" and blob[8:12] == b"WEBP", f"Bad plate {t}"
        )
        require(
            int.from_bytes(blob[4:8], "little") + 8 == len(blob), f"Length of plate {t}"
        )
        require(sha256(blob).hexdigest() == digest, f"Checksum of plate {t}")


def build(data, report):
    source = PAGE.read_text(encoding="utf-8")
    for key, item in (("@@PLATES@@", data), ("@@TIMES@@", report)):
        body = json.dumps(item, allow_nan=False, separators=(",", ":"))
        require(
            "<" not in body and "@" not in body and source.count(key) == 1, "Template"
        )
        source = source.replace(key, body)
    return source.encode("utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check", action="store_true", help="Compare against the local HTML"
    )
    ap.add_argument("--plates", type=Path, help="Output from viewer.stills")
    ap.add_argument(
        "--captures", type=Path, help="Also compare with the archived film inputs"
    )
    ap.add_argument("--page", type=Path, default=OUT)
    opt = ap.parse_args()
    if opt.plates:
        data = pack(opt.plates)
    else:
        page = opt.page.read_text(encoding="utf-8")
        data = json.loads(page.split(NEG, 1)[1].split("</script>", 1)[0])
    validate(data)
    report = reading(opt.captures)
    result = build(data, report)
    if opt.check:
        require(
            result == opt.page.read_bytes(), "Delay viewer differs from the two replays"
        )
    else:
        opt.page.write_bytes(result)
    print(
        "Two clocks verified. 81 stills, 15 input pairs, 459 positions in each trajectory."
    )
    print(
        f"At {STRIKE} ms the latest exposure is {report['age']} ms old. "
        f"Ball-centre height difference {report['dz']:.3f} mm."
    )


if __name__ == "__main__":
    main()
