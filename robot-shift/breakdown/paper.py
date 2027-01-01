"""Painted glass, alignment guides and photographed lights for One Return."""

from functools import lru_cache
import json

from PIL import Image, ImageDraw, ImageColor
import numpy as np
import cv2

from cinema.enamel import fit, swallow, disk
from cinema.edit import edge, clip
from . import cue as C
from .prism import ROOT, take, project, v
from . import path

W, H = C.WIDTH, C.HEIGHT
NW, NH = 864, 652
POS = (74, 982)
TOP = 192
MILK = "#fff0d5"
BLUE = "#78ead5"
AMBER = "#ffb76f"
RED = "#ffa078"
ICE = "#b7d3d2"
DIM = "#85a8ad"
MUTED = "#436771"
RULE = "#2c4c55"
DARK = "#07171d"


def photo(arr):
    return Image.fromarray(np.ascontiguousarray(arr))


def rgb(code):
    return np.array(ImageColor.getrgb(code), np.float32)


def ink(a, b, k):
    return tuple(np.round(rgb(a) * (1 - clip(k)) + rgb(b) * clip(k)).astype(int))


def label(d, x, y, w, h, copy, face="han", color=MILK, align=0.5, space=0):
    fit(d, (x, y, w, h), copy, face, color, align=align, space=space)


def glass(w, h, top, mid, rim, seed=181, contrast=1.0):
    y, x = np.mgrid[:h, :w].astype("f")
    r = np.sqrt(((x - 0.52 * w) / w) ** 2 + ((y - 0.34 * h) / h * 0.78) ** 2)
    base = np.maximum(0.0, 1.0 - r * 1.32)[:, :, None]
    stops = (y / h)[:, :, None]
    img = rgb(mid) * base + (1.0 - base) * (rgb(top) * (1 - stops) + rgb(rim) * stops)
    noise = np.random.default_rng(seed).standard_normal((h, w, 1), dtype="f")
    img += contrast * (noise * 1.15 + 0.77 * np.sin(1.224 * y[:, :, None]))
    return photo(np.clip(img, 0, 255).astype(np.uint8))


def lead(d, small, caption, colour):
    # Hand-painted ticket on the top edge.
    swallow(d, 83, 61, 22, BLUE, 1, 0.04)
    swallow(d, 145, 61, 22, "#fc886f", -1, 0.04)
    disk(d, (114, 61), 5.6, AMBER)
    label(d, 192, 44, 210, 34, "双燕球社", "ming", MILK, 0, 4)
    d.line((379, 44, 379, 77), RULE, 2)
    label(d, 411, 46, 273, 30, "这 一 拍", "han", ICE, 0, 4)
    label(d, 805, 45, 1041, 32, small, "thin", colour, 1, 2)
    d.line((74, 105, 1846, 105), RULE, 2)
    d.line((74, 105, 120, 105), colour, 2)
    if caption:
        font_size = 66 if len(caption) <= 12 else 61
        label(d, 98, 902, 1724, font_size, caption, "han", MILK, 0.5, 2)
    else:
        for z in (-1, 0, 1):
            disk(d, (960 + 34 * z, 933), 4, colour)
    d.line((74, 1016, 1846, 1016), RULE, 1)
    label(d, 74, 1031, 665, 22, "R O B O T   S H I F T     /     W I N D O W   R A L L Y", "num", DIM, 0, 1)
    label(d, 1356, 1029, 490, 24, "MuJoCo    ·    物理仿真", "thin", DIM, 1, 1)


@lru_cache(1)
def paper():
    return glass(W, H, "#0a232a", "#0a1e26", "#020e14", contrast=0.65)


@lru_cache(6)
def printed(sub, heading, colour=BLUE):
    pic = paper().copy()
    lead(ImageDraw.Draw(pic), heading, sub, colour)
    return pic


def base(i, heading):
    return printed(C.line(i), heading).copy()


