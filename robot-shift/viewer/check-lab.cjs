// Load the standalone HTML with networking disabled. No local server or external dependencies at playback.
const assert = require("node:assert/strict");
const path = require("node:path");
const { read, launch } = require("./common.cjs");

async function checkPairs(page, widths) {
  const map = await page.evaluate(() => lab.clips.filter((c) => c.which).map((c) => c.which));
  assert.deepEqual(map, [
    [1, 2],
    [3, 2],
    [5, 4],
    [4, 6],
    [7, 8],
  ]);
  await page.evaluate(() => {
    lab.activate(0, false);
    document.querySelector('[data-angle="3d"]').click();
  });
  await page.locator("#splitIt").click();
  const snapshot = () =>
    page.evaluate(() => {
      const byId = (id) => document.getElementById(id).textContent;
      return {
        time: lab.time,
        clocks: [byId("clock"), byId("duration")],
        pixels: byId("pixels"),
        pred: byId("predict"),
        i: lab.current,
        cover: lab.stage.peer !== null,
        status: [byId("verdict0"), byId("verdict1")],
        count: [byId("progress0"), byId("progress1")],
        focus: byId("feedTitle"),
        total: byId("done"),
        label: byId("reading"),
      };
    });
  const start = await snapshot();
  assert.equal(start.time, 0.424);
  assert.ok(start.cover && start.i === 9 && start.pixels.includes(" 0 "));
  await page.locator('#jumps [data-sec="0.450"]').click();
  let state = await snapshot();
  assert.deepEqual(state.clocks, ["0.450", "3.784"]);
  assert.ok(state.pixels.includes(" 68 ") && state.pred.includes("0.50 mm"));
  await page.locator("#highlight").click();
  const masks = () =>
    page.evaluate(() =>
      [0, 1].map((j) => {
        const mask = document.getElementById("mask" + j);
        const data = mask.getContext("2d").getImageData(0, 0, mask.width, mask.height).data;
        let total = 0;
        for (let k = 3; k < data.length; k += 4) total += data[k] === 255;
        if (mask.getBoundingClientRect().width <= 0) throw Error("Mask should be visible");
        return total;
      }),
    );
  assert.deepEqual(await masks(), [0, 68]);
  await page.locator('#jumps [data-sec="0.510"]').click();
  assert.deepEqual(await masks(), [77, 112]);
  state = await snapshot();
  assert.ok(state.pixels.includes(" 189 ") && state.pred.includes("33.41 mm"));
  await page.locator("#watch1").click();
  assert.ok((await snapshot()).focus.startsWith("②"));
  for (const width of widths) {
    await page.setViewportSize({ width, height: 870 });
    const result = await page.evaluate(async () => {
      await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)));
      const $ = (id) => document.getElementById(id),
        stacked = window.innerWidth <= 600;
      const [a, b] = Array.from(document.querySelectorAll(".lane"), (n) => n.getBoundingClientRect());
      const wrong = [
        ...document.querySelectorAll(
          ".lane, #delta, #matchTools, .toolbar, .controls, .visual, .workspace, #jumps, .paneScore, header, .tools, aside, .card",
        ),
      ].filter((el) => el.scrollWidth > el.clientWidth + 1);
      const overlap = stacked ? a.bottom > b.top + 0.5 : a.right > b.left + 0.5;
      const world = $("world"),
        small = document.createElement("canvas");
      small.width = 64;
      small.height = 64;
      const ctx = small.getContext("2d");
      lab.paint();
      ctx.drawImage(world, 0, 0, 64, 64);
      const colors = [0, 1].map((i) => {
        const x = stacked ? 0 : i * 32,
          y = stacked ? i * 32 : 0;
        return new Set(
          new Uint32Array(ctx.getImageData(x, y, stacked ? 64 : 32, stacked ? 32 : 64).data.buffer),
        ).size;
      });
      return [
        document.documentElement.scrollWidth,
        overlap,
        wrong.map((n) => n.id || n.className),
        colors.every((n) => n > 45),
      ];
    });
    assert.deepEqual(result, [width, false, [], true]);
  }
  await page.selectOption("#clip", "10");
  await page.locator('#jumps [data-sec="0.806"]').click();
  state = await snapshot();
  assert.equal(state.time, 0.806);
  assert.equal(await page.locator("#mask1").isVisible(), false);
  assert.deepEqual(state.status.slice(0, 1), ["未穿过窗口"]);
  await page.evaluate(() => lab.jump(2.3));
  state = await snapshot();
  assert.deepEqual(state.count, ["1 / 8", "4 / 8"]);
  assert.equal(state.total, "04");
  assert.ok(state.pixels.includes("已停帧"));
  await page.locator("#watch0").click();
  state = await snapshot();
  assert.equal(state.total, "01");
  assert.ok(state.label.includes("不读图"));
  await page.locator("#splitIt").click();
  state = await snapshot();
  assert.ok(!state.cover && state.i === 3 && state.time === 0.806);
  const results = await page.evaluate(() => {
    const scores = [];
    for (const [i, r] of lab.clips.entries())
      if (r.which) {
        lab.activate(i, false);
        lab.jump(r.score.seconds);
        scores.push([0, 1].map((j) => document.getElementById("progress" + j).textContent));
      }
    return scores;
  });
  assert.deepEqual(results, [
    ["8 / 8", "8 / 8"],
    ["1 / 8", "8 / 8"],
    ["2 / 8", "8 / 8"],
    ["8 / 8", "2 / 8"],
    ["64 / 64", "64 / 64"],
  ]);
  console.log(
    "Five synchronized comparisons, exact times, both framebuffers, RGB differences and outcomes OK",
  );
}

