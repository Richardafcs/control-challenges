// The film is rendered from the same pose records as the interactive replays.
// Camera moves are continuous in film time. Only simulation time is remapped.
import { Vector3 } from "three";
import { unpack } from "./world.js";
import { Stage } from "./stage.js";
import { RallyStage, times } from "./rally-scene.js";
import { eyes } from "./eyes.js";

const W = 1920,
  H = 1080,
  full = [0, 0, W, H],
  half = (i) => [960 * i, 0, 960, H];
const paper = "#f5f7ef",
  mint = "#69f6c6",
  amber = "#ffb644",
  coral = "#ff8269",
  light = "#b6cfe0",
  ink = "#071926",
  blue = "#85caff";
const sans = '"Noto Sans CJK SC", sans-serif',
  mono = '"Liberation Mono",monospace',
  display = '"DejaVu Sans",sans-serif';
const el = () => document.createElement("canvas");
const out = el(),
  before = el(),
  court = el(),
  feeds = [el(), el()];
let D, c, stage, r, read, scale, roster;
window.boot = async (s, w, h) => {
  D = await unpack(s);
  scale = w / W;
  out.width = w;
  out.height = h;
  c = out.getContext("2d", { alpha: false });
  c.scale(scale, scale);
  stage = new Stage(before, { ...D.base, meshes: D.meshes }, true);
  r = new RallyStage(court, { ...D.rgb, meshes: D.meshes }, true);
  roster = new Map([[0, r.rig]]);
  read = eyes(D.rgb.eye, feeds);
  await document.fonts.ready;
};
const clamp = (v) => Math.min(1, Math.max(0, v));
const mix = (x, y, a) => x + (y - x) * a;
const u = (x, y, a) => clamp((a - x) / (y - x));
const smooth = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x));
const ease = (x, y, t) => smooth(u(x, y, t));
const ramp = (x, y, t) => 1 - (1 - u(x, y, t)) ** 3;
const two = (n) => String(n).padStart(2, "0");
function alpha(a, fn) {
  if (a <= 0) return;
  c.save();
  c.globalAlpha *= clamp(a);
  fn();
  c.restore();
}
function rect(x, y, w, h, fill, round = 0) {
  c.fillStyle = fill;
  if (!round) c.fillRect(x, y, w, h);
  else {
    c.beginPath();
    c.roundRect(x, y, w, h, round);
    c.fill();
  }
}
function line(x0, y0, x1, y1, fill = paper, w = 2) {
  c.strokeStyle = fill;
  c.lineWidth = w;
  c.beginPath();
  c.moveTo(x0, y0);
  c.lineTo(x1, y1);
  c.stroke();
}
function disk(x, y, rad, color, stroke = 0) {
  c.beginPath();
  c.arc(x, y, rad, 0, Math.PI * 2);
  if (stroke) {
    c.strokeStyle = color;
    c.lineWidth = stroke;
    c.stroke();
  } else {
    c.fillStyle = color;
    c.fill();
  }
}
function type(str, x, y, size, fill = paper, anchor = "left", font = sans, bold = 700, spacing = 0) {
  c.font = `${bold} ${size}px ${font}`;
  c.letterSpacing = spacing + "px";
  c.textAlign = anchor;
  c.textBaseline = "alphabetic";
  c.fillStyle = fill;
  c.fillText(str, x, y);
  return c.measureText(str).width;
}
function number(str, x, y, size, fill = mint, anchor = "left", spacing = -1) {
  return type(str, x, y, size, fill, anchor, mono, 700, spacing);
}
function gradient(x, y, x1, y1, ...stops) {
  const g = c.createLinearGradient(x, y, x1, y1);
  stops.forEach((v) => g.addColorStop(v[0], v[1]));
  rect(0, 0, W, H, g);
}
const fadeLeft = (w = 1150) =>
  gradient(0, 0, w, 0, [0, "#061520fc"], [0.5, "#061520ed"], [0.8, "#0615208c"], [1, "#06152000"]);
