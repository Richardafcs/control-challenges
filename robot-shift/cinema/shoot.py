"""Shoot the motion picture from pose negatives and scripted practicals."""

import argparse
from functools import lru_cache
import time
from pathlib import Path
import os
import numpy as np
import cv2
from . import telltales, shingle, after, air, booth, district, elevated, iris, meter, optics, scope, weather
from .studio import Stage, WORK, develop, rgb, sin
from .finish import polish
from .edit import FPS, CUT, HEIGHT, WIDTH, at, clip, smooth, edge


@lru_cache(6)
def roll(scene):
    if scene in ("pact", "outro"):
        return after.Cast(scene)
    if scene not in ("a", "b", "tape"):
        raise ValueError(scene)
    return booth.Track(scene)


def rental(sh, x):
    # The pre-roll and the complete measured run consume exactly 12 s.
    if sh.name == "buy":
        return 12.0 - max(0.0, 0.93 - (at("read") - x) / FPS)
    if sh.action == "b":
        return max(0.0, 11.07 - sh.at(x))
    return None


def ready(setup, threads=4, printed=True, production=False):
    s = Stage(jobs=threads, production=production)
    if setup == "road":
        district.build(s)
    elif setup == "meter":
        booth.palette(s)
        booth.arcade_material(s)
        meter.counter(s)
        meter.install(s)
        weather.sky(s)
    else:
        booth.body(s)
        booth.install(s)
        after.install(s)
        weather.sky(s)
        if setup == "pupil":
            scope.build(s)
        if setup == "eye":
            iris.folio(s)
            s.light(
                "subjekt",
                (0.166, -0.264, 0.554),
                "febe69",
                0.021,
                (0.219, -0.418, 0.589),
                0.043,
                reach=0.77,
                shadow=0.65,
            )
            s.light(
                "bluek",
                (-0.297, -0.437, 0.384),
                "598ae2",
                0.017,
                (-0.243, -0.394, 0.22),
                0.069,
                reach=0.76,
                shadow=0.69,
            )
    if printed and setup != "meter":
        telltales.install(s)
        s.styles[s.coats["ball"]][9] = 13
        if setup == "room":
            district.foyer(s)
        from .enamel import bat_stamp

        for i, k in enumerate("LR"):
            ix = s.tex(k + "varnish", bat_stamp(i))
            s.styles[s.coats[k + "rubber"]][8:10] = ix, 11
    s.build()
    return s


def piece(sh, x):
    s = sh.name
    if sh.action == "a":
        return "work"
    if sh.action == "tape":
        return "tape"
    if sh.action == "b" or s == "buy":
        return "play"
    if s == "shut" and x < sh.offset + 7.0:
        return "work"
    return "dark"


def eyelid(sh, x):
    if sh.action in ("a", "b"):
        return 1.0
    if sh.name == "buy":
        return edge(x, at("buy") + 6.95, 11.0)
    if sh.name == "shut":
        return 1.0 - edge(x, at("shut") + 3.8, 13.0)
    if sh.name == "afterglow":
        return 0.0
    return 0.0


def eye(s, sh, x, x0, x1, mode, q):
    k = eyelid(sh, x)
    left = rental(sh, x)
    on = sh.action in ("a", "b") or left is not None and left < 12.0
    iris.opening(s, eyelid(sh, x0), eyelid(sh, x1), rent=left, on=on, company=mode == "work")
    iris.feed(s, q, sh.at(x), 1.02 if q and q.name in ("a", "b") else 0.0)
    s.power("alley", 0)
    s.power("rail", 0.08)
    s.power("fill", 0)
    amp = 0.38 + 0.73 * k
    if sh.name == "buy":
        amp *= 1.0 + 0.36 * edge(x, sh.offset + 5, 7)
    if sh.name == "afterglow":
        s.power("bluek", 0.356)
    s.power("subjekt", amp)
    if sh.name == "free":
        s.power("bluek", 0.58)
    weather.ambient(s, 0.025, 0.12)
    return dict(glow=1.13, vign=0.37, streaks=0.013, exposure=0.19 if mode == "work" else 0.675, sat=1.045)


