export const $ = (id) => document.getElementById(id);
export const toggle = (id, value) => $(id).setAttribute("aria-pressed", String(value));
export const on = (id) => $(id).getAttribute("aria-pressed") === "true";
export const txt = (id, text) => {
  text = String(text);
  if ($(id).textContent !== text) $(id).textContent = text;
};
export const f2 = (v) => v.toFixed(2);
export function watch(stage, settings) {
  const { clips, show, select, points } = settings;
  let index = 0,
    now = 0,
    playing = false,
    last = 0,
    idle = 0,
    ticks = [],
    duration = 0,
    ready = false;
  const canvas = $("world"),
    seek = $("scrub"),
    list = $("clip");
  const paint = () => {
    if (!ready) return;
    const rec = clips[index];
    txt("clock", f2(now));
    seek.value = now;
    $("line").firstElementChild.style.width = (100 * now) / duration + "%";
    for (const tick of ticks) tick.classList.toggle("on", now >= tick.t);
    show(rec, now, index);
  };
  function size() {
    const b = canvas.getBoundingClientRect(),
      ratio = Math.min(2, window.devicePixelRatio || 1);
    stage.resize(
      Math.max(2, Math.round((b.width * ratio) / 2) * 2),
      Math.max(2, Math.round((b.height * ratio) / 2) * 2),
    );
    paint();
  }
  function run(p) {
    if (p && now >= duration - 0.0001) now = 0;
    playing = p;
    idle = 0;
    last = performance.now();
    $("play").innerHTML =
      '<svg viewBox="0 0 24 24">' +
      (p ? '<path d="M5 4h5v16H5zm9 0h5v16h-5z"/>' : '<path d="M6 4.5v15L20 12Z"/>') +
      "</svg>";
    $("play").setAttribute("aria-label", p ? "暂停" : "播放");
  }
  function jump(t) {
    run(false);
    now = Math.max(0, Math.min(duration, t));
    paint();
  }
  function activate(i, play = true) {
    ready = false;
    index = i;
    now = 0;
    list.value = String(i);
    const rec = clips[i];
    now = settings.start?.(rec) ?? 0;
    duration = rec.score.seconds;
    txt("duration", f2(duration));
    seek.max = duration;
    ticks.forEach((e) => e.remove());
    ticks = [];
    for (let t of points(rec)) {
      const node = document.createElement("b");
      node.t = t;
      node.style.left = (t / duration) * 100 + "%";
      $("line").appendChild(node);
      ticks.push(node);
    }
    select(rec, i);
    ready = true;
    size();
    run(play);
  }
  function step(delta) {
    const ts = ticks.map((o) => o.t);
    const to = delta < 0 ? [...ts].reverse().find((t) => t < now - 0.003) : ts.find((t) => t > now + 0.003);
    jump(to ?? (delta < 0 ? 0 : duration));
  }
  clips.forEach((c, i) => list.add(new Option(c.title, i)));
  list.onchange = () => activate(+list.value, true);
  seek.oninput = () => jump(+seek.value);
  $("play").onclick = () => run(!playing);
  $("reset").onclick = () => jump(0);
  $("prev").onclick = () => step(-1);
  $("next").onclick = () => step(1);
  for (const b of document.querySelectorAll("[data-angle]")) {
    b.onclick = () => {
      for (const other of document.querySelectorAll("[data-angle]"))
        other.setAttribute("aria-pressed", String(other === b));
      stage.mode = b.dataset.angle;
      stage.home();
      paint();
    };
  }
  for (const b of document.querySelectorAll(".toggles button"))
    b.onclick = () => {
      toggle(b.id, !on(b.id));
      paint();
    };
  for (const [button, dlg] of [
    ["help", "guide"],
    ["license", "credits"],
  ]) {
    $(button).onclick = () => {
      run(false);
      $(dlg).showModal();
    };
    $(dlg).querySelector(".close").onclick = () => $(dlg).close();
  }
  document.addEventListener("keydown", (e) => {
    if (
      e.ctrlKey ||
      e.metaKey ||
      e.altKey ||
      document.querySelector("dialog[open]") ||
      e.target.tagName === "SELECT"
    )
      return;
    if (e.code === "Space" && e.target.tagName !== "BUTTON") {
      e.preventDefault();
      run(!playing);
    }
    if (["ArrowLeft", "ArrowRight"].includes(e.code)) {
      e.preventDefault();
      jump(now + (e.code === "ArrowLeft" ? -1 : 1) * (e.shiftKey ? 0.1 : 0.01));
    }
  });
  let start = null;
  canvas.onpointerdown = (e) => {
    start = { x: e.clientX, y: e.clientY, ...stage.orbit };
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (!start) return;
    stage.orbit.yaw = start.yaw - (e.clientX - start.x) * 0.006;
    stage.orbit.pitch = start.pitch + (e.clientY - start.y) * 0.005;
    paint();
  };
  canvas.onpointercancel =
    canvas.onlostpointercapture =
    canvas.onpointerup =
      () => {
        start = null;
      };
  canvas.ondblclick = () => {
    stage.home();
    paint();
  };
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      stage.orbit.zoom = Math.min(2, Math.max(0.49, stage.orbit.zoom * Math.exp(e.deltaY * 0.001)));
      paint();
    },
    { passive: false },
  );
  new ResizeObserver(size).observe(canvas);
  const loop = (stamp) => {
    if (playing && !document.hidden) {
      const dt = Math.min(0.1, Math.max(0, (stamp - last) / 1000));
      if (now >= duration) {
        idle += dt;
        if (!on("loop")) run(false);
        else if (idle > 0.8) {
          now = settings.start?.(clips[index]) ?? 0;
          idle = 0;
          paint();
        }
      } else {
        now = Math.min(duration, now + dt * Number($("speed").value));
        paint();
      }
    }
    last = stamp;
    requestAnimationFrame(loop);
  };
  // Chapter links are one-based, just like the numbered cases in the UI.
  // Accept only a local clip index and an in-range time. No external data loads.
  function fromLink() {
    const q = new URLSearchParams(location.hash.slice(1));
    const i = Number(q.get("clip")) - 1,
      t = Number(q.get("t") || 0);
    if (
      !Number.isInteger(i) ||
      i < 0 ||
      i >= clips.length ||
      !Number.isFinite(t) ||
      t < 0 ||
      t > clips[i].score.seconds
    )
      return;
    activate(i, false);
    jump(t);
    settings.fromLink?.(clips[i], q);
  }
  activate(0, true);
  if (location.hash) queueMicrotask(fromLink);
  window.addEventListener("hashchange", fromLink);
  $("load").hidden = true;
  requestAnimationFrame(loop);
  return {
    paint,
    jump,
    activate,
    run,
    stage,
    clips,
    get time() {
      return now;
    },
    get current() {
      return index;
    },
    get playing() {
      return playing;
    },
  };
}
