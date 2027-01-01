"""Picture conform. Times are frame edges at 24 fps.

The edit has independent clocks for the three scored matches, for the
staged hand acting, and for the coin. A retime can only change the viewing
rate. Every time on a scored track is within its recording.
"""

from dataclasses import dataclass
import numpy as np

FPS = 24
WIDTH = 1920
HEIGHT = 804
# Shape-preserving cubic clock. Knots are frame edge, milliseconds
# and milliseconds per film frame. The camera has already settled on
# the rubber by the start of the change of direction.
_LIFT = [
    (0.0, 481.0, 2.667),
    (1.0, 484.0, 3.553),
    (6.0, 509.0, 6.094),
    (11.0, 548.0, 6.583),
    (15.0, 571.0, 3.833),
    (19.0, 582.5, 1.907),
    (24.0, 589.5, 1.435),
    (27.0, 593.9, 1.429),
    (28.5, 596.0, 1.39),
]


def lift(frame):
    for (a, ta, da), (b, tb, db) in zip(_LIFT, _LIFT[1:]):
        if frame <= b:
            u = (frame - a) / (b - a)
            span = (tb - ta) / (b - a)
            return 0.001 * (
                ta + (frame - a) * (da + u * (3 * span - 2 * da - db + u * (da + db - 2 * span)))
            )
    raise ValueError("outside the lift")


@dataclass(frozen=True)
class Shot:
    name: str
    frames: int
    stage: str
    action: str
    start: float
    end: float
    offset: int
    hold: float = 0
    shutter: float = 0.45

    @property
    def stop(self):
        return self.offset + self.frames

    @property
    def seconds(self):
        return self.frames / FPS

    def u(self, x):
        return min(1.0, max(0.0, (x - self.offset) / self.frames))

    def at(self, x):
        r = np.clip((x - self.offset) / (self.frames - self.hold), 0.0, 1.0)
        if self.name in ("middle", "edge", "adapt"):
            # Same shutter on the three returns. The 29th centre samples
            # the start of the contact step. Slow down smoothly around
            # that step, then accelerate into the continuous rise.
            delta = 40.0 * r - 28.5
            if delta <= 0:
                return lift(40.0 * r)
            return 0.596 + delta * (0.00139 + (0.031 / 11.5 - 0.00139) * (delta / 11.5) ** 2)
        if self.name == "safety":
            f = 49.0 * r
            if f <= 29.0:
                return 0.723 + 0.066 * f / 29.0
            u = (f - 29.0) / 20.0
            v = 0.066 / 29.0 * 20.0
            return 0.789 + u * (v + u * (0.0935 - v))
        if self.name in ("depart", "ascend"):
            return 0.627 + 0.096 * r + 0.035 * r * r * (1.0 - r)
        return float(self.start + r * (self.end - self.start))

    def frame(self, t):
        if self.name in ("middle", "edge", "adapt", "depart", "ascend", "safety"):
            l, r = self.offset, self.stop
            for _ in range(42):
                k = (l + r) * 0.5
                if self.at(k) < t:
                    l = k
                else:
                    r = k
            return 0.5 * (l + r)
        return self.offset + (self.frames - self.hold) * (t - self.start) / (self.end - self.start)


CUT = []
SHOTS = {}


def add(name, n, stage, track="", a=0.0, b=0.0, pad=0.0, angle=0.45):
    if name in SHOTS:
        raise ValueError(name)
    sh = Shot(name, n, stage, track, a, b, CUT[-1].stop if CUT else 0, pad, angle)
    SHOTS[name] = sh
    CUT.append(sh)
    return sh


def at(name, x=0.0):
    return SHOTS[name].offset + x


def shot_at(x):
    return next((s for s in CUT if s.offset <= x < s.stop), CUT[0] if x < 0 else CUT[-1])


