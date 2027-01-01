import { unpack, camera, setTime, view } from "./world.js";
import { Stage, at, outcome } from "./stage.js";
import { $, txt, watch, f2 } from "./lab-controls.js";

class Duo extends Stage {
  constructor(canvas, data) {
    super(canvas, data);
    this.mode = "near";
  }
  home() {
    this.orbit = { yaw: 0, pitch: 0, zoom: 1 };
  }
  renderAt(t) {
    const { gl, rigs, width, height, orbit } = this;
    const stacked = window.innerWidth <= 600;
    const w = stacked ? width : width / 2,
      h = stacked ? height / 2 : height;
    const ratio = w / h;
    gl.setScissorTest(true);
    rigs.forEach((rig, i) => {
      const rec = rig.rec;
      const here = Math.min(t, rec.score.seconds);
      setTime(rig, here, this.data.rate, this.data.scale);
      let aim = view(rec, ratio, this.mode === "wide" ? "wide" : "close");
      if (this.mode === "near") {
        let u = Math.max(0, Math.min(1, (here - 1.1) / 0.72));
        u = u * u * (3 - 2 * u);
        const span = Math.max(0.169, 0.33 / ratio);
        const dir = Math.sign(rec.score.nominal_dv_mm_s);
        aim.target = [dir * 0.142 * u, rec.target[1], 0.125];
        aim.yaw = dir * 0.055 * u;
        aim.pitch = 0.395 - 0.105 * u;
        aim.span = aim.span * (1 - u) + u * span;
      }
      aim.yaw += orbit.yaw;
      aim.pitch = Math.min(1.57, Math.max(0.03, aim.pitch + orbit.pitch));
      aim.span *= orbit.zoom;
      camera(rig, ratio, aim);
      const px = stacked ? 0 : w * i,
        py = stacked ? (1 - i) * h : 0;
      gl.setViewport(px, py, w, h);
      gl.setScissor(px, py, w, h);
      gl.clear();
      gl.render(rig.scene, rig.camera);
    });
    gl.setScissorTest(false);
  }
}

