"""Typeset the cinema programme and lab notebook as one offline reading room.

Pandoc is only needed for typesetting. The distributed page can be checked
against its source texts, template, photographs and embedded data without it.
All frame numbers are zero-based in the feature edit. Stop edges are exclusive.
"""

import argparse
import base64
import html
import posixpath
import re
import subprocess
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("book.in")
PAGE = ROOT / "book.html"
FONTS = "cinema/fonts/brush.ttf"
SRT = "media/borrowed-light.zh.srt"
PLATES = "media/folio"
MENU = [
    ("散场以后", "borrowed-light one-return look aim holdout"),
    ("双拍穿窗", "rally endurance clearance follow last-step"),
    ("另外三项任务", "results guard reserve"),
    (
        "回到实验室",
        "guide play review protocol confirmation guard-plan adaptive-plan reserve-plan",
    ),
    (
        "双拍穿窗的实验约定",
        "rally-plan endurance-plan follow-plan holdout-plan look-plan aim-plan",
    ),
    ("制作与复现", "cinema breakdown viewer film lettering notice"),
]
SPECIAL = {
    "guide": "README.md",
    "notice": "NOTICE.md",
    "cinema": "cinema/README.md",
    "lettering": "cinema/fonts/README.md",
    "viewer": "viewer/README.md",
    "breakdown": "breakdown/README.md",
}
NAMES = {
    "borrowed-light": "《借光》制作手记",
    "one-return": "打中拍心，球就能过窗吗？",
    "guide": "四项任务与使用说明",
    "notice": "制作来源与许可",
    "lettering": "店里的字与字体许可",
    "cinema": "《借光》制作与复现",
    "film": "《风向反了，还接得住吗？》拍摄笔记",
    "results": "前三项任务的两轮配对实验",
    "confirmation": "稳球第二轮的追加方案",
}
FILES = {
    key: SPECIAL.get(key, f"docs/{key}.md") for _, keys in MENU for key in keys.split()
}
BY_PATH = {path: key for key, path in FILES.items()}
# Chapter stills are also frames of the corresponding excerpt.
SCENES = [
    (
        "一枚工钱",
        "等不到的那一声",
        802,
        1026,
        "wait",
        23,
        "赤拍停在窗的另一边，面前空着。",
    ),
    (
        "它们替自己装了什么",
        "沿着钢卷尺往回看",
        1074,
        1406,
        "rule",
        25,
        "卷尺用青红两色的胶带固定，垂下来的两根线贴在「严禁改装」上。",
    ),
    (
        "十二秒怎么花",
        "一直退到眼睛里",
        1649,
        1912,
        "dance",
        174,
        "两只球拍还在回击，球场外已经能看见一圈倒数的灯。",
    ),
    (
        "把最后五拍带走",
        "前五声有球，后来呢？",
        1844,
        2232,
        "secret",
        44,
        "两只球拍背后的灯都灭了，左边一只正好碰到发亮的按键。",
    ),
]
CONTACT = [
    (
        "edge",
        "照搬动作",
        "球来到青拍左边，燕子留在右边。",
        "风已经反过来了。照着上一次挥拍，青拍也能打到球。",
    ),
    (
        "adapt",
        "看球调整",
        "球还在原处，青拍向左挪了，侧倾小了。",
        "球心跟「照搬动作」在同一处。青拍挪到了球下，也转了。",
    ),
    (
        "middle",
        "上一局",
        "青拍在画面右边，球也在右边。",
        "这次风向相反。「照搬动作」用的就是这套挥拍指令。",
    ),
]
EXPOSURES = {shot: index for _, _, _, _, shot, index, _ in SCENES}
EXPOSURES.update({shot: 28 for shot, *_ in CONTACT})


def photo(shot):
    return f"{PLATES}/{shot}.jpg"