def touch(s, q, t):
    # Reactive light in the playing rubber. Animate it only from the
    # time of a logged hit. The material cannot change the collision.
    for when, side in q.hits:
        if when <= t < when + 0.079:
            m, g = q.at(when - 0.002)
            paddle = m[10 + 10 * side]
            p = paddle[:3, :3].T @ (m[-1, :3, 3] - paddle[:3, 3])
            a = s.paints[s.coats["LR"[side] + "rubber"]]
            if a[9] == 11:
                a[3:6] = p[0], p[1], 1000 * (t - when) + 0.3


def case(s, sh, x, x0, x1, mode, q):
    a, b, t = [sh.at(r) for r in (x0, x1, x)]
    if q is None:
        # Stay with the measured hands where a point ends. The next cut to
        # an idle state can occur during the ellipsis at the payment console.
        hold = {
            "wait": "tape",
            "shut": "a",
            "bolt": "a",
            "afterglow": "b",
            "dawn": "outro",
            "title": "outro",
        }.get(sh.name)
        neutral = roll(hold or "a")
        stamp = neutral.end if hold else 0.0
        neutral.place(s, stamp, ball=False)
    else:
        q.place(s, a, b)
    telltales.animate(s, q, a, b)
    booth.relight(s, mode)
    if sh.stage != "road":
        after.hush(s)
    if sh.stage == "room" and "openNow" in s.coats:
        shingle.rain(s, (x0 - at("dawn")) / FPS, (x1 - at("dawn")) / FPS, mode != "work", False)
        if mode != "work":
            s.lit("hot", 0.081)
            s.lit("makers", 0.097)
    weather.ambient(s, 0.019, 0.079)
    if q and q.hits:
        booth.ball_light(s, q, t)
        air.illuminate(s, q, a, b)
        touch(s, q, t)
        for j, k in enumerate("LR"):
            c = max([0.0] + [np.exp(-(t - time) * 19.5) for time, i in q.hits if t >= time and i == j])
            s.paints[s.coats[k + "rim"], 3:6] *= 1.0 + c * 0.62
            s.paints[s.coats[k + "pilot"], 3:6] *= 1.0 + 0.82 * c
    exposure = 0.03 if mode == "work" else 0.54
    if mode == "dark":
        after.space(s)
        if sh.stage == "room":
            weather.ambient(s, 0.011, 0.126)
            after.hand_light(s, q, t, sh.action)
            exposure = 1.32 if sh.name not in ("answer", "ask", "knock", "reply") else 1.12
            # A low glimmer from the tariff sign. It fades late in the duet.
            s.power("alley", 0.026, "de6749")
            s.power("fill", 0.014 if sh.name != "wait" else 0.009, "8eb3c1")
            s.power("topfill", 0.0046, "db8a39")
            if sh.name == "wait":
                s.lit("Rrim", 0.23 * (1.0 - edge(sh.u(x), 0.056, 0.73)) + 0.032)
                s.lit("strikeR", 0.046)
                s.power("feet", 0.0)
    if mode == "play":
        set_play(s, t, rental(sh, x))
    if mode == "tape":
        s.power("key", 0.0)
        s.power("blue", 0.026, "347c9e")
        exposure = 0.81
        if sh.name == "slit":
            since = x - sh.frame(0.806)
            # At the conservative stop, the gate gives one red notice.
            # The amber bulb dies in place. No invented collision or exit.
            lamp = 1.0 - edge(since, 1.1, 6.8)
            fail = edge(since, 0.0, 1.15)
            k = 0.026 + 0.974 * np.exp(-max(0.0, since) * 0.137)
            close = edge(x - sh.offset, 0.08, 14.0)
            s.power("key", 0.003 * close, "ff6933")
            s.power("alley", 0.04 - 0.027 * fail, "e45834")
            s.lit("ball", (0.939 - 0.069 * close) * lamp + 0.001)
            s.power("atball", (1.0 - 0.002 * close) * lamp + 0.07 * k * close)
            strip = s.paints[s.coats["gatetube"], 3:6]
            strip[:] = (strip * (1.0 - close) + rgb("65e4d1") * (1.42 * close)) * (1.0 - fail) + rgb(
                "ff2c05"
            ) * 2.08 * fail * k
            exposure = 0.81 - 0.231 * close + 0.039 * fail
    return dict(glow=1.145, vign=0.315, exposure=exposure, sat=1.032, streaks=0.019)


