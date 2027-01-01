// A portrait cut of pair 5A, with one film clock and two recorded simulations.
import { Vector3 } from "three";
import { unpack } from "./world.js";
import { RallyStage, times } from "./rally-scene.js";
import { eyes } from "./eyes.js";
const W = 1080,
  H = 1920,
  full = [0, 0, W, H];
const el = () => document.createElement("canvas");
const out = el(),
  stage = el(),
  feeds = [el(), el()];
let data, c, scale, scene, rigs;
const ink = "#061722",
  paper = "#f6f6f1",
  mint = "#73ffcb",
  coral = "#ff8875",
  amber = "#ffb34c",
  haze = "#b4cedc",
  sky = "#8acaff",
  soft = "#274452";
const sans = '"Noto Sans CJK SC",sans-serif',
  mono = '"Liberation Mono",monospace',
  latin = '"DejaVu Sans",sans-serif';
const left = 78,
  right = 1002,
  mid = W / 2;
const fit = (x) => Math.max(0, Math.min(1, x));
const u = (a, b, t) => fit((t - a) / (b - a));
const ease = (a, b, t) => {
  let p = u(a, b, t);
  return p * p * (3 - 2 * p);
};
const pop = (a, b, t) => 1 - (1 - u(a, b, t)) ** 3;
const mix = (a, b, k) => a + (b - a) * k;
const two = (n) => String(n).padStart(2, "0");
const shot = (target, span, yaw, pitch) => ({ target, span, yaw, pitch });
window.boot = async (str, w, h) => {
  data = await unpack(str);
  scale = w / W;
  out.width = w;
  out.height = h;
  c = out.getContext("2d", { alpha: false });
  c.scale(scale, scale);
  scene = new RallyStage(stage, data, true);
  rigs = [scene.rig, scene.build(1)];
  const read = eyes(data.eye, feeds);
  read.forEach((copy, i) => copy(data.clips[0].series[55].rgb[i]));
  await document.fonts.ready;
};
function fade(f, fn) {
  if (f <= 0) return;
  c.save();
  c.globalAlpha *= fit(f);
  fn();
  c.restore();
}
function block(x, y, w, h, color, r = 0) {
  if (w <= 0 || h <= 0) return;
  c.fillStyle = color;
  if (!r) {
    c.fillRect(x, y, w, h);
    return;
  }
  c.beginPath();
  c.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2));
  c.fill();
}
function dot(x, y, r, col, stroke = 0) {
  c.beginPath();
  c.arc(x, y, r, 0, 2 * Math.PI);
  if (stroke) {
    c.lineWidth = stroke;
    c.strokeStyle = col;
    c.stroke();
  } else {
    c.fillStyle = col;
    c.fill();
  }
}
function line(x1, y1, x2, y2, col, w = 2) {
  c.beginPath();
  c.moveTo(x1, y1);
  c.lineTo(x2, y2);
  c.strokeStyle = col;
  c.lineWidth = w;
  c.stroke();
}
function type(str, x, y, sz, color = paper, align = "left", face = sans, weight = 700, tracking = 0) {
  c.font = weight + " " + sz + "px " + face;
  c.fillStyle = color;
  c.letterSpacing = tracking + "px";
  c.textAlign = align;
  c.textBaseline = "alphabetic";
  const width = c.measureText(str).width;
  const min = x - (align === "center" ? width / 2 : align === "right" ? width : 0);
  if (min < -1 || min + width > W + 1) throw Error("Outside film: " + str);
  c.fillText(str, x, y);
  return width;
}
const num = (s, x, y, sz, clr = mint, anchor = "left") =>
  type(String(s), x, y, sz, clr, anchor, mono, 700, -0.7);