def develop(directory):
    """Develop seven frames straight from the raw 2048 x 858 shooting directory."""
    from cinema.conform import frames
    from cinema.edit import SHOTS

    for _, _, first, stop, shot, offset, _ in SCENES:
        if not first <= SHOTS[shot].offset + offset < stop <= 2397:
            raise ValueError(shot)
    for shot, *_ in CONTACT:
        s = SHOTS[shot]
        if abs(s.at(s.offset + EXPOSURES[shot] + 0.5) - 0.596) > 1e-9:
            raise ValueError("Contact frame changed")
    (ROOT / PLATES).mkdir(parents=True, exist_ok=True)
    for shot, idx in EXPOSURES.items():
        j = SHOTS[shot].offset + idx
        (image,) = frames(directory, "png", "brush", window=(j, j + 1))
        if image.shape != (858, 2048, 3) or image.dtype.name != "uint8":
            raise ValueError(f"Unexpected source for {shot}")
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-s",
                "2048x858",
                "-pix_fmt",
                "rgb24",
                "-i",
                "pipe:0",
                "-vf",
                "scale=1536:644:flags=lanczos:out_range=full",
                "-frames:v",
                "1",
                "-pix_fmt",
                "yuvj444p",
                "-q:v",
                "2",
                "-threads",
                "1",
                "-update",
                "1",
                "-y",
                str(ROOT / photo(shot)),
            ],
            input=image.tobytes(),
            check=True,
        )


# A cut-out from the unbroken second reel. There are only three positions,
# to avoid implying that there are intermediate measurements here.
LAST_HIT = [
    (
        596,
        "瞄好",
        "盯住下边两块屏里的大橙点。赤燕看过了来球，定下在哪儿接、什么时候接。",
    ),
    (599, "看丢", "台上的球还在落。大橙点却在两边都消失了，剩下的小点是干扰。"),
    (600, "打回", "球刚离开赤燕的拍面，已经在往上飞。仿真停在这里，屏幕上留着最后收到的那一对图。"),
]


def still(frame):
    return f"{PLATES}/twelve-{frame}.jpg"


def portraits(folder):
    for index, _, _ in LAST_HIT:
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(folder / f"{index:04}.png"),
                "-frames:v",
                "1",
                "-vf",
                "scale=900:1200:flags=lanczos:out_range=full",
                "-pix_fmt",
                "yuvj444p",
                "-q:v",
                "2",
                "-threads",
                "1",
                "-update",
                "1",
                "-y",
                str(ROOT / still(index)),
            ],
            check=True,
        )


def lost():
    pages = []
    for i, (frame, tag, caption) in enumerate(LAST_HIT):
        pages.append(f"""
      <label><input class="sr" type="radio" name="lost" value="{frame}"{" checked" if not i else ""} aria-label="{tag}。{caption}">
        <span class="tab"><i aria-hidden="true">{i + 1}</i>{tag}</span>
        <img width="900" height="1200" loading="lazy" src="{still(frame)}" alt="{caption}">
        <span class="line" aria-hidden="true">{caption}</span>
      </label>""")
    return f"""
<figure class="lost bleed" id="last-hit">
  <fieldset>
    <legend class="sr">最后一拍，球去哪儿了？用三个按钮查看。</legend>
    <div class="lost-steps">
      <div class="lost-head"><small>余 光　·　仿 真 定 格</small>
        <strong>最后一拍，<br>球去哪儿了？</strong></div>
      {"".join(pages)}
      <a href="media/twelve.mp4" class="original"><span aria-hidden="true">▶</span> 原速看完整一局</a>
    </div>
  </fieldset>
</figure>"""


def source_hash():
    want = {f"docs/{p.name}" for p in (ROOT / "docs").glob("*.md")} | set(
        SPECIAL.values()
    )
    if set(BY_PATH) != want or len(FILES) != len(BY_PATH):
        raise ValueError(f"Update the book index: {sorted(want ^ set(BY_PATH))}")
    h = sha256()
    for name in [
        *FILES.values(),
        "viewer/book.py",
        "viewer/book.in",
        "viewer/turn.in",
        "viewer/turn.py",
        "cinema/turn.py",
        "cinema/last_touch.py",
        "media/folio/last-touch.jpg",
        FONTS,
        SRT,
        *(photo(s) for s in EXPOSURES),
        *(still(i) for i, _, _ in LAST_HIT),
    ]:
        h.update(name.encode())
        h.update(sha256((ROOT / name).read_bytes()).digest())
    return h.hexdigest()


