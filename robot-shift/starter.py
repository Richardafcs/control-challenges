"""A working entry point for new policies. Copy this file and change one method."""

from policy import Policy


class Entry:
    """Example that smooths gate measurements and uses the reference for the rest."""

    def __init__(self, layout, home, masked=False):
        self.layout = layout
        self.home = home
        self.base = Policy(layout, home, masked)
        self.filtered = None
        self.step = getattr(self, layout.task)

    def weigh(self, t, loads):
        # The two tagged readings arrive in arbitrary order. dict(loads)["L"]
        # gives the left pad load in newtons. It includes bias and noise.
        return self.base.weigh(t, loads)

    def gate(self, t, top):
        # Smooth the height before the reference controller calculates a stroke.
        # A longer average reduces noise but also delays a fast closing gate.
        self.filtered = top if self.filtered is None else 0.4 * self.filtered + 0.6 * top
        return self.base.gate(t, self.filtered)

    def beam(self, t, x):
        # x is a delayed observation in metres. self.layout.target[0] is the
        # world x coordinate of the goal. Only the two end pads may be touched.
        return self.base.beam(t, x)
