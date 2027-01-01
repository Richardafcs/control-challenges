"""Add two synchronized rollouts of your local controller to an offline viewer."""

import argparse
import base64
import gzip
import json
from pathlib import Path

from challenge import load_policy
from policy import Policy
from run import simulate
from scenes import TASKS, Test
from viewer.export import record

TEMPLATE = Path(__file__).resolve().parent / "media/replay.html"
ARCHIVE = '<script type="application/octet-stream" id="archive">'


def build(task, seed, stress, policy, output):
    if output.exists():
        raise FileExistsError(f"Choose a new --out filename. {output} already exists.")
    if abs(seed) > 2**53 - 1:
        raise ValueError("Keep seeds within the JavaScript exact-integer range")
    entry = load_policy(policy)
    prefix, split, tail = TEMPLATE.read_text(encoding="utf-8").partition(ARCHIVE)
    if not split:
        raise ValueError("Cannot find embedded archive in media/replay.html")
    raw, end, suffix = tail.partition("</script>")
    data = json.loads(gzip.decompress(base64.b64decode(raw)))
    first_diff = None
    for flip in (False, True):
        case = Test(task, seed, flip, stress)
        twin = "B" if flip else "A"
        outcomes = []
        for name, controller in (("reference", Policy), ("custom", entry)):
            row = {"mode": name, **simulate(case, controller=controller)}
            clip = record(row, controller=controller)
            data["clips"][f"{task}/custom/{twin}/{name}"] = clip
            outcomes.append(row["reason"])
            print(twin, name, row["reason"], f"{row['seconds']:.2f} s")
        if first_diff is None and outcomes[0] != outcomes[1]:
            first_diff = twin
    data["custom"] = {"task": task, "policy": policy, "twin": first_diff or "A", "stress": stress}
    packed = gzip.compress(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode(),
        compresslevel=6,
        mtime=0,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as out:
        out.write(prefix + split + base64.b64encode(packed).decode() + end + suffix)
    print("Open", output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=TASKS)
    p.add_argument("seed", type=int)
    p.add_argument("--stress", action="store_true")
    p.add_argument("--policy", default="starter:Entry")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    name = f"{args.task}-{args.seed}-{'stress' if args.stress else 'standard'}.html"
    build(args.task, args.seed, args.stress, args.policy, args.out or Path("work") / name)


if __name__ == "__main__":
    main()