# Day rate. We return to the same geographical axis three times.
add("glass", 41, "eye", "a", 0.0, 0.118)
add("serve", 34, "room", "a", 0.118, 0.278)
add("company", 24, "room", "a", 0.278, 0.365)
add("gust", 44, "room", "a", 0.365, 0.481)
add("middle", 40, "room", "a", 0.481, 0.627)
add("across", 22, "room", "a", 0.627, 1.22, angle=0.38)
add("job", 79, "room", "a", 1.22, 4.511666666666667, angle=0.32)
add("record", 30, "meter", "a", 4.511666666666667, 5.761666666666667, angle=0.88)
add("watched", 34, "eye", "a", 5.761666666666667, 7.178333333333333)
add("train", 47, "road", "a", 7.178333333333333, 9.136666666666667)
add("sign", 48, "road", "a", 9.136666666666667, 11.066, pad=1.696)
# The last train, the last turn and the end of free sight.
add("shut", 35, "eye")
add("bolt", 65, "road")
add("stub", 72, "meter")
add("wage", 40, "meter")
add("rewind", 55, "meter", angle=0.94)
add("free", 38, "eye")
# Same commands. The first return is VALID. The next window is not cleared.
add("again", 38, "room", "tape", 0, 0.294)
add("reflex", 16, "room", "tape", 0.294, 0.365)
add("oppose", 44, "room", "tape", 0.365, 0.481)
add("edge", 40, "room", "tape", 0.481, 0.627)
add("depart", 20, "room", "tape", 0.627, 0.723)
add("margin", 29, "room", "tape", 0.723, 0.789)
# The stop check at .806 fires before motion advances. Let the little
# bulb die during a long exposure of that final state. No extra bounce.
add("slit", 47, "room", "tape", 0.789, 0.806, pad=17.5)
add("wait", 44, "room")
# An earned coin meets its tariff.
add("cost", 48, "meter")
add("rule", 57, "meter", angle=0.264)
add("option", 41, "meter")
add("ask", 46, "room", "pact", 0.0, 1.479)
add("signal", 19, "meter", "pact", 1.479, 1.924)
add("pause", 35, "room", "pact", 1.924, 2.99)
add("decide", 35, "room", "pact", 2.99, 3.88)
add("answer", 11, "room", "pact", 3.88, 4.134)
# An old steel tape measure. 0 is the instant the pin releases the token.
add("pin", 28, "meter", "coin", -0.077, 0.263)
add("bridge", 18, "meter", "coin", 0.263, 0.593)
add("flight", 17, "meter", "coin", 0.593, 0.872, angle=0.27)
add("fare", 25, "meter", "coin", 0.872, 1.234, angle=0.28)
# The first nine tenths of a second are stretched. No time jump inside B.
add("buy", 30, "eye")
add("read", 42, "eye", "b", 0.0, 0.255)
add("toss", 18, "room", "b", 0.255, 0.365)
add("same", 44, "room", "b", 0.365, 0.481)
add("adapt", 40, "room", "b", 0.481, 0.627)
add("ascend", 20, "room", "b", 0.627, 0.723)
add("safety", 49, "room", "b", 0.723, 0.8825)
add("dance", 245, "pupil", "b", 0.8825, 11.07, pad=0.5, angle=0.33)
# Last tiny fraction of the rented sight, shown in real time.
add("spent", 18, "pupil")
add("afterglow", 34, "eye")
add("vacant", 36, "meter")
add("knock", 55, "room", "outro", 0.0, 1.86)
add("reply", 31, "room", "outro", 1.86, 3.118)
add("secret", 98, "room", "outro", 3.118, 7.201333333333333)
add("stay", 66, "room", "outro", 7.201333333333333, 9.58)
add("dawn", 52, "road")
add("title", 113, "road")
add("credit", 133, "credit")
TOTAL = CUT[-1].stop


# Film time references for sounds and practicals.
def moment(track, t, units="seconds"):
    for sh in CUT:
        if sh.action == track and sh.start - 1.0e-10 <= t <= sh.end + 1.0e-10:
            return sh.frame(t) / (FPS if units == "seconds" else 1)
    raise ValueError((track, t))


def lead(name):
    return at(name) / FPS


def clip(x):
    return max(0.0, min(1.0, float(x)))


def smooth(x):
    k = clip(x)
    return k * k * (3.0 - 2.0 * k)


def edge(x, start, duration):
    return smooth((x - start) / duration)


if __name__ == "__main__":
    for s in CUT:
        print(
            f"{s.offset:5}  {s.offset / FPS:7.3f}  {s.seconds:5.2f}  {s.name:13} {s.stage:9} {s.action:6} {s.start:7.3f} {s.end:7.3f}"
        )
    print(TOTAL, TOTAL / FPS)
