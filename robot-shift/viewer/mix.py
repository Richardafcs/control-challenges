"""Place effects from the simulation event log on the 88-second edit.

Requires local 48 kHz stereo PCM16 stems called score.wav, foley.wav and
sweep.wav. For a rebuild with the released sound, reuse the film's AAC stream
instead. No network access or external audio downloads.
"""

import argparse
import json
import wave
from pathlib import Path

import numpy as np

RATE = 48_000
ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"


def load(directory, stem, seconds):
    with wave.open(str(directory / f"{stem}.wav"), "rb") as fp:
        assert (fp.getframerate(), fp.getnchannels(), fp.getsampwidth(), fp.getnframes()) == (
            RATE,
            2,
            2,
            seconds * RATE,
        )
        return (
            np.frombuffer(fp.readframes(fp.getnframes()), "<i2").reshape(-1, 2).astype(np.float32)
            / 32768
        )


def gain(db):
    return 10 ** (db / 20)


def sample(sec):
    return round(sec * RATE)


def save(path, pcm):
    with wave.open(str(path), "wb") as fp:
        fp.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        fp.writeframes(np.rint(np.clip(pcm, -1, 1) * 32767).astype("<i2").tobytes())


# Boundaries inside the two original effects takes, in seconds.
POCK = (
    (0.124, 0.187, 0.370),
    (0.652, 0.709, 0.882),
    (1.31, 1.413, 1.665),
    (1.924, 2.085, 2.297),
    (2.628, 2.794, 2.988),
    (3.374, 3.430, 3.678),
)
AIR = ((5.537, 5.687, 5.890), (8.164, 8.292, 8.535), (11.264, 11.421, 11.654))
METAL = (0.049, 0.164, 0.722)
GUST = (2.675, 3.543, 5.016)
RISE = (5.875, 7.485, 7.548)


