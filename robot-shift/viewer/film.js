import { unpack } from "./world.js";
import { Stage, at } from "./stage.js";

const W = 1280,
  H = 720,
  TOP = 86,
  BODY = 526;
const hero = document.getElementById("render"),
  out = document.getElementById("film");
out.width = W;
out.height = H;
const c = out.getContext("2d"),
  ink = "#092135",
  lime = "#6ef1c7",
  orange = "#ffb159",
  white = "#f7fafb",
  soft = "#abbfce";
let stage, data;
const ease = (x) => {
  x = Math.max(0, Math.min(1, x));
  return x * x * (3 - 2 * x);
};
const fade = (a, b, t) => a + (b - a) * ease(t);
const fixed = (n, d = 1) => n.toFixed(d).replace(/^-0\.0$/, "0.0");
const mm = (n) => fixed(Math.abs(n));
function write(text, x, y, size, color = white, bold = 600, align = "left", mono = false) {
  c.font =
    bold + " " + size + "px " + (mono ? '"Liberation Mono",monospace' : '"Noto Sans CJK SC", sans-serif');
  c.fillStyle = color;
  c.textAlign = align;
  c.textBaseline = "middle";
  c.fillText(text, x, y);
}
function rect(x, y, w, h, color, r = 0) {
  c.fillStyle = color;
  c.beginPath();
  c.roundRect(x, y, w, h, r);
  c.fill();
}
function pill(text, x, y, color) {
  c.font = 'bold 19px "Noto Sans CJK SC",sans-serif';
  const w = c.measureText(text).width + 32;
  rect(x, y, w, 39, "rgba(5,25,43,.89)", 7);
  write(text, x + 16, y + 18, 19, color);
}
function mapTime(t, points) {
  for (let i = 1; i < points.length; i++) {
    const [a, x] = points[i - 1],
      [b, y] = points[i];
    if (t <= b) return x + ((y - x) * (t - a)) / (b - a);
  }
  return points.at(-1)[1];
}
const chapters = [
  {
    length: 5.8,
    number: "01",
    title: "盲盒称重",
    caption: "两箱外观相同。把较重的放进绿框，另一箱放回原处。",
    keys: ["weigh/standard/A/reference", "weigh/standard/B/reference"],
    labels: ["A    原始装箱", "B    交换重量"],
    time: [
      [0, 0],
      [1.77, 1.77],
      [2.42, 1.82],
      [4.9, 4.3],
    ],
    aim: (t, i) => ({
      target: [0, -0.052, fade(0.16, 0.075, t / 1.66)],
      yaw: fade(0.25, 0.62, t / 1.55),
      pitch: fade(0.48, 0.69, t / 1.83),
      span: fade(0.665, 0.403, t / 1.8),
    }),
  },
  {
    length: 5.0,
    number: "02",
    title: "弹簧闸门",
    caption: "右手按下按钮，左手推箱过闸。两手松开后，闸门要复位。",
    keys: ["gate/stress/A/reference"],
    labels: ["A    按闸顶高度调整行程"],
    time: [
      [0, 0],
      [1.58, 1.58],
      [3.05, 2.5],
      [4.6, 4.05],
    ],
    aim: (t) => ({
      target: [-0.004, -0.083, fade(0.102, 0.064, t / 1.1)],
      yaw: fade(0.35, -0.12, t / 4.05),
      pitch: 0.725,
      span: fade(0.41, 0.318, t / 1.45) + 0.068 * ease((t - 2.9) / 1.05),
    }),
  },
  {
    length: 3.3,
    number: "02",
    title: "固定行程的两种失误",
    caption: "同样请求下压 58 毫米，闸门的反应却不同。",
    keys: ["gate/stress/A/masked", "gate/stress/B/masked"],
    labels: ["A    低传动比", "B    高传动比"],
    time: [
      [0, 0.24],
      [2.42, 2],
    ],
    aim: (t) => ({ target: [0, -0.078, 0.071], yaw: 0.25, pitch: 0.756, span: 0.419 }),
  },
  {
    length: 6.0,
    number: "03",
    title: "跷跷板稳球",
    caption: "只能压两端的绿垫。球突然向右滚动时，把它带回目标带。",
    keys: ["beam/stress/B/reference"],
    labels: ["B    球位读数延迟 50 毫秒"],
    time: [
      [0, 0],
      [2.8, 2.8],
      [3.7, 3.24],
      [5.71, 5.25],
    ],
    aim: (t, i, rec) => ({
      target: [0.028 * ease((t - 1.3) / 1.3), rec.target[1], 0.142],
      yaw: fade(0.19, -0.04, t / 3.5),
      pitch: fade(0.52, 0.365, t / 3.1),
      span: fade(0.39, 0.28, t / 2.9),
    }),
  },
  {
    length: 6.3,
    number: "03",
    title: "同一次冲击，两种结果",
    caption: "目标靠近右端。新版先留出 7 毫米，再根据滚动速度急刹。",
    keys: ["beam/fail/B/reference", "beam/fail/B/braking"],
    labels: ["原版    常规纠偏", "新版    留出距离并急刹"],
    time: [
      [0, 1.61],
      [0.95, 2.56],
      [2.85, 3.18],
      [4.92, 5.25],
    ],
    aim: (t, i, rec) => ({ target: [0.109, rec.target[1], 0.122], yaw: 0.04, pitch: 0.4, span: 0.365 }),
  },
];

