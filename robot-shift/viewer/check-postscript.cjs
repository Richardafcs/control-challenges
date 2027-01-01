/* Test the actual offline map, MP4, and linked 3D views against the trial log.
   Use --root <unpacked robot-shift> to test an extracted release. */
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { launch, read, json } = require("./common.cjs");
const opt = process.argv.indexOf("--root");
const repo = opt < 0 ? path.resolve(__dirname, "..") : path.resolve(process.argv[opt + 1]);
const file = (...p) => path.join(repo, ...p);
const media = (name) => file("media", name);
const issues = [];
const screens = process.argv.includes("--screens");
const dest = path.resolve(__dirname, "../work");
const trials = read(file("results/holdout/trials.jsonl"))
  .trim()
  .split("\n")
  .map((s) => JSON.parse(s));
const result = json(file("results/holdout/summary.json"));
const example = result.failed_episodes[0] || result.closest_success;
const format = (n) => n.toLocaleString("en-US");
const thousandths = (n) => Math.round(n * 1000);
const coords = (p, q) => "#" + new URLSearchParams({ pair: p, step: q });
const id = (n) => (n - 1) * 2;
const expected = Array.from({ length: 1024 }, (_, i) => {
  const pair = trials.slice(2 * i, 2 * i + 2);
  assert.equal(pair.length, 2);
  return pair.some((r) => !r.passed) ? 0 : pair.some((r) => r.gate_mm < 5) ? 1 : 2;
});

