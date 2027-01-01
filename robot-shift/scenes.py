"""Generate the three contact-driven tasks. No policy runs in this module."""

import random
from dataclasses import dataclass
from xml.etree import ElementTree as E

from piper import HOME, body, cell, geom, start

TASKS = ("weigh", "gate", "beam")
DURATION = {"weigh": 4.30, "gate": 4.05, "beam": 5.25}
PADS = 0.251
PANEL = 0.098
DECK = 0.020
PRESSHEIGHT = 0.121
DOORHEIGHT = 0.073
BALL = 0.021
MASK = {"contype": 16, "conaffinity": 7}
SOLID = {"contype": 8, "conaffinity": 7}


@dataclass(frozen=True)
class Layout:
    task: str
    stations: tuple  # unordered (kind,x,y) items in metres
    target: tuple  # world x,y


@dataclass(frozen=True)
class Test:
    task: str
    seed: int
    flip: bool = False
    stress: bool = False


def trial(case):
    """The paired case changes one hidden choice, not the visible layout."""
    if case.task not in TASKS:
        raise ValueError(case.task)
    rng = random.Random(int(case.seed))
    u = rng.uniform
    swap = bool(rng.getrandbits(1))
    hidden = bool(rng.getrandbits(1)) ^ bool(case.flip)
    stress = case.stress
    root, world = cell()
    world.find("geom").attrib.update(contype="8", conaffinity="7")
    home = HOME
    if case.task == "weigh":
        w = u(0.128, 0.183)
        stations = [("box", s * (w + u(-0.008, 0.008)), u(-0.049, 0.014)) for s in (-1, 1)]
        target = (u(-0.041, 0.041), u(-0.164, -0.110))
        light = u(0.036, 0.06)
        delta = u(0.006, 0.017) if stress else u(0.035, 0.070)
        private = {
            "heavy": int(hidden),
            "light": light,
            "delta": delta,
            "noise": 0.054 if stress else 0.018,
        }
        for i, (_, x, y) in enumerate(stations):
            part = body(world, "parcel" + str(i), (x, y, 0.0231))
            E.SubElement(part, "freejoint")
            geom(
                part,
                "box" + str(i),
                (0, 0, 0),
                (0.021, 0.018, 0.023),
                mass=light + delta * (i == int(hidden)),
                friction=".56 .003 .0002",
                conaffinity=0,
            )
    elif case.task == "gate":
        x = (1 if rng.getrandbits(1) else -1) * u(0.118, 0.174)
        y = u(-0.016, 0.016)
        bx = -x + u(-0.018, 0.018)
        by = u(-0.072, -0.014)
        gatey = u(-0.094, -0.065)
        stations = [("button", bx, by), ("parcel", x, y), ("gate", x, gatey)]
        target = (x, u(-0.184, -0.150))
        ratio = (
            (u(0.68, 0.80) if stress else u(0.84, 0.99))
            if hidden
            else (u(1.42, 1.56) if stress else u(1.13, 1.34))
        )
        k = u(80, 131) if not stress else u(125, 166)
        private = {
            "lever": ratio,
            "spring": k,
            "mu": u(0.28, 0.52),
            "noise": 0.0009 if stress else 0.00035,
        }
        geom(world, "deck", (x, -0.080, 0.009), (0.066, 0.156, 0.011), **SOLID)
        for i, s in enumerate((-1, 1)):
            geom(
                world, "guide" + str(i), (x + 0.048 * s, -0.080, 0.029), (0.006, 0.156, 0.009), **SOLID
            )
        button = body(world, "button", (bx, by, PRESSHEIGHT - 0.009), gravcomp="1")
        E.SubElement(
            button,
            "joint",
            name="press",
            type="slide",
            axis="0 0 -1",
            range="0 .101",
            damping="3.8",
            stiffness=str(k),
        )
        geom(button, "key", (0, 0, 0), (0.039, 0.009), "cylinder", mass=0.084, **MASK)
        gate = body(world, "gate", (x, gatey, DOORHEIGHT - 0.04), gravcomp="1")
        E.SubElement(gate, "joint", name="slide", type="slide", axis="0 0 -1", damping="1.5")
        geom(gate, "barrier", (0, 0, 0), (0.041, 0.005, 0.040), mass=0.070, **MASK)
        E.SubElement(
            root.find("equality"),
            "joint",
            joint1="slide",
            joint2="press",
            polycoef=f"0 {ratio} 0 0 0",
            solref=".004 1",
        )
        cart = body(world, "parcel", (x, y, DECK + 0.0211))
        E.SubElement(cart, "freejoint")
        geom(
            cart,
            "cargo",
            (0, 0, 0),
            (0.020, 0.018, 0.021),
            mass=0.075,
            friction=f"{private['mu']} .002 .0002",
            priority=1,
            conaffinity=0,
        )
    else:
        y = u(-0.089, -0.038)
        sign = 1 if rng.getrandbits(1) else -1
        x0 = sign * u(0.035, 0.092)
        target = (-sign * u(0.042, 0.098), y)
        stations = [("pad", -PADS, y), ("pad", PADS, y), ("ball", x0, y)]
        speed = u(0.29, 0.46) if stress else u(0.12, 0.26)
        private = {
            "kick": speed * (1 if hidden else -1),
            "mass": u(0.025, 0.050),
            "noise": 0.0016 if stress else 0.00055,
            "damping": u(0.035, 0.090),
            "lag": 5 if stress else 2,
            "kick_tick": rng.randint(238, 286),
        }
        geom(world, "pivot", (0, y, 0.04), (0.027, 0.031, 0.04), **SOLID)
        pivot = PANEL - 0.009
        rail = body(world, "beam", (0, y, pivot))
        E.SubElement(
            rail,
            "joint",
            name="tilt",
            type="hinge",
            axis="0 1 0",
            range="-.155 .155",
            damping=str(private["damping"]),
            stiffness="1.0",
        )
        geom(rail, "track", (0, 0, 0), (0.221, 0.034, 0.009), mass=0.29, **MASK)
        for i, s in enumerate((-1, 1)):
            geom(rail, "pad" + str(i), (s * PADS, 0, 0), (0.030, 0.034, 0.009), mass=0.038, **MASK)
            geom(
                rail, "rail" + str(i), (0, s * 0.032, 0.016), (0.221, 0.003, 0.007), mass=0.016, **MASK
            )
            geom(rail, "end" + str(i), (s * 0.211, 0, 0.024), (0.006, 0.029, 0.015), mass=0.012, **MASK)
        orb = body(world, "ball", (x0, y, PANEL + BALL + 0.00005))
        E.SubElement(orb, "freejoint")
        geom(
            orb,
            "orb",
            (0, 0, 0),
            (BALL,),
            "sphere",
            mass=private["mass"],
            condim=3,
            friction=".60 .001 .0001",
            conaffinity=0,
        )
        home = tuple((x, y, PANEL + 0.013, 0.003) for x in (-PADS, PADS))
    if swap:
        stations.reverse()
    m, d = start(root, home)
    return Layout(case.task, tuple(stations), target), private, m, d, home