class Mixer:
    def __init__(self, folder, data):
        self.music = load(folder, "score", 88)
        self.foley = load(folder, "foley", 14)
        self.sweep = load(folder, "sweep", 9)
        self.data = data
        self.fx = np.zeros_like(self.music)
        self.keys = []

    def cue(self, at, clip, kind, db, pan=0.0, speed=1.0, shape=1.0, source=None, tags=None):
        """Anchor to a transient, not the start of a leading air tail."""
        stem = self.foley if source is None else source
        a, hit, b = clip
        waves = stem[sample(a) : sample(b)].astype(float)
        assert 0 <= at < 88 and 0.3 <= speed <= 2.4 and abs(pan) <= 1
        index = np.arange(0, len(waves) - 1, speed)
        if speed != 1:
            waves = np.stack([np.interp(index, np.arange(len(waves)), z) for z in waves.T], axis=1)
        n = len(waves)
        left, right = min(320, n // 4), min(1480, n // 4)
        waves[:left] *= np.sin(np.linspace(0, np.pi / 2, left))[:, None] ** 2
        waves[-right:] *= np.cos(np.linspace(0, np.pi / 2, right))[:, None] ** 2
        # Remove source offset before the final envelope so every join starts at zero.
        waves -= np.mean(waves, axis=0)
        waves[:24] *= np.linspace(0, 1, 24)[:, None]
        waves[-24:] *= np.linspace(1, 0, 24)[:, None]
        waves /= np.max(np.abs(waves))
        if shape > 1:
            waves = np.tanh(waves * shape) / np.tanh(shape)
        waves *= np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)])
        waves *= gain(db)
        start = sample(at) - round((sample(hit) - sample(a)) / speed)

        def add(pos, sig):
            j0, j1 = max(0, pos), min(len(self.fx), pos + len(sig))
            if j1 > j0:
                self.fx[j0:j1] += sig[j0 - pos : j1 - pos]

        add(start, waves)
        if clip in POCK or clip in AIR:
            # Two early room reflections, with no repeat hit in the counter.
            add(start + sample(0.0118), waves[:, ::-1] * 0.107)
            add(start + sample(0.0274), waves * 0.061)
        self.keys.append(dict(t=round(at, 6), effect=kind, pan=round(pan, 3), **(tags or {})))

    def ping(self, t, index, level=-11, pan=0, speed=1.0, kind="tap", tags=None):
        i = index % 6
        self.cue(t, POCK[i], kind, level, pan, speed, (4.2, 4.1, 2.7, 1.65, 3.2, 1.37)[i], tags=tags)

    def air(self, t, index=0, level=-17, pan=0, speed=1.0, kind="air", tags=None):
        self.cue(t, AIR[index % 3], kind, level, pan, speed, 1.45, tags=tags)

    def metal(self, t, pan=0, level=-13, speed=1.0):
        self.cue(t, METAL, "stop", level, pan, speed, source=self.sweep)
        self.ping(t, 5, level - 4.5, pan, 0.825, "rim")

    def gust(self, t, db=-15, pan=0, speed=1):
        self.cue(t, GUST, "gust", db, pan, speed, source=self.sweep)

    def rise(self, t, db=-20, speed=1):
        self.cue(t, RISE, "rise", db, 0, speed, source=self.sweep)

    def rally(self, clip, begin, finish, simulation0, rate, pan=None, level=0, take=""):
        """Re-time each actual hit and window pass with the same map as the image."""
        rec = self.data["rallies"][clip]
        for e in rec["events"]:
            if e["kind"] not in ("hit", "clear"):
                continue
            sec = begin + (e["time"] - simulation0) / rate
            if sec < begin - 1e-7 or sec > finish + 1e-7:
                continue
            note = {"clip": clip, "source_s": e["time"], "take": take, "index": e["index"]}
            j = e["index"]
            if e["kind"] == "hit":
                side = e["side"]
                pos = pan if pan is not None else (0.39 if side else -0.39)
                boost = np.clip((e["speed"] - 2.8) * 2, -1.25, 0.9)
                pitch = (0.91 if side else 1.1) * (1 + 0.019 * ((j % 3) - 1))
                self.ping(sec, j + 3 * side, -11.0 + level + boost, pos, pitch, "hit", note)
            else:
                pos = pan if pan is not None else (0.25 if j % 2 == 0 else -0.25)
                self.air(sec, j, -24.5 + level, pos, 0.74 + 0.055 * (j % 3), "clear", note)

    def edit(self):
        # Four hand-offs. The little mechanical sounds are editorial foley.
        self.rise(3.12, -18, 0.72)
        self.air(3.10, 0, -19, 0.35, 0.7)
        self.gust(4.02, -18, -0.19, 1.42)
        for j, side in enumerate((-0.33, 0.33)):
            for a, b, v in ((0.90, -19, 0.7), (1.16, -25, 0.6), (1.79, -15, 1.08), (3.18, -19, 0.7)):
                self.ping(4 + (a - 0.40) / 1.22 + 0.015 * j, j + 2, b, side, v)
        self.air(4.89, 1, -24, 0, 0.44)
        self.air(6.00, 0, -20, 0.12, 0.62)
        self.rise(7.0, -24, 1.73)
        self.air(7.58, 1, -22, 0.5, 0.42)
        self.metal(7 + (1.11 - 0.21) / 1.2, 0.45, -22, 1.58)
        self.air(8.35, 2, -18, -0.43, 0.52)
        self.ping(7 + (2.21 - 0.21) / 1.2, 2, -16, -0.43, 0.83)
        self.metal(9.42, 0.37, -23, 1.21)
        self.rise(10, -27, 1.5)
        self.air(10.22, 0, -23, -0.15, 0.56)
        self.gust(12, -14, 0.21, 1.325)
        self.air(12, 1, -14, 0.24, 0.68)
        self.rise(14.73, -20, 0.73)
        old = self.data["actions"]["old"]["events"]["end_stop"]
        self.metal(12 + 3.2 * (old - 2.7) / 0.466, -0.55, -10, 0.99)
        self.air(15.2, 1, -20, 0.61, 0.66)
        self.ping(15.25, 5, -15, 0.61, 1.28)
        for j in range(7):
            self.ping(16.62 + j * 0.18, j, -21 if j != 4 else -17, (j - 3) * 0.18, 0.91 + j * 0.027)
        self.rise(19.5, -22, 1.4)
        self.air(19.5, 1, -19, 0, 0.86)
        self.gust(19.5 + 3.75 * (2.6 - 2.44) / 0.574, -19, 0.38, 0.83)
        self.rise(23.25, -19, 0.88)
        self.metal(23.25, 0.54, -9, 0.82)

        self.gust(24, -17, 0, 1.4)
        self.rally(1, 24, 28, 0, 1, level=-1)
        self.rise(28, -18, 1.46)
        self.rally(2, 28, 32, 0.10, 0.155, level=1)
        self.rise(30.09, -24, 0.92)
        self.rally(2, 32, 36, 0.72, 0.35, pan=-0.22, level=-1.4)
        self.rise(36, -22, 1.11)
        self.rally(1, 36, 38.5, 0.14, 0.1136, pan=0)
        self.gust(38.5, -14, 0, 0.87)
        self.air(38.56, 1, -17, -0.78, 0.66)
        self.air(38.56, 2, -17, 0.78, 0.81)
        self.rise(39.52, -28, 1.37)
        self.ping(40.5, 2, -14, -0.35, 0.91)
        self.ping(40.501, 3, -14, 0.35, 1.16)
        self.air(42.46, 0, -20, 0.19, 0.7)
        self.rise(44, -19, 1.01)
        self.rally(3, 44, 49, 0.51, 0.08, pan=-0.60, level=-3)
        self.rally(2, 44, 49, 0.51, 0.08, pan=0.60, level=-3)
        self.rise(47.70, -22, 0.75)
        self.metal(47.70, -0.64, -10, 1.14)
        self.air(48.1, 2, -14, 0.59, 0.82)
        self.rally(2, 49, 52.5, 0.91, 1, pan=0.52, level=0)
        self.rise(52.52, -20, 1.53)
        self.air(53.04, 1, -18, 0.42, 0.42)
        self.rise(56, -18, 1.11)
        self.rally(5, 56, 60, 0.25, 0.38, pan=-0.67, level=-3)
        self.rally(4, 56, 60, 0.25, 0.38, pan=0.67, level=-3)
        self.metal(56 + (1.304 - 0.25) / 0.38, -0.64, -15, 1.32)
        self.air(60, 1, -15, 0.3, 0.68)
        self.rally(6, 60, 62.6, 0.73, 0.59 / 2.6, pan=0.38)
        self.metal(62.6, 0.37, -13, 0.84)
        self.rise(64, -19, 1.03)
        for j in range(3):
            self.ping(65 + j, 3, -17 + j, 0, 0.7 + 0.17 * j, "count")
        self.rise(68, -19, 0.90)
        self.rally(0, 68, 80, 0, 1, level=-0.37, take="unbroken")
        main = [e for e in self.keys if e.get("take") == "unbroken"]
        assert len(main) == 49 and sum(e["effect"] == "hit" for e in main) == 25
        assert main[-1]["t"] == 79.066
        self.air(80, 0, -17, 0.08, 0.62)
        for j in range(3):
            self.ping(80.08 + j * 0.446, j + 2, -17, (j - 1) * 0.42, 1.01 + 0.04 * j, "table")
        self.rise(85.53, -28, 0.63)
        self.air(85.65, 1, -26, 0.14, 0.49)

    def premix(self):
        # Gain changes in dB. Leave space for the two comparison trials.
        keys = [
            (0, 0),
            (3.72, 1),
            (4.5, 5),
            (11.55, 5),
            (12, -1),
            (14.4, -1),
            (14.72, -5),
            (15.35, -1),
            (16.53, 1),
            (19.5, 3),
            (22.1, 2),
            (23.12, -4),
            (23.87, -4),
            (24, -2),
            (27.9, -2),
            (28.55, -3.3),
            (35.58, -2),
            (36.1, -3),
            (38.1, -4),
            (38.47, -9),
            (39.82, -5.2),
            (42.98, -3.7),
            (44, -5.6),
            (47.5, -5.6),
            (47.7, -9),
            (48.72, -5),
            (49.03, -3),
            (51.9, -2.4),
            (52.9, -1),
            (56, -1),
            (58.74, -3.3),
            (59.02, -2.1),
            (60, -1),
            (62.43, -3),
            (62.60, -6),
            (63.86, -3.6),
            (64, 1.3),
            (67.89, -0.4),
            (68, -1.9),
            (78.56, -1.9),
            (79.2, -1.3),
            (79.92, 0),
            (80, 1),
            (84, 3),
            (87, 2),
            (88, -30),
        ]
        sec = np.arange(len(self.music)) / RATE
        time, db = zip(*keys)
        music = self.music * gain(np.interp(sec, time, db))[:, None]
        mixed = music + self.fx
        peak = np.max(np.abs(mixed))
        print(f"{len(self.keys)} cues, raw peak {20 * np.log10(peak):.2f} dB")
        save(WORK / "premix.wav", mixed * min(1, 0.94 / peak))
        (WORK / "cues.json").write_text(
            json.dumps(sorted(self.keys, key=lambda e: e["t"]), indent=2) + "\n"
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stems", type=Path)
    args = cli.parse_args()
    data = json.loads((WORK / "feature-events.json").read_text())
    assert data["duration"] == 88 and data["fps"] == 30
    m = Mixer(args.stems, data)
    m.edit()
    m.premix()


if __name__ == "__main__":
    main()