def rewrite(key, markup):
    def attribute(m):
        field, original = m.groups()
        if field == "id":
            return f'id="{key}--{original}"'
        parts = urlsplit(html.unescape(original))
        if parts.scheme in ("http", "https") and field == "href":
            return m.group(0)
        if parts.netloc or parts.scheme or parts.path.startswith("/"):
            raise ValueError(f"Unexpected {m.group(0)} in {key}")
        rel = FILES[key]
        if parts.path:
            rel = posixpath.normpath(posixpath.join(posixpath.dirname(rel), parts.path))
        if rel == ".." or rel.startswith("../"):
            raise ValueError(f"Bad path {rel} in {key}")
        if rel == "book.html" and parts.fragment:
            ref = "#" + unquote(parts.fragment)
        elif rel in BY_PATH:
            ref = (
                "#"
                + BY_PATH[rel]
                + (("--" + unquote(parts.fragment)) if parts.fragment else "")
            )
        else:
            ref = parts._replace(path=rel).geturl()
        attr = ' loading="lazy"' if field == "src" else ""
        return f'{field}="{html.escape(ref, quote=True)}"{attr}'

    # Give links in a row their own touch targets. Chinese full-width
    # spaces may otherwise hang past the edge, even when the text wraps.
    def references(m):
        links = re.split(r"[ 　]·[ 　]", m[1])
        if len(links) < 2 or not all(
            re.fullmatch(r'<a href="[^"]+">[^<]+</a>', a) for a in links
        ):
            return m[0]
        return '<p class="references">' + "\n".join(links) + "</p>"

    markup = re.sub(r'\b(href|src|id)="([^"]+)"', attribute, markup)
    markup = re.sub(r"<p>([^\n]+?)</p>", references, markup)
    markup = markup.replace(
        "<table>",
        '<div class="wide" role="region" aria-label="可横向滚动的数据表" tabindex="0"><table>',
    )
    return markup.replace("</table>", "</table></div>")


def movie(index, item):
    _, name, start, stop, shot, _, description = item

    def stamp(t):
        return f"{t // 1440:02d}′{t // 24 % 60:02d}″"

    return f"""<figure class="take bleed" data-start="{start}" data-stop="{stop}">
  <div class="screen">
    <img src="{photo(shot)}" alt="{description}" width="1536" height="644">
    <button class="show" aria-label="重看正片片段，{name}" type="button"><span aria-hidden="true">▶</span></button>
  </div>
  <figcaption><b>{index:02d}</b><span>{name}</span><small title="正片第 {start} 到 {stop - 1} 帧，从零起算">{stamp(start)} – {stamp(stop)}</small></figcaption>
</figure>"""


def contact_strip():
    plates = []
    for i, (shot, name, desc, caption) in enumerate(CONTACT):
        plates.append(f"""<label>
<input type="radio" name="plate" value="{shot}"{" checked" if i == 0 else ""}>
<span>{name}</span>
<span class="negative"><img src="{photo(shot)}" width="1536" height="644" alt="{desc}">
<span>{caption}</span></span>
</label>""")
    return (
        """<figure class="strip bleed"><figcaption>盯住球，来回切换前两张。<small>同一机位　/　同一时刻</small></figcaption>
<fieldset><legend class="sr">切换触球的画面</legend>"""
        + "\n".join(plates)
        + """</fieldset>
</figure>"""
    )


