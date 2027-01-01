// Verify the two-policy replay under a fully offline browser context.
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { read, launch } = require("./common.cjs");
const file = path.resolve(process.argv[2] || path.resolve(__dirname, "../media/late-roll.html"));
async function main() {
  const b = await launch();
  try {
    const page = await b.newPage({ offline: true, viewport: { width: 1280, height: 830 } });
    page.setDefaultTimeout(120000);
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("request", (r) => {
      if (!/^(data:|blob:)/.test(r.url())) errors.push(r.url().slice(0, 90));
    });
    await page.setContent(read(file));
    await page.waitForFunction(() => window.lab && lab.current === 2);
    assert.deepEqual(errors, []);
    const state = await page.evaluate(() => {
      const [a, b, d] = lab.clips;
      const j = Math.round(lab.time * 100);
      return {
        controls: d.pair.map((s) => s.duel.name),
        t: lab.time,
        start: d.start,
        pos: lab.current,
        playing: lab.playing,
        marks: d.marks,
        same:
          a.score.seed === b.score.seed && a.score.mode === b.score.mode && a.score.flip === b.score.flip,
        inputs: a.series.slice(0, j + 1).every((s, i) => s.rgb.every((v, k) => v === b.series[i].rgb[k])),
        angles: [a.series[j].tilt, b.series[j].tilt],
        delta: document.getElementById("predict").textContent,
        pixels: document.getElementById("pixels").textContent,
        scores: [a.score, b.score],
      };
    });
    assert.ok(state.same && !state.playing);
    assert.equal(state.pos, 2);
    assert.equal(state.t, state.start);
    if (state.marks.some(([n]) => n === "指令首次不同")) {
      assert.ok(state.inputs && state.pixels.includes(" 0 "));
      if (state.controls.includes("修正侧倾") && state.controls.includes("原策略")) {
        assert.ok(state.delta.includes("侧倾"));
        assert.notEqual(state.angles[0], state.angles[1]);
      }
    }
    console.log(
      JSON.stringify({
        controls: state.controls,
        marks: state.marks,
        delta: state.delta,
        seed: state.scores[0].seed,
      }),
    );
    const dest = path.resolve(__dirname, "../work");
    if (process.argv.includes("--screens")) fs.mkdirSync(dest, { recursive: true });
    for (const width of [1280, 960, 768, 601, 390, 320]) {
      await page.setViewportSize({ width, height: 830 });
      const overflow = await page.evaluate(() =>
        [
          ...document.querySelectorAll(
            "html,#delta,#matchTools,#jumps,aside,.lane,.paneScore,.card,.toolbar",
          ),
        ]
          .filter((o) => o.scrollWidth > o.clientWidth + 2)
          .map((o) => o.id || o.className || o.tagName),
      );
      assert.deepEqual(overflow, [], String(width));
      if (process.argv.includes("--screens") && [1280, 390].includes(width)) {
        await page.screenshot({
          path: path.join(dest, "duel-" + width + ".jpg"),
          type: "jpeg",
          quality: 93,
          fullPage: true,
        });
      }
    }
    await page.setViewportSize({ width: 1280, height: 830 });
    for (const [label, t] of state.marks) {
      await page.getByRole("button", { name: label, exact: true }).click();
      assert.ok(await page.evaluate((t) => Math.abs(lab.time - t) < 1e-6 && !lab.playing, t));
      if (label === "首次失误" && process.argv.includes("--screens")) {
        await page.screenshot({ path: path.join(dest, "duel-end.jpg"), type: "jpeg", quality: 93 });
      }
    }
    const end = await page.evaluate(() => {
      lab.jump(lab.clips[lab.current].score.seconds);
      return [0, 1].map((i) => document.getElementById("progress" + i).textContent);
    });
    assert.deepEqual(
      end,
      state.scores.map((s) => s.completed + " / " + s.goal),
    );
    await page.locator("#watch1").click();
    await page.locator("#splitIt").click();
    assert.equal(await page.evaluate(() => lab.current), 1);
    assert.deepEqual(errors, []);
    console.log("Paired movie, equal inputs until commands diverge, terminal counts and six widths OK");
  } finally {
    await b.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
