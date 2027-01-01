// Synchronised comparisons are views onto the original recordings.
// No additional trajectories or estimated sensor images are generated.
import { $, on, txt, toggle } from "./lab-controls.js";
import { times } from "./rally-scene.js";
import { eyes } from "./eyes.js";

export const blind = (rec) => rec.title.includes("复播");
const fixed = (rec) => rec.title.includes("固定节奏");
const side = (rec) => (rec.score.flip ? "B" : "A");
const control = (rec) =>
  rec.duel
    ? rec.duel.name
    : blind(rec)
      ? "照搬 " + (rec.score.flip ? "A" : "B")
      : fixed(rec)
        ? "固定频率"
        : rec.title.includes("当前策略")
          ? "当前策略"
          : rec.score.mode === "shift"
            ? "在线估计"
            : "持续追球";
const label = (rec) => side(rec) + " · " + control(rec);
const score = (rec) => rec.score;
const changes = (x, y) => x.rgb[0] !== y.rgb[0] || x.rgb[1] !== y.rgb[1];
const sec = (t) => t.toFixed(3);
const first = (list, kind) => list.events.find((e) => e.kind === kind)?.time;
function marks(left, right) {
  const buttons = [];
  const limit = Math.min(left.series.length, right.series.length);
  const diff = left.series.slice(0, limit).findIndex((row, i) => changes(row, right.series[i]));
  const gust = first(left, "wind");
  if (gust !== undefined && gust === first(right, "wind")) buttons.push(["起风", gust]);
  if (diff >= 0) buttons.push(["图像首次不同", diff / 100]);
  const cutoff = Math.min(score(left).seconds, score(right).seconds);
  if (diff >= 0 && diff + 6 < limit) {
    const a = left.series[diff + 6].intent,
      b = right.series[diff + 6].intent;
    if (a && b && a[0] === b[0]) buttons.push(["看预判", (diff + 6) / 100]);
  }
  const ends = [left, right].filter((z) => !z.score.passed).map((z) => z.score.seconds);
  if (ends.length) buttons.push(["首次失误", Math.min(...ends)]);
  else buttons.push(["先完成", cutoff]);
  return buttons.sort((a, b) => a[1] - b[1]);
}

export function matchups(clips) {
  const list = [];
  for (let i = 0; i < clips.length; i++)
    for (let j = i + 1; j < clips.length; j++) {
      const a = clips[i],
        b = clips[j],
        x = a.score,
        y = b.score;
      if (x.seed !== y.seed || x.mode !== y.mode || x.goal !== y.goal) continue;
      const winds = x.flip !== y.flip;
      if (a.duel || b.duel) {
        if (!a.duel || !b.duel || winds || !a.duel.marks) continue;
        const mode = { standard: "常规", stress: "压力", shift: "变频" }[x.mode];
        const title = mode + " " + x.goal + " 次 · " + a.duel.name + " / " + b.duel.name;
        list.push({
          title,
          which: [i, j],
          pair: [a, b],
          marks: a.duel.marks,
          note:
            a.duel.start == null
              ? "同一阵风。这两局在结束前没有出现不同的控制指令。角度是计划的拍面侧倾。"
              : "同一阵风。指令首次不同时，两边收到的图像仍相同。读数为计划的侧倾或抬拍速度，触拍按钮按左侧时钟定位。",
          score: { ...x, seconds: Math.max(x.seconds, y.seconds) },
          duel: true,
          start: a.duel.start ?? 0,
        });
        continue;
      }
      if (winds && (blind(a) || blind(b) || fixed(a) || fixed(b))) continue;
      const replay = blind(a) || blind(b);
      const which = blind(b) || fixed(b) ? [j, i] : [i, j];
      const pair = which.map((k) => clips[k]);
      const kind = winds ? "两种风向" : replay ? "复播对照" : "窗口频率";
      const mode = { standard: "常规", stress: "压力", shift: "变频" }[x.mode];
      const label = winds
        ? "两边每次穿窗后的风向相反。"
        : replay
          ? "同一阵风，一边把另一局的指令原样重放，一边执行当前策略。"
          : "开局和风向相同。一边用固定频率外推，一边持续估计频率。";
      const title = mode + " " + x.goal + " 次 · " + kind + (replay ? " " + side(a) : "");
      list.push({
        title,
        which,
        pair,
        note: label + "点画面编号查看该侧的相机和计数。",
        marks: marks(...pair),
        score: { ...score(pair[0]), seconds: Math.max(x.seconds, y.seconds) },
      });
    }
  return list;
}

