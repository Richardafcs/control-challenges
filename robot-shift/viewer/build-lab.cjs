// Each output contains all recorded observations, 3D assets, library code and licences.
const fs = require("node:fs");
const zlib = require("node:zlib");
const { read, json, bundle } = require("./common.cjs");
const [type, source, target] = process.argv.slice(2);
if (!["rally", "guard"].includes(type) || !target) throw Error("Use rally|guard data.json output.html");
const data = json(source);
const out = require("node:path").resolve(target);
process.chdir(__dirname);
data.meshes = json("meshes.json");
const licenses = ["../LICENSE", "../assets/LICENSE", "node_modules/three/LICENSE"]
  .map(read)
  .join("\n\n")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;");
const payload = zlib.gzipSync(Buffer.from(JSON.stringify(data)), { level: 9 }).toString("base64");
const html = read(type + ".html")
  .replace("__STYLE__", () => read("lab.css"))
  .replace("__LICENSES__", () => licenses)
  .replace("__DATA__", () => payload)
  .replace("__APP__", () => bundle(type + ".js").replace(/<\/script/gi, "<\\/script"));
fs.writeFileSync(out, html);
console.log("Wrote", target, Buffer.byteLength(html), "bytes");
