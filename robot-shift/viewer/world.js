import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { toCreasedNormals, mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const PI = Math.PI;
// Only the massless render details below are cosmetic. All link, finger and
// workpiece transforms are reconstructed from the measured rigid-body poses.
const ivory = 0xf1eee6,
  charcoal = 0x223039,
  steel = 0xb7c7c7,
  hot = 0xff5632;
const mint = 0x2ad9b7,
  amber = 0xffab25,
  navy = 0x162e41,
  blue = 0x488bdb;
const robot = {
  gray_mat: ivory,
  light_gray_mat: 0xe3ecee,
  light_medium_gray_mat: steel,
  dark_gray_mat: 0x25313b,
  darker_gray_mat: 0x19232e,
  red_mat: hot,
  black_mat: 0x111820,
  white_mat: ivory,
  light_blue: 0x87b7c9,
};
const v3 = (...v) => new T.Vector3(...v);
const mats = new Map();
function mat(c, rough = 0.62, metal = 0.05) {
  const key = [c, rough, metal].join();
  if (!mats.has(key))
    mats.set(key, new T.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal }));
  return mats.get(key);
}
const flat = (color, opacity = 1) =>
  new T.MeshBasicMaterial({ color, opacity, transparent: opacity < 1, depthWrite: opacity === 1 });
