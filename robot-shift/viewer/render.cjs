const fs = require("node:fs");
const { once } = require("node:events");
const { spawn } = require("node:child_process");
const { launch, packed, bundle } = require("./common.cjs");
process.chdir(__dirname);
const fps = 24,
  proof = process.argv.includes("--proof");
const frame = (page, index, local) => page.evaluate((x) => window.filmFrame(x), { index, local });
async function run() {
  const browser = await launch();
  let ff;
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    page.on("pageerror", (e) => console.error(e));
    await page.setContent(
      '<!doctype html><html lang="zh-Hans"><meta charset="UTF-8"><canvas id="render"></canvas><canvas id="film"></canvas></html>',
    );
    await page.addScriptTag({ content: bundle("film.js") });
    const lengths = await page.evaluate((s) => window.filmInit(s), packed());
    const frames = lengths.map((t) => Math.round(t * fps));
    const total = frames.reduce((x, y) => x + y, 0);
    const start = Date.now();
    let done = 0;
    if (proof) {
      const shots = [
        [0, 0.03],
        [0, 2.9],
        [0, 5.1],
        [1, 0.7],
        [1, 2.27],
        [2, 2.8],
        [3, 3.25],
        [4, 2.32],
        [4, 5.5],
      ];
      for (let [i, t] of shots) {
        fs.writeFileSync(
          "../work/proof-" + i + "-" + t + ".jpg",
          Buffer.from(await frame(page, i, t), "base64"),
        );
      }
      console.log("Checked storyboard frames", shots.length);
      return;
    }
    fs.mkdirSync("../media", { recursive: true });
    ff = spawn(
      "ffmpeg",
      [
        "-v",
        "error",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        String(fps),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-threads",
        "3",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "../work/render.mp4",
      ],
      { stdio: ["pipe", "ignore", "inherit"] },
    );
    const complete = once(ff, "close");
    for (let i = 0; i < frames.length; i++) {
      for (let j = 0; j < frames[i]; j++) {
        const jpg = Buffer.from(await frame(page, i, j / fps), "base64");
        if (!ff.stdin.write(jpg)) await once(ff.stdin, "drain");
        if (++done % 48 === 0 || done === 1 || done === total)
          console.log(done, "of", total, Math.round((Date.now() - start) / done), "ms per frame");
      }
    }
    ff.stdin.end();
    const [exit] = await complete;
    if (exit) throw new Error("ffmpeg exited " + exit);
    fs.renameSync("../work/render.mp4", "../media/demo.mp4");
  } finally {
    if (ff && !ff.stdin.writableEnded) ff.stdin.end();
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