function phase(rec, t) {
  const status = at(rec, t);
  if (status.ended) return outcome[rec.score.reason] || rec.score.reason;
  if (status.state === "probe") return "预警";
  if (status.state === "brake") return "急刹";
  return status.phase;
}
function contact(rec, t) {
  if (t >= rec.score.events.end_stop) return "撞到端挡";
  const distance = rec.gap[Math.min(Math.floor(t * 500 + 0.00001), rec.gap.length - 1)];
  return Math.max(0, distance).toFixed(2) + " mm";
}
function chart(node, a, b, t, plot) {
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const w = node.clientWidth,
    h = node.clientHeight;
  if (node.width !== Math.round(w * dpr) || node.height !== Math.round(h * dpr)) {
    node.width = Math.round(w * dpr);
    node.height = Math.round(h * dpr);
  }
  const c = node.getContext("2d");
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.clearRect(0, 0, w, h);
  const x0 = 29,
    x1 = w - 8,
    y0 = 13,
    y1 = h - 20;
  const max = Math.max(a.score.seconds, b.score.seconds);
  const x = (s) => x0 + (s / max) * (x1 - x0),
    y = (g) => y1 - ((y1 - y0) * Math.max(0, g)) / 200;
  plot.jump = (px) => Math.max(0, Math.min(max, ((px - x0) * max) / (x1 - x0)));
  const stripe = (xx, yy, x2, y2, color, width = 1) => {
    c.strokeStyle = color;
    c.lineWidth = width;
    c.beginPath();
    c.moveTo(xx, yy);
    c.lineTo(x2, y2);
    c.stroke();
  };
  c.font = "10px monospace";
  c.textAlign = "right";
  for (let i = 0; i <= 150; i += 50) {
    c.fillStyle = "#a0b6c4";
    c.fillText(String(i), x0 - 5, y(i) + 3);
    stripe(x0, y(i), x1, y(i), i === 0 ? "#8f5e57" : "#294153");
  }
  c.textAlign = "center";
  for (let i = 0; i < max; i++) {
    c.fillStyle = "#a0b6c4";
    c.fillText(i + "s", x(i), h - 5);
  }
  const kick = a.score.kick_s;
  c.fillStyle = "#ffbe474a";
  c.fillRect(x(kick), y0, x(0.06) - x0, y1 - y0);
  c.fillStyle = "#ffbf51";
  c.fillText("受推", x(kick + 0.03), 10);
  for (const [rec, color] of [
    [a, "#ff8775"],
    [b, "#50eebe"],
  ]) {
    c.strokeStyle = color;
    c.lineWidth = 1.9;
    c.beginPath();
    rec.gap.forEach((g, i) => c.lineTo(x(i / 500), y(g)));
    c.stroke();
    const k = Math.min(rec.gap.length - 1, Math.floor(t * 500 + 0.00001));
    c.beginPath();
    c.arc(x(k / 500), y(rec.gap[k]), 3, 0, Math.PI * 2);
    c.fillStyle = color;
    c.fill();
  }
  stripe(x(t), y0, x(t), y1, "#e5f9ff96");
}
async function init() {
  const data = await unpack($("payload").textContent.trim());
  $("payload").remove();
  const stage = new Duo($("world"), data);
  const clips = data.examples.map((ex) => {
    let [a, b] = ex.keys.map((k) => data.clips[k]);
    const long = Math.max(a.score.seconds, b.score.seconds);
    return { ...ex, a, b, score: { ...ex.score, seconds: long } };
  });
  let plot = {},
    tabs = [];
  const name = (c) =>
    ({ braking: "急刹版", guard: "提前反应", adaptive: "分段防护", extra: "再留 0.6 mm" })[c.score.mode];
  const points = (c) =>
    [c.score.kick_s, c.a.score.events.end_stop, c.b.nearest, c.score.kick_s + (c.score.settled_s || 0)]
      .filter(Boolean)
      .sort((x, y) => x - y)
      .filter((t, i, a) => !i || t - a[i - 1] > 0.004);
  function select(c, index) {
    const { a, b } = c,
      s = b.score;
    stage.select(c.keys);
    stage.home();
    tabs.forEach((btn, i) => btn.setAttribute("aria-pressed", String(i === index)));
    txt("caseNo", s.flip ? "B 局" : "A 局");
    txt("old", name(a));
    txt("version", name(b));
    txt(
      "push",
      (s.nominal_dv_mm_s > 0 ? "向右推 → " : "← 向左推 ") +
        Math.abs(s.nominal_dv_mm_s).toFixed(1) +
        " mm/s",
    );
    txt("target", s.goal_mm.toFixed(2) + " mm");
    txt("when", f2(s.kick_s) + " s");
    txt("speedIn", s.nominal_dv_mm_s.toFixed(2) + " mm/s");
    txt("lag", c.score.set.includes("shift") ? "60 ms" : "50 ms");
    txt("seed", "seed " + s.seed);
    const bumped = s.reason === "end_stop";
    txt("verdict", bumped ? "撞挡时刻" : "受推后最小间隙");
    txt("gap", bumped ? s.events.end_stop.toFixed(3) : b.min_mm.toFixed(2));
    txt("units", bumped ? "s" : "mm");
    $("gap").style.color = s.passed ? "var(--mint)" : "var(--coral)";
    txt(
      "caption",
      c.score.set === "diagnostic"
        ? "额外余量是在看过这局失误后试的。只做诊断，原来的失败仍然计入总数。"
        : s.passed
          ? "受推后 " + f2(s.settled_s) + " 秒恢复稳定。最小间隙出现在第 " + b.nearest.toFixed(3) + " 秒。"
          : "这局也计为失败。" + (outcome[s.reason] || s.reason) + "。可点击曲线比较受推前后的位置。",
    );
    $("drift").hidden = s.reason !== "early_drift";
    if (s.reason === "early_drift") {
      const when = s.kick_s - s.pre_ms / 1000;
      const row = b.series[Math.round(when * 100)];
      txt(
        "before",
        "受推前连续稳定 " +
          s.pre_ms +
          " ms，要求 350 ms。最后一次越界时偏差 " +
          Math.abs(row[1]).toFixed(2) +
          " mm，速度 " +
          Math.abs(row[2]).toFixed(1) +
          " mm/s。",
      );
      $("inspect").onclick = () => window.lab.jump(when);
    }
    txt("seeknear", bumped ? "跳到撞挡一刻" : "跳到最接近端挡的一刻");
  }
  function show(c, t) {
    const { a, b } = c;
    txt("left", phase(a, t));
    txt("right", phase(b, t));
    const left = contact(a, t),
      right = contact(b, t);
    txt("gapA", left);
    txt("gapB", right);
    txt("valA", name(a) + " " + left);
    txt("valB", name(b) + " " + right);
    stage.renderAt(t);
    chart($("chart"), a, b, t, plot);
  }
  for (let i = 0; i < 7; i++) {
    const btn = document.createElement("button");
    btn.innerText = String(i + 1).padStart(2, "0");
    btn.setAttribute("aria-label", "查看原失误 " + (i + 1));
    btn.onclick = () => window.lab.activate(i);
    $("cases").appendChild(btn);
    tabs.push(btn);
  }
  $("seeknear").onclick = () => {
    let b = clips[window.lab.current].b;
    window.lab.jump(b.score.events.end_stop || b.nearest);
  };
  $("chart").onpointerdown = (e) =>
    window.lab.jump(plot.jump(e.clientX - e.currentTarget.getBoundingClientRect().left));
  window.lab = watch(stage, { clips, select, show, points, start: (c) => c.score.kick_s - 0.24 });
}
init().catch((e) => {
  console.error(e);
  $("load").textContent = "未能打开回放。请用支持 WebGL 2 和 gzip 解压的新版桌面浏览器打开。";
});