function bytes(str) {
  let s = atob(str),
    a = new Uint8Array(s.length);
  for (let i = 0; i < a.length; i++) a[i] = s.charCodeAt(i);
  return a;
}
export async function unpack(str) {
  let stream = new Blob([bytes(str)]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Response(stream).json();
}
function draw(parent, shape, material, p = [0, 0, 0], q, cast = true) {
  let o = new T.Mesh(shape, material);
  o.position.set(...p);
  if (q) o.quaternion.set(q[1], q[2], q[3], q[0]);
  o.castShadow = cast;
  o.receiveShadow = true;
  parent.add(o);
  return o;
}
function box(parent, dims, c, p, r = 0.001, q, cast = true) {
  const geo = r
    ? new RoundedBoxGeometry(...dims, 1, Math.min(r, 0.47 * Math.min(...dims)))
    : new T.BoxGeometry(...dims);
  return draw(parent, geo, c.isMaterial ? c : mat(c), p, q, cast);
}
function cyl(parent, rad, z, c, p) {
  let o = draw(parent, new T.CylinderGeometry(rad, rad, z, 48), c.isMaterial ? c : mat(c), p);
  o.rotateX(PI / 2);
  return o;
}
function texture(w, h, fn) {
  let canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  fn(canvas.getContext("2d"), w, h);
  let t = new T.CanvasTexture(canvas);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
function gridMap() {
  return texture(2720, 1656, (c, w, h) => {
    c.fillStyle = "#1c354d";
    c.fillRect(0, 0, w, h);
    c.translate(w / 2, h / 2);
    // 50 mm grid and 100 mm crosses.
    for (let i = -13; i <= 13; i++) {
      c.fillStyle = i % 2 ? "#244058" : "#2b455c";
      c.fillRect(i * 100, -h / 2, 1.5, h);
      c.fillRect(-w / 2, i * 100, w, 1.5);
    }
    c.fillStyle = "#52748a";
    for (let x = -6; x <= 6; x++)
      for (let y = -4; y <= 4; y++) {
        c.fillRect(x * 200 - 6, y * 200 - 0.5, 13, 1.8);
        c.fillRect(x * 200 - 0.5, y * 200 - 6, 1.8, 13);
      }
    // Printed ruler running along the near edge of the work zone.
    c.font = "16px monospace";
    c.textAlign = "center";
    for (let k = -36; k <= 36; k++) {
      const x = k * 20;
      c.fillStyle = k % 10 === 0 ? "#87a9bb" : "#456078";
      c.fillRect(x, 566, k % 5 ? 1.5 : 2.3, k % 10 === 0 ? 19 : k % 5 === 0 ? 12 : 7);
      if (k % 10 === 0) c.fillText((k * 10).toString(), x, 608);
    }
    c.font = "bold 19px monospace";
    c.textAlign = "left";
    c.fillStyle = "#8cabb9";
    c.fillText("R S   /   0 3", -1190, 694);
    for (let i = 0; i < 6; i++) c.fillRect(-1190 + 28 * i, 720, 16, 8);
    c.textAlign = "right";
    c.fillText("P I P E R    /    0 1", 1180, 704);
    c.fillRect(920, 718, 260, 3);
    for (let x of [-1, 1])
      for (let y of [-1, 1]) {
        c.fillStyle = "#7691a2";
        c.fillRect(x * 853, y * 533, 40 * x, -4 * y);
        c.fillRect(x * 893, y * 533, 4 * x, -40 * y);
      }
  });
}
function softShadow() {
  let t = texture(96, 96, (ctx, w, h) => {
    let g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    g.addColorStop(0, "rgba(0,0,0,1)");
    g.addColorStop(0.6, "rgba(0,0,0,.6)");
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  });
  return t;
}
function makeArm(meshes) {
  // Combine parts with the same link and material into one draw call.
  let parts = new Map(),
    root = Array.from({ length: 10 }, () => new T.Group());
  for (let [id, c, p, f] of meshes) {
    const pos = Float32Array.from(new Int16Array(bytes(p).buffer), (x) => x / 60000);
    const face = new Uint16Array(bytes(f).buffer);
    const g = new T.BufferGeometry();
    g.setAttribute("position", new T.BufferAttribute(pos, 3));
    g.setIndex(new T.BufferAttribute(face, 1));
    const key = id + "," + c;
    if (!parts.has(key)) parts.set(key, []);
    parts.get(key).push(toCreasedNormals(g, 0.68, 1e-5));
    g.dispose();
  }
  for (let [k, gs] of parts) {
    const [id, c] = k.split(",");
    const mesh = mergeGeometries(gs, false);
    mesh.userData.shared = true;
    const surface = mat(robot[c] || ivory, 0.44, c.includes("dark") ? 0.34 : 0.13);
    draw(root[+id], mesh, surface);
  }
  return root;
}
// Painted placement marks sit just above each collision surface.
function goal(parent, x, y, z, active = true, w = 0.067, h = 0.061) {
  const color = active ? 0x53ffcf : 0x9ec6d8;
  const ink = flat(color, active ? 0.93 : 0.58);
  const fade = flat(color, active ? 0.19 : 0.055);
  const h0 = z + 0.00008;
  draw(parent, new T.PlaneGeometry(w, h), fade, [x, y, h0], null, false);
  for (let sx of [-1, 1])
    for (let sy of [-1, 1]) {
      const span = 0.016,
        thick = 0.0022;
      box(
        parent,
        [span, thick, 0.0001],
        ink,
        [x + (sx * (w - span)) / 2, y + (sy * h) / 2, z + 0.00021],
        0,
        null,
        false,
      );
      box(
        parent,
        [thick, span, 0.0001],
        ink,
        [x + (sx * w) / 2, y + (sy * (h - span)) / 2, z + 0.00021],
        0,
        null,
        false,
      );
    }
  if (active) {
    const ring = draw(parent, new T.RingGeometry(0.007, 0.009, 32), ink, [x, y, z + 0.0002], null, false);
    draw(parent, new T.CircleGeometry(0.0022, 24), ink, [x, y, z + 0.00022], null, false);
  }
}
function parcel(group, half) {
  const [x, y, z] = half;
  box(group, [2 * x, 2 * y, 2 * z], mat(0xff9114, 0.46, 0.09), [0, 0, 0], 0.002);
  box(group, [2 * x + 0.0002, 2 * y + 0.0002, 0.006], 0xffc45c, [0, 0, z - 0.0031], 0.001);
  // Matching labels and bands reveal no information about the mass.
  box(group, [2 * x - 0.001, 0.007, 0.00045], 0xffe3ac, [0, 0, z + 0.00012], 0.0002);
  for (let side of [-1, 1]) {
    box(group, [0.006, 0.00035, 2 * z - 0.002], 0x87441f, [side * x * 0.62, -y - 0.00013, 0], 0);
    box(group, [0.006, 2 * y - 0.001, 0.00045], 0x87441f, [side * x * 0.62, 0, z + 0.00014], 0);
  }
  box(group, [0.014, 0.00038, 0.013], ivory, [0, -y - 0.00021, -0.002], 0.00012);
  for (let i = -2; i <= 2; i++) {
    box(group, [i % 2 ? 0.0016 : 0.0009, 0.00015, 0.008], charcoal, [i * 0.0023, -y - 0.0005, -0.002], 0);
  }
}
function physicalProps(rig) {
  const { rec, bodies, scene, lib } = rig;
  box(scene, [1.36, 0.828, 0.05], 0x0c2133, [0, 0, -0.0252], 0.006, undefined, false);
  const table = new T.MeshStandardMaterial({ map: lib.map, roughness: 0.86 });
  draw(scene, new T.PlaneGeometry(1.355, 0.823), table, [0, 0, 0], null, false);
  const find = (name) => rec.stations.find((s) => s[0] === name);
  if (rec.task === "weigh") {
    goal(scene, ...rec.target, 0);
    for (let [, x, y] of rec.stations) goal(scene, x, y, 0, false, 0.053, 0.047);
  }
  if (rec.task === "gate") {
    const [, u, v] = find("button"),
      [, x, gy] = find("gate");
    cyl(scene, 0.047, 0.006, navy, [u, v, 0.003]);
    cyl(scene, 0.0455, 0.003, steel, [u, v, 0.007]);
    // Compress the visual bellows with the actual sliding button.
    const bellows = new T.Group();
    scene.add(bellows);
    rig.spring = bellows;
    bellows.position.set(u, v, 0.007);
    cyl(bellows, 0.023, 1, 0x26475a, [0, 0, 0.5]);
    for (let i = 0; i < 10; i++) cyl(bellows, 0.028, 0.052, 0x45647a, [0, 0, (i + 0.5) * 0.1]);
    goal(scene, ...rec.target, 0.02, true, 0.064, 0.055);
    box(scene, [0.083, 0.012, 0.00026], 0x172737, [x, gy, 0.0201], 0, null, false);
    for (let s of [-1, 1]) {
      for (let j = 0; j < 8; j++)
        box(
          scene,
          [0.0018, 0.011, 0.00028],
          0x7db5c0,
          [x + s * 0.037, -0.207 + j * 0.035, 0.02012],
          0,
          null,
          false,
        );
    }
  }
  for (let g of rec.geoms) {
    const { name, size, pos, quat, body } = g,
      group = bodies[body],
      dims = size.map((x) => 2 * x);
    if (name === "table") continue;
    if (name.startsWith("foot")) {
      cyl(group, size[0], size[1] * 2, 0x1e2b34, pos);
      cyl(group, size[0] + 0.0003, 0.005, steel, [pos[0], pos[1], 2 * pos[2] - 0.004]);
      cyl(group, size[0] + 0.0003, 0.003, body === 0 ? mint : hot, [pos[0], pos[1], 0.009]);
    } else if (body >= 1 && body <= 18) {
      box(group, dims, 0x172631, pos, 0.00055, quat);
    } else if (name.startsWith("box") || name === "cargo") {
      parcel(group, size);
      let m = new T.MeshBasicMaterial({
        color: 0x000914,
        transparent: true,
        depthWrite: false,
        map: lib.shadow,
      });
      let sh = draw(scene, new T.PlaneGeometry(0.095, 0.095), m, [0, 0, 0.0005], null, false);
      sh.userData.height = name === "cargo" ? 0.02048 : 0.00046;
      rig.shadows.push([group, sh]);
    } else if (name === "deck") {
      box(group, dims, 0x425f76, pos, 0.002, quat);
    } else if (name.startsWith("guide")) {
      box(group, dims, steel, pos, 0.0016, quat);
      for (let y of [-0.21, 0.05]) cyl(group, 0.0032, 0.0007, navy, [pos[0], y, pos[2] + size[2]]);
    } else if (name === "key") {
      cyl(group, size[0], 2 * size[1], mint, pos);
      cyl(group, 0.033, 0.002, 0x0e837a, [0, 0, 0.0083]);
      cyl(group, 0.029, 0.002, 0x3ce4bc, [0, 0, 0.00864]);
      draw(group, new T.RingGeometry(0.012, 0.014, 48), flat(0xe8fff3), [0, 0, 0.0099], null, false);
    } else if (name === "barrier") {
      box(group, dims, 0xe83e23, pos, 0.001, quat);
      for (let i = -2; i <= 2; i++) {
        let stripe = box(group, [0.008, 0.0006, 0.046], 0xffe6a1, [i * 0.015, -size[1], 0.017], 0);
        stripe.rotation.y = 0.22;
        box(group, [0.008, 0.009, 0.00028], 0xffe6a1, [i * 0.015 + 0.005, 0, 0.04005], 0);
      }
    } else if (name === "pivot") {
      box(group, dims, 0x526e87, pos, 0.003, quat);
      let hub = cyl(group, 0.016, 0.068, steel, [pos[0], pos[1], pos[2] + 0.035]);
      hub.rotation.x = 0;
      let axle = cyl(group, 0.009, 0.07, navy, [pos[0], pos[1], pos[2] + 0.035]);
      axle.rotation.x = 0;
    } else if (name === "track") {
      box(group, dims, 0xb5c7d0, pos, 0.0012, quat);
      box(group, [0.404, 0.057, 0.00028], 0x355164, [0, 0, 0.00903], 0, null, false);
      let tx = rec.target[0];
      box(group, [0.024, 0.057, 0.00032], mint, [tx, 0, 0.00924], 0, null, false);
      for (let s of [-1, 1]) {
        box(group, [0.0018, 0.057, 0.00035], 0xf1ffff, [tx + s * 0.012, 0, 0.0094], 0, null, false);
        box(group, [0.025, 0.0006, 0.014], mint, [tx, s * 0.0351, 0.016], 0, null, false);
      }
    } else if (name.startsWith("rail")) {
      box(group, dims, 0x8da7b6, pos, 0.001, quat);
    } else if (name.startsWith("end")) {
      box(group, dims, hot, pos, 0.0012, quat);
    } else if (name.startsWith("pad")) {
      box(group, dims, 0x1aab9e, pos, 0.0025, quat);
      for (let i = -2; i <= 2; i++)
        box(group, [0.003, 0.046, 0.00044], 0x83ffe6, [pos[0] + i * 0.009, 0, 0.009], 0);
    } else if (name === "orb") {
      const r = size[0];
      draw(group, new T.SphereGeometry(r, 48, 32), mat(0xff7b13, 0.26, 0.22), pos);
      // Two radial bands follow the simulated ball quaternion.
      for (let off of [-0.004, 0.004]) {
        let band = draw(
          group,
          new T.TorusGeometry(Math.sqrt(r * r - off * off), 0.00093, 8, 60),
          mat(0xffe2a0),
          [0, off, 0],
        );
        band.rotation.x = PI / 2;
      }
      draw(group, new T.SphereGeometry(0.0034, 16, 10), mat(0x8f301e), [0, -0.02, 0]);
    } else throw new Error("Unmapped collider " + name);
  }
}
export function library(meshes) {
  return { arm: makeArm(meshes), map: gridMap(), shadow: softShadow() };
}
export function makeRig(rec, lib) {
  const scene = new T.Scene();
  scene.background = new T.Color(0xb6c1c7);
  const bodies = [scene];
  for (let i = 1; i <= rec.bodies; i++) {
    const o = i <= 18 ? lib.arm[1 + ((i - 1) % 9)].clone() : new T.Group();
    bodies.push(o);
    scene.add(o);
  }
  let rig = {
    rec,
    lib,
    scene,
    bodies,
    shadows: [],
    camera: new T.PerspectiveCamera(30, 1, 0.008, 10),
    data: new Int16Array(bytes(rec.frames).buffer),
  };
  physicalProps(rig);
  let amb = new T.HemisphereLight(0xf4faff, 0xe4f2fe, 1.68);
  scene.add(amb);
  let key = new T.DirectionalLight(0xfff1d8, 2.35);
  key.position.set(-0.5, -0.65, 1.9);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, {
    left: -0.87,
    right: 0.87,
    bottom: -0.87,
    top: 0.87,
    near: 0.12,
    far: 3.3,
  });
  key.shadow.normalBias = 0.0008;
  key.shadow.bias = -0.00012;
  key.shadow.radius = 2;
  scene.add(key);
  rig.key = key;
  const fill = new T.DirectionalLight(0xd0eeff, 1.12);
  fill.position.set(0.8, 0.6, 0.45);
  scene.add(fill);
  const rim = new T.DirectionalLight(0xffede3, 0.78);
  rim.position.set(0.15, 1, 0.7);
  scene.add(rim);
  const floor = draw(scene, new T.PlaneGeometry(50, 50), mat(0x53637a, 1), [0, 0, -0.1], null, false);
  floor.receiveShadow = false;
  return rig;
}
const q = new T.Quaternion();
export function setTime(rig, t, rate, scale) {
  let { rec, data, bodies } = rig;
  let frame = Math.min(rec.count - 1, Math.max(0, t * rate));
  let j = Math.floor(frame),
    f = frame - j,
    n = rec.bodies * 7;
  let a = j * n,
    b = Math.min(j + 1, rec.count - 1) * n;
  for (let i = 1; i < bodies.length; i++, a += 7, b += 7) {
    const o = bodies[i];
    o.position.set(
      (data[a] * (1 - f) + data[b] * f) / scale,
      (data[a + 1] * (1 - f) + data[b + 1] * f) / scale,
      (data[a + 2] * (1 - f) + data[b + 2] * f) / scale,
    );
    o.quaternion.set(data[a + 4], data[a + 5], data[a + 6], data[a + 3]).normalize();
    q.set(data[b + 4], data[b + 5], data[b + 6], data[b + 3]).normalize();
    o.quaternion.slerp(q, f);
  }
  if (rig.spring) {
    rig.spring.scale.z = Math.max(0.006, bodies[19].position.z - 0.014);
  }
  for (let [o, s] of rig.shadows) {
    s.position.set(o.position.x, o.position.y, s.userData.height);
    s.material.opacity = 0.42 * Math.exp(-Math.max(0, o.position.z - s.userData.height - 0.022) * 22);
  }
}
export function disposeRig(rig) {
  rig.scene.traverse((n) => {
    if (n.geometry && !n.geometry.userData.shared) n.geometry.dispose();
    if (n.material && ![...mats.values()].includes(n.material)) n.material.dispose();
    if (n.shadow) n.shadow.dispose();
  });
}
export function camera(rig, aspect, aim) {
  const c = rig.camera;
  c.aspect = aspect;
  c.up.set(0, 0, 1);
  const { target, yaw, pitch, span } = aim;
  const d = span / (2 * Math.tan((c.fov * Math.PI) / 360));
  c.position
    .set(Math.sin(yaw) * Math.cos(pitch) * d, -Math.cos(yaw) * Math.cos(pitch) * d, Math.sin(pitch) * d)
    .add(v3(...target));
  c.lookAt(...target);
  c.updateProjectionMatrix();
}
export function view(rec, aspect, kind) {
  const task = rec.task;
  let pitch = 0.66,
    yaw = 0.13,
    target = [0, -0.01, 0.147],
    span = 0.55,
    w = 0.7;
  if (task === "weigh") {
    yaw = 0.61;
    pitch = 0.66;
    target = [0, -0.047, 0.132];
    span = 0.488;
    w = 0.59;
  }
  if (task === "gate") {
    target = [0, -0.036, 0.122];
    span = 0.52;
    pitch = 0.82;
    yaw = -0.145;
  }
  if (task === "beam") {
    target = [0, rec.target[1], 0.175];
    w = 0.8;
    span = 0.48;
    pitch = 0.5;
    yaw = 0.06;
  }
  if (kind === "top") {
    pitch = PI / 2 - 0.001;
    yaw = 0;
    target = [0, -0.02, 0.074];
    span = 0.58;
    w = task === "beam" ? 0.82 : 0.7;
  }
  if (kind === "close") {
    w = 0.5;
    span = 0.303;
    target = [0, -0.068, 0.071];
    pitch = 0.7;
    yaw = 0.74;
    if (task === "gate") {
      w = 0.49;
      span = 0.352;
      target = [0, -0.092, 0.057];
      pitch = 0.74;
      yaw = 0.295;
    }
    if (task === "beam") {
      w = 0.66;
      span = 0.3;
      pitch = 0.4;
      yaw = 0;
      target = [0, rec.target[1], 0.122];
    }
  }
  if (kind === "wide") {
    w = 0.96;
    span = 0.761;
    pitch = 0.455;
    yaw = 0.16;
    target = [0, 0.048, 0.205];
  }
  return { target, yaw, pitch, span: Math.max(span, w / aspect) };
}
export function makeRenderer(canvas, high = false) {
  let r = new T.WebGLRenderer({
    canvas,
    antialias: true,
    preserveDrawingBuffer: high,
    alpha: false,
    powerPreference: "high-performance",
  });
  r.autoClear = false;
  r.outputColorSpace = T.SRGBColorSpace;
  r.shadowMap.enabled = true;
  r.shadowMap.type = T.PCFShadowMap;
  r.toneMapping = T.ACESFilmicToneMapping;
  r.toneMappingExposure = 1.02;
  return r;
}