def typeset(key):
    path = ROOT / FILES[key]
    raw = subprocess.run(
        [
            "pandoc",
            "-f",
            "gfm",
            "-t",
            "html5",
            "--no-highlight",
            "--wrap=none",
            str(path),
        ],
        check=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout
    title = re.match(r'<h1 id="[^"]+">(.+?)</h1>\n', raw)
    if not title:
        raise ValueError(f"Missing headline in {path}")
    name = NAMES.get(key, html.unescape(re.sub("<[^>]+>", "", title.group(1))))
    body = rewrite(key, raw[title.end() :])
    if key == "borrowed-light":
        if body.count("<!-- last-hit -->") != 1:
            raise ValueError("Missing portrait spread")
        body = body.replace("<!-- last-hit -->", lost())
        for i, item in enumerate(SCENES, 1):
            target = f">{item[0]}</h2>"
            if body.count(target) != 1:
                raise ValueError(item[0])
            body = body.replace(target, target + "\n" + movie(i, item))
    elif key == "one-return":
        body = body.replace("<h2 ", contact_strip() + "\n<h2 ", 1)
    headline = title.group(1)
    if key == "one-return":
        headline = headline.replace("球就能过窗吗？", "<span>球就能过窗吗？</span>")
    return name, headline, body


def page(folder=None):
    from . import turn
    from .screen import encoded, read_srt

    style, figure, player, _ = turn.parts(folder)

    keys = list(FILES)
    docs = {k: typeset(k) for k in keys}

    def link(k):
        return f'<a href="#{k}">{html.escape(docs[k][0])}</a>'

    contents, papers = [], []
    for section, group in MENU:
        contents.append(f"<section><h2>{section}</h2>")
        for key in group.split():
            j = keys.index(key)
            number = f"{j + 1:02d}"
            name, headline, body = docs[key]
            if key == "borrowed-light":
                after = "球还没碰到框，怎么就停了？</p>"
                if body.count(after) != 1:
                    raise ValueError("Missing photo essay")
                body = body.replace(after, after + "\n" + figure)
            contents.append(f'<a href="#{key}"><i>{number}</i>{html.escape(name)}</a>')
            kicker = (
                "制作手记　/　内含结尾"
                if j == 0
                else ("单球实验" if j == 1 else section)
            )
            nxt = keys[(j + 1) % len(keys)]
            papers.append(f"""<article id="{key}" aria-labelledby="{key}--title" data-name="{html.escape(name)}">
<div class="rubric"><span>{kicker}</span><small>VOL. 01　/　{number}</small></div>
<h1 tabindex="-1" id="{key}--title">{headline}</h1>
{body}
<footer><a class="source" download href="{FILES[key]}">原文　↓</a>
<div><small>{"下一篇" if j + 1 < len(keys) else "回到开头"}</small>{link(nxt)}</div></footer>
</article>""")
        contents.append("</section>")
    params = {
        "SOURCES": source_hash(),
        "FONT": base64.b64encode((ROOT / FONTS).read_bytes()).decode("ascii"),
        "TOC": "\n".join(contents),
        "PIVOT_STYLE": style,
        "PIVOT_PLAYER": player,
        "PAGES": "\n".join(papers),
        "CC": encoded(read_srt(ROOT / SRT)),
    }
    src = TEMPLATE.read_text(encoding="utf-8")
    for key, value in params.items():
        src = src.replace("@@" + key + "@@", value)
    if "@@" in src:
        raise ValueError("Unexpanded book template")
    return src


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.refs = set()
        self.docs = []

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if "id" in attrs:
            key = attrs["id"]
            if key in self.ids:
                raise ValueError(f"Duplicate bookmark {key}")
            self.ids.add(key)
            if tag == "article":
                self.docs.append(key)
        for field in ("href", "src"):
            link = attrs.get(field, "")
            if link.startswith("#"):
                self.refs.add(unquote(link[1:]))
            elif urlsplit(link).scheme and not (tag == "a" and field == "href"):
                raise ValueError(f"External resource: {link[:60]}")


def examine(text):
    from .turn import images

    images(text=text)
    parser = Reader()
    parser.feed(text)
    if parser.docs != list(FILES) or not (parser.refs <= parser.ids):
        raise ValueError(f"Broken index or jump: {parser.refs - parser.ids}")
    if f'content="{source_hash()}"' not in text:
        raise ValueError("The book no longer matches the included source files")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="Verify the published book without Pandoc"
    )
    mode.add_argument(
        "--fresh", action="store_true", help="Also compare to a fresh Pandoc build"
    )
    mode.add_argument(
        "--stills",
        type=Path,
        help="Build the JPEGs from the original 2048 × 858 PNG sequence first",
    )
    mode.add_argument(
        "--portraits",
        type=Path,
        help="Make the three last-hit proofs from the 50 fps negatives",
    )
    ap.add_argument("--turn", type=Path, help="Use new WebP plates from cinema.turn")
    args = ap.parse_args()
    if args.check and args.turn:
        ap.error("Use --fresh to compare external plates")
    if args.stills:
        develop(args.stills)
    if args.portraits:
        portraits(args.portraits)
    if args.check or args.fresh:
        text, sep, proof = PAGE.read_text(encoding="utf-8").rpartition("<!-- book ")
        if not sep or proof != sha256(text.encode()).hexdigest() + " -->\n":
            raise ValueError("The reading copy has changed")
        if args.fresh and page(args.turn) != text:
            raise ValueError("Pandoc output differs")
    else:
        text = page(args.turn)
    examine(text)
    if not (args.check or args.fresh):
        PAGE.write_text(
            text + "<!-- book " + sha256(text.encode()).hexdigest() + " -->\n",
            encoding="utf-8",
        )
    print(
        f"book.html: {len(FILES)} articles, {len(SCENES)} excerpts and {len(CONTACT)} matched views OK"
    )


if __name__ == "__main__":
    main()
