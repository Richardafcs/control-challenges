// Check the offline visualization against both raw logs, including failed twins.
const assert = require("node:assert/strict");
const { launch, read } = require("./common.cjs");
const path = require("node:path");
const file = (f) => read(path.resolve(__dirname, "..", f));

function raw() {
  const data = {};
  for (const name of ["rally", "endurance"]) {
    for (const line of file("results/" + name + "/trials.jsonl")
      .trim()
      .split("\n")) {
      const item = JSON.parse(line);
      if (item.control && item.control !== "player") continue;
      const bucket = (data[item.goal] ??= {});
      const group = (bucket[item.mode] ??= new Map());
      if (!item.flip) group.set(item.seed, [item]);
      else group.get(item.seed).push(item);
    }
  }
  return data;
}
async function checkSections(page, card, expected, n, mode) {
  const dialog = page.locator("#section");
  await card.locator(".section-launch").click();
  await dialog.waitFor({ state: "visible" });
  const reading = () =>
    page.evaluate(() => ({
      um: document.querySelector("#um").textContent.trim(),
      step: Number(document.querySelector("#step").value),
      length: Number(document.querySelector("#step").max),
      index: document.querySelector("#index").textContent,
      ms: document.querySelector("#ms").textContent,
      edge: document.querySelector("#edge").textContent,
      wind: document.querySelector("[data-wind][aria-pressed=true]").dataset.wind,
      geometry: document.querySelector("#screen").innerHTML.includes("NaN"),
    }));
  let data = await reading();
  assert.equal(data.um, expected.toFixed(3) + " mm");
  assert.equal(data.length, n);
  assert.ok(!data.geometry && data.step <= n);
  if (n === 64 && mode === "shift") {
    assert.equal(data.step, 31);
    assert.equal(data.wind, "1");
    assert.equal(data.ms, "13.726–13.728 s");
    assert.ok(data.edge.includes("右边"));
    for (const width of [1170, 700, 520, 391, 320]) {
      await page.setViewportSize({ width, height: 900 });
      const overflow = await dialog.evaluate((el) =>
        [el, ...el.querySelectorAll(".meter,.board,.controls,#ms,#um,.tracktop")].some(
          (x) => x.scrollWidth > x.clientWidth + 1,
        ),
      );
      assert.equal(overflow, false, "section overflow @ " + width);
      if (process.argv.includes("--screens") && width === 1170) {
        await dialog.screenshot({
          path: path.join(__dirname, "..", "work", "pair119.jpg"),
          quality: 96,
          type: "jpeg",
        });
      }
      if (process.argv.includes("--screens") && [1170, 391].includes(width)) {
        await page.screenshot({
          path: path.join(__dirname, "..", "work", "section-119-" + width + ".jpg"),
          quality: 92,
          type: "jpeg",
        });
      }
    }
    await page.setViewportSize({ width: 1160, height: 930 });
  }
  await page.keyboard.press(data.step === 1 ? "ArrowRight" : "ArrowLeft");
  assert.notEqual((await reading()).step, data.step);
  await page.locator("#minimum").click();
  assert.equal((await reading()).step, data.step);
  await page.locator('[data-wind="' + (1 - Number(data.wind)) + '"]').click();
  assert.notEqual((await reading()).wind, data.wind);
  assert.equal((await reading()).step, data.step);
  await page.locator("#step").press("End");
  assert.equal((await reading()).step, n);
  assert.ok(await page.locator("#next").isDisabled());
  await page.locator("#prev").click();
  assert.equal((await reading()).step, n - 1);
  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "hidden" });
}