def guides(pic, x, y, w=NW, h=NH):
    d = ImageDraw.Draw(pic)
    # Small framing brackets. They don't mark a measured position.
    for a, u in ((x - 1, 1), (x + w, -1)):
        for b, r in ((y - 1, 1), (y + h, -1)):
            d.line(((a + u * 21, b), (a, b), (a, b + r * 21)), MUTED, 2)


def panels(i, heading, labels, colours=(MILK, MILK), height=43):
    pic = base(i, heading)
    d = ImageDraw.Draw(pic)
    for x, copy, col in zip(POS, labels, colours):
        label(d, x, 125, NW, height, copy, "han", col, space=3)
        guides(pic, x, TOP)
    return pic


def dashed(d, a, b, color, width=3, space=15, gap=8):
    direction = np.asarray(b) - a
    n = np.linalg.norm(direction)
    if n < 1:
        return
    direction = direction / n
    for t in np.arange(0, n, space + gap):
        d.line(
            [tuple(a + direction * t), tuple(a + direction * min(n, t + space))], fill=color, width=width
        )


def pointer(d, x, y, dx, c, weight=6):
    if abs(dx) < 3:
        return
    tail = (x, y)
    tip = x + dx
    d.line([tail, (tip, y)], c, weight)
    a = min(22.0, abs(dx) * 0.65) * np.sign(dx)
    d.polygon([(tip, y), (tip - a, y - a * 0.59), (tip - a, y + a * 0.59)], c)


def shift(pic, i):
    # The dashed rubber is the real B run under the untouched A commands.
    # It is shown in the identical lens at the very same instant.
    t = edge(i, 292, 9) * (1 - edge(i, 335, 7))
    if t <= 0.0:
        return
    top = pic.copy()
    d = ImageDraw.Draw(top)
    old = take("b_old")
    new = take("b_move")
    cam = path.swing(0.0)
    at = lambda p: project(cam, p, NW, NH) + v(POS[0], TOP)
    m = old.xy[1]
    centre = m[:3, 3] + old.normal * 0.004
    current = new.xy[1][:3, 3] + new.normal * 0.004

    def rim(a):
        return tuple(at(centre + 0.052 * (m[:3, 0] * np.cos(a) + m[:3, 1] * np.sin(a))))

    ball = at(new.xy[0])
    for a in np.arange(42) * np.pi / 21:
        if np.linalg.norm(rim(a + 0.042) - ball) > 90:
            d.line([rim(a), rim(a + 0.084)], MILK, 5)
    row = TOP + 606
    x0, x1 = at(centre)[0], at(current)[0]
    d.line((x0, row, x0, row - 32), ICE, 3)
    disk(d, (x0, row), 6, MILK)
    pointer(d, x0, row, (x1 - x0) * edge(i, 296, 16), "#ffca68", 7)
    label(d, x0 + 24, row - 22, 211, 38, "上局位置", "han", MILK, 0, 1)
    pic.paste(Image.blend(pic, top, t))


def diameter(key, part):
    q = take(key)
    m = q.xy[1]
    cam = path.swing(1)
    right = cam[3:6]
    in_plane = np.cross(cam[9:12], q.normal)
    if in_plane @ right < 0:
        in_plane = -in_plane
    in_plane /= np.linalg.norm(in_plane)
    centre = m[:3, 3] + 0.004 * q.normal
    return [project(cam, centre + in_plane * r, NW, NH) + v(POS[part], TOP) for r in (-0.052, 0.052)]


