"""Public geometry, command limits and camera calibration. Units are SI."""

from dataclasses import dataclass

import numpy as np

CONTROL_HZ = 100
DT = 1 / CONTROL_HZ
SUBSTEPS = 5
H = DT / SUBSTEPS
G = 9.81
R = 0.016
MASS = 0.0027
FACE = 0.052
THICK = 0.004
NECK = 0.150
DROP = 0.145
POST = 0.024
GATE_HALF = 0.004
Y0, Z0 = -0.116, 0.384
WZ, WY = 4.15, 3.15
RESTITUTION = 0.805
GOAL = 8
TIMEOUT = 6.0
LIMIT = (0.79, 0.74, 0.79, 5.6, 4.8)
ACCEL = (12.0, 12.0, 15.0, 89.0, 74.0)
LOWER = ((-0.275, Y0 - 0.085, 0.069, -0.61, -0.44), (0.098, Y0 - 0.085, 0.069, -0.61, -0.44))
UPPER = ((-0.098, Y0 + 0.085, 0.185, 0.61, 0.44), (0.275, Y0 + 0.085, 0.185, 0.61, 0.44))
HOME = ((-0.182, Y0, 0.099, 0.32, 0.0), (0.182, Y0, 0.099, -0.32, 0.0))

# The two cameras are parallel to the xz and xy planes. Coordinates
# are measured at pixel centres. z and y increase towards the top.
WIDTH, HEIGHT = 224, 160
PPM = 280.0
CENTRE = ((WIDTH - 1) / 2, (HEIGHT - 1) / 2)
Z_MID = 0.278
Y_MID = Y0


@dataclass(frozen=True)
class View:
    """Images were captured at stamp. Proprioception is current at time.

    The public motor state is a reference integrator, shape (2,5) with
    x,y,z of the paddle pivot and two tilt angles beta,gamma. Velocities
    have the same column order. measured is (2,6), centre and unit normal.
    """

    time: float
    stamp: float
    images: np.ndarray
    reference: np.ndarray
    velocity: np.ndarray
    measured: np.ndarray
