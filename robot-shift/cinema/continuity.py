"""After capture and acting, check the picture edit against the simulation.

No new trials here. Window scores come from the evaluator. This program
also checks a separate question: do the film-only props reach the recorded
ball between 2 ms pose samples or across the virtual shutter?
"""

import numpy as np

from . import booth, optics, scope, telltales, iris
from .edit import CUT, FPS, SHOTS, TOTAL, at, moment
from .shoot import roll, rental, shutter_intervals
from .studio import Stage, point

RADIUS = 0.016


def require(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def near(actual, expected, atol=1.0e-8):
    np.testing.assert_allclose(actual, expected, rtol=0.0, atol=atol)


def edit():
    require(CUT[0].offset == 0 and CUT[-1].stop == TOTAL, "incomplete edit")
    for a, b in zip(CUT, CUT[1:]):
        require(a.stop == b.offset, "overlap or hole in cut")
    for k in ("a", "tape", "b"):
        seq = [s for s in CUT if s.action == k]
        q = roll(k)
        near(seq[0].start, 0.0)
        near(seq[-1].end, q.end)
        for left, right in zip(seq, seq[1:]):
            near(left.end, right.start)
        for s in seq:
            x = np.linspace(s.offset, s.stop, 4 * s.frames + 1)
            t = np.array([s.at(z) for z in x])
            near(t[[0, -1]], [s.start, s.end])
            require(np.min(np.diff(t)) >= -1.0e-11, s.name + " plays backwards")
            for z in x[::5]:
                if z < s.stop - s.hold:
                    near(s.frame(s.at(z)), z)
        for t, side in q.hits:
            f = moment(k, t, "frames")
            require(seq[0].offset <= f < seq[-1].stop, "event outside shot")
        clocks = q.src["clocks"]
        near(clocks[:, 0], np.arange(len(clocks)) * 0.01)
        near(clocks[:, 1], np.maximum(0.0, clocks[:, 0] - 0.02))
        for t in [0.0, 0.214, 0.45, 0.596, q.end]:
            near(q.read(t), q.src["eyes"][min(round(np.floor(t * 100 + 1e-6)), len(clocks) - 1)], 0.0)
        print(k, "one serve +", len(q.hits) - 1, "returns,", q.end, "seconds")
    # The same photography and the same clock for the change of air.
    for names in [
        ("gust", "oppose", "same"),
        ("middle", "edge", "adapt"),
        ("depart", "ascend"),
        ("margin", "safety"),
    ]:
        group = [SHOTS[n] for n in names]
        for f in np.arange(min(s.frames for s in group)) + 0.5:
            cams = [optics.take(s, s.offset + f) for s in group]
            for cam in cams[1:]:
                near(cam, cams[0])
            ts = [s.at(s.offset + f) for s in group]
            near(ts, np.full_like(ts, ts[0]))
    for early, late in (
        ("edge", "depart"),
        ("adapt", "ascend"),
        ("depart", "margin"),
        ("ascend", "safety"),
        ("margin", "slit"),
    ):
        before, after = SHOTS[early], SHOTS[late]
        near(optics.take(before, before.stop), optics.take(after, after.offset))
    near(SHOTS["slit"].at(SHOTS["slit"].stop - SHOTS["slit"].hold), 0.806)
    for name in ("middle", "edge", "adapt"):
        near(SHOTS[name].at(at(name, 28.5)), 0.596)
    # Only the last stretch is labelled as real time.
    s = SHOTS["dance"]
    near((s.frames - s.hold) / FPS, s.end - s.start)
    near(rental(s, s.stop - 0.5), 0.0)
    near(rental(SHOTS["read"], at("read")), 11.07)
    near(rental(SHOTS["buy"], at("read")), 11.07)
    near(rental(SHOTS["buy"], at("buy")), 12.0)
    # Last five strokes, then an echo on the switches, played on separate tracks.
    strikes = roll("b").hits[-5:]
    taps = roll("outro").beats[3:8]
    near([a for _, a in strikes], [a for a, *_ in taps])
    near(np.diff([moment("b", t) for t, _ in strikes]), np.diff([moment("outro", t) for _, t, *_ in taps]))


def min_distance(starts, stops):
    """Minimum distance from zero along a batch of 3-D segments."""
    d = stops - starts
    k = -np.sum(starts * d, axis=1) / np.maximum(1.0e-29, np.sum(d * d, axis=1))
    return np.linalg.norm(starts + d * np.clip(k[:, None], 0.0, 1.0), axis=1).min()


def segments(k, q):
    # Relative positions match the transforms that Embree interpolates
    # between shutter open and close. Also include all the unretimed 2 ms steps.
    pos = q.pose[:, -1, :3]
    segments = [np.stack([pos[:-1], pos[1:]], axis=1)]
    gates = [np.stack([q.gate[:-1], q.gate[1:]], axis=1)]
    for s in CUT:
        if s.action != k:
            continue
        sample = []
        for j in range(s.offset, s.stop):
            intervals = shutter_intervals(s, j)
            near(sum(w for _, _, w in intervals), 1.0)
            for a, b, w in intervals:
                t0, t1 = s.at(a), s.at(b)
                require(w > 0.0 and 0.0 <= t0 <= t1 + 1.0e-12 <= q.end + 2.0e-12, "shutter")
                for stamp, _ in q.hits:
                    require(
                        not t0 + 1.0e-9 < stamp - q.dt < t1 - 1.0e-9, "sub-exposure cuts across a bounce"
                    )
                sample.append([q.at(t0), q.at(t1)])
        segments.append(np.array([[m[-1, :3, 3] for m, _ in row] for row in sample]))
        gates.append(np.array([[g for _, g in row] for row in sample]))
    return np.concatenate(segments), np.concatenate(gates)


def diaphragm():
    """The blade blanks must fit under the engraved ring, even when open."""
    a = np.linspace(np.arcsin(-iris.CLEAR / iris.PIVOT), np.arcsin(0.00156 / iris.PIVOT), 1025)
    # Account for blade tilt and both sides of the stock. Rotation around
    # the centre doesn't affect radius. The largest radius of an outline
    # occurs on a vertex. Bound inter-sample displacement by its arc.
    for z in (-0.00043, -0.00001):
        x, y = iris.OUTLINE.T
        y = np.cos(0.057) * y + np.sin(0.057) * z
        p = (x + 1j * y) * np.exp(1j * a[:, None])
        radial = np.max(np.abs(p + iris.PIVOT))
        upper = radial + np.max(np.abs(p)) * 0.5 * np.max(np.diff(a))
        require(upper < 0.065, "visible blade tail outside iris faceplate")
    print(f"Blade blank sweep below 65 mm, one face at most {upper * 1000:.2f} mm")


def props():
    stage = Stage()
    booth.body(stage)
    telltales.install(stage)
    # Use conservative envelopes. Passing proves separation for these
    # recordings only. Never use this to promote or reject a scored run.
    for k in ("a", "tape", "b"):
        q = roll(k)
        pos, g = segments(k, q)
        rail = pos.copy()
        rail[:, :, 2] -= g[:, :, 1]
        gate = rail.copy()
        gate[:, :, 1] -= g[:, :, 0]
        low = np.inf
        for name, p in [("gate", gate), ("carriage", rail)]:
            a, b = np.min(p, axis=1), np.max(p, axis=1)
            for vertices, _ in stage.buffers[name]:
                pts = vertices[:, :3]
                delta = np.maximum(np.maximum(pts.min(0) - b, a - pts.max(0)), 0.0)
                low = min(low, np.min(np.sum(delta * delta, axis=1)))
        fixed = np.sqrt(low) - RADIUS
        cloth = np.inf
        for side in (-1, 1):
            root = np.array(telltales.ROOT) * [1.0, side, 1.0]
            d = min_distance(gate[:, 0] - root, gate[:, 1] - root)
            # Every vertex on the folded strip is inside a ball with
            # this radius. Its convex hull is too, even across the shutter.
            cloth = min(cloth, d - RADIUS - telltales.LENGTH - telltales.HALF)
        require(min(fixed, cloth) > 0.0, k + " film prop may reach the ball")
        print(
            f"{k} lower bounds for the filmed path (mm), rig {fixed * 1e3:.3f}, ribbons {cloth * 1e3:.3f}"
        )
    # The camera must stay inside the open bore while crossing the leaf plane.
    inv = np.linalg.inv(scope.MOUNT)
    at_bore = []
    for f in np.arange(110.0, 157.0, 0.125):
        c = scope.reverse(f)
        p = point(inv, c[:3])
        if -0.009 - c[14] <= p[2] <= 0.005 + c[14]:
            at_bore.append(np.linalg.norm(p[:2]) + c[14])
    require(at_bore and max(at_bore) < 0.0373, "camera clips the iris")


if __name__ == "__main__":
    edit()
    diaphragm()
    props()
    print("Picture clocks, shared camera paths, echo and prop clearances checked.")
