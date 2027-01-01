const fs = require("node:fs");
const { read, bundle, packed } = require("./common.cjs");
process.chdir(__dirname);
const licenses = ["../LICENSE", "../assets/LICENSE", "node_modules/three/LICENSE"]
  .map(read)
  .join("\n\n")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;");
const html = read("page.html")
  .replace("__LICENSES__", () => licenses)
  .replace("__DATA__", () => packed())
  .replace("__APP__", () => bundle("app.js").replace(/<\/script/gi, "<\\/script"));
fs.mkdirSync("../media", { recursive: true });
fs.writeFileSync("../media/replay.html", html);
console.log("Offline replay", Buffer.byteLength(html), "bytes");
