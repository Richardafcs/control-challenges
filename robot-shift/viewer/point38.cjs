// Vertical postscript. Every shot is drawn from the distributed same-wind replay.
const { read, json, launch, bundle } = require("./common.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const zlib = require("node:zlib");
process.chdir(path.resolve(__dirname, ".."));
const argv = process.argv.slice(2);
const has = (k) => argv.includes(k);
const val = (k, d) => (has(k) ? argv[argv.indexOf(k) + 1] : d);
const fps = 30,
  length = 34,
  first = Number(val("--start", 0)),
  end = Number(val("--end", length));
const proof = has("--at") || has("--proof");
const width = proof ? 540 : 1080,
  height = (width * 16) / 9;
const folder = path.resolve(proof ? "work/point38-proof" : "work/point38");
const file = (n) => path.join(folder, String(n).padStart(5, "0") + ".jpg");
const frame = (t) => Math.round(fps * t);
const picks = [
  0, 0.65, 1.6, 2.3, 3.25, 3.42, 4.5, 5.18, 5.4, 5.85, 6.9, 7.5, 8.68, 9.25, 9.85, 10.4, 11.82, 12.6, 13.67,
  14.32, 15.1, 16.08, 17.3, 17.73, 18.88, 19.98, 20.47, 21.68, 23.4, 23.67, 24.7, 26.4, 28.7, 29.2, 30.3,
  31.9, 33.3, 33.88,
];
function inputs(includeLast) {
  const src = read("media/late-roll.html")
    .split('<script id="payload" type="application/octet-stream">')[1]
    .split("</script>")[0];
  const data = JSON.parse(zlib.gunzipSync(Buffer.from(src, "base64")));
  const [a, b] = data.clips;
  assert.deepEqual(
    data.clips.map((c) => [c.score.seed, c.score.flip, c.duel.key, c.score.completed, c.score.seconds]),
    [
      [7632236032492753, false, "player", 37, 16.484],
      [7632236032492753, false, "roll", 64, 28.134],
    ],
  );
  assert.deepEqual(
    [a.duel.start, a.series[55].stamp, a.series[55].tilt, b.series[55].tilt],
    [0.55, 0.52, -1.26447, -1.5633],
  );
  assert.deepEqual(
    a.series.slice(0, 56).map((e) => e.rgb),
    b.series.slice(0, 56).map((e) => e.rgb),
  );
  for (const c of data.clips)
    assert.deepEqual(
      c.events
        .filter((e) => e.kind === "hit")
        .slice(0, 2)
        .map((e) => e.time),
      [0.21, 0.616],
    );
  const cross = b.events.filter((e) => e.kind === "clear")[37];
  assert.deepEqual([a.score.gate_mm, cross.time, Math.round(cross.margin * 1e6)], [-0.124, 16.57, 25219]);
  assert.equal(b.events.filter((e) => e.kind === "hit")[38].time, 16.786);
  const report = json("results/follow/summary.json").groups.shift;
  const all = read("results/follow/trials.jsonl")
    .trim()
    .split("\n")
    .map((t) => JSON.parse(t))
    .filter((r) => r.mode === "shift");
  const pairSet = json("results/follow/plan.json").sets.shift;
  assert.equal(pairSet[4], a.score.seed);
  const names = ["player", "serve", "roll", "follow"];
  data.matrix = names.map((name, k) => {
    const flags = pairSet.map((seed, i) => {
      const p = all.slice(8 * i + k * 2, 8 * i + k * 2 + 2);
      assert.deepEqual(
        p.map((r) => [r.seed, r.flip, r.control]),
        [
          [seed, false, name],
          [seed, true, name],
        ],
      );
      return p.every((r) => r.passed);
    });
    assert.equal(flags.filter(Boolean).length, report.controls[name].full.both);
    return flags;
  });
  assert.deepEqual(
    data.matrix.map((row) => row.filter(Boolean).length),
    [64, 72, 121, 128],
  );
  if (includeLast) {
    const final = json("results/holdout/summary.json");
    const cases = read("results/holdout/trials.jsonl")
      .trim()
      .split("\n")
      .map((t) => JSON.parse(t));
    const ids = json("results/holdout/plan.json").seeds;
    assert.equal(ids.length, 1024);
    assert.equal(cases.length, 2048);
    const flags = ids.map((s, i) => {
      const p = cases.slice(2 * i, 2 * i + 2);
      assert.deepEqual(
        p.map((r) => [r.seed, r.flip, r.control, r.mode]),
        [
          [s, false, "follow", "shift"],
          [s, true, "follow", "shift"],
        ],
      );
      return p.every((r) => r.passed) ? (p.every((r) => r.gate_mm >= 5) ? 2 : 1) : 0;
    });
    assert.equal(flags.filter(Boolean).length, final.full.both);
    assert.equal(flags.filter((v) => v === 2).length, final.both_at_least_mm["5"]);
    data.holdout = {
      flags,
      both: final.full.both,
      safe: final.both_at_least_mm["5"],
      ci: final.full.wilson95,
    };
  }
  for (const c of data.clips) for (const [i, row] of c.series.entries()) if (i !== 55) delete row.rgb;
  return zlib.gzipSync(JSON.stringify(data), { level: 3 }).toString("base64");
}
async function render() {
  assert(first >= 0 && end <= length && end > first);
  const list = has("--at") ? val("--at").split(",").map(Number) : picks;
  let frames = proof
    ? list.filter((t) => t >= first && t < end).map(frame)
    : Array.from({ length: frame(end) - frame(first) }, (_, i) => frame(first) + i);
  assert(frames.every((n) => n >= 0 && n < fps * length && Number.isInteger(n)));
  const input = inputs(frames.some((n) => n >= 29 * fps));
  if (has("--verify")) {
    console.log("Validated clocks, observations, pairing and scores for the vertical edit.");
    return;
  }
  if (!proof && !has("--force")) frames = frames.filter((n) => !fs.existsSync(file(n)));
  if (!frames.length) return;
  fs.mkdirSync(folder, { recursive: true });
  const b = await launch();
  try {
    const p = await b.newPage({ offline: true, viewport: { width, height } }),
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("request", (r) => {
      if (!/^(blob:|data:)/.test(r.url())) errors.push(r.url().slice(0, 60));
    });
    p.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text().slice(0, 180));
    });
    await p.setContent('<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><body></body></html>');
    await p.addScriptTag({ content: bundle("point38.js") });
    await p.evaluate(async ({ input, width, height }) => window.boot(input, width, height), {
      input,
      width,
      height,
    });
    const start = Date.now();
    for (const [i, n] of frames.entries()) {
      const blob = await p.evaluate((t) => window.expose(t), n / fps);
      if (errors.length) throw Error(errors.join("\n"));
      const buf = Buffer.from(blob, "base64"),
        out = file(n);
      assert.ok(buf.length > 2800 && buf.readUInt16BE(buf.length - 2) === 0xffd9);
      fs.writeFileSync(out + ".tmp", buf);
      fs.renameSync(out + ".tmp", out);
      if (proof || i % 60 === 0 || i === frames.length - 1)
        console.log(
          n,
          (n / fps).toFixed(3),
          i + 1,
          "/",
          frames.length,
          Math.round((Date.now() - start) / (i + 1)),
          "ms/frame",
        );
    }
  } finally {
    await b.close();
  }
}
render().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
