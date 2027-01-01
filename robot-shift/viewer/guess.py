"""A projected forecast and an unobserved segment of the filmed ball path.

All positions are from the active policy or a passive trajectory witness.
The two offline estimators receive exactly the same raw sensor sequence for
this example up through and including the fifth post-onset camera update.
"""

from unittest.mock import patch

import numpy as np

from rally import run
from rally.look import Cutoff, require
from rally.player import HIT
from rally.spec import H


def forecast(case, onset):
    def one(split):
        frames, centres, plan, eyes, events = [], [], [], [], []
        agent = Cutoff(onset, 5)
        agent.segment_flight = split

        class Observer(run.Plant):
            def begin(self):
                super().begin()
                centres.append(self.p.copy())

        def watch(now, robot, player, view, scene):
            if player.seen <= player.limit:
                eyes.append(view.images.copy())
            if player.seen == player.limit:
                require(round(view.stamp * 1000) == 470, "Last image changed")
                frames.extend(player.flight)
                plan.append(player.plan)

        with patch.object(run, "Plant", Observer):
            run.simulate(case, lambda: agent, observe=watch, log=events)
        hit = next(e for e in events if e["kind"] == "hit" and e["index"] == 2)
        require(hit["time"] == 0.598 and hit["side"] == 0, "Expected the blue paddle")
        until = round(hit["time"] / H)
        require(len(plan) == 1 and plan[0].side == 0, "Unclear plan")
        return np.array(frames), np.array(eyes), np.array(centres[:until]), np.array(plan[0].landing)

    frames, eyes, truth, split = one(True)
    single_frames, single_eyes, single_truth, single = one(False)
    for a, b in zip((frames, eyes, truth), (single_frames, single_eyes, single_truth), strict=True):
        require(np.array_equal(a, b), "Forecast changed its own input")
    require(len(frames) == 26 and (frames[:, 0] > onset / 1000).sum() == 5, "Detections changed")
    require(split[2] == single[2] == HIT and split[0] == single[0], "Lateral comparison only")
    # Stop exactly at the requested height by interpolating a single
    # descending Euler step, before the return applies its impulse.
    unseen = truth[round(frames[-1, 0] / H) :]
    k = np.flatnonzero(unseen[:, 2] <= HIT)[0]
    require(k > 0 and unseen[k - 1, 2] > HIT, "Crossing height")
    a, b = unseen[k - 1], unseen[k]
    real = a + (b - a) * ((HIT - a[2]) / (b[2] - a[2]))
    require(
        split[1] < real[1] < single[1] and abs(real[1] - split[1]) < abs(real[1] - single[1]),
        "Read caption",
    )
    points = np.vstack((unseen[:k], real))

    def mm(arr):
        return np.round(np.asarray(arr)[..., :2] * 1000, 6).tolist()

    return {
        "history": mm(frames[:, 1:]),
        "split": mm(split),
        "single": mm(single),
        "truth": mm(points),
        "height": round(HIT * 1000),
    }
