import { unpack } from "./world.js";
import { at, Stage, titles } from "./stage.js";
import { info, modes, fmt, details, renderScores } from "./notes.js";
import { plot } from "./plot.js";

const $ = (id) => document.getElementById(id);
const put = (id, s) => {
  if ($(id).textContent !== s) $(id).textContent = s;
};
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));
const buttons = (id) => Array.from($(id).querySelectorAll("[data-key]"));
const pressed = (id, key) =>
  buttons(id).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.key === key)));
function bind(id, fn) {
  buttons(id).forEach((b) => b.addEventListener("click", () => fn(b.dataset.key)));
}
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const state = {
  task: "weigh",
  level: "standard",
  twin: "A",
  mode: "reference",
  parallel: false,
  focus: 0,
  angle: "auto",
};
let stage,
  data,
  recs = [],
  time = 0,
  duration = 4.3,
  jump = 0,
  playing = false,
  previous = 0,
  dirty = true,
  moveChart;
const selected = () => recs[state.focus];
const replayTag = (r) => (r.flip ? "B" : "A") + " · " + modes[r.mode];
const altMode = () =>
  state.level === "custom"
    ? "custom"
    : state.task === "beam" && state.mode !== "masked"
      ? "braking"
      : "masked";

function updateSelection() {
  const { task, level, twin, mode, parallel, focus } = state;
  const story = info[task],
    beam = task === "beam",
    rec = selected(),
    r = rec.score;
  put("title", titles[task]);
  put("topic", story.tag);
  put("taskbrief", story.brief);
  const personal = level === "custom";
  if (data.custom)
    $("level").querySelector('[value="custom"]').textContent = data.custom.stress
      ? "我的压力测试"
      : "我的常规测试";
  for (const option of $("level").options) {
    option.hidden = option.disabled =
      option.value === "custom"
        ? data.custom?.task !== task
        : !beam && ["fail", "limit"].includes(option.value);
  }
  $("level").value = level;
  $("twin").querySelector('[data-key="B"]').textContent = story.twin + " B";
  $("modes").querySelector('[data-key="braking"]').hidden = !beam || personal;
  $("modes").querySelector('[data-key="masked"]').hidden = personal;
  $("modes").querySelector('[data-key="custom"]').hidden = !personal;
  for (const [k, v] of Object.entries({ tasks: task, twin, modes: mode, angles: state.angle }))
    pressed(k, v);
  $("compare").setAttribute("aria-pressed", parallel);
  put(
    "compare-text",
    parallel
      ? "收起策略对照"
      : personal
        ? "与原版并排对照"
        : altMode() === "braking"
          ? "原版与急刹版对比"
          : "原版与关闭反馈对比",
  );
  put("seed", "SEED " + r.seed);
  const swap =
    task === "weigh" ? "交换两箱的重量。" : task === "beam" ? "反转推球方向。" : "切换闸门的传动比。";
  let text =
    twin === "both"
      ? "两侧只" + swap + "点击画面上的标签，查看对应一局的读数。"
      : r.masked
        ? story.masked
        : r.mode === "braking"
          ? story.braking
          : story.rule;
  if (parallel) {
    text =
      altMode() === "braking" ? "同一推力，左侧是原版，右侧是急刹版。点击画面标签切换读数。" : story.masked;
  }
  if (personal)
    text =
      "本地策略 " +
      data.custom.policy +
      "。" +
      (parallel ? "左侧是原版，右侧是自写策略。" : "可切换 A、B 查看不同条件。") +
      "这些回放不计入下方成绩。";
  put("explain", text);
  put("focus", recs.length > 1 ? replayTag(r) + "读数" : "传感器与状态");
  $("badges")
    .querySelectorAll("button")
    .forEach((b, i) => b.setAttribute("aria-pressed", i === focus));
  for (let k of [0, 1]) {
    put("meas" + k, story.labels[k]);
    put("unit" + k, story.unit);
  }
  jump = Math.min(story.event(r), r.seconds);
  put("jump", story.jump + " ↗");
  $("mark").style.left = (100 * jump) / duration + "%";
  moveChart = plot($("chart"), rec, duration);
  let cmd = r.mode === "braking" ? "python braking.py " : "python run.py " + task + " ";
  cmd += r.seed + (r.stress ? " --stress" : "") + (r.flip ? " --flip" : "") + (r.masked ? " --masked" : "");
  if (personal)
    cmd =
      "python replay_case.py " +
      task +
      " " +
      r.seed +
      (r.stress ? " --stress" : "") +
      " --policy " +
      data.custom.policy;
  put("command", cmd);
  dirty = true;
}

