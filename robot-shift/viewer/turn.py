"""A turn around the last measured instant. Keep the control test independent
of the optional photo renderer. The magazine carries the photographs once.
"""

import argparse
import base64
import json
import re
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book.html"
SOURCE = Path(__file__).with_suffix(".in")
ID = '<script type="application/json" id="window-views">'
COUNT = 62
STAMP = 0.806


def images(folder=None, text=None):
    """Read a new set or reuse the release photos when typesetting a new edition."""
    if folder is None:
        if text is None:
            text = BOOK.read_text(encoding="utf-8")
        if text.count(ID) != 1:
            raise ValueError("Need the magazine or a fresh directory of photographs")
        series = json.loads(text.split(ID)[1].split("</script>")[0])
    else:
        series = [
            base64.b64encode((folder / f"{j:02}.webp").read_bytes()).decode("ascii")
            for j in range(COUNT)
        ]
    if len(series) != COUNT:
        raise ValueError("Unexpected number of views")
    seen = set()
    for item in series:
        p = base64.b64decode(item, validate=True)
        if not (
            p[:4] == b"RIFF"
            and p[8:16] == b"WEBPVP8 "
            and p[23:26] == b"\x9d\x01\x2a"
            and int.from_bytes(p[4:8], "little") == len(p) - 8
            and int.from_bytes(p[26:28], "little") == 1152
            and int.from_bytes(p[28:30], "little") == 768
        ):
            raise ValueError("Damaged WebP or unexpected format")
        seen.add(sha256(p).digest())
    if len(seen) != COUNT:
        raise ValueError("Duplicate camera views")
    return json.dumps(series, separators=(",", ":"))


def parts(folder=None):
    source = SOURCE.read_text(encoding="utf-8")

    def part(key):
        matches = re.findall(f"<!-- {key} -->(.*?)<!-- /{key} -->", source, re.DOTALL)
        if len(matches) != 1:
            raise ValueError(key)
        return matches[0]

    if source.count("@@SLIDES@@") != 1:
        raise ValueError("Photos are missing")
    series = images(folder)
    return (
        part("print"),
        part("plate"),
        part("projector").replace("@@SLIDES@@", series),
        source.replace("@@SLIDES@@", series),
    )


def measure(captures=None):
    """Recompute the red light from the common incident shot and frozen records."""
    import numpy as np

    from cinema.capture import SEED, TRIALS
    from rally import run
    from rally.look import require
    from rally.scene import Case, draw
    from rally.spec import GATE_HALF, G, H, R
    from rally.study import Playback, Recorded

    rows = [
        r
        for r in map(json.loads, TRIALS.read_bytes().splitlines())
        if r["seed"] == SEED
    ]

    def repeat(goal, policy, label):
        case = Case(SEED, "stress", True, goal)
        events = []
        score = run.simulate(case, lambda: policy, log=events)
        require(
            [dict(control=label, **score)]
            == [
                r
                for r in rows
                if r["control"] == label
                and all(r[k] == v for k, v in vars(case).items())
            ],
            "Archived case",
        )
        return draw(case), events

    record = Recorded()
    run.simulate(Case(SEED, "stress", False, 8), lambda: record)
    scene, old = repeat(8, Playback(record.tape), "transfer")
    other, live = repeat(24, Recorded(), "player")
    require(old[:3] == live[:3] and old[2]["kind"] == "wind", "Matching disturbance")
    require(old[3]["time"] == live[3]["time"] == 0.598, "First return")
    require(old[3]["incoming"] == live[3]["incoming"], "Incoming velocity")
    t = old[-1]["time"]
    require(old[-1]["reason"] == "window" and t == STAMP, "Frozen instant")
    require(
        live[4]["kind"] == "clear"
        and live[4]["time"] == 0.838
        and live[5]["kind"] == "wind",
        "Crossing",
    )
    require(live[-1]["reason"] == "pass", "Live episode")

    # From hit through the start of the next crossing there is only gravity.
    # Independently step that short *recorded* flight, never beyond the stop.
    def state(events):
        hit = events[3]
        p = np.array(hit["ball"])
        v = np.array(hit["outgoing"])
        n = round((t - hit["time"]) / H)
        require(abs(t - hit["time"] - n * H) < 1.0e-10, "Integral step")
        for _ in range(n):
            v[2] -= G * H
            p += v * H
        return p, v

    (p, v), (b, u) = map(state, [old, live])
    require(np.allclose(p, old[-1]["ball"], rtol=0, atol=1.0e-11), "Stop centre")
    gate = scene.gate(t)
    require(gate == other.gate(t) and scene.window == other.window, "Aperture")
    if captures:
        i = round(STAMP / H)
        for k, ps, vs in [("tape", p, v), ("b", b, u)]:
            with np.load(captures / f"{k}.npz") as take:
                require(abs(take["time"][i] - t) < 1.0e-11, "Exposure time")
                require(
                    np.allclose(take["kinematics"][i], [ps, vs], rtol=0, atol=1.0e-11),
                    "Kinematics",
                )
                require(
                    np.allclose(take["gates"][i], gate, rtol=0, atol=1.0e-11), "Window"
                )
                require(
                    np.allclose(take["poses"][i, -1, :3], ps, rtol=0, atol=1.0e-11),
                    "Ball pose",
                )
    plane = -p[0] - GATE_HALF - R
    outside = gate[0] - scene.window[0] - p[1]
    inner = min(scene.window - np.abs(b[1:] - gate)) - R
    bound = run.margin(scene, t, *p, v[0], v[1], v[2] - G * H)
    require(
        0 < plane < v[0] * H and outside > 0, "Separated along X and outside along Y"
    )
    require(abs(b[0]) < GATE_HALF + R and inner > 0, "Other take at the window")
    require(
        np.round(1000 * np.array([plane, outside, bound]), 3).tolist()
        == [0.931, 8.257, -13.138],
        "Aperture measurements",
    )
    print(
        f"At {t:.3f} s, forward gap {1000 * plane:.4f} mm, centre beyond opening by {1000 * outside:.4f} mm. No step after stop."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--captures", type=Path, help="Also compare to the pose negatives"
    )
    parser.add_argument(
        "--plates",
        type=Path,
        help="Read the photos from cinema.turn instead of the magazine",
    )
    parser.add_argument(
        "--out", type=Path, help="Export the single feature to a new offline HTML file"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check that the magazine matches these plates and projector",
    )
    args = parser.parse_args()
    measure(args.captures)
    if args.check or args.out:
        style, figure, projector, complete = parts(args.plates)
        if args.check:
            page = BOOK.read_text(encoding="utf-8")
            if not all(page.count(part) == 1 for part in (style, figure, projector)):
                raise ValueError("Camera spread differs from the book")
            print("Checked the camera spread and 62 photographs.")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as fd:
                fd.write(complete)


if __name__ == "__main__":
    main()