def pupil(s, sh, x, a, b):
    f = x - at("dance")
    if sh.action == "b":
        params = case(s, sh, x, a, b, "play", roll("b"))
        scope.iris_cue(s, f, rental(sh, x))
        scope.blades(s, -1.0, -1.0, mounted=f >= 110)
        return params
    # Hold exactly the last sample as the power goes off. There is no
    # simulation, continuation of the ball or additional contact here.
    k = x - sh.offset
    q = roll("b")
    q.place(s, q.end)
    telltales.animate(s, q, q.end, q.end)
    booth.relight(s, "play")
    after.hush(s)
    set_play(s, q.end, 0.0)
    scope.iris_cue(s, f, 0.0)
    scope.blades(s, a - sh.offset, b - sh.offset)
    weather.ambient(s, 0.015, 0.07)
    r = np.exp(-1.174 * k)
    s.lit("ball", r * 0.689)
    s.lit("gatetube", r * 0.071)
    for key in "LR":
        s.lit(key + "rim", 0.47 * r + 0.091)
        s.lit(key + "pilot", 0.068 + 0.12 * r)
    # Brief residual light on the moving leaves.
    s.lit("rearshutter", 0.0041 + 0.014 * edge(k, 1.0, 6.0), "6a87ad")
    s.lit("mark", 0.23 * np.exp(-0.083 * k), "ff943d")
    s.lit("inlay", 0.006 + 0.19 * np.exp(-0.179 * k), "ffb262")
    s.lamps[s.practicals["cobalt"], 6:9] *= 2.7
    s.lamps[s.practicals["saffron"], 6:9] *= 1.9
    s.lit("barrel", 0.69 * np.exp(-0.25 * k) + 0.018)
    s.lit("reverseface", 0.99 * np.exp(-0.19 * k) + 0.058)
    return dict(glow=1.148, vign=0.345, exposure=0.583, sat=1.03, streaks=0.011)


def set_play(s, t, remaining):
    for j in range(12):
        s.lit("rent" + str(j), (0.069 + 0.078 * edge(t, 0.84, 1.86)) * edge(remaining, j, 0.135))
    # On return, the lamp under the curved screen heats up over the next
    # eight seconds. The work tubes stay off. Colour is a story cue only.
    h = edge(t, 1.27, 6.28)
    s.power("key", 0.033 + 0.011 * h, "ffb770")
    s.power("blue", 0.062 - 0.009 * h, "4276ba")
    s.power("rim1", 0.156 + 0.072 * h, "7fd8be")
    s.power("rim2", 0.193 + 0.092 * h, "ff9563")
    s.power("feet", 0.021 + 0.021 * h, "ff8a4a")
    s.power("rail", 0.135 + 0.065 * h, "616cfd")
    s.power("alley", 0.041 + 0.035 * h, "ff8036")
    s.lit("dream", 0.42 + 0.634 * h)
    s.lit("cold", 0.114 + 0.117 * h)
    s.lit("greenLED", 0.039)
    if t > 6.34:
        # The last few remaining tubes take their light away with them.
        bars = sum(edge(remaining, j, 0.194) for j in range(5))
        dim = 0.041 + 0.959 * (bars * 0.2) ** 1.36
        for n in ["key", "rim1", "rim2", "blue", "rail", "alley", "feet", "fill", "vermillion", "topfill"]:
            s.lamps[s.practicals[n], 6:9] *= dim
        fade = edge(t, 6.34, 0.55)
        s.lit("dream", ((0.42 + 0.634 * h) * (1.0 - fade) + fade) * dim)
        s.lit("cold", ((0.114 + 0.117 * h) * (1.0 - fade) + 0.212 * fade) * dim)
        s.lit("juice", (0.187 + 0.056 * fade) * dim)
        s.lit("gatetube", 0.433 * dim + 0.097)


