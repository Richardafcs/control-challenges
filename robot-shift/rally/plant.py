"""Articulated PiPER arms with short racket brackets and powered gimbals.

The paddles have a smooth circular face. We use a normal impulse for the
light ball, rather than relying on soft solver penetration to set its bounce.
MuJoCo steps all arm, paddle and ball coordinates. There is no pose reset
or direct change of velocity during a rally.
"""

from functools import lru_cache
from math import isfinite
from xml.etree import ElementTree as E

import mujoco as mj
import numpy as np

from piper import ARM, KD, KP, body, cell, geom, ik

from .spec import (
    ACCEL,
    DROP,
    DT,
    FACE,
    HOME,
    LIMIT,
    LOWER,
    MASS,
    NECK,
    POST,
    THICK,
    UPPER,
    G,
    H,
    R,
)

# Forward distance of link 6 from the virtual wrist point used by piper.ik.
WRIST = 0.123
TILT_KP, TILT_KD = 1.8, 0.022
TAU = np.array(2 * [*np.divide(KD, KP), 0.0] + 4 * [TILT_KD / TILT_KP])
MIN, MAX = np.array(LOWER), np.array(UPPER)
VMAX, DV = np.array(LIMIT), np.multiply(ACCEL, DT)


@lru_cache(maxsize=1)
def model():
    root, world = cell()
    root.find("option").set("timestep", str(H))
    for i, side in enumerate(ARM):
        wrist = root.find(f".//body[@name='{side}link6']")
        sign = 1 if i == 0 else -1
        mask = {"contype": 2 << i, "conaffinity": (5, 3)[i]}
        geom(wrist, side + "stem", (0, sign * NECK / 2, DROP), (0.006, NECK / 2 + 0.005, 0.006), **mask)
        geom(
            wrist,
            side + "pin",
            (0, sign * NECK, DROP - POST / 2 + 0.0025),
            (0.006, POST / 2 - 0.0025),
            "cylinder",
            **mask,
        )
        # Frames of the left and right wrists have opposite yaw.
        paddle = body(
            wrist,
            side + "face",
            (0, sign * NECK, DROP - POST),
            quat=("0 1 0 0", "0 0 1 0")[i],
            gravcomp="1",
        )
        for axis, label in (("0 1 0", "pitch"), ("1 0 0", "roll")):
            name = side + label
            E.SubElement(
                paddle,
                "joint",
                name=name,
                type="hinge",
                axis=axis,
                range="-.72 .72",
                armature=".00005",
                frictionloss="0",
            )
            E.SubElement(
                root.find("actuator"),
                "position",
                name=name,
                joint=name,
                kp=str(TILT_KP),
                kv=str(TILT_KD),
                forcerange="-.55 .55",
                ctrlrange="-.74 .74",
            )
        geom(
            paddle,
            side + "rubber",
            (0, 0, 0),
            (FACE, THICK),
            "cylinder",
            mass=0.041,
            contype=0,
            conaffinity=0,
        )
    sphere = body(world, "ball", (0, 0, 0))
    # Translational degrees of freedom suffice for a frictionless sphere.
    for n, a in zip("xyz", ("1 0 0", "0 1 0", "0 0 1")):
        E.SubElement(sphere, "joint", type="slide", name="ball" + n, axis=a)
    geom(sphere, "orb", (0, 0, 0), (R,), "sphere", mass=MASS, contype=1, conaffinity=7)
    m = mj.MjModel.from_xml_string(E.tostring(root, encoding="unicode"))
    assert m.nv == m.nq == 23 and m.nu == 18
    assert m.body("ball").id == m.nbody - 1 and abs(m.opt.gravity[2] + G) < 1e-10
    return m


def solve(r):
    actuators = np.empty(18)
    for i, (x, y, z, beta, gamma) in enumerate(r):
        actuators[7 * i : 7 * i + 7] = ik(i, (x, y + NECK, z + DROP - POST - WRIST, 0.003))
        actuators[14 + 2 * i : 16 + 2 * i] = (beta, gamma)
    return actuators