function shade(y, h, a, b) {
  const g = c.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, a);
  g.addColorStop(1, b);
  block(0, y, W, h, g);
}
function edges(top = 580, bottom = 530) {
  shade(0, top, "#051520ff", "#05152000");
  shade(H - bottom, bottom, "#05152000", "#051520ff");
}
function headlineShade(h) {
  shade(0, h, "#0416238c", "#0416239e");
  shade(h, 218, "#0416239e", "#04162300");
}
function brand(rightText) {
  c.save();
  c.translate(left, 118);
  c.lineCap = "round";
  line(3, -5, 16, -27, mint, 6);
  line(16, -27, 38, -16, mint, 6);
  dot(16, -27, 7, mint);
  dot(16, -27, 3, ink);
  line(1, 0, 15, 0, mint, 5);
  line(40, -25, 36, -13, paper, 3);
  dot(48, -32, 5.5, amber);
  type("ROBOT SHIFT", 70, 0, 33, paper, "left", latin, 700, 3);
  c.restore();
  type(rightText, right, 117, 35, haze, "right", sans, 550);
}
function tag(str, x, y, tone) {
  const ww = typeWidth(str, 38) + 44;
  block(x, y - 48, ww, 67, tone, 10);
  type(str, x + 22, y, 38, ink);
}
function typeWidth(str, sz) {
  c.font = "700 " + sz + "px " + sans;
  c.letterSpacing = "0px";
  return c.measureText(str).width;
}
function pulse([x, y], k, tone, r = 85) {
  if (k < 0 || k >= 1) return;
  fade(1 - k, () => {
    dot(x, y, r * (0.43 + 0.65 * k), tone, 4);
    dot(x, y, r * (0.28 + 0.55 * k), tone, 1.5);
  });
}
function projection(rig, vec, [x, y, w, h]) {
  const p = new Vector3(...vec).project(rig.camera);
  return [x + (w * (p.x + 1)) / 2, y + (h * (1 - p.y)) / 2];
}
function view(i, s, camera, box = full, trail = true, aim = false) {
  const rig = rigs[i],
    rec = rig.rec;
  s = Math.min(rec.score.seconds, Math.max(0, s));
  const [x, y, w, h] = box;
  scene.resize(Math.round(w * scale), Math.round(h * scale));
  const hold = s >= rec.score.seconds || s === 0.55;
  const label = hold ? JSON.stringify([s, camera, box, trail, aim]) : null;
  if (!hold || rig.label !== label) {
    scene.draw(s, trail, aim, 0, camera, rig, w / h);
    rig.label = label;
    if (hold) {
      const a = (rig.still ??= el());
      a.width = stage.width;
      a.height = stage.height;
      a.getContext("2d", { alpha: false }).drawImage(stage, 0, 0);
    }
  }
  c.drawImage(hold ? rig.still : stage, x, y, w, h);
  const point = projection(rig, rig.bodies[21].position.toArray(), box);
  const hits = rec.events.filter((e) => e.kind === "hit" && e.time <= s + 1e-7);
  return { rec, point, n: Math.max(0, hits.length - 1), s, rig };
}
function tickbar(tone, f, y, w = 924, x = left) {
  const gap = 4,
    d = (w + gap) / 64;
  for (let j = 0; j < 64; j++) {
    block(x + j * d, y, d - gap, 19, j < f ? tone : "#334b5a", 2);
  }
}
function ballAt(i, t) {
  const rec = data.clips[i],
    { row, f, idx } = times(rec, t);
  const q = rec.series[idx + 1]?.p || rec.end;
  return row.p.map((v, j) => mix(v, q[j], f - idx));
}
function opening(t) {
  const s = Math.min(16.484, 16.245 + 0.1195 * t),
    m = ballAt(0, s),
    k = ease(0, 2.55, t);
  const cam = shot(
    [m[0] * 0.56, -0.111, m[2] * 0.72 + 0.28 * 0.443 + 0.023 * k],
    0.57 - 0.277 * k,
    -0.49 - 0.83 * k,
    0.228 - 0.123 * k,
  );
  const { point, n } = view(0, s, cam);
  edges(620, 570);
  headlineShade(484);
  shade(0, 250, "#03121bd4", "#07172300");
  shade(1210, 260, "#07172300", "#0717239c");
  shade(1470, 450, "#0717239c", "#071723f8");
  brand("双拍穿窗  /  仿真");
  type("第 38 次穿窗", left, 319, 108, paper);
  type(t < 2 ? "看准了？" : "没过去。", left, 478, 137, t < 2 ? mint : coral);
  const q = pop(2, 2.23, t);
  pulse(point, (t - 2) / 0.59, coral, 196);
  fade(1 - q, () => {
    type("原策略", left, 1540, 48, haze);
    num(s.toFixed(3) + " s", right, 1540, 53, paper, "right");
    tickbar(mint, n, 1605);
    num(two(n) + " / 64", left, 1721, 84, paper);
    type("连续回击", right, 1718, 50, haze, "right");
  });
  fade(q, () => {
    type("穿窗余量下界", left, 1502 + 22 * (1 - q), 51, paper);
    const w = num("−0.124", left - 7, 1697 + 24 * (1 - q), 182, coral);
    type("mm", left + w + 13, 1694, 80, coral, "left", latin);
  });
}
function windback(t) {
  const a = ease(3.4, 5.23, t),
    s = mix(16.484, 0.55, a);
  const r = view(0, s, shot([0, -0.068, 0.27], 1.11 - 0.18 * a, -0.55 + 0.96 * a, 0.39 - 0.14 * a));
  edges();
  headlineShade(455);
  brand("同一局  /  倒放");
  type("倒回第一次接球", left, 344, 95);
  num(s.toFixed(3) + " s", left, 474, 95, mint);
  tickbar(mint, r.n, 1590);
  num(two(r.n) + " / 64", left, 1720, 85, paper);
  for (let j = 0; j < 3; j++) {
    const x = right - 56 * j;
    fade(0.4 + 0.6 * (0.5 + 0.5 * Math.cos((t - 3.4) * 14 - j * 1.6)), () => {
      c.fillStyle = mint;
      c.beginPath();
      c.moveTo(x, 1648);
      c.lineTo(x - 43, 1680);
      c.lineTo(x, 1712);
      c.fill();
    });
  }
}
function decision(t) {
  const a = ease(5.3, 9.2, t);
  const r = view(
    0,
    0.55,
    shot([-0.123, -0.126, 0.217], 0.541 - 0.064 * a, 0.46 - 0.53 * a, 0.19 + 0.14 * a),
    [0, 100, 1080, 1170],
    true,
    true,
  );
  shade(100, 364, "#061722", "#06172200");
  shade(924, 346, "#06172200", "#061722");
  headlineShade(380);
  brand("首次指令分歧");
  const since = pop(5.3, 5.82, t);
  type("画面完全相同", left, 297 + 31 * (1 - since), 102, paper);
  num("0.550 s", left, 398, 64, mint);
  type("两路图像相差 0 像素", right, 394, 43, haze, "right");
  pulse(r.point, (t - 5.38) / 0.78, mint, 168);
  const swap = ease(7.05, 7.39, t);
  fade(1 - swap, () => {
    block(48, 1132, 984, 638, "#071d2be6", 28);
    for (let i = 0; i < 2; i++) {
      const x = 76 + 476 * i;
      type(i ? "俯视" : "正面", x, 1230, 45, paper);
      type(i ? "X / Y" : "X / Z", x + 437, 1230, 38, mint, "right", mono);
      c.save();
      c.imageSmoothingEnabled = false;
      c.drawImage(feeds[i], x, 1273, 448, 320);
      c.restore();
    }
    type("相机采集于 0.520 秒", mid, 1703, 48, haze, "center");
  });
  fade(swap, () => {
    block(48, 1121, 984, 612, "#081d2cf2", 32);
    type("计划的拍面侧倾", 104, 1239, 60, paper);
    line(103, 1290, 976, 1290, "#43616a", 2);
    for (let i = 0; i < 2; i++) {
      const x = 104 + 456 * i;
      type(i ? "临近触球再调整" : "原策略", x, 1392, 44, haze);
      num(data.clips[i].series[55].tilt.toFixed(2) + "°", x - 5, 1542, 110, i ? mint : paper);
    }
    type("第一条不同的指令，目标差了 0.30°", mid, 1666, 44, amber, "center");
  });
}
window.expose = (t) => {
  block(0, 0, W, H, ink);
  if (t < 3.4) opening(t);
  else if (t < 5.3) windback(t);
  else if (t < 9.2) decision(t);
  else if (t < 20.2) duet(t);
  else if (t < 23.5) finish(t);
  else if (t < 29) histogram(t);
  else last(t);
  return out.toDataURL("image/jpeg", 0.963).split(",")[1];
};
function duet(t) {
  const first = t < 12.3,
    live = t < 14.2,
    locked = t >= 19.2;
  const s = first
    ? 0.55 + 0.1 * (t - 9.2)
    : live
      ? 13.984 + t - 12.3
      : 15.884 + 0.2 * (Math.min(t, 19.2) - 14.2);
  brand(
    first
      ? "第一次回击  /  0.1×"
      : live
        ? "同一阵风  /  原速"
        : locked
          ? "回看第 38 次  /  定格"
          : "第 38 次穿窗  /  0.2×",
  );
  const tones = [coral, mint];
  const m = first ? ease(9.2, 12.2, t) : 0;
  for (let i = 0; i < 2; i++) {
    const y = 172 + 772 * i;
    const secs = Math.min(s, data.clips[i].score.seconds);
    const center = ballAt(0, Math.min(secs, data.clips[0].score.seconds));
    const f = ease(16.19, 16.469, secs) * (1 - ease(16.565, 16.808, secs));
    const cam = first
      ? shot(
          [-0.142 + 0.12 * m, -0.112, 0.207 + 0.056 * m],
          0.31 + 0.076 * m,
          0.295 - 0.647 * m,
          0.195 + 0.026 * m,
        )
      : shot(
          [center[0] * f * 0.51, -0.073 - 0.037 * f, 0.262 + (center[2] - 0.249) * f],
          0.589 - 0.372 * f,
          0.295 - 1.626 * f,
          0.246 - 0.133 * f,
        );
    const frame = [0, y, 1080, 755],
      r = view(i, s, cam, frame, true, first);
    shade(y, 222, "#061521fc", "#06152100");
    shade(y + 497, 258, "#06152100", "#061521fa");
    const color = tones[i];
    tag(i ? "修正侧倾" : "原策略", left, y + 78, color);
    num(r.s.toFixed(3) + " s", right, y + 78, 48, paper, "right");
    if (first) {
      pulse(r.point, (s - 0.616) / 0.036, color, 112);
      type(i ? "继续用新图像修正" : "沿用已定的侧倾", left, y + 693, 48, paper);
      num(two(r.n) + " / 64", right, y + 695, 50, color, "right");
    } else {
      const flash = i ? 16.57 : 16.484;
      if (s >= flash - 1e-7) {
        pulse(r.point, (s - flash) / 0.089, color, 170);
        type(i ? "穿窗成功" : "未能穿窗", left, y + 687, 55, color);
        num(i ? "+25.219 mm" : "−0.124 mm", right, y + 689, 64, color, "right");
      } else {
        type("连续回击", left, y + 688, 46, haze);
        num(two(r.n) + " / 64", right, y + 690, 59, paper, "right");
      }
    }
  }
  const caption = first
    ? "同一风向，之后每拍重新判断。"
    : live
      ? "同一布局   /   同步回放"
      : t < 17.2
        ? "再看第 38 次穿窗。"
        : "读数为穿窗余量下界";
  type(caption, mid, 1813, 47, first ? mint : paper, "center");
}
function finish(t) {
  const s = Math.min(28.134, 25.034 + t - 20.2);
  const d = ease(20.2, 23.5, t);
  const rec = view(
    1,
    s,
    shot([0.009, -0.058, 0.25], 1.08 - 0.228 * d, -0.54 + 0.98 * d, 0.215 + 0.208 * d),
  );
  edges(560, 620);
  headlineShade(445);
  brand("侧倾版  /  原速");
  type("这一次，打满了。", left, 338, 92, paper);
  type("同一局 · 原策略停在 37 次", left, 438, 48, haze);
  num(s.toFixed(3) + " s", right, 1470, 46, haze, "right");
  tickbar(mint, rec.n, 1517);
  num(two(rec.n), left - 6, 1730, 203, mint);
  num("/ 64", left + 271, 1723, 89, paper);
  type("连续回击", right, 1715, 57, paper, "right");
  const hits = rec.rec.events.filter((e) => e.kind === "hit" && e.time <= s + 0.000001);
  pulse(rec.point, (s - hits.at(-1).time) / 0.155, mint, 98);
}
function background(t) {
  const grad = c.createRadialGradient(963, 160, 37, 760, 530, 1690);
  grad.addColorStop(0, "#103440");
  grad.addColorStop(0.62, "#081f2c");
  grad.addColorStop(1, "#051722");
  block(0, 0, W, H, grad);
  c.save();
  c.beginPath();
  c.rect(0, 0, W, H);
  c.clip();
  for (let i = 0; i < 7; i++) {
    const x = 1140 - i * 52 + 15 * Math.sin(t * 0.84);
    c.beginPath();
    c.ellipse(x, 35, 524 + i * 4, 230 + i * 37, -0.6, 0, Math.PI * 2);
    c.strokeStyle = "#49e5be0c";
    c.lineWidth = 2;
    c.stroke();
  }
  c.restore();
}
function histogram(t) {
  background(t);
  brand("变频组  /  64 次挑战");
  type("看全组 128 对布局", left, 314, 96, paper);
  type("两个风向都打满 64 次，才算一对。", left, 418, 47, haze);
  const labels = ["原策略", "只改发球", "只改回击侧倾", "两项合用"];
  const colors = [sky, amber, mint, coral];
  const select = (base, val) => (base ? (val ? 0 : 3) : val ? 2 : 1);
  for (let i = 0; i < 4; i++) {
    const y = 563 + i * 273;
    const row = data.matrix[i],
      n = row.filter(Boolean).length;
    const p = pop(23.47 + i * 0.61, 24.02 + i * 0.61, t);
    fade(0.16 + 0.84 * p, () => {
      type(labels[i], left, y, 55, i === 3 ? mint : paper);
      num(n, right - 169, y + 2, 91, i === 3 ? mint : paper, "right");
      num("/ 128", right, y, 47, haze, "right");
      for (let k = 0; k < 128; k++) {
        const x = left + 29 * (k % 32),
          yy = y + 49 + 29 * Math.floor(k / 32);
        const paint = select(data.matrix[0][k], row[k]);
        const wave = pop(23.58 + i * 0.61 + 0.003 * k, 23.83 + i * 0.61 + 0.003 * k, t);
        block(x, yy, 23, 23, "#2a4352", 4);
        if (paint !== 1) block(x, yy, 23, 23 * wave, colors[paint], 4);
      }
    });
  }
  const lx = [left, 331, 558, 806];
  ["保留", "都没过", "新增", "丢失"].forEach((title, i) => {
    const x = lx[i];
    block(x, 1652, 26, 26, i === 1 ? "#405868" : colors[i], 5);
    type(title, x + 45, 1680, 41, paper);
  });
  type("同一格对应同一布局，以原策略为基准。", left, 1798, 43, haze);
}
function last(t) {
  const d = data.holdout;
  background(t);
  brand("最终复测  /  变频组");
  type("两项合用，再来", left, 299, 91);
  type("1,024 对。", left - 4, 472, 143, mint);
  type("原策略未参与这轮，合并策略保持不变。", left, 568, 43, haze);
  for (let i = 0; i < 1024; i++) {
    const x = left + 14.48 * (i % 64),
      y = 699 + 19.25 * Math.floor(i / 64);
    const q = pop(29.04 + i * 0.001, 29.3 + i * 0.001, t);
    block(x, y, 11, 15, "#24414b", 2);
    block(x, y, 11, 15 * q, [coral, amber, mint][d.flags[i]], 2);
  }
  const p = pop(30.05, 30.41, t);
  fade(p, () => {
    num(d.both.toLocaleString("en-US"), left, 1235, 157, paper);
    num("/ 1,024", right, 1228, 72, haze, "right");
    type("双向通过率", left, 1351, 51, haze);
    num(((100 * d.both) / 1024).toFixed(2) + "%", right, 1356, 72, mint, "right");
    line(left, 1431, right, 1431, soft, 2);
    for (const [j, txt] of ["每次余量均达 5 mm", "均通过，有余量不足 5 mm", "至少一局失误"].entries()) {
      const color = [mint, amber, coral][j];
      const y = 1516 + j * 88;
      block(left, y - 34, 27, 27, color, 5);
      type(txt, left + 50, y, 43, paper);
      num([d.safe, d.both - d.safe, 1024 - d.both][j], right, y, 56, color, "right");
    }
    type("MuJoCo 仿真  /  未做实机测试", left, 1815, 39, haze);
  });
  fade(ease(33.63, 34, t), () => block(0, 0, W, H, ink));
}
