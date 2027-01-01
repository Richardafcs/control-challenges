"use strict";
(() => {
  const get = (id) => document.getElementById(id);
  const contents = JSON.parse(get("archive").textContent);
  const { groups, names, ids, goal, limits, featured, total } = contents;
  const params = new URLSearchParams(location.hash.slice(1));
  let mode = params.get("mode") === "stress" ? "stress" : "shift";
  let limit = limits.includes(Number(params.get("mm"))) ? Number(params.get("mm")) : 0;
  let policy = ids.indexOf(params.get("vs"));
  if (policy < 1) policy = 3;
  let selected = 0,
    step = 1,
    list = [],
    picker = "any",
    jump = 1;
  const filters = { any: "全部布局", gain: "新增通过", loss: "丢失通过", both: "都通过", miss: "都没过" };
  const winds = ["A", "B"];
  const humans = {
    window: "没能穿窗",
    rim: "擦到拍边",
    drop: "落球",
    out: "飞出场地",
    timeout: "超时",
    bad_return: "无效回击",
    double_touch: "连续触拍",
  };
  function reason(r) {
    return humans[r.reason] || r.reason;
  }
  const groupName = () => (mode === "shift" ? "变频" : "压力");
  const fixed = (x) => (x / 1000).toFixed(3);
  const pass = (r) => r.t.length === goal && r.m.every((v) => v >= limit * 1000);
  const win = (p, k) => pass(p.runs[k * 2]) && pass(p.runs[k * 2 + 1]);
  const state = (p, k = policy) =>
    win(p, 0) ? (win(p, k) ? "both" : "loss") : win(p, k) ? "gain" : "miss";
  const count = (v, k = policy) => groups[mode].filter((p) => state(p, k) === v).length;
  const signed = (n) => (n > 0 ? "+" + n : String(n));
  const color = (x) => (x >= 10000 ? "fine" : x >= 5000 ? "middle" : "tight");
  const episode = (n) => names[Math.floor(n / 2)] + " " + winds[n % 2];
  const now = () => groups[mode][selected];
  function address() {
    const q = new URLSearchParams({ mode, mm: limit, vs: ids[policy], pair: selected + 1, step });
    try {
      history.replaceState(null, "", "#" + q.toString());
    } catch {}
  }
  function table() {
    const pairs = groups[mode],
      n = pairs.length;
    for (const b of document.querySelectorAll("[data-mode]"))
      b.setAttribute("aria-pressed", String(b.dataset.mode === mode));
    for (const b of document.querySelectorAll("[data-mm]"))
      b.setAttribute("aria-pressed", String(Number(b.dataset.mm) === limit));
    get("heading").textContent = groupName() + " · " + n + " 对新布局";
    get("bars").innerHTML = names
      .map((label, k) => {
        const both = pairs.filter((p) => win(p, k)).length;
        const gains = count("gain", k),
          losses = count("loss", k);
        const text = k ? `+${gains}<i> / </i><span>−${losses}</span>` : "<i>基准</i>";
        const choice = k
          ? `<button data-policy="${ids[k]}" aria-pressed="${k === policy}" title="与原策略比较">${label}</button>`
          : `<span>${label}</span>`;
        return `<div class="row${k === policy ? " selected" : ""}" data-both="${both}" data-gains="${gains}" data-losses="${losses}">${choice}<div class="bar"><div style="width:${(both / n) * 100}%"></div></div><strong>${both}<span> / ${n}</span></strong><div class="net">${text}</div></div>`;
      })
      .join("");
    get("filter").setAttribute("aria-label", names[policy] + "相对原策略的变化");
    for (const [i, f] of [...document.querySelectorAll(".flights")].entries())
      f.classList.toggle("selected", policy === i);
    for (const b of get("bars").querySelectorAll("[data-policy]"))
      b.onclick = (e) => {
        policy = ids.indexOf(b.dataset.policy);
        picker = "any";
        table();
        fill(selected, step);
        if (e.detail === 0)
          get("bars").querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
      };
    const delta = count("gain") - count("loss");
    const until = delta === 0 ? "净变化 0 对" : (delta > 0 ? "净增 " : "净减 ") + Math.abs(delta) + " 对";
    get("verdict").innerHTML =
      `${names[policy]}相对原策略<strong> ${until}</strong>，双向通过率变化 ${signed(Number(((delta / n) * 100).toFixed(1)))} 个百分点。`;
    get("basis").textContent =
      `每对先后打两局，第二局将风向反转。两局都从发球开始，连续完成 ${goal} 次回击才过。每格显示对应回击前的穿窗余量下界，红格表示该次未完成。${limit ? "斜纹表示过了窗，但未达到所选余量。" : ""}`;
    for (const o of get("filter").options) {
      const size = o.value === "any" ? pairs.length : count(o.value);
      o.textContent = filters[o.value] + " · " + size;
      o.disabled = !size;
    }
  }
  function fill(prefer, forceStep) {
    const pairs = groups[mode];
    list = pairs.map((_, i) => i).filter((i) => picker === "any" || state(pairs[i]) === picker);
    get("filter").value = picker;
    get("pair").replaceChildren(...list.map((i) => new Option("第 " + (i + 1) + " 对", String(i))));
    const firstGain = pairs.findIndex((p) => state(p) === "gain");
    const initial = list.includes(firstGain) ? firstGain : list[0];
    select(list.includes(prefer) ? prefer : initial, forceStep);
  }
  function command() {
    const policy = ids[Number(get("other").value)];
    const flag = get("wind").value === "1" ? " --flip" : "";
    get("command").textContent =
      `python -m rally.duel ${now().seed} --mode ${mode}${flag} --after ${policy}`;
  }
  function type(r, k) {
    if (k < r.t.length) return color(r.m[k]);
    if (k === r.t.length && r.reason !== "pass") return "fail";
    return "none";
  }
  function focus(runs) {
    const losses = runs.map((r, i) => [i, r.t.length + 1]).filter(([, j]) => j <= goal);
    if (losses.length > 0) {
      get("jump").textContent = "首个失误";
      return losses.sort((a, b) => a[1] - b[1])[0];
    }
    let worst = Infinity,
      target;
    runs.forEach((r, i) =>
      r.m.forEach((x, j) => {
        if (x < worst) {
          worst = x;
          target = [i, j + 1];
        }
      }),
    );
    get("jump").textContent = "最小余量";
    return target;
  }
  function select(id, forceStep) {
    selected = id;
    const { seed, runs } = now();
    get("pair").value = String(selected);
    get("seed").textContent = "seed " + seed;
    const [first, target] = focus(runs);
    jump = target;
    get("wind").value = String(first % 2);
    get("other").value = String(policy);
    if (mode === "shift" && featured && selected + 1 === featured[0] && policy !== 1) {
      get("other").value = "2";
      get("wind").value = String(featured[1]);
    }
    command();
    for (const [i, r] of runs.entries()) {
      const lane = get("cells" + i);
      [...lane.children].forEach((cell, j) => {
        const c = type(r, j);
        cell.className = c + (j < r.t.length && r.m[j] < 1000 * limit ? " under" : "");
      });
    }
    read(forceStep >= 1 && forceStep <= goal ? forceStep : jump);
  }
  function read(n) {
    step = Math.min(goal, Math.max(1, n));
    get("scrub").value = String(step);
    get("at").textContent = `第 ${step} 次`;
    const k = step - 1,
      { runs } = now();
    const stops = [],
      measured = [];
    for (const [i, r] of runs.entries()) {
      const cell = get("cells" + i),
        m = get("mm" + i),
        t = get("time" + i);
      cell.querySelector(".active")?.classList.remove("active");
      cell.children[k].classList.add("active");
      const c = type(r, k),
        stopped = c === "fail";
      const v = r.m[k],
        available = v !== undefined;
      m.textContent = available ? fixed(v) : "—";
      m.className = "read " + (available ? c : "empty");
      t.className = "time" + (stopped ? " stop" : c === "none" ? " empty" : "");
      t.textContent = stopped ? "× " + fixed(r.end) : c === "none" ? "—" : fixed(r.t[k]);
      if (stopped) stops.push(episode(i) + " " + reason(r));
      else if (c !== "none") measured.push([v, i]);
    }
    const result = filters[state(now())];
    let note;
    if (stops.length) note = stops.join("、") + "。× 后是终止时刻。";
    else if (measured.length) {
      const [v, i] = measured.sort((a, b) => a[0] - b[0])[0];
      note = `${measured.length} 局完成本次回击，${episode(i)} 的穿窗余量最小，剩 ${fixed(v)} mm。`;
    } else note = "所有球路都已提前结束。";
    get("readout").textContent = `第 ${selected + 1} 对 · ${names[policy]}${result}　${note}`;
    const link = get("sync");
    link.hidden = !(featured && mode === "shift" && selected + 1 === featured[0]);
    if (!link.hidden) {
      const dir = featured[1],
        first = runs[dir],
        other = runs[4 + dir];
      // Align by ordinal in the table, then switch to a single simulation
      // clock in 3D. After the reference stops, use the surviving return.
      const last = first.t.length;
      const t = k < last ? first.t[k] : k === last ? first.end : other.t[k];
      link.href = "../media/late-roll.html#clip=3&t=" + fixed(t);
      link.textContent =
        "看 " +
        winds[dir] +
        " 局" +
        (k === last ? "失误" : (k < last ? "原策略" : "侧倾版") + "第 " + step + " 次回击") +
        " ↗";
    }
    address();
  }
  function move(by) {
    select(list[(list.indexOf(selected) + list.length + by) % list.length]);
  }
  function setup() {
    get("count").textContent =
      `${total.toLocaleString("en-US")} 局 · ${total / 8} 个新布局 · 每局最多 ${goal} 次回击`;
    get("ticks").innerHTML = Array.from({ length: goal }, (_, j) =>
      j === 0 || (j + 1) % 8 === 0 ? `<span style="grid-column:${j + 1}">${j + 1}</span>` : "",
    ).join("");
    const lane = (i) =>
      `<div class="run trip"><div class="who"><b>${i % 2 ? "" : names[i / 2]}</b><span>${winds[i % 2]}</span></div><div class="cells" id="cells${i}">${"<i></i>".repeat(goal)}</div><div class="read" id="mm${i}"></div><div class="time" id="time${i}"></div></div>`;
    get("lines").innerHTML = names
      .map((_, k) => `<div class="flights">${lane(2 * k)}${lane(2 * k + 1)}</div>`)
      .join("");
    for (const c of document.querySelectorAll(".cells")) {
      const point = (e) => {
        const bounds = c.getBoundingClientRect();
        const w = c.children[1].getBoundingClientRect().left - c.children[0].getBoundingClientRect().left;
        const col = Math.floor((e.clientX - bounds.left) / w);
        read(col + 1);
      };
      c.addEventListener("click", point);
      c.addEventListener("pointermove", (e) => {
        if (e.buttons === 1) point(e);
      });
    }
    get("other").replaceChildren(...names.slice(1).map((n, i) => new Option(n, String(i + 1))));
    get("other").onchange = get("wind").onchange = command;
    get("prev").onclick = () => move(-1);
    get("next").onclick = () => move(1);
    get("pair").onchange = (e) => select(Number(e.target.value));
    get("filter").onchange = (e) => {
      picker = e.target.value;
      fill(selected);
    };
    get("scrub").max = goal;
    get("scrub").oninput = (e) => read(Number(e.target.value));
    get("back").onclick = () => read(step - 1);
    get("ahead").onclick = () => read(step + 1);
    get("jump").onclick = () => read(jump);
    for (const b of document.querySelectorAll("[data-mode]"))
      b.onclick = () => {
        if (mode === b.dataset.mode) return;
        mode = b.dataset.mode;
        picker = "any";
        table();
        fill();
      };
    for (const b of document.querySelectorAll("[data-mm]"))
      b.onclick = () => {
        limit = Number(b.dataset.mm);
        picker = "any";
        table();
        fill(selected, step);
      };
    if (featured) {
      get("featured").textContent = `定位分屏示例 · 变频 ${featured[0]}${winds[featured[1]]}`;
      get("featured").onclick = () => {
        mode = "shift";
        limit = 0;
        policy = 3;
        picker = "any";
        table();
        fill(featured[0] - 1, groups.shift[featured[0] - 1].runs[featured[1]].t.length + 1);
      };
    } else {
      get("featured").hidden = true;
      get("featureLink").hidden = true;
    }
    table();
    const pair = Number(params.get("pair")),
      requested = Number(params.get("step"));
    if (Number.isInteger(pair) && pair > 0 && pair <= groups[mode].length)
      fill(pair - 1, Number.isInteger(requested) ? requested : 0);
    else if (mode === "shift" && limit === 0 && policy === 3 && featured) get("featured").click();
    else fill();
  }
  setup();
})();