def payment(s, sh, x, x0, x1):
    weather.ambient(s, 0.021, 0.138)
    u = sh.u(x)
    k = sh.name

    def stroke(t):
        f = clip((t - at("stub") - 1.0) / 20.0)
        return 0.8 * f + 0.2 * np.floor(f * 12) / 12.0

    def drop(t):
        return min(2.0, (t - at("wage") - 5.0) * 0.018)

    def pay(t):
        if sh.action == "coin":
            return sh.at(t)
        return 2.0 if k == "vacant" else -3.0

    def transport(t):
        if k == "record":
            return sh.at(t)
        if k == "rewind":
            f = sh.u(t)
            return 11.066 * (1.0 - edge(f, 0.028, 0.735)) + 0.87 * max(0.0, f - 0.829)
        return 11.066 if t < at("rewind") else 0.806

    off = float(x >= at("stub"))
    free = 0.0
    charge = 0.179 if off else 0.032
    wage = 0.493 if off else 0.056
    train = 0.49
    route = 0.22
    lit = 0.0
    if k == "record":
        s.lit("strikeL", 0.04)
        s.lit("strikeR", 0.05)
        train = 0.94
    if k in ("stub", "wage"):
        wage = 1.0
        charge = 0.074
    if k == "rewind":
        free = 0.06 + 0.93 * edge(u, 0.216, 0.16)
        wage = 0.247
    if k in ("cost", "rule", "option", "signal"):
        charge = 0.96
        wage = 0.667
        if k == "cost":
            charge = 0.34 + 0.57 * edge(u, 0.05, 0.143) + 0.098 * edge(u, 0.217, 0.1)
        route = 0.515 if k == "rule" else 0.36
    if sh.action == "coin":
        wage = 0.71
        charge = 0.76
        free = 0.016
        lit = edge(sh.at(x), 0.943, 0.028)
        route = 0.941
    if k == "vacant":
        charge = 0.67
        wage = 0.29
        train = 0.38
        route = 0.102
    meter.cue(
        s,
        stroke(x0),
        stroke(x1),
        transport(x0),
        transport(x1),
        pay(x0),
        pay(x1),
        drop(x0),
        drop(x1),
        free,
        charge,
        off,
        lit,
    )
    meter.focus(s, free, charge, wage, train, route)
    if k == "record":
        s.lit("ticker", 1.21 + 0.269 * sin(x * 0.58), "ff3f19")
        s.lit("reelight", 0.063)
        s.power("amp", 0.69)
        s.power("gutter", 1.294)
    # Two homemade bulbs complete a circuit with the contacts in the counter.
    lightL, lightR = 0.004, 0.004
    if k == "rule":
        s.power("tube", 1.74)
        s.power("gutter", 0.479)
    if k == "signal":
        lightL = 2.8 * edge(u, 0.014, 0.11)
        s.power("amberbar", 0.23)
        s.power("gutter", 0.242)
    if k == "vacant":
        s.lit("amber", 0.045)
    if sh.action == "coin":
        lightL = 2.22
        lightR = 2.26 * edge(sh.at(x), -0.08, 0.029)
        s.lit("look", 0.128 + lit * 1.15)
        s.lit("sensor", 0.176 + 2.161 * lit)
    for key, scale in zip("LR", (lightL, lightR)):
        s.lit("strike" + key, scale)
        s.power("wipe" + key, 0.47 * scale)
    return dict(glow=1.076, vign=0.275, streaks=0.012, exposure=0.192 if k == "vacant" else 0.34, sat=1.037)