async function tab(browser, hash = "") {
  const p = await browser.newPage({ offline: true, viewport: { width: 1348, height: 920 } });
  p.setDefaultTimeout(120000);
  p.on("request", (r) => {
    if (!/^(blob:|data:)/.test(r.url())) issues.push(r.url().slice(0, 72));
  });
  p.on("pageerror", (err) => issues.push(err.message));
  if (hash) {
    await p.evaluate(async (fragment) => {
      const done = new Promise((resolve) => addEventListener("hashchange", resolve, { once: true }));
      location.hash = fragment;
      await done;
    }, hash);
  }
  return p;
}
async function snap(p, tag) {
  if (!screens) return;
  fs.mkdirSync(dest, { recursive: true });
  await p.screenshot({
    path: path.join(dest, "point38-" + tag + ".jpg"),
    type: "jpeg",
    quality: 92,
    fullPage: true,
  });
}
async function map(p) {
  const source = read(media("point38.html"));
  const poster = "data:image/jpeg;base64," + fs.readFileSync(media("point38.jpg")).toString("base64");
  assert(source.includes('src="../media/point38.mp4"'));
  await p.setContent(
    source.replace('src="../media/point38.mp4"', "").replace("../media/point38.jpg", poster),
  );
  await p.waitForFunction(() => document.querySelectorAll("#matrix i").length === 1024);
  const info = await p.evaluate(() => JSON.parse(document.querySelector("#records").textContent));
  assert.equal(info.rows.length, 1024);
  assert.deepEqual([info.index, info.side, info.ci], [example.number, example.wind, result.full.wilson95]);
  assert.equal(info.cues.length, 14);
  for (const [i, [seed, a, b]] of info.rows.entries()) {
    for (const [j, rec] of [a, b].entries()) {
      const r = trials[2 * i + j];
      assert.deepEqual([seed, !!j, "shift", "follow"], [r.seed, r.flip, r.mode, r.control]);
      assert.deepEqual(rec, {
        t: r.return_s.map(thousandths),
        m: r.window_mm.map(thousandths),
        end: thousandths(r.seconds),
        reason: r.reason,
      });
    }
  }
  assert.deepEqual(
    await p.locator("#matrix i").evaluateAll((ns) => ns.map((x) => Number(x.dataset.kind))),
    expected,
  );
  assert.equal(await p.locator("#total").textContent(), format(result.full.both) + " / 1,024");
  assert.equal(
    await p.locator("#percent").textContent(),
    ((100 * result.full.both) / 1024).toFixed(2) + "%",
  );
  const featured = trials[id(info.index) + Number(info.side === "B")];
  const target = featured.passed
    ? featured.window_mm.indexOf(featured.gate_mm) + 1
    : featured.completed + 1;
  const chosen = async () => Number(await p.locator("#pair").inputValue()) + 1;
  const shot = async () => Number(await p.locator("#scrub").inputValue());
  assert.deepEqual([await chosen(), await shot()], [info.index, target]);
  assert((await p.locator("#at").textContent()).includes(featured.gate_mm.toFixed(3) + " mm"));
  const hash = "#clip=3&t=" + (info.moment / 1000).toFixed(3);
  const solo = hash.replace("clip=3", "clip=" + (info.side === "A" ? 1 : 2));
  assert.equal(await p.locator("#limit").getAttribute("href"), "../media/limit.html" + hash);
  assert.equal(await p.locator("#single").getAttribute("href"), "../media/limit.html" + solo);
  if (!featured.passed) assert.equal(info.moment, thousandths(featured.seconds));
  for (const width of [1348, 1120, 940, 880, 812, 724, 670, 480, 420, 390, 320]) {
    await p.setViewportSize({ width, height: 920 });
    const dimensions = await p.evaluate(() => [
      document.body.scrollWidth,
      ...Array.from(
        document.querySelectorAll(
          "html,body,header,nav,article,.map,.row,#legend,#interval,#linked,#map,#jumpers,.profile,figcaption,section,h1,h2,footer,.links,.stats,.pick,#stops",
        ),
      )
        .filter((m) => m.scrollWidth > m.clientWidth + 2)
        .map((m) => m.className || m.id || m.tagName),
    ]);
    assert.deepEqual(dimensions, [width]);
    if ([1348, 390, 320].includes(width)) await snap(p, "page-" + width);
    await p.locator("#matrix").press("Home");
    await p.locator("#matrix").press("ArrowDown");
    const cols = await p
      .locator("#matrix")
      .evaluate((n) => getComputedStyle(n).gridTemplateColumns.split(" ").length);
    assert([32, 64].includes(cols));
    assert.equal(await chosen(), 1 + cols);
    await p.locator("#featured").click();
  }
  await p.setViewportSize({ width: 1240, height: 890 });
  await p.locator("#matrix").press("End");
  assert.equal(await chosen(), 1024);
  await p.locator("#next").click();
  assert.equal(await chosen(), 1);
  await p.locator("#prev").click();
  assert.equal(await chosen(), 1024);
  for (const k of [0, 1, 2]) {
    const b = p.locator('#legend button[data-kind="' + k + '"]');
    const n = expected.filter((v) => k === v).length;
    assert.equal(await b.locator("b").textContent(), format(n));
    assert.equal(await b.isDisabled(), !n);
    if (n) {
      await b.click();
      assert.equal(expected[(await chosen()) - 1], k);
    }
  }
  const stops = new Map();
  for (const entry of result.failed_episodes) {
    const i = entry.number;
    stops.set(i, Math.min(entry.completed + 1, stops.get(i) ?? 65));
  }
  const categories = [...new Set(stops.values())].sort((a, b) => a - b);
  assert.deepEqual(
    categories,
    await p.locator("[data-stop]").evaluateAll((ns) => ns.map((o) => Number(o.dataset.stop))),
  );
  for (const n of categories) {
    const ids = [...stops].filter(([, step]) => step === n).map(([i]) => i);
    const btn = p.locator('[data-stop="' + n + '"]');
    assert.equal(await btn.textContent(), "第 " + n + " 次 · " + ids.length + " 对");
    const seen = [];
    for (const _ of ids) {
      await btn.click();
      seen.push(await chosen());
      assert.equal(await shot(), n);
    }
    assert.deepEqual(
      seen.sort((a, b) => a - b),
      ids,
    );
  }
  await p.locator("#matrix i").nth(66).click();
  assert.equal(await chosen(), 67);
  await p.locator("#pair").selectOption("32");
  assert.equal(await chosen(), 33);
  await p.locator("#scrub").press("End");
  assert.equal(await shot(), 64);
  assert.equal(await p.locator("#permalink").getAttribute("href"), coords(33, 64));
  await p.evaluate((fragment) => (location.hash = fragment), coords(42, 9));
  await p.waitForFunction(() => document.querySelector("#scrub").value === "9");
  assert.equal(await chosen(), 42);
  assert((await p.locator("#command").textContent()).includes(String(trials[id(42)].seed)));
  await p.locator("#featured").click();
  assert.deepEqual([await chosen(), await shot()], [info.index, target]);
  await p.locator("#scrub").press("Home");
  await p.locator("#focus").click();
  assert.equal(await shot(), target);
  return { hash, solo, ms: info.moment };
}