def guide(pic, j, key, part, pair=False):
    # The guide and dotted reference are parallel translations of
    # projected, measured diameters. No angle exaggeration.
    d = ImageDraw.Draw(pic)
    s = key[0] + "_old"
    offset = C.DOUBLE if pair else C.TURN + 48
    finish = C.DOUBLE_RELEASE if pair else C.RELEASE
    t = edge(j, offset, 8) * (1 - edge(j, finish - 6, 6))
    if not t:
        return
    q0, q1 = diameter(key, part)
    ref0, ref1 = diameter(s, part)
    delta = v(0, 118)
    if part == 1 or pair:
        dashed(d, ref0 + delta, ref1 + delta, ink(DARK, MILK, t), width=5, space=19, gap=13)
    u = edge(j, offset + 3, 11) * (1 - edge(j, finish - 6, 6))
    if u > 0.0:
        colour = ink(DARK, "#ffc45d", u)
        for z in (q0, q1):
            dashed(d, z + v(0, 34), z + delta, colour, width=2, space=5, gap=7)
        d.line([tuple(q0 + delta), tuple(q1 + delta)], colour, 7)
        for z in (q0, q1):
            disk(d, tuple(z + delta), 7.6, colour)
        if pair:
            x0 = 0.5 * (ref0 + ref1)[0]
            x1 = 0.5 * (q0 + q1)[0]
            y = TOP + 559
            d.line((x0, TOP + 507, x0, y), ink(DARK, MILK, t), 3)
            d.line((x1, TOP + 507, x1, y), colour, 3)
            disk(d, (x0, y), 6.0, ink(DARK, MILK, t))
            pointer(d, x0, y, (x1 - x0) * edge(j, offset + 8, 15), colour, 7)


def flag(pic, rows=(0, 1)):
    # Tiny windsocks for the sign of the dominant (transverse) component.
    d = ImageDraw.Draw(pic)
    for i in rows:
        dx = (1, -1)[i]
        x = POS[i] + (37 if i == 0 else NW - 37)
        v0 = 126
        d.line((x, v0 - 2, x, v0 + 44), MUTED, 4)
        for j in range(5):
            lo = x + dx * (3 + j * 14)
            hi = lo + dx * 14
            d.polygon(
                [(lo, v0 + 2 * j), (hi, v0 + 2 * (j + 1)), (hi, v0 + 34 - j), (lo, v0 + 35 - j)],
                "#ff8c61" if j % 2 == 0 else MILK,
            )


def reverse_wind(i, cinematic, photo_at):
    pic = panels(
        i, "仍然只改拍面角度    ·    换个风向", ("反过来的风", "刚才的风    /    已过窗"), (MILK, BLUE)
    )
    # Hold the B verdict on the right. Show the first A gust on the left.
    w = round(cinematic.height * NW / NH)
    x0 = (cinematic.width - w) // 2
    tile = cinematic.crop((x0, 0, x0 + w, cinematic.height)).resize((NW, NH), Image.Resampling.LANCZOS)
    pic.paste(tile, (POS[0], TOP))
    pic.paste(photo_at("rise", "b_tilt", path.FLY), (POS[1], TOP))
    flag(pic)
    return pic


def first(i, photo_at):
    if i < C.FALL:
        key, j = "drop", path.FALL
        labels = ("靠近拍心", "靠近拍边")
        heading = "同一颗来球    ·    触球前定格"
    elif i < C.TURN:
        key, j = "drop", min(path.FALL, i - C.FALL)
        labels = ("只改左右位置", "只改拍面角度")
        heading = "同一阵风    ·    换入这次算出的指令" if i < 292 else "虚线是照搬上局指令时的拍面"
    elif i < C.RELEASE:
        key, j = "turn", min(path.TURN, i - C.TURN)
        labels = ("只改左右位置", "只改拍面角度")
        heading = "定格转到侧面    ·    比一比拍面" if i < 400 else "白虚线是原拍面    ·    黄线是调整后"
    else:
        key, j = "rise", i - C.RELEASE
        labels = ("只改左右位置", "只改拍面角度")
        heading = "同步慢放    ·    判停后定格"
    pts = []
    colours = []
    for a, labeltext in zip(path.FIRST, labels):
        q = take(a)
        t, lens = path.shot(key, a, j)
        if t >= q.stop - 1.0e-9:
            status = "过窗" if q.pass_ok else "判停"
            pts.append(f"{labeltext}    /    {status}")
            colours.append(BLUE if q.pass_ok else RED)
        else:
            pts.append(labeltext)
            colours.append(MILK)
    pic = panels(i, heading, tuple(pts), tuple(colours))
    for n, (x, name) in enumerate(zip(POS, path.FIRST)):
        img = photo_at(key, name, j)
        pic.paste(img, (x, TOP))
        if key == "turn":
            guide(pic, i, name, n)
    if C.FALL + path.FALL <= i < C.TURN:
        shift(pic, i)
    if 341 <= i < C.RELEASE:
        k = edge(i, 341, 7) * (1 - edge(i, C.RELEASE - 9, 9))
        if k:
            d = ImageDraw.Draw(pic)
            d.line((POS[1] + 272, 178, POS[1] + 272 + round(320 * k), 178), AMBER, 5)
    return pic