class Plant:
    def __init__(self, serve):
        self.m = m = model()
        self.d = d = mj.MjData(m)
        self.face = tuple(m.body(s + "face").id for s in ARM)
        self.ref = np.array(HOME)
        self.vel = np.zeros_like(self.ref)
        self.prev = solve(self.ref)
        d.ctrl[:] = self.prev
        d.qpos[m.jnt_qposadr[m.actuator_trnid[:, 0]]] = d.ctrl
        for side in ARM:
            d.qpos[m.joint(side + "joint8").qposadr[0]] = -0.003
        self.p = d.qpos[-3:]
        self.v = d.qvel[-3:]
        self.p[:], self.v[:] = serve[:3], serve[3:]
        self.rates = np.zeros_like(d.ctrl)
        self.start = self.prev.copy()
        self.dofs = m.jnt_dofadr[m.actuator_trnid[:, 0]]
        self.gains = m.actuator_gainprm[:, 0]
        self.friction = m.dof_frictionloss[self.dofs]
        self.acc = np.zeros_like(d.qvel)
        self.torque = self.acc.copy()
        self.caps = m.actuator_ctrlrange
        mj.mj_forward(m, d)

    def measure(self):
        d = self.d
        return np.array([(*d.xpos[i], *d.xmat[i, 2::3]) for i in self.face])

    def command(self, requested):
        # A bad numerical command is never silently interpreted as a valid move.
        a = np.asarray(requested, dtype=float)
        if a.shape != (2, 5) or not all(map(isfinite, a.flat)):
            raise ValueError("Expected two finite (vx,vy,vz,pitch rate,roll rate) commands")
        v = np.clip(a, -VMAX, VMAX)
        v = self.vel + np.clip(v - self.vel, -DV, DV)
        old = self.ref
        self.ref = np.clip(old + v * DT, MIN, MAX)
        self.vel = (self.ref - old) / DT
        self.start = self.prev
        self.prev = solve(self.ref)
        self.old_rates = self.rates
        self.rates = (self.prev - self.start) / DT
        self.slope = (self.rates - self.old_rates) / DT
        self.acc[self.dofs] = self.slope

    def advance(self, j):
        # Join adjacent velocity references with constant acceleration.
        # This causal interpolation has half a control interval of delay.
        dt = j * H
        v = self.old_rates + self.slope * dt
        q = self.start + self.old_rates * (dt - 0.5 * DT) + 0.5 * self.slope * dt**2
        # Feed forward inertial and velocity-dependent loads. Only the arm
        # dofs enter the servo, with the original PD gains and force limits.
        mj.mj_mulM(self.m, self.d, self.torque, self.acc)
        tau = (self.torque + self.d.qfrc_bias - self.d.qfrc_passive)[self.dofs]
        tau += self.friction * np.tanh(v / 0.09)
        ctrl = q + (v + H * self.slope) * TAU + tau / self.gains
        self.d.ctrl[:] = np.clip(ctrl, self.caps[:, 0], self.caps[:, 1])
        mj.mj_step2(self.m, self.d)

    def begin(self):
        self.d.qfrc_applied.fill(0.0)
        mj.mj_step1(self.m, self.d)

    def touch(self, i, restitution):
        """Check a front-face contact. Return an event only on impact.

        Apply the same normal impulse with opposite sign at both bodies.
        jac includes the point velocity due to tilt. M is the current full
        joint-space inertia, including paddle and arm reflected mass.
        """
        d, m = self.d, self.m
        b = self.face[i]
        origin = d.xpos[b]
        n = d.xmat[b, 2::3]
        rel = self.p - origin
        height = float(rel @ n)
        distance = height - R - THICK
        if distance > 0.006 or height < 0:
            return None
        radial2 = max(0.0, float(rel @ rel) - height**2)
        if radial2 > (FACE + R) ** 2:
            return None
        point = self.p - height * n
        jac = np.zeros((3, m.nv))
        mj.mj_jac(m, d, jac, None, point, b)
        relative = np.array(-n @ jac)
        relative[-3:] = n
        speed = float(relative @ d.qvel)
        if speed >= 0 or distance > -0.5 * H * speed:
            return None
        if radial2 > FACE**2:
            return {"kind": "rim"}
        if distance < -0.006:
            return {"kind": "penetration"}
        inv = np.empty((1, m.nv))
        mj.mj_solveM(m, d, inv, relative.reshape(1, -1))
        impulse = -(1 + restitution) * speed / float(relative @ inv[0])
        d.qfrc_applied[:] += relative * (impulse / H)
        return {
            "kind": "hit",
            "side": i,
            "speed": -speed,
            "impulse": impulse,
            "radial": radial2**0.5,
            "gap": distance,
            "normal": tuple(n),
            "face_speed": float(n @ jac @ d.qvel),
            "incoming": tuple(self.v),
        }
