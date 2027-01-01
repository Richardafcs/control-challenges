"""PiPER dual arm plant. Adapted from Copula Lab (MIT) and MuJoCo Menagerie.
The end-effector command is the world xyz of the virtual point 214 mm along
the final axis. Contacts, joint lag and loads are resolved in MuJoCo.
"""

from math import acos, asin, atan2, cos, hypot, pi
from pathlib import Path
from xml.etree import ElementTree as E

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent
SOURCE = E.parse(ROOT / "assets/piper.xml")
BASE = ((-0.181, 0.222, 0.062, -pi / 2), (0.181, 0.222, 0.062, -pi / 2))
DT = 0.002
# Model order is fixed. Observations handed to the controller may be permuted.
ARM = ("L", "R")
JAW = ("L7", "L8", "R7", "R8")
KP = (800, 800, 800, 440, 270, 270)
KD = (22.6, 27.4, 17.8, 6.2, 2.5, 1.95)
HOME = ((-0.182, -0.045, 0.155, 0.032), (0.182, -0.045, 0.155, 0.032))


def vec(x):
    return " ".join(map(str, x))


def ik(side, cmd):
    """Vertical wrist solution; 7th entry is the requested half aperture."""
    x, y, z, gap = cmd
    bx, by, bz, A = BASE[side]
    x -= bx
    y -= by
    r = hypot(x, y)
    if r <= 0.0014165:
        raise ValueError("singular wrist request over base")
    a = atan2(y, x) - asin(0.0014165 / r)
    r *= cos(a - atan2(y, x))
    w = z - bz - 0.123 + 0.214
    l1, l2 = 0.285031, 0.251714
    t = acos(max(-1, min(1, (r * r + w * w - l1 * l1 - l2 * l2) / (2 * l1 * l2))))
    u = pi - 0.10095 - atan2(w, r) - atan2(l2 * np.sin(t), l1 + l2 * cos(t))
    v = t - pi + 0.27567
    roll = a + pi * (side == 0)
    return a - A, u, v, 0, pi / 2 - u - v + 0.08725, roll, gap


def body(parent, name, pos, **kw):
    return E.SubElement(parent, "body", name=name, pos=vec(pos), **kw)


def geom(parent, name, pos, half, kind="box", **kw):
    return E.SubElement(
        parent,
        "geom",
        name=name,
        pos=vec(pos),
        size=vec(half),
        type=kind,
        **{k: str(v) for k, v in kw.items()},
    )


def arm(root, index):
    x, y, z, yaw = BASE[index]
    p = ARM[index]
    raw = E.fromstring(E.tostring(SOURCE.find("worldbody/body")))
    raw.attrib.update(pos=vec((x, y, z)), euler=vec((0, 0, yaw)))
    root.find("worldbody").append(raw)
    for i, node in enumerate(raw.iter("body")):
        node.set("name", p + node.get("name"))
        for g in node.findall("geom"):
            node.remove(g)
        for j in node.findall("joint"):
            j.set("name", p + j.get("name"))
        # Robot masks isolate its simplified link shapes from adjacent links.
        attr = {"contype": 2 << index, "conaffinity": 5 if not index else 3}
        if i >= 7:
            geom(
                node,
                p + str(i),
                (0, -0.029 if i == 7 else 0.029, -0.0035),
                (0.011, 0.029, 0.0035),
                friction="2.2 .009 .0002",
                condim=6,
                priority=2,
                **attr,
            )
        elif i in (0, 2, 3, 5, 6):
            end = {
                0: "0 0 .11",
                2: ".28358 .028726 0",
                3: "-.24221 .068514 0",
                5: "0 .091 .0014165",
                6: "0 0 .05",
            }[i]
            E.SubElement(
                node,
                "geom",
                name=p + "link" + str(i),
                type="capsule",
                size=".031",
                fromto="0 0 0 " + end,
                **{k: str(v) for k, v in attr.items()},
            )
    for i, a in enumerate(SOURCE.find("actuator")):
        kw = dict(a.attrib)
        for k in ("name", "joint"):
            kw[k] = p + kw[k]
        if i < 6:
            kw.update(kp=str(KP[i]), kv=str(KD[i]))
        else:
            kw.update(kp="100", kv="4")
        E.SubElement(root.find("actuator"), "position", **kw)
    E.SubElement(
        root.find("equality"),
        "joint",
        joint1=p + "joint8",
        joint2=p + "joint7",
        polycoef="0 -1 0 0 0",
        solref=".004 1",
    )
    geom(
        root.find("worldbody"),
        "foot" + p,
        (x, y, z / 2),
        (0.062, z / 2),
        "cylinder",
        contype=0,
        conaffinity=0,
    )


def cell():
    root = E.fromstring("""<mujoco model="robot-shift">
    <compiler angle="radian"/>
    <option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="15" tolerance="1e-9"/>
    <default><geom solref=".005 1" solimp=".95 .99 .001" friction=".65 .003 .0002"/></default>
    <worldbody/><equality/><actuator/></mujoco>""")
    root.find("default").append(SOURCE.find("default/default"))
    world = root.find("worldbody")
    geom(world, "table", (0, 0, -0.025), (0.68, 0.414, 0.025))
    for i in range(2):
        arm(root, i)
    return root, world


def start(root, home=HOME):
    m = mj.MjModel.from_xml_string(E.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    for i, c in enumerate(home):
        row = ik(i, c)
        d.ctrl[i * 7 : i * 7 + 7] = row
        d.qpos[i * 8 : i * 8 + 8] = (*row, -row[-1])
    mj.mj_forward(m, d)
    return m, d