def second(i, photo_at):
    j = max(0, i - C.DOUBLE_RELEASE)
    names, cols = [], []
    for title, k in zip(("反过来的风", "刚才的风"), path.SECOND):
        q = take(k)
        done = path.shot("both", k, j)[0] >= q.stop - 1.0e-9
        if done and not q.pass_ok:
            raise ValueError("Unexpected comparison")
        names.append(title + ("    /    过窗" if done else ""))
        cols.append(BLUE if done else MILK)
    tag = (
        "白虚线是原拍面    ·    黄线是调整后"
        if i < C.DOUBLE_RELEASE
        else "位置和角度一起改    ·    两种风向"
    )
    pic = panels(i, tag, tuple(names), tuple(cols))
    flag(pic)
    for n, (x, name) in enumerate(zip(POS, path.SECOND)):
        pic.paste(photo_at("both", name, j), (x, TOP))
        if i < C.DOUBLE_RELEASE:
            guide(pic, i, name, n, True)
    return pic


@lru_cache(1)
def grid():
    pic = glass(NW, NH, "#061920", "#102a35", "#000d15", contrast=0.68)
    d = ImageDraw.Draw(pic)
    for x in range(12, NW, 32):
        for y in range(3, NH, 32):
            disk(d, (x, y), 1.2, "#29434e")
    return pic


def loupe(pic, x, z, w, t):
    # Analytic magnifying glass. Centre the close-up exactly halfway
    # between the ball and the nearest point on the rising sill.
    ball, _, gate = take("a_tilt").at(t)
    corner = v(0.004, gate[1] - 0.061)
    offset = v(ball[0], ball[2]) - corner
    r = np.linalg.norm(offset)
    if offset[0] < 0.0 or offset[1] < 0.0 or not 0.016 < r < 0.017:
        raise ValueError("Recheck the cutaway")
    mid = corner + offset * (0.5 * (r - 0.016) / r)
    k = 5.6
    c = v(167, 172)
    pixel = lambda pt: c + v(1, -1) * (pt - mid) * 6350.0 * k
    cp = pixel(corner)
    bp = pixel(corner + offset)
    layer = grid().copy()
    d = ImageDraw.Draw(layer)
    d.rectangle((cp[0] - 0.008 * 6350 * k, cp[1], cp[0], cp[1] + 0.008 * 6350 * k), "#32595f")
    d.line((0, cp[1] + 4, cp[0], cp[1] + 4), "#88f4d3", 9)
    d.line((0, cp[1] + 1, cp[0], cp[1] + 1), "#ffffff", 2)
    disk(d, tuple(bp), 0.016 * 6350 * k, "#f48427", "#ffca88", 6)
    mask = Image.new("L", pic.size, 0)
    disk(ImageDraw.Draw(mask), tuple(c), 129, 255)
    pic.paste(layer, (0, 0), mask)
    d = ImageDraw.Draw(pic)
    d.line([(254, 272), (316, 345), (x + w - 39, z - 9)], MILK, 2)
    disk(d, tuple(c), 129, None, MILK, 4)
    disk(d, (x + w, z - 1), 38, None, MILK, 3)
    label(d, 16, 323, 235, 34, "判停时放大", "han", ICE)


