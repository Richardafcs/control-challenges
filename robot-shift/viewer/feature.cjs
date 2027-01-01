// Offline feature render. One time coordinate for the visual and sound cuts.
const fs = require("node:fs");
const path = require("node:path");
const zlib = require("node:zlib");
const strict = require("node:assert/strict");
const { launch, json, bundle } = require("./common.cjs");
const args = process.argv.slice(2);
const ROOT = path.resolve(__dirname, "..");
process.chdir(ROOT);
const param = (key, fallback) => (args.includes(key) ? args[args.indexOf(key) + 1] : fallback);
const FPS = 30,
  TOTAL = 88 * FPS;
const still = args.includes("--still"),
  poster = still ? "still" : args.includes("--cover"),
  proof = poster || args.includes("--proof") || args.includes("--at");
const directory = path.resolve(param("--dir", proof ? "work/proofs" : "work/features"));
const stamp = (sec) => Math.round(sec * FPS);
const output = (n) => path.join(directory, String(n).padStart(5, "0") + ".jpg");
const width = Number(param("--width", proof && !poster ? 960 : 1920));
const height = (width * 9) / 16;
strict.ok(Number.isInteger(height) && height >= 180);
const initial = Number(param("--start", 0)),
  final = Number(param("--end", 88));
const defaultProof = [
  0.3, 1.65, 3.7, 4.45, 5.62, 6.6, 7.52, 8.68, 9.55, 10.1, 11.65, 12.4, 14.6, 15.78, 17.7, 19.3, 20.8,
  22.85, 23.48, 24.16, 25.6, 27.76, 28.26, 29.4, 30.49, 31.7, 32.63, 34.8, 36.8, 38.7, 39.91, 40.7, 42.9,
  44.4, 45.17, 46.9, 47.91, 48.72, 49.89, 51.5, 53.7, 55.58, 56.33, 57.95, 59.43, 60.52, 62.87, 63.64,
  64.27, 65.69, 67.75, 68.25, 69.72, 72.89, 75.7, 78.96, 79.75, 80.31, 81.2, 82.4, 84.71, 85.77, 86.99,
  87.9,
];
function pack() {
  const rgb = json("work/rally-data.json");
  const beam = json("work/guard-data.json");
  const early = json("work/clips.json");
  const gaps = json("results/adaptive/clearance.json").slice(0, 7);
  const stats = json("results/adaptive/summary.json").groups;
  const groups = json("results/rally/summary.json").groups;
  const endurance = json("results/endurance/summary.json").groups;
  const r = rgb.clips;
  const audit = json("results/rally/vision.json").observations.find(
    (a) => a.seed === r[2].score.seed && a.mode === "stress",
  );
  strict.deepEqual([audit.gust_s, audit.frame_ms, audit.action_ms], [0.424, 26, 26]);
  strict.equal(r[0].events.filter((e) => e.kind === "hit").length, 25);
  strict.equal(r[0].events.filter((e) => e.kind === "clear").length, 24);
  strict.deepEqual(
    r[1].events.filter((e) => e.kind === "hit").map((e) => e.time),
    r[0].events
      .filter((e) => e.kind === "hit")
      .slice(0, 9)
      .map((e) => e.time),
  );
  strict.equal(Math.round(1e5 * (r[1].series[51].intent[3] - r[2].series[51].intent[3])), 3341);
  strict.deepEqual([r[2].score.seconds, r[5].score.seconds, r[6].score.seconds], [3.784, 1.304, 1.32]);
  strict.deepEqual([r[2].events[0].time, r[2].events[3].time, r[2].events[4].time], [0.214, 0.598, 0.838]);
  strict.deepEqual([r[2].events[2].dv[1], r[3].events[2].dv[1]], Array(2).fill(-r[1].events[2].dv[1]));
  strict.deepEqual(
    r[2].series.slice(0, 45).map((g) => g.rgb),
    r[1].series.slice(0, 45).map((g) => g.rgb),
  );
  strict.notDeepEqual(r[2].series[45].rgb, r[1].series[45].rgb);
  strict.ok(r[2].series.slice(72, 213).every((z, k) => Math.abs((k + 70) / 100 - z.stamp) < 1e-6));
  strict.deepEqual(
    r.slice(0, 7).map((c) => c.score.completed),
    [24, 8, 8, 1, 8, 2, 2],
  );
  strict.ok(
    r[1].score.seed === r[2].score.seed &&
      r[2].score.seed === r[3].score.seed &&
      r[2].score.flip &&
      r[3].score.flip,
  );
  strict.ok(r[4].score.seed === r[5].score.seed && r[4].score.seed === r[6].score.seed);
  strict.equal(r[2].events.find((e) => e.kind === "wind").time, 0.424);
  strict.equal(r[3].score.seconds, 0.806);
  strict.equal(r[0].score.seconds, 11.066);
  strict.equal(gaps[4].gap_mm, 4.0955);
  strict.equal(beam.clips["10b"].score.seed, 3232695491926930);
  const main = stats
    .filter((g) => g.set === "stress" || g.set === "shift_edge")
    .map((g) => g.adaptive.both);
  const compare = (mode, control) =>
    groups.find((g) => g.mode === mode && g.control === control && g.goal === 8).both;
  const stress = [compare("stress", "transfer"), compare("stress", "player")];
  const shift = [compare("shift", "fixed_period"), compare("shift", "player")];
  const long = endurance.map((g) =>
    g.checkpoints.filter((x) => [8, 24, 64].includes(x.goal)).map((x) => x.both),
  );
  strict.deepEqual(
    [main, stress, shift, long],
    [
      [4095, 262],
      [0, 255],
      [60, 233],
      [
        [128, 126, 121],
        [112, 100, 76],
      ],
    ],
  );
  const clips = {
    weigh: early.clips["weigh/standard/A/reference"],
    gate: early.clips["gate/stress/A/reference"],
    old: beam.clips["4a"],
    rescue: beam.clips["4b"],
    miss: beam.clips["10b"],
  };
  rgb.clips = r.slice(0, 7);
  strict.equal(clips.old.score.events.end_stop, 3.1);
  strict.equal(clips.miss.score.events.end_stop, 3.014);
  strict.deepEqual(
    [gaps[4].nearest_s, clips.rescue.score.kick_s, clips.rescue.score.seed],
    [3.166, 2.7, gaps[4].seed],
  );
  strict.equal(clips.gate.score.held_ms, 210);
  const timeline = {
    fps: FPS,
    duration: 88,
    gaps,
    main,
    stress,
    shift,
    long,
    audit,
    actions: Object.fromEntries(Object.entries(clips).map(([k, c]) => [k, c.score])),
    rallies: rgb.clips.map((c) => ({ score: c.score, events: c.events })),
  };
  fs.mkdirSync("work", { recursive: true });
  fs.writeFileSync("work/feature-events.json", JSON.stringify(timeline, null, 2) + "\n");
  // The eye inset uses the actual B inputs. Other views need only poses and geometry.
  rgb.clips.forEach((rec, i) =>
    rec.series.forEach((row) => {
      if (i !== 2) delete row.rgb;
    }),
  );
  const data = {
    rgb,
    base: { rate: early.rate, scale: early.scale, clips },
    meshes: json("viewer/meshes.json"),
    gaps,
    main,
    stress,
    shift,
    long,
  };
  return zlib.gzipSync(JSON.stringify(data), { level: 4 }).toString("base64");
}
async function run() {
  fs.mkdirSync(directory, { recursive: true });
  const input = pack();
  if (args.includes("--data")) return;
  let frames =
    still && args.includes("--at")
      ? param("--at", "").split(",").map(Number).map(stamp)
      : poster
        ? [still ? 12 : 0]
        : proof
          ? (args.includes("--at") ? param("--at", "").split(",").map(Number) : defaultProof).map(stamp)
          : Array.from({ length: stamp(final) - stamp(initial) }, (_, i) => i + stamp(initial));
  strict.ok(frames.every((x) => Number.isInteger(x) && x >= 0 && x < TOTAL));
  if (!proof && !args.includes("--force")) frames = frames.filter((f) => !fs.existsSync(output(f)));
  if (!frames.length) return;
  console.log(frames.length, "frames", width + "x" + height, "from", frames[0], "to", frames.at(-1));
  const browser = await launch();
  try {
    const page = await browser.newPage({ offline: true, viewport: { width, height } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (e) => {
      if (e.type() === "error") errors.push(e.text().slice(0, 210));
    });
    await page.setContent(
      '<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8"><style>body{margin:0}canvas{display:none}</style></head><body></body></html>',
    );
    await page.addScriptTag({ content: bundle("feature.js") });
    await page.evaluate(async ({ input, width, height }) => window.boot(input, width, height), {
      input,
      width,
      height,
    });
    const start = Date.now();
    for (const [j, n] of frames.entries()) {
      const path = still
        ? args.includes("--at")
          ? output(n)
          : "work/rally-still.jpg"
        : poster
          ? "work/cover.jpg"
          : output(n);
      const encoded = await page.evaluate(({ n, poster, fps }) => window.expose(n / fps, poster), {
        n,
        poster,
        fps: FPS,
      });
      if (errors.length) throw Error(errors.join("\n"));
      const data = Buffer.from(encoded, "base64");
      if (data.length < 2000 || data.readUInt16BE(data.length - 2) !== 0xffd9)
        throw Error("incomplete jpeg");
      fs.writeFileSync(path + ".tmp", data);
      fs.renameSync(path + ".tmp", path);
      if (proof || j === 0 || (j + 1) % 60 === 0 || j === frames.length - 1)
        console.log(
          "frame",
          n,
          "sec",
          (n / FPS).toFixed(2),
          Math.round((Date.now() - start) / (j + 1)),
          "ms/frame",
          j + 1 + "/" + frames.length,
        );
    }
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