def street(s, sh, x, x0, x1, q, ripple):
    for k in "LR":
        s.lit("strike" + k, 0.097)

    def clock(x):
        return (x - at("train")) / FPS - 0.323

    t = clock(x)

    def closure(x):
        # The grille hits a rubber bumper and rebounds by about 16 mm.
        f = (x - at("bolt")) / 52
        if f >= 1.0:
            return 1.0 - 0.0074 * abs(np.sin(36 * (f - 1))) * np.exp(-14 * (f - 1))
        return 0.43 * smooth(f) + 0.57 * clip(f)

    def go(t):
        k = (t - at("bolt")) / FPS
        if k <= 0.042:
            return 1.0
        return (1.0 - edge(k, 0.053, 0.042)) + 0.6 * edge(k, 0.187, 0.026) * (1.0 - edge(k, 0.288, 0.09))

    level = go(x)
    # The outdoor marquee flickers briefly after the eye has shut.
    seeing = float(q is not None)
    iris.opening(s, seeing, on=bool(seeing), company=bool(seeing))
    iris.feed(s, q, sh.at(x), 0.82 if q else 0)
    meter.cue(
        s,
        printing=clip((x - at("stub")) / 24.0),
        off=1.0 - level,
        fare=0.161,
        pay=1.6 if sh.name == "title" else -4.0,
    )
    district.hour(s, t, level, level, closure(x))
    district.curtains(s, closure(x0), closure(x1))
    shingle.rain(s, (x0 - at("dawn")) / FPS, (x1 - at("dawn")) / FPS, q is None, sh.name == "dawn")
    elevated.train(s, clock(x0), clock(x1))
    if sh.name == "dawn":
        s.lit("openTom", 0.18, "91eeea")
        s.power("shopMercury", 0.117, "ec8653")
    if ripple:
        weather.ripplefield(s, t)
    return dict(
        glow=1.246, vign=0.31, streaks=0.031, exposure=0.363 if sh.name != "dawn" else 0.765, sat=1.036
    ), level


def shutter_intervals(sh, j):
    # Within a shutter a straight segment can cut the corner of a bounce.
    # The solver applies the impulse at the START of its 2 ms step and
    # reports the return at its END. Split at the first of those two edges.
    # A held final sample also needs a separate, static exposure.
    x = j + 0.5
    a, b = x - sh.shutter * 0.5, x + sh.shutter * 0.5
    cuts = [a, b]
    if sh.action in ("a", "b", "tape"):
        q = roll(sh.action)
        for stamp, _ in q.hits:
            t = stamp - q.dt
            if sh.at(a) + 1.0e-10 < t < sh.at(b) - 1.0e-10:
                cuts.append(sh.frame(t))
        if a < sh.stop - sh.hold < b:
            cuts.append(sh.stop - sh.hold)
        cuts.sort()
    return [(l, r, (r - l) / (b - a)) for l, r in zip(cuts, cuts[1:])]


def subframe(s, sh, a, b, w, h, spp, quality, seed, print_it, ripple):
    x = 0.5 * (a + b)
    t0, t1 = sh.at(a), sh.at(b)
    cam = np.stack([optics.take(sh, a), optics.take(sh, b)])
    s.reset()
    mode = piece(sh, x)
    q = None if sh.action in ("", "coin") else roll(sh.action)
    if sh.stage == "pupil":
        params = pupil(s, sh, x, a, b)
    elif sh.stage == "meter":
        params = payment(s, sh, x, a, b)
    else:
        params = case(s, sh, x, a, b, mode, q)
        if sh.stage == "eye":
            params = eye(s, sh, x, a, b, mode, q)
        elif sh.stage == "road":
            params, level = street(s, sh, x, a, b, q, ripple)
    if print_it:
        print(sh.name, x, sh.at(x), flush=True)
    img0, dt = s.expose(cam, w, h, spp, quality, seq=seed)
    if quality >= 2:
        img = polish(img0, 0.917 if spp <= 4 else 0.892)
    else:
        img = img0
    if sh.stage == "road":
        if quality > 0:
            img = weather.volume(s, img, cam, district.lights(level), k=27 if quality >= 2 else 9, step=5)
        if sh.name != "dawn":
            z = at("train") + 0.323 * FPS
            img = weather.storm(
                s, img, cam, (a - z) / FPS, (b - z) / FPS, intensity=0.449 if sh.name != "train" else 0.382
            )
    if sh.stage in ("room", "pupil") and sh.name != "spent":
        if quality > 1:
            img = weather.volume(s, img, cam, weather.indoor_lights(mode))
        img = air.vapour(s, img, cam, q, t0, t1, 0.91)
    return img, params, dt