def profile(name, t, detail=False):
    # A true XZ projection. The ball stays safely between the vertical
    # posts throughout this view. Show the entire slab thickness.
    src = take(name)
    p, _, g = src.at(t)
    if abs(p[1] - g[0]) + 0.016 >= 0.057:
        raise ValueError("Check side clearance")
    scale = 6350.0
    x0 = 447.0
    to_screen = lambda p: v(x0 + scale * p[0], 389.0 + scale * (0.35 - p[2]))
    sill = to_screen((0, 0, g[1] - 0.061))
    x, y = to_screen(p)
    z = sill[1]
    w = 0.004 * scale
    r = 0.016 * scale

    pic = grid().copy()
    d = ImageDraw.Draw(pic)
    d.rectangle((x0 - w, 0, x0 + w, z), fill="#104046")
    d.line((x0 - w, 0, x0 - w, z), "#297570", 2)
    d.line((x0 + w, 0, x0 + w, z), "#297570", 2)
    dashed(d, v(x0 + w, 0), v(x0 + w, z + 152), BLUE, 2, 8, 12)
    foot = (x0 - w, z, x0 + w, z + 2 * w)
    d.rectangle(foot, "#32595f")
    d.rectangle((foot[0], z, foot[2], z + 9), "#88f4d3")
    d.rectangle((foot[0] + 5, z + 23, foot[2] - 5, z + 27), "#183e4c")
    d.line((x0 - w, z + 4, x0 + w, z + 4), "#dcffe8", 3)
    d.line([(x0 + w, z + 34), (x0 + 68, z + 113), (x0 + 148, z + 113)], DIM, 3)
    label(d, x0 + 167, z + 93, 175, 35, "窗沿", "thin", ICE, 0)
    d.line((109, 498, 109, 426), BLUE, 4)
    d.line([(96, 438), (109, 424), (122, 438)], BLUE, 4)
    label(d, 63, 526, 210, 36, "窗在上升", "han", BLUE, 0)
    # Short trail of the past only.
    samples = [to_screen(row[1:4]) for row in src.samples if t - 0.08 < row[0] < t]
    if t < 0.8621 and samples:
        d.line([tuple(z) for z in samples] + [(x, y)], "#bf8859", width=4)
    disk(d, (x, y), r, "#e86b30")
    for i in reversed(range(101)):
        k = i / 101.0
        disk(d, (x - (1 - k) * 0.38 * r, y - (1 - k) * 0.5 * r), r * k, ink("#ffdb77", "#e76719", k**1.35))
    disk(d, (x, y), r, None, "#ffc478", 3)
    d.arc([x - r * 0.79, y - r * 0.79, x + r * 0.79, y + r * 0.79], 207, 242, fill="#fff1c4", width=9)
    if detail:
        loupe(pic, x0, z, w, t)
    return pic


def side_time(i):
    t = clip((i - C.CROSS_START) / (C.CROSS_END - C.CROSS_START))
    return 0.777 + (0.862 - 0.777) * t


def split(i):
    t = side_time(i)
    keys = ["a_tilt", "b_tilt"]
    labels, colours = [], []
    for name, key in zip(("反过来的风", "刚才的风"), keys):
        q = take(key)
        labeltext = name
        colour = MILK
        if t >= q.stop - 1.0e-8:
            labeltext += "    /    " + ("过窗" if q.pass_ok else "安全判停")
            colour = BLUE if q.pass_ok else RED
        labels.append(labeltext)
        colours.append(colour)
    fig = panels(i, "只改拍面角度    ·    窗沿侧视剖面", tuple(labels), tuple(colours))
    flag(fig)
    for x, key in zip(POS, keys):
        img = profile(key, min(t, take(key).stop), key == "a_tilt" and i >= C.CROSS_END + 4)
        fig.paste(img, (x, TOP))
    return fig


