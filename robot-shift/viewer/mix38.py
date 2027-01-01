"""Remix the same original local Sound material for the vertical edit.

Requires the three creation WAVs described in README.md. To reproduce the
released film from its distributed audio, use assemble.py --point38 instead.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from mix import RATE, ROOT, WORK, Mixer, gain, sample, save


def edit(folder):
    # Imported here to leave rendering from archived films independent of MuJoCo.
    import base64
    import gzip

    raw = (ROOT / "media/late-roll.html").read_text(encoding="utf-8")
    payload = raw.split('<script id="payload" type="application/octet-stream">')[1].split("</script>")[
        0
    ]
    data = json.loads(gzip.decompress(base64.b64decode(payload)))
    clips = data["clips"]
    assert [r["score"]["completed"] for r in clips] == [37, 64]
    x = Mixer(folder, {"rallies": clips})
    # Use the score's own closing section and place the foley on this edit's clock.
    x.music = x.music[sample(54) :].copy()
    x.fx = np.zeros_like(x.music)
    x.rally(0, 0, 2, 16.245, 0.1195, level=0.3, take="close-up")
    x.gust(1.28, -19, 0.18, 0.72)
    x.metal(2, -0.16, -11, 0.78)
    x.air(3.47, 2, -17, -0.3, 0.6)
    x.rise(5.3, -14, 0.82)
    # Accelerating editorial clicks as the archive scrubs backwards.
    for i, at in enumerate((3.62, 3.86, 4.07, 4.24, 4.37, 4.47, 4.55, 4.62, 4.68, 4.73, 4.77)):
        x.ping(at, 2 if i % 2 else 4, -25.5 - 0.3 * i, 0.41 - 0.085 * i, 1 + 0.069 * i, "scrub")
    x.ping(5.3, 5, -14, 0, 1.04, "frame")
    x.air(7.20, 1, -18, -0.13, 0.82)
    x.ping(7.29, 0, -17, -0.49, 0.89, "tilt")
    x.ping(7.31, 1, -18, 0.49, 1.13, "tilt")
    x.rise(9.18, -21, 1.17)
    for i, pan in enumerate((-0.58, 0.58)):
        # On the shared first touch, the two channels land at the same instant.
        # As the flights diverge the timing comes from each run independently.
        x.rally(i, 9.2, 12.3, 0.55, 0.1, pan, -5, "first return")
        x.rally(i, 12.3, 14.2, 13.984, 1, pan, -5, "sync")
        x.rally(i, 14.2, 19.2, 15.884, 0.2, pan, -2.5, "window 38")
    x.gust(12.30, -22, 0, 1.24)
    x.rise(17.2, -19, 0.91)
    x.metal(17.2, -0.62, -11.5, 0.78)
    x.air(17.63, 2, -18, 0.62, 0.74)
    x.gust(20.22, -21, 0.23, 1.22)
    x.rally(1, 20.2, 23.3, 25.034, 1, level=-1, take="final returns")
    x.air(23.48, 0, -20, 0.26, 0.85)
    for j in range(4):
        x.ping(23.58 + j * 0.61, j + 1, -22, 0, 1.12, "table")
    x.rise(29, -23, 1.33)
    x.air(29, 1, -19, -0.24, 0.77)
    x.ping(30.12, 4, -19, 0.28, 0.92, "count")
    cues = sorted(x.keys, key=lambda a: a["t"])
    hits = [e for e in cues if e["effect"] == "hit"]
    assert all(0 <= e["t"] < 34 for e in cues)
    assert len([e for e in hits if abs(e["t"] - 9.86) < 1e-5]) == 2
    assert abs(hits[-1]["t"] - 23.3) < 1e-5
    assert abs(hits[0]["source_s"] - 16.256) < 1e-6
    assert not any(e["clip"] == 0 and e["t"] > 17.2 for e in hits)
    assert any(e["effect"] == "clear" and abs(e["t"] - 17.63) < 1e-6 and e["clip"] == 1 for e in cues)
    assert any(e["effect"] == "hit" and abs(e["t"] - 18.71) < 1e-6 and e["clip"] == 1 for e in cues)
    levels = [
        (0, -40),
        (0.075, -2.4),
        (0.39, -1.7),
        (1.64, -1.6),
        (1.963, -9),
        (2.54, -6),
        (3.22, -4),
        (3.6, -2.3),
        (5.22, -1.3),
        (5.38, -5),
        (7.04, -4),
        (9.2, -2.1),
        (12.3, -2.1),
        (14.2, -2.8),
        (16.8, -3.0),
        (17.18, -9),
        (17.64, -8),
        (18.1, -5.2),
        (20.2, -1.6),
        (22.9, -2.0),
        (23.48, -1.0),
        (26, 1),
        (29, 2.0),
        (32, 2.8),
        (33.4, 2),
        (33.98, -36),
        (34, -68),
    ]
    xp, yp = zip(*levels)
    music = x.music * gain(np.interp(np.arange(len(x.music)) / RATE, xp, yp))[:, None]
    floor = sample(0.03)
    music[:floor] *= np.linspace(0, 1, floor)[:, None]
    mix = music + x.fx
    peak = np.max(np.abs(mix))
    assert mix.shape == (RATE * 34, 2)
    WORK.mkdir(exist_ok=True)
    save(WORK / "point38-premix.wav", mix * min(1, 0.94 / peak))
    (WORK / "point38-cues.json").write_text(json.dumps(cues, indent=2) + "\n", encoding="utf8")
    print(
        len(cues),
        "cues,",
        len(hits),
        "contacts,",
        sum(e["effect"] == "clear" for e in cues),
        "clearances.",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    edit(p.parse_args().directory)