function change(fresh = false, start = 0) {
  const { task, level, twin, mode, parallel } = state;
  const replay = !fresh && time >= duration - 0.0001;
  const pairs = parallel
    ? [
        [twin, "reference"],
        [twin, altMode()],
      ]
    : twin === "both"
      ? [
          ["A", mode],
          ["B", mode],
        ]
      : [[twin, mode]];
  const keys = pairs.map(([a, b]) => [task, level, a, b].join("/"));
  recs = keys.map((k) => data.clips[k]);
  if (recs.some((x) => !x)) throw new Error("Clip missing " + keys.join());
  stage.select(keys);
  duration = Math.max(...recs.map((rec) => rec.score.seconds));
  $("time").max = duration;
  put("end", fmt(duration, 2));
  const badges = $("badges");
  badges.replaceChildren();
  badges.style.gridTemplateColumns = "repeat(" + keys.length + ",1fr)";
  $("viewport").classList.toggle("dual", keys.length > 1);
  recs.forEach((rec, i) => {
    const pane = document.createElement("div");
    pane.className = "pane";
    const button = document.createElement("button");
    button.title = "查看本局的传感器读数";
    button.append(document.createElement("i"), replayTag(rec.score));
    button.onclick = () => {
      state.focus = i;
      updateSelection();
    };
    const tag = document.createElement("span");
    tag.className = "flag";
    tag.id = "tag" + i;
    pane.append(button, tag);
    badges.append(pane);
  });
  state.focus = parallel ? 1 : 0;
  updateSelection();
  if (fresh) {
    time = start;
    setAngle("auto");
    setPlay(!reduced);
  } else {
    time = replay ? 0 : Math.min(time, duration);
    if (replay) setPlay(!reduced);
    else if (time >= duration) setPlay(false);
  }
  resize();
}
function setAngle(kind) {
  state.angle = kind;
  pressed("angles", kind);
  stage.orbit = { yaw: 0, pitch: 0, zoom: 1 };
  dirty = true;
}
function setPlay(value) {
  playing = value;
  if (value && time >= duration - 0.0001) time = 0;
  previous = performance.now();
  $("play").setAttribute("aria-label", value ? "暂停" : "播放");
  $("play").title = value ? "暂停" : "播放";
  $("play")
    .querySelector("path")
    .setAttribute("d", value ? "M3 2h3v12H3zM10 2h3v12h-3z" : "M3 2l11 6-11 6z");
  dirty = true;
}
function seek(t) {
  setPlay(false);
  time = clamp(t, 0, duration);
  dirty = true;
}
function resize() {
  const box = $("viewport").getBoundingClientRect();
  const px = Math.min(1.9, window.devicePixelRatio || 1);
  stage.resize(box.width * px, box.height * px);
  dirty = true;
}
function redraw() {
  const closePair =
    state.angle === "auto" &&
    state.task === "beam" &&
    recs.length === 2 &&
    (state.level === "fail" || state.level === "limit");
  const detail = (r, i, aspect) => {
    const s = clamp((time - 0.48) / 0.94, 0, 1);
    const t = s * s * (3 - 2 * s),
      side = Math.sign(r.target[0]);
    return {
      target: [side * t * 0.11, r.target[1], 0.16 - t * 0.032],
      pitch: 0.46,
      yaw: 0.05,
      span: Math.max(0.48 - 0.134 * t, (0.76 - 0.35 * t) / aspect),
    };
  };
  stage.render(time, state.angle, closePair ? detail : null);
  $("time").value = time;
  $("fill").style.width = (100 * time) / duration + "%";
  put("now", fmt(time, 2));
  recs.forEach((rec, i) => {
    const s = at(rec, time);
    put("tag" + i, s.phase);
    const tag = $("tag" + i);
    const kind = s.ended ? (s.pass ? " win" : " loss") : s.hit || s.state === "brake" ? " hit" : "";
    if (tag.className !== "flag" + kind) tag.className = "flag" + kind;
    if (state.focus === i) {
      for (let k of [0, 1]) put("val" + k, fmt(s.v[k], rec.task === "weigh" ? 2 : 1));
      moveChart(s);
      put("readout", details(rec, time, s));
    }
  });
}
function tick(now) {
  if (playing) {
    time = Math.min(duration, time + clamp((now - previous) * 0.001, 0, 0.15) * Number($("speed").value));
    if (time >= duration) setPlay(false);
    dirty = true;
  }
  previous = now;
  if (dirty) {
    redraw();
    dirty = false;
  }
  requestAnimationFrame(tick);
}
function openTask(task, level = "standard") {
  const counter = level === "fail" || level === "limit";
  Object.assign(state, {
    task,
    level,
    twin: level === "custom" ? data.custom.twin : counter ? "B" : "A",
    mode: level === "custom" ? "custom" : counter ? "braking" : "reference",
    parallel: counter || level === "custom",
  });
  change(true, counter ? 1.45 : 0);
}
function rescue() {
  openTask("beam", "fail");
  $("speed").value = ".5";
}
function configure() {
  bind("tasks", (task) => openTask(task));
  bind("angles", setAngle);
  bind("twin", (key) => {
    state.twin = key;
    if (key === "both") state.parallel = false;
    change();
  });
  bind("modes", (key) => {
    state.mode = key;
    state.parallel = false;
    change();
  });
  $("compare").onclick = () => {
    if (state.parallel) {
      state.mode = selected().score.mode;
    } else if (state.twin === "both") {
      state.twin = selected().score.flip ? "B" : "A";
    }
    state.parallel = !state.parallel;
    if (state.parallel) state.mode = altMode();
    change();
  };
  $("level").onchange = (e) => openTask(state.task, e.target.value);
  $("rescue").onclick = rescue;
  $("play").onclick = () => setPlay(!playing);
  $("restart").onclick = () => {
    time = 0;
    setPlay(true);
  };
  $("jump").onclick = () => seek(jump);
  $("time").oninput = (e) => seek(Number(e.target.value));
  $("chart").onclick = (e) => {
    const b = $("chart").getBoundingClientRect();
    const x = (312 * (e.clientX - b.left)) / b.width;
    seek(Math.min(selected().score.seconds, ((x - 8) / 296) * duration));
  };
  $("reset").onclick = () => setAngle(state.angle);
  const canvas = $("screen");
  let drag;
  canvas.ondblclick = () => setAngle(state.angle);
  canvas.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, ...stage.orbit };
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    stage.orbit.yaw = drag.yaw - (e.clientX - drag.x) * 0.007;
    stage.orbit.pitch = clamp(drag.pitch + (e.clientY - drag.y) * 0.006, -1.48, 1.45);
    dirty = true;
  });
  canvas.addEventListener("lostpointercapture", () => (drag = null));
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      stage.orbit.zoom = clamp(stage.orbit.zoom * Math.exp(e.deltaY * 0.0012), 0.42, 2.1);
      dirty = true;
    },
    { passive: false },
  );
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    setPlay(false);
    failure();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    $("loading").hidden = true;
    dirty = true;
  });
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.metaKey || e.ctrlKey || e.target.closest("input,select,button,summary,a")) return;
    if (e.key === " ") {
      e.preventDefault();
      setPlay(!playing);
    }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      seek(time + (e.key === "ArrowLeft" ? -0.1 : 0.1));
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) setPlay(false);
  });
  new ResizeObserver(resize).observe($("viewport"));
}
function failure() {
  $("loading").hidden = false;
  $("loading").innerHTML =
    '<b>无法加载三维画面</b>请使用支持 WebGL 2 和 gzip 解压的新版浏览器。<a href="demo.mp4">打开同目录下的视频演示</a>';
}
async function main() {
  data = await unpack($("archive").textContent.trim());
  $("archive").remove();
  renderScores(data, $);
  stage = new Stage($("screen"), data);
  configure();
  if (location.hash === "#rescue") rescue();
  else if (data.custom) openTask(data.custom.task, "custom");
  else openTask("weigh");
  redraw();
  $("loading").hidden = true;
  document.body.dataset.ready = "true";
  previous = performance.now();
  requestAnimationFrame(tick);
}
main().catch((e) => {
  console.error(e);
  failure();
});
