"""Two simulated orthographic RGB cameras, with jitter, clutter and missing frames.

This is a calibrated task sensor with a controlled background, not a
photorealistic render or an object-state channel. The blob detector in
player.py must estimate which of the orange objects is the ball.
"""

import random
from math import cos, sin, tau

import numpy as np

from .spec import CENTRE, FACE, HEIGHT, PPM, WIDTH, Y_MID, Z_MID, R

U, V = CENTRE
SPRITES = 16


def backdrop():
    a = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    y, x = np.ogrid[0:HEIGHT, 0:WIDTH]
    b = (np.sin(x * 0.04) + np.cos(y * 0.05)) * 4
    a[:] = np.stack((20 + b, 37 + b, 49 + b), axis=-1)
    a[10::14, :, :] += 9
    a[:, 13::14, :] += 9
    a[:, WIDTH // 2 - 1 : WIDTH // 2 + 1, :] += 15
    a[[1, -2], :] = a[:, [1, -2]] = (45, 70, 80)
    return a


def make_sprites():
    patches = []
    y, x = np.mgrid[-6:7, -6:7]
    for dy in range(SPRITES):
        for dx in range(SPRITES):
            rx, ry = x - dx / SPRITES, y - dy / SPRITES
            alpha = np.clip(R * PPM + 0.5 - np.hypot(rx, ry), 0, 1)
            tone = 1 - np.minimum(1.0, np.hypot(rx + 1.2, ry + 1.9) / 7)
            col = np.stack((225 + 30 * tone, 82 + 93 * tone, 19 + 31 * tone), axis=-1)
            col[(rx + 1.15) ** 2 + (ry + 1.7) ** 2 < 0.85] = [255, 232, 161]
            patches.append(
                (
                    alpha > 0,
                    (col * alpha[:, :, None] + (1 - alpha[:, :, None]) * [20, 37, 49]).astype(np.uint8),
                )
            )
    return patches


BACK = backdrop()
SPR = make_sprites()


def marker(a, u, v):
    # Two horizontal fiducials bracket the opening. Their centres are
    # quantized only on rendering, independently of the world precision.
    i = round(v)
    a[i - 1 : i + 2, u - 5 : u + 5] = [51, 232, 191]
    a[i - 2 : i + 3, u - 1 : u + 1] = [120, 255, 214]


def orb(a, x, y):
    sx = round(x * SPRITES)
    sy = round(y * SPRITES)
    x, dx = divmod(sx, SPRITES)
    y, dy = divmod(sy, SPRITES)
    if not (6 <= x < WIDTH - 6 and 6 <= y < HEIGHT - 6):
        return
    mask, img = SPR[dy * SPRITES + dx]
    np.copyto(a[y - 6 : y + 7, x - 6 : x + 7], img, where=mask[..., None])


def silhouette(a, x, z, nx, nz, top):
    # Orthographic projection of the racket. Its shape is a sensor cue only.
    ix = round(x)
    h = round(z)
    w = int(FACE * PPM)
    if top:
        for j, span in ((12, 6), (9, 10), (6, 12), (3, w)):
            a[h - j : h + j + 1, ix - span : ix + span + 1] = [62, 90, 117]
        a[h - 1 : h + 1, ix - w : ix + w] = [153, 176, 205]
    else:
        edge = max(-10, min(10, round(nx * w / max(0.5, nz))))
        for j in range(-w, w + 1, 3):
            v = h + round(j * edge / w)
            a[v - 1 : v + 2, ix + j - 1 : ix + j + 2] = [157, 182, 211]


class Camera:
    def __init__(self, scene):
        self.rng = rng = random.Random(scene.camera_seed)
        self.phase = [rng.uniform(0, tau) for _ in range(4)]
        self.noise = scene.image_noise
        self.lost = scene.lost
        self.window = scene.window
        self.blackout = 0

    def frame(self, t, p, faces):
        # p contains the three coordinates of the ball and the two of the gate.
        x, y, z, gy, gz = p
        rng = self.rng
        if self.blackout <= 0 and rng.random() < self.lost:
            self.blackout = 1 + int(rng.random() < 0.32)
        self.blackout -= 1
        images = np.empty((2, HEIGHT, WIDTH, 3), np.uint8)
        images[:] = BACK
        for j, a in enumerate(images):
            mid = (Z_MID, Y_MID)[j]
            extent = self.window[1 - j]
            k = 2 - j
            for f in faces:
                silhouette(a, U + f[0] * PPM, V - (f[k] - mid) * PPM, f[3], f[5], j)
            v = V - ((gz, gy)[j] - mid) * PPM + rng.gauss(0, self.noise)
            top = v - extent * PPM
            bottom = v + extent * PPM
            a[: round(top), 110:114] = [55, 124, 125]
            a[round(bottom) :, 110:114] = [55, 124, 125]
            marker(a, WIDTH // 2, top)
            marker(a, WIDTH // 2, bottom)
            # Moving orange reflections and smaller points can share the ball hue.
            for i, phase in enumerate(self.phase):
                u = round(U + 94 * sin(phase + t * (2.6 + 0.3 * i)))
                h = round(V + 57 * cos(phase * (3 + j) + t * (1.4 + 0.4 * i)))
                a[h - 1 : h + 2, u - 1 : u + 2] = [241, 134, 36]
            u = U + x * PPM + rng.gauss(0, self.noise)
            h = V - ((z, y)[j] - mid) * PPM + rng.gauss(0, self.noise)
            if self.blackout < 0:
                orb(a, u, h)
            # A narrow occluding grille in the front image.
            if j == 0:
                a[20:145, 61:63] = [43, 63, 77]
                a[20:145, 161:163] = [43, 63, 77]
        images.setflags(write=False)
        return images