@lru_cache(1)
def lights():
    src = ROOT / "results" / "aim"
    plans = json.loads((src / "plan.json").read_bytes())
    scores = json.loads((src / "summary.json").read_bytes())
    rows = [json.loads(r) for r in (src / "trials.jsonl").read_bytes().splitlines()]
    tape = {(r["seed"], r["flip"], r["condition"]): r for r in rows}
    out = []
    for labelname in ("move", "tilt", "both"):
        row = tuple(
            all(tape[s, f, labelname]["clear_ms"] is not None for f in (False, True))
            for s in plans["seeds"]
        )
        if len(row) != 256 or sum(row) != scores["conditions"][labelname]["clear_pairs"]:
            raise ValueError("Bad lamp count")
        out.append(row)
    return tuple(out)


@lru_cache(1)
def led_bg():
    im = glass(520, 520, "#041015", "#0a1b22", "#030f15", contrast=0.86)
    d = ImageDraw.Draw(im)
    for y in range(20, 510, 32):
        for x in range(20, 510, 32):
            disk(d, (x, y), 13, "#041015", "#254049", 1)
            disk(d, (x, y), 10, "#1d3a43")
            d.arc((x - 9, y - 9, x + 9, y + 9), 216, 305, fill="#40606b", width=2)
    return np.array(im)


