"""Spatial signal treatment in a compressed-light domain for the animated film."""

import numpy as np
from functools import lru_cache
import oidn


class Grain:
    def __init__(self, w, h):
        self.dev = oidn.NewDevice()
        oidn.CommitDevice(self.dev)
        self.f = oidn.NewFilter(self.dev, "RT")
        self.color = np.zeros((h, w, 3), "f")
        self.result = np.empty_like(self.color)
        for key, arr in [("color", self.color), ("output", self.result)]:
            oidn.SetSharedFilterImage(self.f, key, arr, oidn.FORMAT_FLOAT3, w, h)
        oidn.CommitFilter(self.f)
        if oidn.GetDeviceError(self.dev):
            raise RuntimeError("Denoiser could not be initialized")

    def __del__(self):
        if hasattr(self, "f"):
            oidn.ReleaseFilter(self.f)
        if hasattr(self, "dev"):
            oidn.ReleaseDevice(self.dev)

    def render(self, im, mix=0.9, knee=2.7):
        # Preserve bright streaks without clipping. Compress linear values monotonically.
        self.color[:] = im[:, :, :3]
        np.sqrt(self.color / (knee + self.color), out=self.color)
        oidn.ExecuteFilter(self.f)
        if oidn.GetDeviceError(self.dev):
            raise RuntimeError("Denoiser failed")
        a = self.color * (1 - mix) + self.result * mix
        t = np.minimum(0.986, a * a)
        return knee * t / (1.0 - t)


@lru_cache(2)
def grain(w, h):
    return Grain(w, h)


def polish(img, mix=0.85):
    a = grain(img.shape[1], img.shape[0])
    img = img.copy()
    img[:, :, :3] = a.render(img, mix)
    return img