// The encoding is canonical. For exact pixel counts, decode both originals
// and compare whole RGBA pixels, not code lengths or individual channels.
export function compareInputs(eye) {
  const a = document.createElement("canvas"),
    b = document.createElement("canvas");
  const [first, second] = eyes(eye, [a, b]);
  const layers = [0, 1].map((i) => {
    const canvas = $("mask" + i);
    canvas.width = eye.width;
    canvas.height = eye.height;
    const ctx = canvas.getContext("2d");
    return { ctx, image: ctx.createImageData(eye.width, eye.height) };
  });
  let previous = null,
    last = 0;
  return (left, right) => {
    if (previous && previous[0] === left && previous[1] === right) return last;
    let count = 0;
    for (let j = 0; j < 2; j++) {
      const { ctx, image } = layers[j];
      image.data.fill(0);
      let n = 0;
      if (left.rgb[j] !== right.rgb[j]) {
        const x = first(left.rgb[j]),
          y = second(right.rgb[j]);
        for (let k = 0; k < x.length; k++)
          if (x[k] !== y[k]) {
            image.data.set([255, 82, 174, 255], 4 * k);
            n++;
          }
      }
      ctx.putImageData(image, 0, 0);
      txt("maskCount" + j, n + " px");
      count += n;
    }
    previous = [left, right];
    last = count;
    return count;
  };
}
const symbol = ["①", "②"];
export function comparisons(stage, data, outcomes, clips) {
  const difference = compareInputs(data.eye);
  const recorded = data.clips.length;
  const panel = $("stage");
  function highlight(value) {
    toggle("highlight", value);
    $("feeds").classList.toggle("marked", value);
  }
  $("highlight").onclick = () => highlight(!on("highlight"));
  function fromLink(rec, params) {
    highlight(!!rec.pair && !$("highlight").disabled && params.get("diff") === "1");
  }
  let focus = 0,
    current = null;
  const follow = (i) => {
    focus = i;
    for (let k = 0; k < 2; k++) toggle("watch" + k, k === i);
    txt("feedTitle", symbol[i] + " 相机画面");
    txt("recordTitle", symbol[i] + " 回合记录");
  };
  for (let k = 0; k < 2; k++)
    $("watch" + k).onclick = () => {
      follow(k);
      window.lab.paint();
    };
  $("splitIt").onclick = () => {
    const lab = window.lab;
    const same = clips[lab.current].score.seed;
    if (current) {
      const t = lab.time,
        solo = current.which[focus],
        orbit = { ...stage.orbit };
      lab.activate(solo, false);
      stage.orbit = orbit;
      lab.jump(t);
    } else {
      let best = clips.findIndex((c) => c.which?.includes(lab.current));
      if (best < 0) best = clips.findIndex((c) => c.which && c.score.seed === same);
      if (best < 0) best = recorded;
      if (best >= clips.length) return;
      const match = clips[best],
        t = lab.time;
      const preserve = match.which.includes(lab.current);
      const pick = match.which.indexOf(lab.current);
      const orbit = { ...stage.orbit };
      lab.activate(best, false);
      if (preserve) {
        follow(pick);
        stage.orbit = orbit;
      }
      lab.jump(preserve ? t : (match.marks.find(([n]) => n === "起风")?.[1] ?? 0));
    }
  };
  $("splitIt").hidden = clips.length === recorded;
  function select(rec, i) {
    current = rec.pair ? rec : null;
    panel.classList.toggle("paired", !!current);
    $("matchTools").hidden = !current;
    $("matchHUD").hidden = !current;
    $("delta").hidden = !current;
    $("evidence").hidden = !current;
    $("feeds").classList.toggle("duo", !!current);
    const controls = $(current ? "pairAngles" : "singleAngles");
    if ($("angles").parentNode !== controls) controls.append($("angles"));
    toggle("splitIt", !!current);
    txt("splitIt", current ? "返回单局" : "分屏复盘");
    if (!current) {
      if (stage.index !== i || stage.peer) stage.set(i);
      txt("feedTitle", "控制器视野");
      txt("recordTitle", "回合记录");
      return;
    }
    stage.set(...current.which);
    current.pair.forEach((r, n) => txt("watch" + n, symbol[n] + " " + label(r)));
    follow(blind(current.pair[0]) || fixed(current.pair[0]) ? 1 : 0);
    const jumps = $("jumps");
    jumps.replaceChildren();
    for (const [name, t] of current.marks) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = name;
      b.title = "跳到 " + sec(t) + " 秒";
      b.dataset.sec = sec(t);
      b.onclick = () => window.lab.jump(t);
      jumps.appendChild(b);
    }
  }
  function pairFrame(t) {
    const rows = current.pair.map((rec, i) => {
      const secNow = Math.min(t, rec.score.seconds);
      const past = rec.events.filter((e) => e.time <= secNow + 1e-6);
      const taps = past.filter((e) => e.kind === "hit");
      const finished = t >= rec.score.seconds - 1e-6;
      const last = past.at(-1);
      const progress = Math.max(taps.length - 1, 0);
      txt("progress" + i, progress + " / " + rec.score.goal);
      let word = finished
        ? outcomes[rec.score.reason] || rec.score.reason
        : last?.kind === "wind" && secNow - last.time < 0.13
          ? last.dv[1] > 0
            ? "侧风向后"
            : "侧风向前"
          : taps.length
            ? taps.at(-1).side
              ? "右拍 → 左拍"
              : "左拍 → 右拍"
            : "发球";
      const node = $("verdict" + i);
      node.className = finished ? (rec.score.passed ? "text-mint" : "text-red") : "";
      txt("verdict" + i, word);
      return { ...times(rec, secNow), rec, secNow, finished };
    });
    txt("clock", sec(t));
    txt("duration", sec(current.score.seconds));
    for (const b of $("jumps").children)
      b.setAttribute("aria-pressed", String(Math.abs(t - Number(b.dataset.sec)) < 0.00051));
    const [a, b] = rows;
    $("feeds").classList.toggle("paused", a.finished || b.finished);
    $("highlight").disabled = a.finished || b.finished;
    if (a.finished || b.finished) {
      txt("pixels", a.finished && b.finished ? "两局均已结束" : (a.finished ? "①" : "②") + " 已停帧");
      const k = a.finished ? a : b;
      txt(
        "predict",
        a.finished && b.finished
          ? "① " + sec(a.rec.score.seconds) + " s  ·  ② " + sec(b.rec.score.seconds) + " s"
          : symbol[a.finished ? 0 : 1] + " 终局 " + sec(k.rec.score.seconds) + " s",
      );
    } else {
      txt("pixels", "两路图像共 " + difference(a.row, b.row).toLocaleString("zh-CN") + " 个像素不同");
      const x = a.row.intent,
        y = b.row.intent;
      const valid = x && y && x[0] === y[0] && t <= x[1] && t <= y[1];
      if (current.duel && valid && a.row.tilt !== null && b.row.tilt !== null) {
        const lift = (t < 0.3 || a.row.tilt === b.row.tilt) && x[5] !== y[5];
        const [one, two] = lift ? [x[5], y[5]] : [a.row.tilt, b.row.tilt];
        const n = lift ? 3 : 2;
        const digits = one !== two && one.toFixed(n) === two.toFixed(n) ? 5 : n;
        txt(
          "predict",
          lift
            ? "抬拍 ① " + one.toFixed(digits) + " ② " + two.toFixed(digits) + " m/s"
            : "侧倾 ① " + one.toFixed(digits) + "° ② " + two.toFixed(digits) + "°",
        );
      } else
        txt(
          "predict",
          valid
            ? "预判 Y 相差 " + (Math.abs(x[3] - y[3]) * 1000).toFixed(2) + " mm"
            : blind(a.rec)
              ? "① 复播时不读图"
              : "暂无同侧落点可比",
        );
    }
    txt("twin", symbol[focus] + " " + side(rows[focus].rec) + " 局");
    stage.both(t, on("trail"), on("intent"), window.innerWidth <= 600);
    return rows[focus];
  }
  function group() {
    if (clips.length === recorded) return;
    const menu = $("clip"),
      old = menu.value;
    const opts = [...menu.options];
    for (let i = 0; i < 2; i++) {
      const group = document.createElement("optgroup");
      group.label = i ? "同步分屏" : "单局回放";
      group.append(...(i ? opts.slice(recorded) : opts.slice(0, recorded)));
      menu.append(group);
    }
    menu.value = old;
  }
  return { group, select, pairFrame, fromLink };
}