const ends = (up = 0.28, down = 0.26) => {
  gradient(
    0,
    0,
    0,
    H,
    [0, "#061624fc"],
    [up * 0.38, "#061624c4"],
    [up, "#06162400"],
    [1 - down, "#06162400"],
    [1 - down * 0.44, "#061624c9"],
    [1, "#061624ff"],
  );
};
function brand(x, y, s = 1) {
  c.save();
  c.translate(x, y);
  c.scale(s, s);
  c.lineCap = "round";
  line(3, -6, 15, -28, mint, 6);
  line(15, -28, 39, -16, mint, 6);
  disk(15, -28, 7, mint);
  disk(15, -28, 2.7, ink);
  line(0, 0, 16, 0, mint, 5);
  line(40, -24, 35, -12, paper, 3);
  disk(47, -32, 5.5, amber);
  type("ROBOT SHIFT", 71, 0, 35, paper, "left", display, 700, 3.5);
  c.restore();
}
function bracket(x, y, w, h, color, l = 18, b = 3) {
  for (let i of [0, 1])
    for (let j of [0, 1]) {
      let X = x + i * w,
        Y = y + j * h;
      line(X, Y, X + (i ? -l : l), Y, color, b);
      line(X, Y, X, Y + (j ? -l : l), color, b);
    }
}
function arrow(x, y, a, len, color = mint, w = 6) {
  c.save();
  c.translate(x, y);
  c.rotate(a);
  c.lineCap = "round";
  line(0, 0, len, 0, color, w);
  for (let i of [-1, 1]) line(len, 0, len - 2.8 * w, i * 2.35 * w, color, w);
  c.restore();
}
function pulse(x, y, q, rad = 80, col = mint) {
  if (q < 0 || q >= 1) return;
  alpha((1 - q) ** 0.85, () => disk(x, y, (0.36 + 0.64 * q) * rad, col, 4 - q * 2));
}
function introTitle(n, label, s, time) {
  const p = ramp(0, 0.44, time);
  rect(83, 62, 74, 57, mint, 6);
  number(n, 120, 105, 44, ink, "center");
  type(label, 180, 112, 53);
  alpha(p, () => type(s, 83, 1008 + 20 * (1 - p), 61));
}
const shot = (target, span, yaw, pitch) => ({ target, span, yaw, pitch });
function offset([x, y, z], span, yaw, pitch, shift) {
  return shot([x - Math.cos(yaw) * shift * span, y - Math.sin(yaw) * shift * span, z], span, yaw, pitch);
}
function proj(rig, point, [x, y, w, h] = full) {
  const v = (point.isVector3 ? point.clone() : new Vector3(...point)).project(rig.camera);
  return [x + 0.5 * w * (1 + v.x), y + 0.5 * h * (1 - v.y)];
}
function beam(keys, sec, view) {
  stage.select(keys);
  stage.resize(out.width, out.height);
  stage.render(sec, "auto", view);
  c.drawImage(before, ...full);
  return stage.rigs;
}
function rally(i, sec, view, box = full, trail = true, aim = false) {
  if (!roster.has(i)) {
    r.rig = null;
    r.set(i);
    roster.set(i, r.rig);
  }
  r.index = i;
  r.rig = roster.get(i);
  const [x, y, w, h] = box;
  const t = Math.min(sec, r.rig.rec.score.seconds);
  r.resize(Math.round(w * scale), Math.round(h * scale));
  // A freeze on one side keeps its own camera and the last state from this run.
  const still = t >= r.rig.rec.score.seconds || t === 0.424 || t === 0.51;
  const key = still ? JSON.stringify([t, trail, aim, view, w, h]) : null;
  if (!still || key !== r.rig.holdKey) {
    r.draw(t, trail, aim, 0, view);
    r.rig.holdKey = key;
    if (still) {
      const snap = (r.rig.hold ??= el());
      snap.width = court.width;
      snap.height = court.height;
      snap.getContext("2d", { alpha: false }).drawImage(court, 0, 0);
    }
  }
  c.drawImage(still ? r.rig.hold : court, x, y, w, h);
  const hits = r.rig.rec.events.filter((e) => e.kind === "hit" && e.time <= t + 0.000001);
  return {
    rig: r.rig,
    rec: r.rig.rec,
    t,
    ...times(r.rig.rec, t),
    ball: proj(r.rig, r.rig.bodies[21].position, box),
    hits,
    count: Math.max(0, hits.length - 1),
  };
}
function cold(t, poster = false) {
  const a = ease(0, 3.84, t);
  const s = 0.318 + 0.106 * ease(-0.5, 3.1, t);
  const yaw = mix(-1.26, -0.72, a);
  const span = mix(0.18, 0.229, a);
  const { ball } = rally(1, s, offset([0, -0.103, 0.321], span, yaw, 0.06 + 0.096 * a, 0.4));
  fadeLeft(1190);
  gradient(0, 0, 0, H, [0, "#07152066"], [0.24, "#07152000"], [0.75, "#07152000"], [1, "#05121ee0"]);
  const x = 112;
  brand(x, 131, 1.08);
  const p = ramp(0.11, 0.78, t),
    q = ramp(0.6, 1.14, t);
  alpha(p, () => {
    type("风向反了，", x, 486 + 50 * (1 - p), 128, paper, "left", sans, 700, -4);
  });
  alpha(q, () => {
    type("还接得住吗？", x, 650 + 50 * (1 - q), 143, mint, "left", sans, 700, -5);
    rect(x, 725, 105 * q, 7, amber);
    type("双臂的四场考验", x, 825, 48, paper, "left", sans, 700, 3);
  });
  const [bx, by] = ball;
  pulse(bx, by, (t - 3.04) / 0.94, 176, paper);
  number("04", x, 984, 35, mint);
  type("项任务", x + 62, 983, 30, light);
  line(x + 186, 955, x + 186, 985, "#426479", 2);
  type("MuJoCo   物理仿真", x + 220, 984, 31, light, "left", sans, 500);
  if (poster) number("01:28", 1804, 984, 33, paper, "right", 1);
}
function pin(x, y, text, side, col = paper, dx = 125, dy = -108) {
  let a = x + side * dx,
    b = y + dy;
  line(x, y, a, b, col, 3);
  disk(x, y, 7, col);
  let w = typeWidth(text, 37) + 42;
  rect(side < 0 ? a - w : a, b - 42, w, 73, "#081a29ef", 7);
  type(text, a + side * 21, b + 9, 37, col, side > 0 ? "left" : "right");
}
function typeWidth(s, size, font = sans) {
  c.font = `700 ${size}px ${font}`;
  c.letterSpacing = "0px";
  return c.measureText(s).width;
}
function tools(t) {
  if (t < 7) {
    let time = t - 4,
      s = 0.4 + 1.22 * time,
      a = ease(-0.8, 3.75, time);
    const [g] = beam(["weigh"], s, () =>
      shot([0, -0.047, 0.126], 0.51 - 0.074 * a, 0.36 - 0.57 * a, 0.61 + 0.27 * a),
    );
    ends();
    introTitle("01", "盲盒称重", "哪只更重？先一起提起来。", time);
    const p = ramp(5.17, 5.47, t);
    alpha(p, () =>
      g.rec.score.loads_N.forEach((v, i) => {
        const [x, y] = proj(g, g.bodies[19 + i].position);
        pin(x, y, v.toFixed(2) + " N", i ? 1 : -1, i ? mint : paper, 124, 100);
      }),
    );
  } else if (t < 10) {
    let time = t - 7,
      s = 0.21 + 1.2 * time,
      a = ease(-0.42, 3.6, time);
    const [g] = beam(["gate"], s, () =>
      shot([0, -0.084, 0.081], 0.48 - 0.09 * a, -0.47 + 0.69 * a, 0.69 - 0.19 * a),
    );
    ends();
    introTitle("02", "弹簧闸门", "右臂压住，左臂趁机推过去。", time);
    const p = ramp(7.64, 7.9, t) * (1 - ease(9.19, 9.34, t));
    alpha(p, () => {
      const [x, y] = proj(g, g.bodies[19].position);
      arrow(x, y - 155 + 22 * p, Math.PI / 2, 68, mint, 8);
    });
    if (s >= 2) {
      const w = u(2, 2.21, s);
      type("过闸时持续按压", 1444, 928, 33, light);
      number(Math.round(g.rec.score.held_ms * w) + " ms", 1444, 1013, 77, mint);
    }
  } else {
    let time = t - 10,
      s = 1.92 + time * 0.39,
      a = ease(-0.45, 2.57, time);
    beam(["rescue"], s, (rec) =>
      shot([0.117 * a, rec.target[1], 0.15 - 0.03 * a], 0.546 - 0.27 * a, -0.49 + 0.55 * a, 0.5 - 0.26 * a),
    );
    ends();
    introTitle("03", "跷跷板稳球", "两只手，谁也不能碰球。", time);
  }
}
function splitLine() {
  line(960, 0, 960, H, "#081827", 9);
  line(960, 0, 960, H, "#597488", 1.5);
}
function duo(labels, colors = [coral, mint], y = 116) {
  for (let i of [0, 1]) {
    const x = 84 + 960 * i;
    rect(x, y - 50, 9, 54, colors[i]);
    type(labels[i], x + 31, y, 53, paper);
  }
}
function measure(t) {
  let s =
    t < 15.2 ? 2.7 + (0.466 * (t - 12)) / 3.2 : t <= 16.5 ? 3.166 : mix(3.166, 5.25, u(16.5, 19.43, t));
  const a = ease(12.23, 15.04, t),
    f = ease(16.5, 19.05, t);
  const rigs = beam(["old", "rescue"], s, (rec) =>
    shot(
      [0.136 + 0.042 * a - 0.052 * f, rec.target[1], 0.117 + 0.013 * a - 0.017 * f],
      0.268 - 0.106 * a + 0.145 * f,
      0.036,
      0.28 - 0.115 * a + 0.16 * f,
    ),
  );
  ends(0.27, 0.32);
  splitLine();
  duo(["急刹", "分段防护"]);
  const pts = rigs.map((rig, i) => proj(rig, rig.bodies[20].position, half(i)));
  const sc = rigs[0].rec.score;
  const flashTime = 12 + ((sc.events.end_stop - 2.7) * 3.2) / 0.466;
  if (t >= flashTime) {
    const q = (t - flashTime) / 0.42;
    alpha(0.29 * (1 - q), () => rect(0, 0, 960, H, coral));
    pulse(...pts[0], q, 243, coral);
  }
  if (t < 16.5) {
    if (t < flashTime) {
      for (let i = 0; i < 2; i++) {
        const [x, y] = pts[i];
        const p = ease(12, 12.51, t);
        alpha(1 - ease(13.12, 13.68, t), () => {
          arrow(x - 222 + 52 * p, y, 0, 111, amber, 9);
        });
      }
      type("同一记强推", 84, 968, 56);
      number("＋459 mm/s", 84, 1030, 43, amber);
      type("能在端挡前刹住吗？", 1044, 988, 54);
    } else {
      type("撞挡", 84, 979, 85, coral);
      number("3.100 s", 301, 979, 51, paper);
      const q = ramp(15.2, 15.58, t);
      if (t < 15.2) type("还差一点…", 1044, 977, 61);
      alpha(q, () => {
        type("最近仅剩", 1044, 982, 55);
        number(D.gaps[4].gap_mm.toFixed(2), 1304, 988 + 18 * (1 - q), 106, mint);
        number("mm", 1572, 985, 52, mint);
        const [x, y] = pts[1];
        bracket(x - 169, y - 166, 342, 332, mint, 28, 4);
      });
    }
  } else {
    const p = ramp(16.5, 16.9, t);
    gradient(0, 0, 0, H, [0, "#07192600"], [0.5, "#07192600"], [0.675, "#061725ea"], [1, "#061725ff"]);
    alpha(p, () => {
      type("原来的 7 次撞挡，全部救回。", 87, 805, 59);
      type("新版每局最小间隙   /   mm", 1827, 805, 34, light, "right");
    });
    D.gaps.forEach((g, i) => {
      let x = 88 + i * 252,
        q = ramp(16.57 + i * 0.18, 16.83 + i * 0.18, t),
        color = i === 4 ? amber : mint;
      alpha(q, () => {
        rect(x, 865, 224 * q, 6, color);
        number(two(i + 1), x, 919, 31, light);
        number(g.gap_mm.toFixed(2), x, 1000 + 16 * (1 - q), 72, color);
      });
    });
  }
}
function miss(t) {
  const b = ease(19.5, 23.46, t);
  const sec = 2.44 + 0.574 * u(19.5, 23.25, t);
  const [g] = beam(["miss"], sec, (rec) =>
    offset(
      [0.15 + 0.04 * b, rec.target[1], 0.119 + 0.011 * b],
      0.249 - 0.11 * b,
      -0.042,
      0.258 - 0.095 * b,
      0.444,
    ),
  );
  const [x, y] = proj(g, g.bodies[20].position);
  fadeLeft(1153);
  gradient(0, 0, 0, H, [0, "#08182766"], [0.32, "#08182700"], [0.7, "#08182700"], [1, "#081827de"]);
  type("换一批新场景", 90, 170, 73);
  type("两侧都稳住才算通过", 91, 244, 37, light);
  function group(y, label, k, bottom, p) {
    alpha(p, () => {
      type(label, 91, y, 42);
      const width = number(
        D.main[k].toLocaleString("en-US"),
        85,
        y + 138 + 24 * (1 - p),
        123,
        k ? amber : mint,
      );
      number("/ " + bottom, 117 + width, y + 135, 57, paper);
    });
  }
  group(408, "压力测试", 0, "4,096", ramp(19.52, 19.97, t));
  group(716, "近端强推，再改延迟、噪声和时机", 1, "512", ramp(20.12, 20.54, t));
  const p = ramp(20.96, 21.33, t);
  alpha(p, () => {
    type("压力组唯一一次撞挡", 1821, 982, 43, paper, "right");
    rect(1828 - 392, 1009, 392, 5, coral);
  });
  if (t >= 23.25) {
    const q = (t - 23.25) / 0.52;
    alpha(0.24 * (1 - q), () => rect(0, 0, W, H, coral));
    pulse(x, y, q, 284, coral);
  }
}
window.expose = (t, poster) => {
  rect(0, 0, W, H, ink);
  if (poster === "still") {
    const yaw = t < 0.61 ? 0.352 : t < 1.15 ? -0.327 : 0.362;
    rally(1, t, shot([0, -0.067, 0.242], 0.564, yaw, 0.202), full, true, false);
    gradient(0, 0, 0, H, [0, "#07152057"], [0.26, "#07152000"], [0.75, "#07152000"], [1, "#05121e90"]);
  } else if (poster) cold(1.81, true);
  else if (t < 4) cold(t);
  else if (t < 12) tools(t);
  else if (t < 19.5) measure(t);
  else if (t < 24) miss(t);
  else later(t);
  return out.toDataURL("image/jpeg", 0.961).split(",")[1];
};
function chapter(t) {
  if (t < 28) {
    const a = ease(23.52, 28.25, t);
    const v = offset([0, -0.068, 0.264], 0.612 + 0.074 * a, 0.78 - 0.94 * a, 0.36 - 0.143 * a, 0.333);
    const g = rally(1, t - 24, v);
    fadeLeft(817);
    const x = 87,
      p = ramp(24, 24.35, t);
    alpha(p, () => {
      rect(x, 176, 98, 77, mint, 5);
      number("04", x + 49, 234, 58, ink, "center");
      type("双拍", x, 476 + 50 * (1 - p), 155);
      type("穿窗", x, 655 + 50 * (1 - p), 155, mint);
      type("窗在动，风也会变。", x, 775, 47);
    });
    const w = 391;
    for (let i = 0; i < 8; i++) rect(x + 50 * i, 901, 41, 9, i < g.count ? amber : "#395466", 2);
    number(two(g.count) + " / 08", x, 980, 53, paper);
    type("连续回击", x + w, 977, 34, light, "right");
  } else if (t < 32) {
    const s = 0.1 + 0.155 * (t - 28),
      a = ease(27.92, 32.4, t);
    const cam = shot([0, -0.096, 0.214], 0.497 + 0.03 * a, 0.61 - a * 1.21, 0.212 + 0.022 * a);
    const state = rally(2, s, cam);
    ends(0.25, 0.26);
    const j = Number(s >= 0.214) + Number(s >= 0.424) + Number(s >= 0.598);
    type("怎样才算一次？", 82, 121, 61);
    number("× 0.155", 1832, 113, 37, light, "right");
    const steps = [
      [98, "发球"],
      [644, "整球过窗"],
      [1233, "对面回击"],
    ];
    for (let [k, [x, label]] of steps.entries()) {
      const active = k < j;
      const color = active ? mint : "#869ba9";
      disk(x + 17, 951, 14, color, active ? 0 : 4);
      type(label, x + 62, 972, 51, active ? paper : light);
      if (k < 2) arrow(x + 325 + k * 66, 951, 0, 140, active ? mint : "#677f8d", 5);
    }
    if (j === 3) {
      const p = ramp(31.2129, 31.48, t);
      alpha(p, () => number("+1", 1665, 990 + 30 * (1 - p), 111, mint));
    }
    if (j === 1 || j === 3) {
      let hit = state.hits.at(-1);
      pulse(...proj(state.rig, hit.ball), (s - hit.time) / 0.093, 136, j === 1 ? coral : blue);
    }
  } else {
    const a = ease(31.78, 36.36, t);
    const s = 0.72 + 0.35 * (t - 32);
    const { row, idx, rig } = rally(
      2,
      s,
      shot([0, -0.075, 0.245], 0.638, 0.195 + 0.47 * a, 0.22 + 0.23 * a),
      [0, 0, 1216, 1080],
      true,
      true,
    );
    if (rig.cursor.visible) {
      const [x, y] = proj(rig, rig.cursor.position, [0, 0, 1216, 1080]);
      disk(x, y, 29, "#0f344e", 10);
      disk(x, y, 29, blue, 5);
      disk(x, y, 4, ink);
    }
    ends(0.258, 0.215);
    rect(1216, 0, 704, 1080, "#091b2a");
    rect(1216, 0, 2, 1080, "#456275");
    type("每 10 毫秒，重新看一眼。", 78, 119, 57);
    type("橙色是来路，蓝圈是预判落点。", 81, 993, 43, paper);
    for (let i = 0; i < 2; i++) {
      let y = 156 + 445 * i;
      read[i](row.rgb[i]);
      c.imageSmoothingEnabled = false;
      c.drawImage(feeds[i], 1341, y, 454, 324);
      c.imageSmoothingEnabled = true;
      bracket(1333, y - 6, 470, 336, "#6a8799");
      type(i ? "俯视" : "正面", 1333, y - 30, 34, mint);
      number(i ? "X / Y" : "X / Z", 1800, y - 30, 34, light, "right");
    }
    const lag = Math.round((idx / 100 - row.stamp) * 1000);
    type("策略输入    ·    RGB 延迟 " + lag + " ms", 1568, 1015, 35, paper, "center");
  }
}
const yWind = (i) => D.rgb.clips[i].events.find((e) => e.kind === "wind").dv[1] * 1000;
function breezes(t) {
  const a = ease(36, 38.46, t);
  const s = 0.14 + 0.284 * u(36, 38.5, t);
  const cam = shot([0, -0.097, 0.228 + a * 0.072], 0.525 - a * 0.186, -0.31 - a * 0.756, 0.23 + 0.22 * a);
  const p = ramp(38.47, 38.72, t);
  for (let i = 0; i < 2; i++) {
    const { ball, rig } = rally(i + 1, s, cam, half(i));
    const [x, y] = ball;
    const dy = yWind(i + 1) > 0 ? 0.045 : -0.045;
    const bp = rig.bodies[21].position;
    const [x1, y1] = proj(rig, [bp.x, bp.y + dy, bp.z], half(i));
    const ang = Math.atan2(y1 - y, x1 - x);
    const col = i ? amber : blue;
    alpha(p, () => {
      const rx = x + 74 * Math.cos(ang),
        ry = y + 74 * Math.sin(ang);
      arrow(rx, ry, ang, p * 176, col, 11);
      pulse(x, y, (t - 38.5) / 0.67, 162, col);
    });
  }
  ends(0.29, 0.31);
  splitLine();
  duo(["A   原风向", "B   风向反转"], [blue, amber]);
  if (t < 38.5) {
    rect(528, 891, 864, 128, "#071725ee", 16);
    type("同一球路，出窗后起风。", 960, 974, 58, paper, "center");
  } else {
    for (let i of [0, 1]) {
      const x = 84 + 960 * i;
      type("侧向速度变化", x, 913, 40);
      number((i ? "−" : "+") + Math.abs(Math.round(yWind(i + 1))) + " mm/s", x, 1002, 75, i ? amber : blue);
    }
  }
}
function divergence(t) {
  const s = t < 40.5 ? 0.424 + 0.026 * (t - 39.5) : 0.45 + 0.06 * u(40.5, 42.5, t);
  const cam = shot([-0.124, -0.076, 0.17], 0.356, 0, 1.569);
  const states = [1, 2].map((n, i) => rally(n, s, cam, half(i), true, true));
  ends(0.35, 0.31);
  splitLine();
  const col = [blue, amber];
  const ys = states.map((g) => g.row.intent[3] * 1000);
  duo(["A   预判落点", "B   预判落点"], col);
  for (let i = 0; i < 2; i++) {
    const x = 84 + 960 * i;
    const g = states[i],
      a = g.row.intent;
    const [mx, my] = proj(g.rig, [a[2], a[3], a[4] - 0.014], half(i));
    const d = ys[i].toFixed(1).replace("-", "−");
    number("Y   " + d + " mm", x, 182, 41, col[i]);
    disk(mx, my, 48, "#10293d", 11);
    disk(mx, my, 48, col[i], 6);
    disk(mx, my, 11, ink);
    disk(mx, my, 7, col[i]);
    line(mx + 53, my, mx + 163, my, ink, 7);
    line(mx + 53, my, mx + 163, my, col[i], 3);
    if (t > 40.5) pulse(mx, my, (t - 40.5) / 0.5, 128, col[i]);
  }
  rect(384, 875, 1152, 157, "#061725f7", 11);
  let elapsed = Math.round(1000 * (s - 0.424));
  if (t < 40.5) {
    type("两边仍收到相同画面", 922, 972, 58, paper, "center");
    number("+" + elapsed + " ms", 1483, 967, 45, mint, "right");
  } else if (t < 41.96) {
    type("起风 26 毫秒后，画面和指令首次不同。", 960, 972, 54, mint, "center");
  } else {
    const delta = Math.abs(ys[0] - ys[1]).toFixed(1);
    type("两个预判落点的横向距离", 484, 975, 51, paper);
    number(delta + " mm", 1441, 980, 74, mint, "right");
  }
}
function experiment(t) {
  const s = t < 49 ? 0.51 + 0.08 * (t - 44) : Math.min(3.784, 0.91 + t - 49);
  const transition = ease(45.16, 47.66, t);
  const open = ease(48.64, 49.32, t);
  const cam = (i) => {
    const a = i ? open : 0;
    return shot(
      [
        -0.121 * (1 - transition),
        -0.103 - 0.01 * transition + 0.02 * a,
        0.196 + 0.202 * transition - 0.147 * a,
      ],
      0.374 - 0.098 * transition + 0.415 * a,
      -0.406 - 0.802 * transition + 1.418 * a,
      0.27 - 0.14 * transition + 0.16 * a,
    );
  };
  const sim = [3, 2].map((n, i) => rally(n, s, cam(i), half(i)));
  ends(0.34, 0.305);
  splitLine();
  const labels = ["照搬 A 的动作", "持续看 B 的画面"];
  duo(labels);
  for (let i = 0; i < 2; i++) {
    const x = 84 + i * 960;
    type("同一阵反向风   /   B", x, 182, 36, light);
  }
  const q = (t - 47.7) / 0.52;
  if (q >= 0) {
    pulse(...sim[0].ball, q, 202, coral);
    alpha(0.22 * (1 - q), () => rect(0, 0, 957, H, coral));
  }
  if (t < 47.7) {
    const first = s >= 0.598;
    rect(447, 879, 1026, 152, "#081928f4", 13);
    type(first ? "第一球，两边都接到了。" : "把 A 的动作，放进 B。", 960, 975, 62, paper, "center");
  } else {
    type("第 2 次过窗失败", 84, 982, 57, coral);
    if (t >= 48.1 && t < 49.42) type("整球穿过", 1044, 982, 57, mint);
    else if (t >= 49.42) {
      const n = sim[1].count;
      number(two(n) + " / 08", 1041, 980, 86, mint);
      type("连续回击", 1481, 977, 46, paper);
    }
  }
  if (t >= 52.5) compareCounts(t);
}
function compareCounts(t) {
  const f = ramp(52.5, 52.91, t);
  alpha(f, () => {
    const bg = c.createRadialGradient(1253, 490, 10, 1253, 490, 1188);
    bg.addColorStop(0, "#143446");
    bg.addColorStop(1, "#061521");
    rect(0, 0, W, H, bg);
    type("压力测试   /   两种风向都要连过 8 次", 959, 159, 58, paper, "center");
    line(960, 265, 960, 998, "#344f5e", 2);
    for (let i = 0; i < 2; i++) {
      const x = 482 + 956 * i,
        count = D.stress[i];
      const color = i ? mint : coral;
      type(i ? "持续读图" : "照搬另一局的动作", x, 333, 52, paper, "center");
      const v = ramp(52.55, 53.56, t);
      for (let k = 0; k < 256; k++) {
        const x0 = x + ((k % 32) - 15.5) * 22;
        const y = 448 + Math.floor(k / 32) * 30;
        disk(x0, y, 7.4, k < count && k < Math.round(v * 256) ? mint : "#344d5e");
      }
      number(count, x + 10, 852, 158, color, "right", -5);
      number("/ 256", x + 48, 845, 68, paper);
      type("通过对数", x, 958, 37, light, "center");
    }
  });
}
function variable(t) {
  if (t < 60) {
    const s = 0.25 + 0.38 * (t - 56);
    const a = ease(56, 58.73, t);
    const shotA = shot(
      [0, -0.091, 0.246 + 0.079 * a],
      0.702 - 0.189 * a,
      0.206 + 0.485 * a,
      0.299 - 0.134 * a,
    );
    const states = [5, 4].map((n, i) => rally(n, s, shotA, half(i)));
    ends(0.363, 0.306);
    splitLine();
    duo(["按固定频率预测", "边打边估计频率"]);
    for (let i = 0; i < 2; i++) {
      const x = 84 + 960 * i;
      const color = i ? mint : coral;
      type("变频组  ·  双向各 8 次    /    画面为 A 局", x, 184, 34, light);
      number(D.shift[i] + " / 256", x, 981, 79, color);
      type("对通过", x + 496, 980, 46, paper);
    }
    if (s >= 1.304) pulse(...states[0].ball, (s - 1.304) / 0.28, 154, coral);
    if (s >= 1.318)
      pulse(
        ...proj(states[1].rig, states[1].rec.events.find((e) => e.time === 1.318).ball, half(1)),
        (s - 1.318) / 0.23,
        154,
        mint,
      );
  } else {
    const s = 0.73 + 0.59 * u(60, 62.6, t);
    const a = ease(60, 62.62, t);
    const { ball } = rally(
      6,
      s,
      offset([0, -0.117, 0.262 + 0.122 * a], 0.505 - 0.225 * a, 0.34 + 0.914 * a, 0.276 - 0.132 * a, 0.387),
    );
    fadeLeft(1150);
    type("同一布局，风又反了。", 90, 218, 65);
    type("在线估计也会失手。", 90, 318, 65, mint);
    rect(92, 421, 103, 7, amber);
    type("A 局", 92, 599, 65);
    number("8 / 8", 320, 609, 100, mint);
    type("B 局", 92, 762, 65);
    number("2 / 8", 320, 773, 100, coral);
    const p = ramp(62.55, 62.89, t);
    alpha(p, () => type("第三次没过窗，这一对得零分。", 90, 975, 47, paper));
    pulse(...ball, (t - 62.6) / 0.56, 197, coral);
  }
}
function later(t) {
  if (t < 36) chapter(t);
  else if (t < 39.5) breezes(t);
  else if (t < 44) divergence(t);
  else if (t < 52.92) experiment(t);
  else if (t < 56) compareCounts(t);
  else if (t < 64) variable(t);
  else finish(t);
}
function ready(t) {
  const a = ease(63.84, 68, t);
  const cam = offset(
    [0.11 - 0.11 * a, -0.119 + 0.057 * a, 0.423 - 0.154 * a],
    0.185 + 0.448 * a,
    -0.942 + 1.302 * a,
    0.118 + 0.181 * a,
    0.412 * (1 - a),
  );
  rally(0, 0, cam);
  const opacity = 1 - ease(66.9, 67.94, t);
  alpha(opacity, () => {
    fadeLeft(1205);
    const p = ramp(64, 64.47, t);
    alpha(p, () => {
      type("接下来，别眨眼。", 88, 257 + 30 * (1 - p), 65);
      const w = number("24", 71, 605, 335, mint, "left", -19);
      type("次", 112 + w, 594, 107);
      type("连续穿窗回击", 89, 756, 91);
      type("共 25 拍    /    原速    /    一镜到底", 96, 905, 44, light);
    });
  });
  const begin = ease(64.79, 65, t);
  alpha(begin * (1 - ease(67.8, 68, t)), () => {
    const x = 1772,
      y = 143;
    disk(x, y, 69, "#071725d9");
    disk(x, y, 69, "#385164", 4);
    c.beginPath();
    c.arc(x, y, 69, -Math.PI / 2, (1.5 - 2 * (t % 1)) * Math.PI);
    c.strokeStyle = amber;
    c.lineWidth = 6;
    c.stroke();
    number(Math.min(3, Math.ceil(68 - t)), x, y + 27, 78, paper, "center");
  });
}
function endurance(t) {
  const s = Math.min(t - 68, 11.066);
  const a = ease(-0.185, 11.35, s);
  const cam = shot(
    [0, -0.062, 0.269],
    0.633 + 0.038 * Math.sin(a * Math.PI),
    0.36 - 0.776 * a,
    0.299 + 0.081 * Math.sin(a * Math.PI),
  );
  const { count, hits, rig } = rally(0, s, cam);
  ends(0.153, 0.164);
  const hit = hits.at(-1);
  if (hit) {
    const p = (t - 68 - hit.time) / 0.208;
    if (p < 1) pulse(...proj(rig, hit.ball), p, 92, hit.side ? coral : blue);
  }
  const w = number(two(count), 76, 143, 113, mint);
  number("/ 24", 113 + w, 141, 60, paper);
  type("连续回击", 81, 208, 38, light);
  const a1 = hits.length;
  number(two(a1), 1746, 140, 83, paper, "right");
  type("拍", 1766, 135, 52);
  number(s.toFixed(3) + " s", 1836, 204, 42, light, "right");
  rect(79, 909, 15, 15, mint, 7);
  type("原速   × 1", 111, 931, 37);
  type("双拍穿窗    /    压力 A", 1842, 931, 35, paper, "right");
  for (let i = 0; i < 24; i++) {
    const x = 81 + i * 73.5;
    let h = 15;
    if (i === count - 1) h += 19 * (1 - ramp(0, 0.22, t - 68 - hit.time));
    rect(x, 1002 - h, 63, h, i < count ? (i === count - 1 ? amber : mint) : "#3b5669", 3);
  }
}
function chart(t) {
  // Each row follows one cohort through three thresholds in the same long runs.
  const gradient = c.createRadialGradient(1415, 617, 16, 1415, 617, 1326);
  gradient.addColorStop(0, "#153b4b");
  gradient.addColorStop(1, "#071725");
  rect(0, 0, W, H, gradient);
  type("能一直打下去吗？", 92, 176, 86, paper);
  type("新布局，每组 128 对。两种风向都达标才算通过。", 95, 264, 43, light);
  const X = [571, 1013, 1455];
  const colors = [mint, amber];
  const t1 = t - 80;
  for (let j = 0; j < 2; j++) {
    const y = 618 + j * 238;
    type(j ? "变频组" : "压力组", 96, y, 65, colors[j]);
    type(j ? "另加视觉干扰" : "频率浮动 ±10%", 98, y + 65, 36, light);
  }
  line(94, 454, 1817, 454, "#537788", 2);
  X.forEach((x, i) => {
    const p = ramp(i * 0.446, i * 0.446 + 0.527, t1);
    alpha(p, () => {
      type([8, 24, 64][i] + " 次回击", x, 405 + 16 * (1 - p), 50);
      for (let j = 0; j < 2; j++) {
        const y = 618 + j * 238;
        number(D.long[j][i], x - 5, y + 13, 118, colors[j], "left", -3);
        type("对", x + 219, y + 5, 42, light);
        rect(x, y + 57, 331, 12, "#324f64", 5);
        rect(x, y + 57, (331 * p * D.long[j][i]) / 128, 12, colors[j], 5);
      }
    });
  });
}
function close(t) {
  const a = ease(85.45, 88, t);
  const sec = 0.235 + 0.096 * a;
  rally(1, sec, offset([0, -0.103, 0.321], 0.256 - 0.076 * a, -0.78 - 0.48 * a, 0.21 - 0.15 * a, 0.4));
  fadeLeft(1241);
  gradient(0, 0, 0, H, [0, "#07152066"], [0.24, "#07152000"], [0.75, "#07152000"], [1, "#05121ee0"]);
  brand(112, 131, 1.08);
  const p = ramp(85.5, 85.98, t);
  alpha(p, () => {
    type("每一拍，", 107, 458 + 34 * (1 - p), 125, paper);
    type("都要重新判断。", 110, 628 + 30 * (1 - p), 111, mint, "left", sans, 700, -3);
    rect(113, 721, 102, 7, amber);
    type("ROBOT SHIFT    /    双臂实验室", 114, 840, 41);
    type("MuJoCo   物理仿真", 113, 984, 31, light, "left", sans, 500);
  });
  alpha(ease(87.52, 88, t), () => rect(0, 0, W, H, "#061520"));
}
function finish(t) {
  if (t < 68) ready(t);
  else if (t < 80) endurance(t);
  else if (t < 85.5) chart(t);
  else close(t);
}