def sample(s, sh, j, w=640, h=268, spp=1, quality=1, print_it=False, grain=0.0056, ripple=True):
    start = time.perf_counter()
    seed = (int(j) + 71) % 92731
    total = 0.0
    dt = 0.0
    s.exposure_spp = 0.0
    parts = shutter_intervals(sh, j)
    for i, (a, b, weight) in enumerate(parts):
        img, params, cost = subframe(s, sh, a, b, w, h, spp, quality, seed + i * 7919, print_it, ripple)
        dt += cost
        s.exposure_spp += s.camera.mean_spp
        if len(parts) > 1:
            total += img * weight
        else:
            total = img
    # A single exposure in linear light, then glare, colour and grain.
    neg = develop(total, **params, grain=grain, seed=seed)
    return neg, time.perf_counter() - start, dt


def picture_path(d, s, j, fmt):
    return Path(d) / s.name / f"{j - s.offset:04d}.{fmt}"


def store_frame(path, image, fmt="jpg"):
    path.parent.mkdir(exist_ok=True, parents=True)
    out = path.with_name("." + path.name)
    params = (
        [
            cv2.IMWRITE_JPEG_QUALITY,
            97,
            cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
            cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444,
        ]
        if fmt == "jpg"
        else [cv2.IMWRITE_PNG_COMPRESSION, 1]
    )
    if not cv2.imwrite(str(out), image[:, :, ::-1], params):
        raise IOError(path)
    os.replace(out, path)


def main():
    p = argparse.ArgumentParser(
        description="Render named camera takes. No sound, titles or fades are burnt in."
    )
    p.add_argument("--out", type=Path, default=WORK / "rushes")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--quality", type=int, choices=(0, 1, 2, 3), default=1)
    p.add_argument("--spp", type=int, default=1)
    p.add_argument("--force", action="store_true")
    p.add_argument("--fmt", default="jpg", choices=["png", "jpg"])
    p.add_argument("--range", type=int, nargs=2, metavar=("START", "STOP"))
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--grain", type=float)
    p.add_argument(
        "--shots", nargs="+", choices=[s.name for s in CUT] + ["road", "eye", "meter", "room", "pupil"]
    )
    args = p.parse_args()
    w = args.width
    h = 2 * round(w * HEIGHT / WIDTH / 2)
    grain = (0.00567 if args.quality >= 2 else 0.00315) if args.grain is None else args.grain
    queue = {}
    for sh in CUT:
        if sh.stage == "credit":
            continue
        if args.shots and sh.name not in args.shots and sh.stage not in args.shots:
            continue
        for frame in range(sh.offset, sh.stop, args.step):
            if args.range and not args.range[0] <= frame < args.range[1]:
                continue
            filename = picture_path(args.out, sh, frame, args.fmt)
            if args.force or not filename.is_file():
                queue.setdefault(sh.stage, []).append((sh, frame, filename))
    n = sum(len(r) for r in queue.values())
    print(f"{n} frames ({w}x{h}, {args.spp} spp at quality {args.quality})", flush=True)
    start = time.perf_counter()
    done = 0
    for stage in ["room", "pupil", "meter", "eye", "road"]:
        if not queue.get(stage):
            continue
        s = ready(stage, args.threads, production=args.quality == 3)
        for sh, j, path in queue[stage]:
            im, d, r = sample(s, sh, j, w, h, args.spp, args.quality, grain=grain, ripple=args.quality >= 2)
            store_frame(path, im, args.fmt)
            done += 1
            if j == sh.offset or j == sh.stop - 1 or done % 16 == 0:
                elapsed = time.perf_counter() - start
                print(
                    f"{done:4}/{n} • {j:4} {sh.name:11} {s.exposure_spp:5.2f}spp {r:6.2f}+{d - r:5.2f} • {elapsed:6.1f}s • avg {elapsed / done:5.2f}s • remaining {(n - done) * elapsed / done / 60.0:5.1f} min",
                    flush=True,
                )
        del s


if __name__ == "__main__":
    main()
