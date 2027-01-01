import { blind, matchups, comparisons } from "./match.js";
import { eyes } from "./eyes.js";
import { unpack } from "./world.js";
import { RallyStage, times } from "./rally-scene.js";
import { $, on, txt, watch } from "./lab-controls.js";

const number = (n) => String(n).padStart(2, "0");
const outcome = {
  pass: "目标达成",
  window: "未穿过窗口",
  drop: "掉球",
  rim: "擦到拍边",
  bad_return: "回球无效",
  out: "球飞出范围",
  double_touch: "触球顺序错误",
  unexpected_crossing: "过窗顺序错误",
  timeout: "超时",
  unintended_contact: "意外碰撞",
  penetration: "拍面穿透",
  solver: "求解异常",
};
async function init() {
  const data = await unpack($("payload").textContent.trim());
  $("payload").remove();
  const stage = new RallyStage($("world"), data);
  const clips = [...data.clips, ...matchups(data.clips)];
  const split = comparisons(stage, data, outcome, clips);
  const paintEye = eyes(data.eye, [$("front"), $("top")]),
    steps = $("steps");
  let painted = null,
    tags = [];
  const select = (rec, i) => {
    split.select(rec, i);
    const s = rec.score;
    txt("goal", number(s.goal));
    txt(
      "condition",
      { standard: "常规", stress: "压力", shift: "变频" }[s.mode] + " · " + s.goal + " 次挑战",
    );
    txt("twin", s.flip ? "B 局" : "A 局");
    txt("seed", "seed " + s.seed);
    txt("caption", rec.note);
    const switcher = $("compare");
    switcher.replaceChildren(new Option("对照同一时刻 ↔", ""));
    clips.forEach((clip, j) => {
      if (j !== i && clip.score.seed === s.seed && clip.score.mode === s.mode) {
        switcher.add(new Option(clip.title, j));
      }
    });
    switcher.hidden = switcher.length <= 1;
    switcher.onchange = () => {
      if (!switcher.value) return;
      const t = window.lab.time,
        orbit = { ...stage.orbit };
      window.lab.activate(Number(switcher.value), false);
      stage.orbit = orbit;
      window.lab.jump(t);
    };
    steps.replaceChildren();
    tags = Array.from({ length: s.goal }, () => steps.appendChild(document.createElement("i")));
    painted = null;
  };
  const points = (rec) => {
    const hits = (rec.pair ?? [rec]).flatMap((r) =>
      r.events.filter((e) => e.kind === "hit").map((e) => e.time),
    );
    return [...new Set(hits)].sort((a, b) => a - b);
  };
  const show = (rec, t) => {
    const paired = !!rec.pair;
    if (paired) {
      const selected = split.pairFrame(t);
      rec = selected.rec;
      t = selected.secNow;
    }
    const { idx, row } = times(rec, t);
    if (painted !== row) {
      paintEye.forEach((draw, i) => draw(row.rgb[i]));
      const xyz = row.ball?.map((n) => Math.round(n * 1000)).join(", ");
      txt(
        "reading",
        blind(rec)
          ? "固定指令 · 不读图像"
          : xyz
            ? "球心估计 (x, y, z)  " + xyz + " mm"
            : "本帧没有识别结果",
      );
      txt("lag", Math.max(0, Math.round((idx / data.rate - row.stamp) * 1000)) + " ms 延迟");
      painted = row;
    }
    const e = rec.events.filter((ev) => ev.time <= t + 0.000001);
    const taps = e.filter((a) => a.kind === "hit"),
      last = taps.at(-1);
    const windows = e.filter((a) => a.kind === "clear"),
      clear = windows.at(-1);
    const done = Math.max(0, taps.length - 1);
    const end = rec.score.seconds <= t + 0.000001;
    const plan = row.intent;
    const valid = plan && t <= plan[1] && !end;
    let label = "追踪发球",
      color = "text-sky";
    if (last) {
      label = last.side ? "右拍 → 左拍" : "左拍 → 右拍";
      color = last.side ? "text-red" : "text-sky";
    }
    if (last && t - last.time < 0.085) {
      label = last.side ? "右拍击球" : "左拍击球";
    }
    if (clear && t - clear.time < 0.12) {
      const dy = e.filter((a) => a.kind === "wind").at(-1)?.dv?.[1] ?? 0;
      label = "侧风 · " + (dy > 0 ? "向后" : "向前");
      color = "text-orange";
    }
    if (end) {
      label = outcome[rec.score.reason] || rec.score.reason;
      color = rec.score.passed ? "text-mint" : "text-red";
    }
    tags.forEach((n, i) => n.classList.toggle("on", i < done));
    txt("hit", number(taps.length));
    txt("done", number(done));
    txt("clear", clear ? (clear.margin * 1000).toFixed(1) : "—");
    txt("side", valid ? (plan[0] ? "右拍" : "左拍") : "—");
    txt("eta", valid ? Math.max(0, Math.round((plan[1] - t) * 1000)) : "—");
    txt("status", label);
    $("status").className = color;
    txt(
      "last",
      end
        ? rec.score.passed
          ? "全程通过"
          : "回合中断"
        : last
          ? "出球 " + Math.hypot(...last.outgoing).toFixed(2) + " m/s"
          : "等待第一拍",
    );
    if (!paired) stage.draw(t, on("trail"), on("intent"));
  };
  window.lab = watch(stage, { clips, show, select, points, fromLink: split.fromLink });
  split.group();
  // A two-policy comparison opens at its first divergent motor request.
  const focus = clips.findIndex((rec) => rec.pair && rec.duel);
  if (focus >= 0) {
    window.lab.activate(focus, false);
    window.lab.jump(clips[focus].start);
  }
}
init().catch((e) => {
  console.error(e);
  $("load").textContent = "未能打开回放。请用支持 WebGL 2 和 gzip 解压的新版桌面浏览器离线打开。";
});
