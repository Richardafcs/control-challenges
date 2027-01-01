"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const { rows, index, side, ci, cues, moment } = JSON.parse($("records").textContent);
  const length = rows.length;
  const seq = (a, b) => a - b;
  const minimum = (r) => Math.min(...r.m);
  const status = (r) => (r.t.length < 64 ? 0 : minimum(r) < 5000 ? 1 : 2);
  const kind = (p) => Math.min(status(p[1]), status(p[2]));
  const passed = rows.filter(kind).length;
  const show = (n) => n.toLocaleString("en-US");
  const mm = (n) => (n / 1000).toFixed(3);
  const movie = document.querySelector("video");
  const featured = rows[index - 1][side === "A" ? 1 : 2];
  const failed = featured.reason !== "pass";
  const reference = "../media/limit.html#clip=3&t=" + mm(moment);
  const times = [
    [0, "原策略在哪一球停下？", "16.484"],
    [3.4, "倒回第一阵风", "0.440"],
    [5.3, "看两边相同的相机画面", "0.550&diff=1"],
    [9.2, "看同一时刻的触拍", "0.616"],
    [12.3, "在原速段检查两条球路", "14.284"],
    [14.2, "跳到第 38 次触拍", "16.256"],
    [17.2, "看原策略的终止时刻", "16.484"],
    [17.63, "看修正后完整过窗", "16.570"],
    [18.71, "看第 38 次有效回击", "16.786"],
    [20.2, "看第 64 次回击", "28.134"],
    [23.5, "对照四种策略的全部球路", null],
    [29, failed ? "看最后复测的首个失误" : "看最后复测中最贴边的球", null],
  ];
  function fallback() {
    if (
      !window.VTTCue ||
      !movie.addTextTrack ||
      Array.from(movie.textTracks).some((t) => t.language.startsWith("en"))
    )
      return;
    const track = movie.addTextTrack("subtitles", "English", "en");
    for (const [a, b, text] of cues) track.addCue(new VTTCue(a, b, text));
    track.mode = "disabled";
  }
  if (movie.readyState >= 1) fallback();
  else movie.addEventListener("loadedmetadata", fallback, { once: true });
  const chapters = [...document.querySelectorAll("[data-at]")];
  function mark(t) {
    const [start, title, stamp] = times.filter((entry) => entry[0] <= t).at(-1);
    $("linked").href = stamp
      ? "../media/late-roll.html#clip=3&t=" + stamp
      : start === 29
        ? reference
        : "../media/follow.html#mode=shift&pair=5&step=38";
    $("moment").textContent = title;
    const current = chapters.filter((o) => Number(o.dataset.at) <= t).at(-1);
    for (const o of chapters) o.setAttribute("aria-current", String(o === current));
  }
  for (const e of ["seeked", "timeupdate", "pause", "ended"])
    movie.addEventListener(e, () => mark(movie.currentTime));
  for (const o of chapters)
    o.onclick = () => {
      const n = Number(o.dataset.at);
      movie.currentTime = n;
      mark(n);
      movie.play().catch(() => movie.focus());
      if (matchMedia("(max-width:720px)").matches)
        movie.scrollIntoView({ block: "center", behavior: "smooth" });
    };
  mark(movie.currentTime || 0);
  const board = $("matrix");
  $("size").textContent = show(length);
  $("total").textContent = show(passed) + " / " + show(length);
  $("percent").textContent = ((100 * passed) / length).toFixed(2) + "%";
  $("interval").textContent = "95% 区间 " + ci.map((v) => (100 * v).toFixed(2) + "%").join("–");
  $("limit").href = reference;
  $("limit").textContent = failed ? "看清单首个失误 ↗" : "看最贴边的一球 ↗";
  $("single").href = "../media/limit.html#clip=" + (side === "A" ? "1" : "2") + "&t=" + mm(moment);
  $("single").textContent = "示例 " + side + " 局 ↗";
  $("featured").textContent = "定位第 " + index + " 对";
  $("pair").replaceChildren(...rows.map((p, i) => new Option("第 " + (i + 1) + " 对", String(i))));
  let selected = null,
    highlight = 0;
  function details(n) {
    const k = n - 1;
    $("scrub").value = n;
    $("label").textContent = "第 " + n + " 次";
    $("permalink").href = "#pair=" + (selected + 1) + "&step=" + n;
    const pair = rows[selected];
    $("at").innerHTML = pair
      .slice(1)
      .map((r, i) => {
        const event =
          k < r.t.length ? mm(r.t[k]) + " s" : k === r.t.length ? "终止 " + mm(r.end) + " s" : "未进行";
        const value = k < r.m.length ? " · " + mm(r.m[k]) + " mm" : "";
        const color = k >= r.t.length ? 0 : r.m[k] < 5000 ? 1 : 2;
        return `<span class="reading" data-kind="${color}">${"AB"[i]}　${event}<b>${value}</b></span>`;
      })
      .join("");
  }
  function choose(i, featuredShot = false) {
    if (!Number.isInteger(i) || i < 0 || i >= length) return;
    if (selected !== null) board.children[selected].classList.remove("current");
    selected = i;
    const pair = rows[selected];
    board.children[i].classList.add("current");
    board.setAttribute("aria-label", "第 " + (i + 1) + " 对。按方向键切换布局。");
    $("pair").value = i;
    $("number").textContent = "seed " + pair[0];
    $("command").textContent =
      "python -m rally.replay " + pair[0] + " --mode shift --goal 64 --policy rally.follow:Follow";
    const stops = [],
      near = [];
    pair.slice(1).forEach((r, j) => {
      const target = $(j ? "b" : "a");
      target.dataset.kind = status(r);
      const reason = { pass: "打满", window: "失窗", rim: "擦边", drop: "落球" }[r.reason] || r.reason;
      const minimumText = r.m.length ? mm(minimum(r)) + " mm" : "—";
      target.innerHTML = `<span>${"AB"[j]}</span><span>${r.t.length} / 64</span><b>${minimumText}</b><span>${mm(r.end)} s</span>`;
      target.title = reason;
      if (r.t.length < 64) stops.push(r.t.length + 1);
      r.m.forEach((n, j) => near.push([n, j + 1]));
    });
    $("focus").textContent = stops.length ? "看失误" : "最小余量";
    highlight = stops.length ? stops.sort(seq)[0] : near.sort((a, b) => a[0] - b[0])[0][1];
    if (featuredShot && i === index - 1) {
      highlight = failed ? featured.t.length + 1 : featured.m.indexOf(minimum(featured)) + 1;
    }
    details(highlight);
  }
  function move(d) {
    choose((selected + length + d) % length);
  }
  function kindCounts() {
    for (const b of document.querySelectorAll("#legend button")) {
      const n = Number(b.dataset.kind);
      const hits = rows.map((p, i) => (kind(p) === n ? i : -1)).filter((i) => i >= 0);
      b.querySelector("b").textContent = show(hits.length);
      b.disabled = hits.length === 0;
      b.title = hits.length ? "轮看该类布局" : "没有这种布局";
      b.onclick = () => choose(hits.find((i) => i > selected) ?? hits[0]);
    }
  }
  function failureSteps() {
    // Count a layout exactly once, even if both attempts end on the serve.
    const groups = new Map();
    rows.forEach(([, a, b], i) => {
      const attempt = Math.min(a.t.length, b.t.length) + 1;
      if (attempt > 64) return;
      if (!groups.has(attempt)) groups.set(attempt, []);
      groups.get(attempt).push(i);
    });
    if (!groups.size) return;
    const place = $("stops");
    place.hidden = false;
    for (const step of [...groups.keys()].sort(seq)) {
      const ids = groups.get(step);
      const btn = document.createElement("button");
      btn.dataset.stop = step;
      btn.title = "轮看第 " + step + " 次失误的布局";
      btn.textContent = "第 " + step + " 次 · " + ids.length + " 对";
      btn.onclick = () => choose(ids.find((i) => i > selected) ?? ids[0]);
      place.append(btn);
    }
  }
  const text = ["失败", "通过，有球不足 5 mm", "通过，全部达到 5 mm"];
  const cells = rows.map((pair, i) => {
    const o = document.createElement("i");
    o.dataset.kind = kind(pair);
    o.title = "第 " + (i + 1) + " 对 · " + text[kind(pair)];
    o.setAttribute("aria-hidden", "true");
    o.onclick = () => choose(i);
    return o;
  });
  board.replaceChildren(...cells);
  board.onkeydown = (e) => {
    const cols = Number(getComputedStyle(board).getPropertyValue("--cols"));
    const delta = {
      ArrowLeft: -1,
      ArrowRight: 1,
      ArrowUp: -cols,
      ArrowDown: cols,
      Home: -selected,
      End: length - 1 - selected,
    }[e.key];
    if (delta === undefined) return;
    e.preventDefault();
    move(delta);
  };
  $("prev").onclick = () => move(-1);
  $("next").onclick = () => move(1);
  $("pair").onchange = (e) => choose(Number(e.target.value));
  $("scrub").oninput = (e) => details(Number(e.target.value));
  $("featured").onclick = () => choose(index - 1, true);
  $("focus").onclick = () => details(highlight);
  kindCounts();
  failureSteps();
  function openLink() {
    const params = new URLSearchParams(location.hash.slice(1));
    const id = Number(params.get("pair"));
    if (Number.isInteger(id) && id >= 1 && id <= length) {
      choose(id - 1);
      const n = Number(params.get("step"));
      if (Number.isInteger(n) && n >= 1 && n <= 64) details(n);
    } else choose(index - 1, true);
  }
  window.addEventListener("hashchange", openLink);
  openLink();
})();