function readout(chap, rec, t, x, w, i) {
  const s = at(rec, t),
    v = s.v,
    r = rec.score,
    finished = s.ended;
  const status = finished ? (s.pass ? lime : "#ff9675") : s.state === "brake" ? orange : white;
  const clock = Math.min(t, r.seconds).toFixed(2) + " s";
  const head = chap.labels[i];
  pill(head, x + 23, TOP + 19, white);
  write(s.phase, x + 28, 646, 26, status, 700);
  write(clock, x + w - 27, 648, 22, soft, 600, "right", true);
  let line;
  if (rec.task === "weigh") {
    const forces = t < 1.83 ? v : r.loads_N;
    line =
      (t < 1.83 ? "即时载荷" : "称重读数") +
      "    左 " +
      fixed(forces[0], 2) +
      " N       右 " +
      fixed(forces[1], 2) +
      " N";
  } else if (rec.task === "gate") {
    line = "按钮行程  " + mm(v[2]) + " mm       闸顶高度  " + fixed(v[1]) + " mm";
    if (w > 800) line += "        滑道高度  20 mm        过闸时允许范围  4–20 mm";
  } else {
    line = "偏离中心  " + mm(v[1]) + " mm        板面倾角  " + fixed(v[3]) + "°";
    if (w > 800) line += "        目标范围  ±12 mm        结束前连续稳定  0.50 s";
    if (!finished && t >= r.kick_s && t < r.kick_s + 0.4) {
      pill("向右推 60 ms  →", x + 23, TOP + BODY - 57, orange);
    }
    if (chap === chapters[4] && finished)
      line = s.pass ? "重新稳住    用时 " + fixed(r.settled_s, 2) + " 秒" : "球碰到右端挡，本局在这里终止";
  }
  write(line, x + 28, 685, 20, soft, 500);
  const progress = Math.min(1, t / r.seconds);
  rect(x, TOP + BODY, w, 4, "#3d5465");
  rect(x, TOP + BODY, Math.max(0.1, progress * w), 4, finished && !s.pass ? "#ff8268" : lime);
}
window.filmInit = async (encoded) => {
  data = await unpack(encoded);
  stage = new Stage(hero, data, true);
  stage.resize(W, BODY);
  return chapters.map((c) => c.length);
};
window.filmFrame = ({ index, local }) => {
  const chap = chapters[index],
    t = mapTime(local, chap.time);
  stage.select(chap.keys);
  stage.render(t, "auto", (r, i) => chap.aim(t, i, r));
  rect(0, 0, W, H, ink);
  c.drawImage(hero, 0, TOP);
  rect(27, 22, 59, 43, lime, 7);
  write(chap.number, 56, 45, 27, ink, 700, "center", true);
  write(chap.title, 105, 40, 33, white, 700);
  write(chap.caption, W - 28, 41, 22, "#d1e1ea", 500, "right");
  const w = W / chap.keys.length;
  chap.keys.forEach((key, i) => readout(chap, data.clips[key], t, i * w, w, i));
  if (chap.keys.length > 1) rect(w - 2, TOP, 4, H - TOP, ink);
  // A small, legible ID survives when shared out of context.
  const tag = "ROBOT SHIFT   /   MuJoCo";
  rect(W - 279, TOP + BODY - 40, 258, 29, "rgba(6,27,46,.72)", 5);
  write(tag, W - 34, TOP + BODY - 24, 16, "#e0eaf0", 500, "right", true);
  return out.toDataURL("image/jpeg", 0.966).split(",")[1];
};
