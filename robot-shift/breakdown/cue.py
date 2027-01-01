"""Frame edges for the two-sided test, at 24 fps. End is exclusive."""

import math

FPS = 24
TOTAL = 1920
WIDTH = 1920
HEIGHT = 1080

QUIZ = 102
FALL = 188
TURN = 361
RELEASE = 455
WIND = 608
REVERSE = 648
CROSS_START = 671
CROSS_END = 740
DOUBLE = 804
DOUBLE_RELEASE = 864
BOARD = 954
EXAMPLE = 1016
COMPARE = 1124
BULBS = (1132, 1175, 1224)
DARK_LAMPS = 1272
IDENTIFY = 1328
FEED = 1384
PREDICT = 1532
GATE = 1588
TOUCH = 1586
WINDOW = 1658
PASS = 1679
END = 1720

# A brief caption keeps the motion legible with or without sound.
CAPTIONS = (
    (0, 76, "整颗球得穿过这扇移动的小窗"),
    (76, QUIZ, "风向变了"),
    (QUIZ, FALL, "你觉得，哪颗球能打回去？"),
    (FALL, 255, "把上一局的指令放两遍"),
    (255, 294, "每次只改一处"),
    (294, 341, "左边，把球拍挪到球底下"),
    (341, 390, "右边，只改拍面角度"),
    (390, RELEASE, "从侧面看，拍面只差了四度多"),
    (RELEASE, 493, ""),
    (493, 546, "接得正的，偏了"),
    (546, WIND, "靠近拍边的，倒是过去了"),
    (WIND, REVERSE, "只改角度就够了吗？"),
    (REVERSE, 716, "两边都只改角度，风向相反"),
    (716, 755, "风一反过来，又过不去了"),
    (755, DOUBLE, "还隔着一丝缝，下一步可能撞上"),
    (DOUBLE, DOUBLE_RELEASE, "这回，位置和角度一起改"),
    (DOUBLE_RELEASE, 920, ""),
    (920, BOARD, "都过去了"),
    (BOARD, EXAMPLE, "再换 256 个新场地"),
    (EXAMPLE, COMPARE, "第一记回球，两个风向都过窗才亮一盏灯"),
    (COMPARE, 1171, "只改左右位置"),
    (1171, 1216, "只改拍面角度"),
    (1216, DARK_LAMPS, "两个一起改"),
    (DARK_LAMPS, IDENTIFY, "还有两盏没亮"),
    (IDENTIFY, FEED, "它怎么知道该怎么打？"),
    (FEED, 1442, "这是它看到的画面"),
    (1442, PREDICT, "我们写的策略，让它一边看，一边算"),
    (PREDICT, GATE, "先算球会落在哪里"),
    (GATE, 1686, "再算球飞回来时，窗会在哪里"),
    (1686, END, "再看一次"),
    (END, TOTAL, ""),
)


def line(i):
    return next(s for a, b, s in CAPTIONS if a <= i < b)


def visit(i):
    # Deliveries come 20 ms after exposure. A pause in screen time
    # holds a single pair of images, never blends sensor measurements.
    knots = (
        (FEED, 26),
        (1440, 36),
        (1520, 52),
        (1558, 52),
        (TOUCH, 62),
        (1619, 62),
        (WINDOW, 84),
        (1671, 84),
        (PASS, 86),
        (END, 86),
    )
    for (a, s), (b, t) in zip(knots, knots[1:]):
        if a <= i < b:
            return math.floor(0.5 + s + (t - s) * (i - a) / (b - a))
    raise IndexError(i)


def verify():
    last = 0
    for a, b, s in CAPTIONS:
        if a != last or b <= a:
            raise ValueError("Cue mismatch")
        last = b
    if last != TOTAL:
        raise ValueError("Missing cue")
    if END + 21 + 179 != TOTAL:
        raise ValueError("Real-time bridge")
    for i, s in [(PREDICT, 52), (TOUCH, 62), (WINDOW, 84), (PASS, 86)]:
        if visit(i) != s:
            raise ValueError("Camera order")