async function movie(p, hash) {
  // Load the distributed bytes without a network request or a web server.
  await p.evaluate(
    (data) => {
      const v = document.querySelector("video");
      const buf = Uint8Array.fromBase64
        ? Uint8Array.fromBase64(data)
        : Uint8Array.from(atob(data), (x) => x.charCodeAt(0));
      v.src = URL.createObjectURL(new Blob([buf], { type: "video/mp4" }));
    },
    fs.readFileSync(media("point38.mp4")).toString("base64"),
  );
  await p.waitForFunction(() => document.querySelector("video").readyState >= 1);
  const meta = await p.evaluate(() => {
    const v = document.querySelector("video"),
      cc = [...v.textTracks].find((t) => t.language.startsWith("en"));
    if (!cc) return [];
    cc.mode = "hidden";
    const n = cc.cues?.length;
    cc.mode = "disabled";
    return [Math.round(1000 * v.duration), v.videoWidth, v.videoHeight, n];
  });
  assert.deepEqual(meta, [34000, 1080, 1920, 14]);
  const chapters = await p.locator("[data-at]").all();
  assert.equal(chapters.length, 5);
  for (const ch of chapters) {
    const at = Number(await ch.getAttribute("data-at"));
    await ch.click();
    await p.waitForFunction((t) => {
      const v = document.querySelector("video");
      return v.currentTime > t && v.currentTime < t + 2 && v.readyState >= 2 && !v.paused;
    }, at);
    await p.evaluate(() => document.querySelector("video").pause());
    assert.equal(await ch.getAttribute("aria-current"), "true");
  }
  const scenes = [
    [0, "16.484"],
    [3.4, "0.440"],
    [5.3, "0.550&diff=1"],
    [9.2, "0.616"],
    [12.3, "14.284"],
    [14.2, "16.256"],
    [17.2, "16.484"],
    [17.63, "16.570"],
    [18.71, "16.786"],
    [20.2, "28.134"],
    [23.5, null, "follow.html#mode=shift&pair=5&step=38"],
    [29, null, "limit.html" + hash],
  ];
  for (const [t, sim, alt] of scenes) {
    await p.evaluate((x) => (document.querySelector("video").currentTime = x), t + 0.08);
    await p.waitForFunction((x) => {
      const v = document.querySelector("video");
      return !v.seeking && v.readyState >= 2 && Math.abs(v.currentTime - x) < 0.004;
    }, t + 0.08);
    assert.equal(
      await p.locator("#linked").getAttribute("href"),
      "../media/" + (alt || "late-roll.html#clip=3&t=" + sim),
    );
    if (t === 17.63 || t === 29) await snap(p, "movie-" + t);
  }
}

async function deepLinks(b, cue) {
  for (const [name, hash, i, t] of [
    ["limit", cue.hash, 2, cue.ms / 1000],
    ["limit", cue.solo, Number(example.wind === "B"), cue.ms / 1000],
    ["late-roll", "#clip=3&t=16.484", 2, 16.484],
  ]) {
    const p = await tab(b, hash);
    await p.setContent(read(media(name + ".html")));
    await p.waitForFunction(() => window.lab && lab.clips);
    const x = await p.evaluate(() => ({
      i: lab.current,
      t: lab.time,
      playing: lab.playing,
      seed: lab.clips[0].score.seed,
      traces: lab.clips
        .slice(0, 2)
        .map((r) => r.events.filter((e) => e.kind === "clear").map((e) => e.time)),
    }));
    assert.deepEqual([x.i, x.t, x.playing], [i, t, false]);
    if (name === "limit") {
      assert.equal(x.seed, example.seed);
      if (example.reason === "pass") {
        const side = Number(example.wind === "B"),
          row = trials[id(example.number) + side];
        assert.equal(t, x.traces[side][row.window_mm.indexOf(row.gate_mm)]);
      }
      await snap(p, "replay-" + i);
    }
    await p.close();
  }
  const p = await tab(b, "#mode=shift&vs=serve&pair=28&step=63");
  await p.setContent(read(media("follow.html")));
  assert.equal(await p.locator("[data-policy=serve]").getAttribute("aria-pressed"), "true");
  assert.equal(await p.locator("#scrub").inputValue(), "63");
  assert((await p.locator("#readout").textContent()).startsWith("第 28 对"));
  await p.close();
}
async function main() {
  const b = await launch();
  try {
    const p = await tab(b);
    const cue = await map(p);
    await movie(p, cue.hash);
    await p.close();
    await deepLinks(b, cue);
    assert.deepEqual(issues, []);
    console.log(
      "Matched 2,048 trials and both replay modes, 11 widths, 12 linked moments, 5 video chapters and 14 subtitles offline.",
    );
  } finally {
    await b.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