async function movieLinks(page, rally) {
  const links = rally
    ? [
        [2, 0.424],
        [2, 0.51],
        [10, 0.424],
        [10, 0.45, true],
        [10, 0.51],
        [11, 0.806],
        [11, 3.784],
        [12, 1.304],
        [13, 1.32],
        [1, 0],
        [14, 0],
      ]
    : [
        [5, 3.166],
        [11, 3.014],
      ];
  for (const [n, t, diff = false] of links) {
    const data = await page.evaluate(
      async ({ n, t, diff }) => {
        const done = new Promise((resolve) => addEventListener("hashchange", resolve, { once: true }));
        location.hash = `clip=${n}&t=${t}${diff ? "&diff=1" : ""}`;
        await done;
        return [
          lab.current + 1,
          lab.time,
          lab.playing,
          document.getElementById("feeds")?.classList.contains("marked") || false,
          document.getElementById("pixels")?.textContent || "",
        ];
      },
      { n, t, diff },
    );
    assert.deepEqual(data.slice(0, 4), [n, t, false, diff]);
    if (diff) assert.ok(data[4].includes(" 68 "));
  }
  const bad = await page.evaluate(async () => {
    const unchanged = [lab.current, lab.time];
    const done = new Promise((resolve) => addEventListener("hashchange", resolve, { once: true }));
    location.hash = "clip=9999&t=NaN";
    await done;
    return JSON.stringify(unchanged) === JSON.stringify([lab.current, lab.time]);
  });
  assert.ok(bad);
  console.log(links.length, "chapter links open at the specified simulation time.");
}

