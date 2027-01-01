const assert = require("node:assert/strict");
const zlib = require("node:zlib");
const { launch, read } = require("./common.cjs");
process.chdir(__dirname);

async function check() {
  const html = read("../media/replay.html");
  const bytes = html.match(
    /<script type="application\/octet-stream" id="archive">([A-Za-z0-9+/=]+)<\/script>/,
  )[1];
  const data = JSON.parse(zlib.gunzipSync(Buffer.from(bytes, "base64")));
  assert.equal(Object.keys(data.clips).length, 40);
  for (const [key, c] of Object.entries(data.clips)) {
    assert.equal(c.count, c.series.length, key);
    assert.equal(c.count, Math.round(c.score.seconds * 100) + 1, key);
    assert.equal(Buffer.from(c.frames, "base64").length, 2 * 7 * c.count * c.bodies, key);
    assert.ok(
      c.series.every((v) => v.length === 4 && v.every(Number.isFinite)),
      key,
    );
    const twin = data.clips[key.replace("/A/", "/B/")];
    assert.deepEqual(c.stations, twin.stations);
    assert.deepEqual(c.target, twin.target);
    assert.deepEqual(
      Buffer.from(c.frames, "base64").subarray(0, 14 * c.bodies),
      Buffer.from(twin.frames, "base64").subarray(0, 14 * c.bodies),
    );
  }
  const browser = await launch(),
    errors = [],
    requests = [];
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 960 },
      offline: true,
      reducedMotion: "reduce",
    });
    const p = await context.newPage();
    p.setDefaultTimeout(30000);
    p.on("request", (r) => {
      if (!/^(blob|data):/.test(r.url())) requests.push(r.url());
    });
    p.on("pageerror", (err) => errors.push(String(err)));
    p.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    await p.setContent(html);
    await p.waitForSelector("body[data-ready=true]");
    const frame = () =>
      p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r()))));
    const click = async (q) => {
      await p.locator(q).click();
      await frame();
    };
    const get = (q) => p.locator(q).innerText();
    const seek = async (t) => {
      await p.locator("#time").evaluate((el, v) => {
        el.value = v;
        el.dispatchEvent(new Event("input", { bubbles: true }));
      }, String(t));
      await frame();
    };
    const choose = async (id) => {
      await p.selectOption("#level", id);
      await frame();
    };
    const task = (key) => click('#tasks button[data-key="' + key + '"]');
    assert.equal(await get("#title"), "盲盒称重");
    await click("#jump");
    assert.equal(await get("#now"), "1.70");
    assert.ok(+(await get("#val1")) > +(await get("#val0")));
    await click('#twin button[data-key="both"]');
    await click("#badges button >> nth=1");
    assert.ok(+(await get("#val1")) < +(await get("#val0")));
    await click('#twin button[data-key="A"]');
    await click("#compare");
    await seek(4.3);
    assert.equal(await get("#tag0"), "通过");
    assert.equal(await get("#tag1"), "送错箱子");
    await task("gate");
    await choose("stress");
    await click('#modes button[data-key="masked"]');
    await click('#twin button[data-key="both"]');
    await seek(2);
    assert.equal(await get("#tag0"), "货物撞闸");
    assert.equal(await get("#tag1"), "下压过深");
    await task("beam");
    await click("#rescue");
    await click("#jump");
    assert.equal(await get("#tag1"), "急刹");
    assert.match(await get("#command"), /braking\.py 1338953140 --stress --flip/);
    await seek(5.25);
    assert.equal(await get("#tag0"), "撞到端挡");
    assert.equal(await get("#tag1"), "通过");
    await choose("limit");
    await seek(5.25);
    for (const i of [0, 1]) assert.equal(await get("#tag" + i), "撞到端挡");
    await choose("standard");
    for (const angle of ["close", "wide", "top", "auto"])
      await click('#angles button[data-key="' + angle + '"]');
    for (let w of [1280, 1024, 820, 690, 390, 320]) {
      await p.setViewportSize({ width: w, height: 820 });
      await frame();
      const dims = await p.evaluate(() => {
        const s = document.querySelector("#screen"),
          a = s.getBoundingClientRect();
        return [document.documentElement.scrollWidth, s.width, s.height, a.width, a.height];
      });
      assert.ok(
        dims[0] <= w &&
          dims[1] > 0 &&
          dims[2] > 0 &&
          Math.abs(dims[1] - dims[3]) < 2 &&
          Math.abs(dims[2] - dims[4]) < 2,
        JSON.stringify(dims),
      );
    }
    await p.setViewportSize({ width: 1180, height: 850 });
    await p.selectOption("#speed", "1.5");
    await click("#restart");
    await p.waitForFunction(() => Number(document.querySelector("#now").textContent) > 0.2);
    await click("#play");
    assert.equal(await p.locator("#play").getAttribute("aria-label"), "播放");
    await seek(1.5);
    await p.focus("#screen");
    await p.keyboard.press("ArrowRight");
    await frame();
    assert.equal(await get("#now"), "1.60");
    assert.match(await get("#followup"), /505/);
    for (const path of process.argv.slice(2)) {
      const other = await context.newPage();
      other.on("request", (r) => {
        if (!/^(blob|data):/.test(r.url())) requests.push(r.url());
      });
      other.on("pageerror", (e) => errors.push(String(e)));
      await other.setContent(read(path));
      await other.waitForSelector("body[data-ready=true]");
      assert.equal(await other.inputValue("#level"), "custom");
      assert.equal(await other.locator("#badges button").count(), 2);
      assert.match(await other.locator("#command").innerText(), /replay_case/);
      assert.match(await other.locator("#focus").innerText(), /我的策略/);
      await other.locator("#time").evaluate((e) => {
        e.value = e.max;
        e.dispatchEvent(new Event("input"));
      });
      await other.waitForSelector(".flag.win, .flag.loss");
      console.log(path, await other.locator(".flag").allInnerTexts());
      await other.click("#compare");
      await other.click("#twin button[data-key=both]");
      await other.click("#badges button >> nth=1");
      await other.selectOption("#level", "standard");
      assert.equal(await other.locator("#badges button").count(), 1);
      await other.selectOption("#level", "custom");
      assert.equal(await other.locator("#badges button").count(), 2);
      await other.close();
    }
    assert.deepEqual(requests, []);
    assert.deepEqual(errors, []);
    console.log(
      "40 embedded trajectories, matched starting geometry, offline controls, 6 viewport widths. No errors or network requests.",
    );
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