async function main() {
  const data = raw();
  const browser = await launch();
  const errors = [];
  try {
    const page = await browser.newPage({ offline: true, viewport: { width: 1240, height: 990 } });
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("request", (r) => errors.push(r.url().slice(0, 64)));
    await page.setContent(file("media/clearance.html"));
    assert.deepEqual(errors, []);
    for (const n of [64, 8, 24]) {
      await page.locator('[data-goal="' + n + '"]').click();
      for (const width of [1240, 1061, 890, 761, 640, 390, 320]) {
        await page.setViewportSize({ width, height: 990 });
        const issues = await page.evaluate(() =>
          [...document.querySelectorAll("main,.card,.chart,.flex,.grid,.key,.wind,.select,.point")]
            .filter(
              (e) => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth + 1,
            )
            .map((e) => [e.className, e.scrollWidth, e.clientWidth]),
        );
        assert.deepEqual(issues, [], n + " @ " + width + " " + JSON.stringify(issues.slice(0, 2)));
        if (process.argv.includes("--screens") && [1240, 390, 320].includes(width)) {
          await page.screenshot({
            path: path.join(__dirname, "..", "work", "clear-" + n + "-" + width + ".jpg"),
            quality: 90,
            type: "jpeg",
            fullPage: true,
          });
        }
      }
      await page.setViewportSize({ width: 1160, height: 930 });
      const actual = await page.evaluate(() => {
        const result = [];
        const slider = document.querySelector("#limit");
        for (let mm = 0; mm <= 20; mm += 0.5) {
          slider.value = mm;
          slider.dispatchEvent(new Event("input"));
          const block = {};
          for (const el of document.querySelectorAll("[data-group]")) {
            const good = el.querySelectorAll(".point.good").length;
            const thin = el.querySelectorAll(".point.thin").length;
            const fail = el.querySelectorAll(".point.fail").length;
            const counts = [...el.querySelectorAll(".counts b")].map((t) => Number(t.textContent));
            const num = parseInt(el.querySelector(".stat").textContent);
            const rate = el.querySelector(".pct").textContent;
            if (
              good !== num ||
              counts[0] !== good + thin ||
              counts[1] !== thin ||
              counts[2] !== fail ||
              rate !== ((100 * good) / (good + thin + fail)).toFixed(1) + "%"
            )
              throw Error("Summary numbers diverged");
            block[el.dataset.group] = [...el.querySelectorAll(".point")]
              .map((b) => b.className.split(" ")[1])
              .join(",");
          }
          result.push(block);
        }
        return result;
      });
      for (let j = 0; j <= 40; j++) {
        const expected = {};
        for (const [mode, rows] of Object.entries(data[n])) {
          expected[mode] = Array.from(rows.values(), (pair) => {
            assert.equal(pair.length, 2);
            if (pair.some((r) => !r.passed)) return "fail";
            return pair.every((r) => r.gate_mm >= j / 2) ? "good" : "thin";
          }).join(",");
        }
        assert.deepEqual(actual[j], expected);
      }
      await page.locator('[data-mm="5"]').click();
      for (const [mode, rows] of Object.entries(data[n])) {
        const card = page.locator('[data-group="' + mode + '"]');
        const first = Array.from(rows.keys())[0];
        const button = card.locator(".point").first();
        await button.click();
        await card.locator("summary").click();
        assert.equal(
          await card.locator(".cmd").textContent(),
          "python -m rally.replay " + first + " --mode " + mode + " --goal " + n,
        );
        await button.press("ArrowDown");
        assert.equal(await card.locator(".index").textContent(), "#017");
        await card.locator(".near").click();
        const selected = await card.locator(".point[aria-pressed=true]").getAttribute("title");
        const min = Math.min(
          ...Array.from(rows.values())
            .filter((pair) => pair.every((r) => r.passed))
            .flatMap((pair) => pair.map((r) => r.gate_mm)),
        );
        assert.ok(selected.includes(min.toFixed(3)));
        await checkSections(page, card, min, n, mode);
        if (await card.locator(".first").isEnabled()) {
          await card.locator(".first").click();
          assert.equal(await card.locator(".point.fail[aria-pressed=true]").count(), 1);
          await card.locator(".section-launch").click();
          assert.ok((await page.locator("#result").textContent()).includes("最后一次"));
          await page.locator("#section .close").click();
        }
      }
      console.log(
        n + " returns, 41 thresholds, seven widths, keyboard, section geometry and replay command checked.",
      );
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