async function check(browser, kind) {
  const page = await browser.newPage({ offline: true, viewport: { width: 1340, height: 838 } });
  page.setDefaultTimeout(180000);
  const errors = [];
  page.on("request", (r) => {
    if (!/^(data|blob):/.test(r.url())) errors.push(r.url().slice(0, 80));
  });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (e) => {
    if (e.type() === "error") errors.push(e.text().slice(0, 200));
  });
  try {
    const rally = kind === "rally";
    const filename = path.join(__dirname, "../media", rally ? "window-rally.html" : "guard.html");
    const src = read(filename);
    assert.ok(!/__(DATA|LICENSES|STYLE|APP)__/.test(src));
    await page.setContent(src, { timeout: 120000 });
    await page.waitForFunction(
      () => window.lab || document.getElementById("load").textContent.includes("未能"),
      null,
      { timeout: 60000 },
    );
    assert.deepEqual(errors, []);
    const count = await page.evaluate(() => {
      window.lab.jump(0);
      return window.lab.clips.filter((c) => !c.which).length;
    });
    assert.ok(rally ? count === 9 : count >= 10);
    const widths = [320, 390, 601, 768, 930, 1340];
    for (const width of widths) {
      await page.setViewportSize({ width, height: 820 });
      const layout = await page.evaluate(async () => {
        await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)));
        const canvas = document.querySelector("#world");
        window.lab.paint();
        const copy = document.createElement("canvas");
        copy.width = 48;
        copy.height = 30;
        const ctx = copy.getContext("2d");
        ctx.drawImage(canvas, 0, 0, 48, 30);
        const rgb = ctx.getImageData(0, 0, 48, 30).data;
        let colours = new Set();
        for (let i = 0; i < rgb.length; i += 4)
          colours.add((rgb[i] << 16) + (rgb[i + 1] << 8) + rgb[i + 2]);
        const overflow = [
          ...document.querySelectorAll(
            "header,.tools,.controls,.visual,aside,#stage,.bar,.workspace,.how,.toolbar",
          ),
        ]
          .filter((x) => x.scrollWidth > x.clientWidth + 1)
          .map((x) => x.id || x.className || x.tagName);
        return [document.documentElement.scrollWidth, canvas.width, canvas.height, colours.size, overflow];
      });
      assert.ok(
        layout[0] === width && layout[1] > 240 && layout[2] > 200 && layout[3] > 45 && !layout[4].length,
        JSON.stringify({ kind, width, layout }),
      );
    }
    console.log(kind, "all display sizes verified");
    for (const key of ["help", "license"]) {
      await page.locator("#" + key).click();
      assert.equal(await page.locator("dialog[open]").count(), 1);
      await page.locator("dialog[open] .close").click();
    }
    for (const angle of await page.locator("[data-angle]").all()) {
      await angle.click();
      assert.equal(await angle.getAttribute("aria-pressed"), "true");
    }
    await page.locator("#reset").click();
    await page.locator("#next").click();
    const event = await page.evaluate(() => lab.time);
    assert.ok(event > 0);
    await page.keyboard.press("ArrowRight");
    assert.ok(Math.abs((await page.evaluate(() => lab.time)) - event - 0.01) < 1e-6);
    await page.locator("#prev").click();
    assert.equal(await page.evaluate(() => lab.time), event);
    await page.locator("#play").click();
    await page.waitForFunction((t) => lab.playing && lab.time > t, event);
    await page.locator("#play").click();
    assert.equal(await page.evaluate(() => lab.playing), false);
    await page.selectOption("#clip", "1");
    assert.equal(await page.evaluate(() => lab.current), 1);
    await page.evaluate(() => lab.jump(0));
    if (rally) {
      await page.evaluate(() => {
        lab.stage.orbit.pitch = 0.08;
        lab.jump(0.41);
      });
      await page.selectOption("#compare", "2");
      assert.ok(
        await page.evaluate(
          () => lab.current === 2 && lab.time === 0.41 && lab.stage.orbit.pitch === 0.08 && !lab.playing,
        ),
      );
      await page.evaluate(() => lab.jump(1.9));
      await page.selectOption("#compare", "3");
      assert.ok(
        await page.evaluate(
          () => lab.current === 3 && lab.time === lab.clips[3].score.seconds && !lab.playing,
        ),
      );
      for (const id of ["trail", "intent", "loop"]) {
        await page.locator("#" + id).click();
        assert.equal(await page.locator("#" + id).getAttribute("aria-pressed"), "false");
      }
    } else {
      await page.locator("#cases button").nth(6).click();
      assert.equal(await page.evaluate(() => lab.current), 6);
      await page.locator("#chart").click({ position: { x: 32, y: 30 } });
      assert.ok(await page.evaluate(() => !lab.playing && lab.time < 0.3));
    }
    for (let i = 0; i < count; i++) {
      const result = await page.evaluate(
        ({ i, rally }) => {
          lab.activate(i, false);
          const rec = lab.clips[i],
            $ = (id) => document.getElementById(id);
          if (rally) {
            const { eye } = lab.stage.data;
            for (const k of [0, Math.floor(rec.series.length * 0.62), rec.series.length - 1]) {
              lab.jump(k / 100);
              const row = rec.series[k];
              for (const j of [0, 1]) {
                // Check every RGB channel independently of the renderer.
                const rgb = Uint8Array.from(atob(eye.base), (x) => x.charCodeAt(0));
                const bytes = Uint8Array.from(atob(row.rgb[j]), (x) => x.charCodeAt(0));
                const loc = new DataView(bytes.buffer);
                for (let p = 0; p < bytes.length; p += 6) {
                  const color = bytes.subarray(p + 3, p + 6);
                  for (let u = 0; u < bytes[p + 2]; u++) rgb.set(color, 3 * (loc.getUint16(p, true) + u));
                }
                const rgba = $(j ? "top" : "front")
                  .getContext("2d")
                  .getImageData(0, 0, eye.width, eye.height).data;
                for (let p = 0; p < rgb.length; p++)
                  if (rgb[p] !== rgba[p + Math.floor(p / 3)])
                    throw new Error("Incorrect camera frame " + [i, k, j, p]);
              }
            }
            lab.jump(rec.score.seconds);
            if (
              +$("done").textContent !== rec.score.completed ||
              +$("hit").textContent !== rec.score.returns
            )
              throw new Error("Final count diverged");
            return rec.score.passed;
          }
          $("seeknear").click();
          const b = rec.b;
          const bumped = b.score.reason === "end_stop";
          if (lab.time !== (bumped ? b.score.events.end_stop : b.nearest))
            throw new Error("Incorrect minimum time");
          if (!bumped && $("gapB").textContent !== b.min_mm.toFixed(2) + " mm")
            throw new Error("Incorrect clearance " + i + " " + $("gapB").textContent + " " + b.min_mm);
          if (b.score.reason === "early_drift") {
            $("inspect").click();
            if ($("drift").hidden || Math.abs(lab.time - (b.score.kick_s - b.score.pre_ms / 1000)) > 1e-6)
              throw new Error("Incorrect drift marker");
          }
          lab.jump(rec.score.seconds);
          if (i < 7 && (!$("gapA").textContent.includes("撞") || !b.score.passed))
            throw new Error("Incorrect collision outcome");
          return b.score.passed;
        },
        { i, rally },
      );
      if (rally) assert.equal(result, [true, true, true, false, true, false, false, true, true][i]);
      else if (i < 10) assert.equal(result, true);
    }
    assert.deepEqual(errors, []);
    if (rally) {
      await checkPairs(page, widths);
      assert.deepEqual(errors, []);
    }
    await movieLinks(page, rally);
    assert.deepEqual(errors, []);
    console.log(kind, count, "clips, six widths, offline input, views and final outcomes OK");
  } finally {
    await page.close();
  }
}
(async () => {
  const browser = await launch();
  try {
    for (const kind of process.argv.length > 2 ? process.argv.slice(2) : ["rally", "guard"]) {
      assert.ok(["rally", "guard"].includes(kind));
      await check(browser, kind);
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
