// This is the conservative geometry of the recorded step, not a video frame.
// Points store step start (ms), lengths (µm) and the limiting side.
const dialog = $("#section"),
  step = $("#step"),
  bars = $("#attempts");
let activeCase, wind, current;
function openSection(group) {
  activeCase = group.list[group.i];
  const label = names[group.mode][0] + "组 · " + goal + " 次 · 第 " + (group.i + 1) + " 对";
  $("#who").textContent = label;
  const { a, b } = activeCase;
  const failure = [a, b].findIndex((r) => r[2] !== "pass");
  setWind(failure < 0 ? Number(b[1] < a[1]) : failure, true);
  dialog.showModal();
  dialog.scrollTop = 0;
}
function pointsOf(w) {
  return (w ? activeCase.b : activeCase.a)[4];
}
function narrowest() {
  const trace = pointsOf(wind);
  return trace.reduce((best, p, k) => (p[1] < trace[best][1] ? k : best), 0);
}
function setWind(j, open = false) {
  wind = j;
  const row = wind ? activeCase.b : activeCase.a;
  const trace = row[4];
  for (const b of $$("[data-wind]")) b.setAttribute("aria-pressed", Number(b.dataset.wind) === j);
  $("#dimensions").textContent = row[3].map((x) => x / 500).join(" × ") + " mm";
  const text = {
    pass: "完成全部回击。",
    window: "最后一次尝试未通过窗框判定。",
    rim: "最后一次穿窗后擦到拍边。",
  };
  $("#result").textContent = "AB"[wind] + " 局 · 回击 " + row[0] + " / " + goal + "　" + text[row[2]];
  step.max = trace.length;
  step.disabled = trace.length === 1;
  displayAttempt(open ? narrowest() : Math.min(current, trace.length - 1));
}
function diagram(row, point) {
  const [w, h] = row[3].map((u) => u / 1000);
  const [, gap, oy, oz, r, ry, rz, side] = point;
  const y = oy / 1000,
    z = -oz / 1000,
    a = ry / 1000,
    b = rz / 1000;
  // Fixed millimetre scale for the specified aperture. For the rare early
  // rejection, zoom out a little to keep the outside part of the ball visible.
  const size = Math.max(87, Math.abs(y) + a + 8, Math.abs(z) + b + 8);
  const wall = [
    [-w, z],
    [w, z],
    [y, h],
    [y, -h],
  ][side];
  const ball = [
    [y - a, z],
    [y + a, z],
    [y, z + b],
    [y, z - b],
  ][side];
  const bound = +limit.value;
  const hue = gap <= 0 ? "#ff9382" : gap < bound * 1000 ? "#ffbd76" : "#76f1c3";
  const target =
    bound > 0
      ? `<rect x="${bound - w}" y="${bound - h}" width="${2 * (w - bound)}" height="${2 * (h - bound)}" stroke="#ffb16c" stroke-width="0.7" stroke-dasharray="3 3" fill="none"/>`
      : "";
  const reference = $("#screen");
  reference.setAttribute("viewBox", [-size, -size, size * 2, size * 2].join(" "));
  reference.innerHTML = `
 <defs>
 <pattern id="ticks" patternUnits="userSpaceOnUse" width="10" height="10"><path d="M0 10V0H10" stroke="#1c4253" stroke-width=".65" fill="none"/></pattern>
 <radialGradient id="orange" cx=".31" cy=".31" r=".76"><stop offset="0" stop-color="#ffd3a1"/><stop offset=".45" stop-color="#ffa855"/><stop offset="1" stop-color="#ee6a29"/></radialGradient>
 </defs>
 <rect x="${-w}" y="${-h}" width="${2 * w}" height="${2 * h}" fill="#091e29" stroke="#327972" stroke-width="5"/>
 <rect x="${-w}" y="${-h}" width="${2 * w}" height="${2 * h}" fill="url(#ticks)" stroke="#8beac9" stroke-width="1"/>
 <path d="M-3 0H3 M0 -3V3" stroke="#97b3bc" stroke-width=".65"/>
 ${target}
 <circle cx="${y}" cy="${z}" r="${r / 1000}" fill="url(#orange)" stroke="#ffb76f" stroke-width=".5"/>
 <rect x="${y - a}" y="${z - b}" width="${a * 2}" height="${b * 2}" fill="none" stroke="#fffbef" stroke-dasharray="2 1.8" stroke-width=".74"/>
 <path d="M${wall.join(" ")} L${ball.join(" ")}" stroke="${hue}" stroke-width="1.2"/>
 <circle cx="${wall[0]}" cy="${wall[1]}" r="4.2" stroke="${hue}" fill="none" stroke-width=".65"/>
 <circle cx="${wall[0]}" cy="${wall[1]}" r="1.8" fill="${hue}"/>
 <circle cx="${ball[0]}" cy="${ball[1]}" r="1" fill="white"/>
 `;
}
function graph(trace) {
  const w = 640 / trace.length,
    bar = Math.min(35, 0.68 * w);
  const low = Math.min(-2, ...trace.map((p) => Math.floor(p[1] / 1000) - 1));
  const high = Math.max(24, ...trace.map((p) => Math.ceil(p[1] / 1000) + 2));
  const Y = (v) => 100 - ((v - low) * 94) / (high - low);
  const zero = Y(0),
    target = Y(+limit.value);
  let el = `<path d="M0 ${zero}H640" stroke="#658288" stroke-width="1" fill="none"/>`;
  trace.forEach((entry, k) => {
    const mm = entry[1] / 1000;
    const x = w * (k + 0.5),
      y = Y(mm);
    const selected = k === current;
    const c = mm <= 0 ? "#ff9382" : mm < +limit.value ? "#ffbc74" : "#76f1c3";
    const length = Math.max(1.2, Math.abs(y - zero));
    const py = mm >= 0 ? zero - length : zero;
    if (selected)
      el += `<rect x="${x - bar / 2 - 1.5}" y="0" width="${bar + 3}" height="104" rx="2" fill="#375669"/>`;
    el += `<rect x="${x - bar / 2}" y="${py}" width="${bar}" height="${length}" rx="1" fill="${c}" opacity="${selected ? 1 : 0.67}"/>`;
    if (selected)
      el += `<path d="M${x - bar / 2 - 1} 2H${x + bar / 2 + 1}" stroke="white" stroke-width="3"/>`;
  });
  if (+limit.value > 0)
    el += `<path d="M0 ${target}H640" stroke="#ffc481" stroke-dasharray="4 4" fill="none" stroke-width="1.3" vector-effect="non-scaling-stroke"/>`;
  bars.innerHTML = el;
}
function displayAttempt(index) {
  const row = wind ? activeCase.b : activeCase.a,
    trace = row[4];
  current = Math.max(0, Math.min(trace.length - 1, index));
  const point = trace[current],
    [time, um, , , , , , side] = point;
  step.value = current + 1;
  step.setAttribute("aria-valuetext", `第 ${current + 1} 次，共 ${trace.length} 次尝试`);
  $("#index").textContent = `第 ${current + 1} / ${trace.length} 次尝试`;
  const sideName = ["左边", "右边", "下边", "上边"][side];
  const rejected = current === trace.length - 1 && row[2] === "window";
  const className = rejected ? "fail" : um < +limit.value * 1000 ? "thin" : "good";
  $("#um").innerHTML = fmt(um) + "<small> mm</small>";
  $("#um").dataset.state = className;
  $("#ms").textContent = fmt(time) + "–" + fmt(time + 2) + " s";
  $("#edge").textContent =
    sideName + " · " + (rejected ? "未通过" : className === "thin" ? "过窗，余量不足" : "达到要求");
  $("#prev").disabled = current === 0;
  $("#next").disabled = current === trace.length - 1;
  $("#target").textContent = "门槛 " + limit.value + " mm";
  diagram(row, point);
  graph(trace);
}
$(".close", dialog).addEventListener("click", () => dialog.close());
for (const b of $$("[data-wind]")) b.addEventListener("click", () => setWind(Number(b.dataset.wind)));
$("#prev").addEventListener("click", () => displayAttempt(current - 1));
$("#next").addEventListener("click", () => displayAttempt(current + 1));
$("#minimum").addEventListener("click", () => displayAttempt(narrowest()));
step.addEventListener("input", () => displayAttempt(+step.value - 1));
dialog.addEventListener("keydown", (event) => {
  if (event.target === step || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    event.preventDefault();
    displayAttempt(current + (event.key === "ArrowLeft" ? -1 : 1));
  }
});
function selectBar(e) {
  const { width, left } = bars.getBoundingClientRect();
  displayAttempt(Math.floor((pointsOf(wind).length * (e.clientX - left)) / width));
}
bars.addEventListener("pointerdown", (e) => {
  if (e.button !== 0) return;
  bars.setPointerCapture(e.pointerId);
  selectBar(e);
});
bars.addEventListener("pointermove", (e) => {
  if (bars.hasPointerCapture(e.pointerId)) selectBar(e);
});
