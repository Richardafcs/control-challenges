const fs = require("node:fs");
const zlib = require("node:zlib");
const esbuild = require("esbuild");
const { chromium } = require("playwright-core");

const read = (file) => fs.readFileSync(file, "utf8");
const json = (file) => JSON.parse(read(file));
function packed() {
  const data = json("../work/clips.json");
  data.meshes = json("meshes.json");
  data.groups = json("../results/summary.json").groups;
  data.confirmation = json("../results/confirmation/summary.json").groups;
  return zlib.gzipSync(Buffer.from(JSON.stringify(data)), { level: 9 }).toString("base64");
}
function bundle(name) {
  return esbuild.buildSync({
    absWorkingDir: __dirname,
    entryPoints: [name],
    bundle: true,
    platform: "browser",
    target: "es2021",
    format: "iife",
    minify: true,
    write: false,
    legalComments: "none",
  }).outputFiles[0].text;
}
function launch() {
  return chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
  });
}
module.exports = { read, json, packed, bundle, launch };