@lru_cache(12)
def plate(lane):
    img = led_bg().copy()
    mask = np.zeros((520, 520), np.uint8)
    for j, value in enumerate(lights()[lane]):
        if not value:
            continue
        x, y = 20 + (j % 16) * 32, 20 + (j // 16) * 32
        cv2.circle(img, (x, y), 10, (75, 221, 193), -1, cv2.LINE_AA)
        cv2.circle(img, (x, y - 1), 8, (133, 248, 214), -1, cv2.LINE_AA)
        cv2.ellipse(img, (x, y), (7, 7), 0, 208, 274, (228, 255, 247), 3, cv2.LINE_AA)
        cv2.circle(mask, (x, y), 10, 255, -1, cv2.LINE_AA)
    haze = cv2.GaussianBlur(mask, (37, 37), 8)
    return (img.astype("i") + haze[:, :, None] * v(0.054, 0.257, 0.239)).clip(0, 255).astype("B")


def rock(i, lane):
    start = C.BULBS[lane]
    if i < start:
        return photo(led_bg())
    if i >= start + 17:
        return photo(plate(lane))
    mask = np.clip(((i - start) - np.arange(520, dtype="f") * 0.022) / 5.9, 0, 1)
    mask = (mask * mask * (3.0 - 2.0 * mask))[:, None, None]
    return photo((led_bg() * (1.0 - mask) + plate(lane) * mask).astype("B"))


def vacancies(i):
    # Same board and same ordering, magnified without rearranging a single bulb.
    faults = [n for n, z in enumerate(lights()[2]) if not z]
    if faults != [52, 73]:
        raise ValueError("Lamp annotation mismatch")
    pic = base(i, "两样一起改    ·    没能通过的两处场地")
    d = ImageDraw.Draw(pic)
    extent = 694
    x, y = 1030, 136
    w = extent / 520
    pic.paste(photo(plate(2)).resize((extent, extent), Image.Resampling.LANCZOS), (x, y))
    guides(pic, x, y, extent, extent)
    for j, (pos, text1, text2) in enumerate(
        zip(faults, ("一处", "另一处"), ("发球就没过窗", "回球飞得太低"))
    ):
        xx = x + (20 + (pos % 16) * 32) * w
        yy = y + (20 + (pos // 16) * 32) * w
        row = 278 + 267 * j
        u = edge(i, C.DARK_LAMPS + 9 * j, 9)
        label(d, 150, row - 54, 395, 40, text1, "ming", ICE, 0, 5)
        label(d, 150, row + 13, 590, 73, text2, "han", MILK, 0, 3)
        if u:
            colour = ink("#71412f", "#ffbd68", u)
            points = [
                (676, row + 53),
                (906, row + 53),
                (xx - 32, yy + (-28 if not j else 32)),
                (xx - 14, yy + (-14 if not j else 14)),
            ]
            d.line(points, "#052128", 12)
            d.line(points, colour, 5)
            disk(d, (xx, yy), 20, None, "#042023", 10)
            disk(d, (xx, yy), 20, None, colour, 6)
            disk(d, (676, row + 53), 7, colour)
    return pic


def ledger(i):
    if i >= C.DARK_LAMPS:
        return vacancies(i)
    pic = base(i, "第一记回球    ·    两种风向都过窗的场地")
    d = ImageDraw.Draw(pic)
    for n, (x, name) in enumerate(zip([90, 700, 1310], ["只改左右位置", "只改拍面角度", "两样一起改"])):
        reveal = i >= C.BULBS[n]
        inkcol = MILK if reveal else DIM
        label(d, x - 20, 139, 560, 47, name, "han", inkcol, space=3)
        pic.paste(rock(i, n), (x, 219))
        guides(pic, x, 219, 520, 520)
        y = C.BULBS[n] + 16
        if i > y:
            amount = sum(lights()[n])
            label(d, x, 758, 520, 78, str(amount), "num", BLUE if amount else ICE, space=3)
    return pic


def test_led(pic_num, yes=True):
    r = pic_num // 2
    yy, xx = np.mgrid[-r:r, -r:r] / r
    d = np.sqrt(xx * xx + yy * yy)
    a = np.arctan2(yy, xx)
    t = np.exp(-(((d - 0.64) * 25.0) ** 2))
    u = d < 0.48
    outer = d < 0.705
    rim_glint = np.maximum(0.0, np.sin(a - 1.41)) ** 4
    b = (
        np.clip(
            0.65 * np.exp(-(((d - 0.575) * 95) ** 2)) + 0.18 * rim_glint + 0.13 * np.cos(d * 16) + 0.51 * t,
            0,
            1,
        )
        * outer
    )
    dye = rgb("#0c232b") * u[..., None] + rgb("#061921") * (~u)[..., None]
    dye += b[..., None] * rgb("#acbaad")
    off = dye + np.exp(-((xx + 0.217) ** 2 + (yy + 0.32) ** 2) * 94)[..., None] * rgb("#526674")
    hot = dye + np.exp(-4.45 * d**2)[..., None] * rgb("#65ffe5") + u[..., None] * rgb("#3f987b")
    hot += np.exp(-((xx + 0.217) ** 2 + (yy + 0.32) ** 2) * 52)[..., None] * rgb("#9dbd9d")
    return photo(np.clip(hot if yes else off, 0, 255).astype("B"))


@lru_cache(1)
def examples():
    return (test_led(266, False), test_led(266, True))


def proof_light(i, example_at):
    pic = base(i, "点灯规则    ·    每处场地打两种风向")
    d = ImageDraw.Draw(pic)
    if i < C.EXAMPLE:
        # Unlit, before scoring. One lamp represents a pair of opposite winds.
        step = edge(i, C.BOARD, 58)
        spread = round(520 + 58 * step)
        img = photo(led_bg()).resize((spread, spread), Image.Resampling.LANCZOS)
        x = 1214 - spread // 2 + 199
        y = 498 - spread // 2
        pic.paste(img, (x, y))
        guides(pic, x, y, spread, spread)
        label(d, 116, 196, 660, 53, "第一记回球", "ming", MILK, 0, 6)
        label(d, 113, 322, 686, 229, "256", "num", BLUE, 0, 7)
        label(d, 118, 635, 735, 64, "一处场地，一盏灯", "han", MILK, 0, 3)
        return pic
    label(d, 130, 145, 1660, 48, "第一处新场地    /    两样一起改", "ming", MILK, space=3)
    complete = C.EXAMPLE + 70
    flag(pic)
    for index, (x, name, tip) in enumerate([(126, "a_first", "风向 A"), (1300, "b_first", "风向 B")]):
        j = i - C.EXAMPLE
        img = example_at(name, j).resize((494, 373), Image.Resampling.LANCZOS)
        pic.paste(img, (x, 280))
        guides(pic, x, 280, 494, 373)
        lab = tip + "  ·  已过窗" if i >= complete else tip
        label(d, x - 22, 704, 538, 45, lab, "han", BLUE if i >= complete else ICE, space=2)
    for x, direction in [(620, 1), (1300, -1)]:
        progress = edge(i, complete, 9)
        d.line((x, 457, x + direction * 240, 457), MUTED, 3)
        d.line((x, 457, x + direction * 240 * progress, 457), BLUE, 5)
        disk(d, (x + direction * 240 * progress, 457), 7.2, BLUE)
    bright = edge(i, complete + 8, 6)
    pic.paste(Image.blend(*examples(), bright), (827, 324))
    label(
        d,
        728,
        641,
        464,
        47,
        "亮一盏" if bright > 0.24 else "两边都过？",
        "han",
        BLUE if bright > 0.24 else ICE,
        space=3,
    )
    return pic


@lru_cache(1)
def telescope():
    with np.load(ROOT / "work/night/b.npz") as archive:
        images = archive["eyes"][0:90]
        stamps = archive["clocks"][0:90]
    p = json.loads((ROOT / "docs" / "first-aim.json").read_bytes())
    q = take("b_player")
    if not np.array_equal(q.sensors, images[: len(q.sensors)]):
        raise ValueError("Camera mismatch")
    if not np.array_equal(stamps[p["command_index"]], [p["command_s"], p["exposure_s"]]):
        raise ValueError("Lock mismatch")
    return p, images, stamps


def sensors(i):
    p, images, stamps = telescope()
    aim = i >= C.PREDICT
    controls = C.visit(i)
    ann = "相机原图    ·    小橙点是干扰" if i < C.FEED + 64 else "相机原图    ·    两路画面同时到达"
    if aim:
        ann = "出拍前的预测    ·    黄圈是落点" if i < C.GATE else "出拍前的预测    ·    黄线是未来的窗沿"
    if i >= C.GATE + 32:
        ann = "看绿标怎样靠近黄线" if i < C.WINDOW else "绿标是相机里的窗沿    ·    黄线是预测"
    pic = panels(i, ann, ("正面", "俯视"), (ICE, ICE))
    for s, x in enumerate(POS):
        img = photo(images[controls, s])
        w, h = 896, 640
        ax = x - (w - NW) // 2
        ay = TOP + (NH - h) // 2
        pic.paste(img.resize((w, h), Image.Resampling.NEAREST), (ax, ay))
        a = p["projections"][s]
        if not aim:
            continue
        d = ImageDraw.Draw(pic)
        # Registration uses the centres of the original camera pixels.
        point = lambda xy: v(ax, ay) + 4.0 * (np.array(xy) + 0.5)
        if i < C.GATE:
            xx, yy = point(a["centre"])
            rad = 27.0 + 29.0 * (1.0 - edge(i, C.PREDICT, 10))
            for ang in (0.0, 90.0, 180.0, 270.0):
                box = (xx - rad, yy - rad, xx + rad, yy + rad)
                d.arc(box, start=ang + 11, end=ang + 79, fill="#ffc75d", width=5)
            if i < C.GATE - 6:
                d.line([(xx - rad - 7, yy), (xx - 93, yy - 43), (xx - 160, yy - 43)], AMBER, 3)
                label(d, xx - 224, yy - 109, 175, 39, "落点", "han", AMBER)
        # The forecast was already present in the last plan. Let the
        # tips appear at plan lock, then draw attention to them after contact.
        if i >= C.PREDICT:
            u, t, b = a["aperture"]
            cx, ty = point((u, t))
            cx, by = point((u, b))
            length = 14 * edge(i, C.PREDICT, 11) + 38 * edge(i, C.GATE, 12)
            colour = ink("#b09865", "#ffce72", edge(i, C.GATE, 8))
            for y in (ty, by):
                for k in (-1, 1):
                    d.line([(cx + k * 21, y), (cx + k * (21 + length), y)], colour, 5)
            if i >= C.GATE + 9:
                d.line((cx + 74, ty, cx + 98, ty), colour, 3)
                label(d, cx + 111, ty - 21, 246, 37, "窗将到这里", "han", AMBER, 0)
    return pic
