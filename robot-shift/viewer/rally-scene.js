import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { library, makeRig, disposeRig, setTime, camera, makeRenderer } from "./world.js";

const mint = 0x1ef4be,
  coral = 0xff5026,
  sky = 0x4299ef,
  ink = 0x182d41,
  silver = 0xd3e1eb;
const v = (...xyz) => new T.Vector3(...xyz);
const paint = (color, metalness = 0.2, roughness = 0.48) =>
  new T.MeshStandardMaterial({ color, metalness, roughness });
const luminous = (color, opacity = 1) =>
  new T.MeshBasicMaterial({
    color,
    toneMapped: false,
    transparent: opacity < 1,
    opacity,
    depthWrite: opacity === 1,
    side: T.DoubleSide,
  });
function put(group, geometry, material, position = [0, 0, 0], shadow = true) {
  const mesh = new T.Mesh(geometry, material);
  mesh.position.set(...position);
  group.add(mesh);
  mesh.castShadow = shadow;
  mesh.receiveShadow = shadow;
  return mesh;
}
const box = (g, d, m, p, round = 0, cast = true) =>
  put(g, round ? new RoundedBoxGeometry(...d, 2, round) : new T.BoxGeometry(...d), m, p, cast);
function disc(g, r, h, m, p, cast = true) {
  const mesh = put(g, new T.CylinderGeometry(r, r, h, 56), m, p, cast);
  mesh.rotation.x = Math.PI / 2;
  return mesh;
}
function ring(g, r, t, m, p) {
  return put(g, new T.RingGeometry(r - t, r, 72), m, p, false);
}
function inkline(g, start, end, material) {
  const line = new T.Line(new T.BufferGeometry().setFromPoints([v(...start), v(...end)]), material);
  g.add(line);
  return line;
}
function equipment(rig, data) {
  const { scene, bodies, rec } = rig;
  const metal = paint(0x48647c, 0.63, 0.37),
    dark = paint(ink),
    light = paint(silver),
    amber = luminous(0xffbb40);
  const zTop = data.thick;
  const green = luminous(mint, 0.93);
  for (let i = 0; i < 2; i++) {
    const s = i ? 1 : -1,
      face = bodies[19 + i],
      colour = i ? coral : sky;
    const glow = luminous(colour),
      rubber = paint(colour, 0.06, 0.58);
    disc(face, data.pad, zTop * 2, rubber, [0, 0, 0]);
    disc(face, data.pad + 0.00055, 0.0016, light, [0, 0, -0.0006]);
    ring(face, data.pad - 0.003, 0.00092, luminous(0xffffff, 0.82), [0, 0, zTop + 0.00063]);
    ring(face, 0.013, 0.00075, luminous(0xffffff, 0.59), [0, 0, zTop + 0.000632]);
    disc(face, 0.013, 0.008, metal, [0, 0, -0.006]);
    put(face, new T.SphereGeometry(0.0084, 16, 12), dark, [0, 0, -0.009]);
    const stem = bodies[i === 0 ? 7 : 16];
    // Visible mounting tongue between the two PiPER fingertips. The stem
    // itself follows the recorded wrist, and the face follows its own gimbal.
    box(stem, [0.017, 0.0058, 0.038], metal, [0, 0, 0.127], 0.001);
    box(stem, [0.023, 0.023, 0.012], light, [0, -s * 0.005, 0.141], 0.002);
    box(stem, [0.02, 0.024, 0.003], glow, [0, -s * 0.005, 0.144], 0.001);
    box(stem, [0.0128, 0.126, 0.0124], metal, [0, -s * 0.078, 0.145], 0.002);
    for (const side of [-1, 1]) {
      box(stem, [0.0008, 0.103, 0.0038], glow, [side * 0.0065, -s * 0.078, 0.145], 0.0003, false);
    }
    disc(stem, 0.006, 0.02, light, [0, -s * 0.15, 0.135]);
    disc(stem, 0.008, 0.006, metal, [0, -s * 0.15, 0.144]);
    box(stem, [0.0124, 0.065, 0.0065], rubber, [0, -s * 0.09, 0.148], 0.002);
    box(stem, [0.006, 0.032, 0.002], glow, [0, -s * 0.09, 0.152], 0.0005);
    const mark = ring(scene, 0.065, 0.00125, luminous(colour, 0.53), [s * 0.182, data.eye.ymid, 0.0004]);
    mark.renderOrder = 1;
    for (let j = 0; j < 3; j++) {
      box(
        scene,
        [0.002, 0.024, 0.00024],
        luminous(colour, 0.55),
        [s * (0.291 + 0.006 * j), data.eye.ymid, 0.00028],
        0,
        false,
      );
    }
    const halo = ring(face, data.pad + 0.002, 0.003, luminous(0xffffff, 0.6), [0, 0, zTop + 0.0005]);
    rig.pulses.push(halo);
  }
  const ball = bodies[21];
  const ballPaint = new T.MeshStandardMaterial({
    color: 0xff6b0c,
    emissive: 0xff7103,
    emissiveIntensity: 0.4,
    metalness: 0.04,
    roughness: 0.24,
  });
  put(ball, new T.SphereGeometry(data.r, 48, 32), ballPaint);
  const bShade = put(
    scene,
    new T.PlaneGeometry(0.063, 0.063),
    new T.MeshBasicMaterial({ map: rig.lib.shadow, color: 0x091829, transparent: true, depthWrite: false }),
    [0, 0, 0.0007],
    false,
  );
  rig.cast = bShade;
  // The rail is set behind the play area. Only the lit opening is scored.
  const [wy, wz] = rec.window;
  const towerY = 0.089;
  for (const y of [towerY]) {
    box(scene, [0.067, 0.053, 0.018], dark, [0, y, 0.009], 0.004);
    box(scene, [0.034, 0.021, 0.536], metal, [0, y, 0.278], 0.004);
    box(scene, [0.021, 0.004, 0.508], dark, [0, y - 0.0105, 0.281], 0.001);
    box(scene, [0.002, 0.0006, 0.436], luminous(0x83b5c8, 0.65), [0, y - 0.0127, 0.28], 0, false);
    for (let i = 0; i < 20; i++)
      box(
        scene,
        [i % 4 === 0 ? 0.014 : 0.007, 0.001, 0.0015],
        light,
        [0.009, y - 0.012, 0.08 + i * 0.023],
        0,
        false,
      );
    box(scene, [0.038, 0.029, 0.009], green, [0, y, 0.545], 0.002);
  }
  const aperture = (rig.window = new T.Group());
  scene.add(aperture);
  const gateOuter = paint(0x0b534f, 0.32, 0.4);
  const hx = data.slab;
  for (const s of [-1, 1]) {
    box(aperture, [2 * hx, 0.01, 2 * wz + 0.022], gateOuter, [0, s * (wy + 0.005), 0], 0.0015);
    box(aperture, [2 * hx, 2 * wy, 0.01], gateOuter, [0, 0, s * (wz + 0.005)], 0.001);
    for (const side of [-1, 1]) {
      box(
        aperture,
        [0.0006, 0.003, 2 * wz + 0.006],
        green,
        [side * (hx + 0.00012), s * (wy + 0.0015), 0],
        0,
        false,
      );
      box(
        aperture,
        [0.0006, 2 * wy, 0.003],
        green,
        [side * (hx + 0.00012), 0, s * (wz + 0.0015)],
        0,
        false,
      );
      for (const y of [-1, 1]) {
        box(
          aperture,
          [0.0007, 0.011, 0.011],
          luminous(0xe9fff4),
          [side * (hx + 0.0003), y * (wy + 0.005), s * (wz + 0.005)],
          0.001,
          false,
        );
      }
    }
    box(aperture, [2 * hx + 0.0002, 0.00048, 2 * wz], green, [0, s * (wy + 0.00012), 0], 0, false);
    box(aperture, [2 * hx + 0.0002, 2 * wy, 0.00048], green, [0, 0, s * (wz + 0.00012)], 0, false);
  }
  const carrier = (rig.carrier = new T.Group());
  scene.add(carrier);
  box(carrier, [0.048, 0.033, 0.039], dark, [0, towerY, 0], 0.004);
  box(carrier, [0.05, 0.035, 0.003], green, [0, towerY, 0.001], 0, false);
  rig.slider = box(carrier, [0.011, 1, 0.009], metal, [0, 0, 0]);
  rig.cursor = ring(scene, 0.024, 0.002, luminous(0xc2edff, 0.95), [0, 0, 0]);
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 2;
    inkline(
      rig.cursor,
      [0.015 * Math.cos(a), 0.015 * Math.sin(a), 0],
      [0.03 * Math.cos(a), 0.03 * Math.sin(a), 0],
      new T.LineBasicMaterial({ color: 0xb3e9fa }),
    );
  }
  rig.impact = ring(aperture, 0.023, 0.002, luminous(0xffffff, 0.47), [0, 0, 0]);
  rig.impact.rotation.y = Math.PI * 0.5;
  const path = new T.Group();
  scene.add(path);
  rig.trail = path;
  const dot = new T.SphereGeometry(1, 12, 8);
  for (let i = 0; i < 26; i++) {
    const f = 1 - i / 26;
    let bead = put(path, dot, luminous(0xff9d2f, f * 0.94), [0, 0, 0], false);
    bead.scale.setScalar(0.0018 + 0.0034 * f);
  }
  // A few linear accents fix the court plane during rotation.
  for (let y of [-0.316, 0.011]) {
    for (let s of [-1, 1]) {
      box(scene, [0.239, 0.00125, 0.0003], luminous(0xaacfe1, 0.4), [s * 0.168, y, 0.00024], 0, false);
      box(scene, [0.036, 0.0018, 0.0004], amber, [s * 0.308, y, 0.00025], 0, false);
    }
  }
  scene.background = new T.Color(0x142d41);
  scene.fog = new T.Fog(0x142d41, 1.73, 3.55);
  for (const o of scene.children)
    if (o.geometry?.parameters?.width === 50) {
      o.material = luminous(0x10283b);
    }
}

export function times(rec, t) {
  const idx = Math.min(rec.series.length - 1, Math.floor(t * 100 + 1e-6));
  const row = rec.series[idx],
    other = rec.series[idx + 1];
  const alpha = Math.min(
    1,
    Math.max(0, (t - idx / 100) / (other ? 0.01 : Math.max(0.00001, rec.score.seconds - idx / 100))),
  );
  const second = other ? other.window : rec.end.slice(3);
  const win = row.window.map((e, j) => e + (second[j] - e) * alpha);
  return { idx, row, win, f: idx + alpha };
}
export class RallyStage {
  constructor(canvas, data, film = false) {
    this.gl = makeRenderer(canvas, film);
    this.lib = library(data.meshes);
    this.data = data;
    this.mode = "3d";
    this.set(0);
  }
  home() {
    this.orbit = { yaw: 0, pitch: 0, zoom: 1 };
  }
  build(index) {
    const rig = makeRig(this.data.clips[index], this.lib);
    rig.pulses = [];
    equipment(rig, this.data);
    return rig;
  }
  set(index, partner = null) {
    if (this.rig) disposeRig(this.rig);
    if (this.peer) disposeRig(this.peer);
    this.index = index;
    this.rig = this.build(index);
    this.peer = partner === null ? null : this.build(partner);
    this.home();
  }
  both(t, trail, aimPoint, stacked) {
    const { gl } = this,
      w = stacked ? this.w : this.w / 2,
      h = stacked ? this.h / 2 : this.h;
    gl.setScissorTest(true);
    for (const [i, rig] of [this.rig, this.peer].entries()) {
      const x = stacked ? 0 : w * i,
        y = stacked ? h * (1 - i) : 0;
      gl.setViewport(x, y, w, h);
      gl.setScissor(x, y, w, h);
      this.draw(Math.min(t, rig.rec.score.seconds), trail, aimPoint, 0, null, rig, w / h);
    }
    gl.setScissorTest(false);
    gl.setViewport(0, 0, this.w, this.h);
  }
  resize(w, h) {
    if (this.w === w && this.h === h) return;
    this.gl.setSize(w, h, false);
    this.w = w;
    this.h = h;
  }
  draw(t, trail = true, aimPoint = true, angle = 0, shot = null, rig = this.rig, ratio = this.w / this.h) {
    const { gl, orbit } = this,
      { rec } = rig;
    const { f, win, row } = times(rec, t);
    setTime(rig, f / 100, 100, this.data.scale);
    const ball = rig.bodies[21].position;
    rig.cast.position.set(ball.x, ball.y, 0.00068);
    rig.cast.material.opacity = 0.4 * (1.2 - ball.z);
    rig.window.position.set(0, win[0], win[1]);
    rig.carrier.position.z = win[1];
    const far = 0.089,
      near = win[0] + rec.window[0] + 0.01;
    rig.slider.scale.y = far - near;
    rig.slider.position.y = (far + near) / 2;
    const g = row.intent;
    rig.cursor.visible = !!g && g[1] + 0.01 >= t && aimPoint;
    if (g) rig.cursor.position.set(g[2], g[3], g[4] - 0.014);
    rig.trail.visible = trail;
    if (trail)
      rig.trail.children.forEach((bead, i) => {
        const s = f - (i + 1) * 0.94;
        if (s <= 0) {
          bead.visible = false;
          return;
        }
        bead.visible = true;
        const k = Math.floor(s),
          a = rec.series[k].p,
          b = rec.series[k + 1]?.p || rec.end;
        bead.position.set(...a.map((x, j) => x + (b[j] - x) * (s - k)));
      });
    let latest = -5;
    const bounces = [-5, -5];
    for (let e of rec.events) {
      if (e.time > t) break;
      if (e.kind === "hit") bounces[e.side] = e.time;
      if (e.kind === "clear") latest = e.time;
    }
    function show(o, age) {
      o.visible = age < 0.21;
      if (o.visible) {
        o.scale.setScalar(1 + age * 2.7);
        o.material.opacity = 0.86 * (1 - age / 0.21);
      }
    }
    rig.pulses.forEach((p, i) => show(p, t - bounces[i]));
    show(rig.impact, t - latest);
    let yaw = 0.416,
      pitch = 0.293,
      span = 0.67,
      width = 0.85,
      target = [0, -0.048, 0.263];
    if (this.mode === "front") {
      yaw = 0;
      pitch = 0.066;
      span = 0.603;
      width = 0.775;
      target = [0, -0.07, 0.254];
    }
    if (this.mode === "above") {
      yaw = 0;
      pitch = 1.555;
      span = 0.78;
      width = 0.845;
      target = [0, 0.022, 0.175];
    }
    if (this.mode === "gate") {
      yaw = 1.095;
      pitch = 0.21;
      span = 0.515;
      width = 0.74;
      target = [0, -0.076, 0.262];
    }
    camera(
      rig,
      ratio,
      shot ?? {
        target,
        yaw: yaw + orbit.yaw + angle,
        pitch: Math.min(1.569, Math.max(0.024, pitch + orbit.pitch)),
        span:
          Math.max(span, this.peer ? 0.64 : 0, (this.peer ? Math.min(width, 0.684) : width) / ratio) *
          orbit.zoom,
      },
    );
    gl.clear();
    gl.render(rig.scene, rig.camera);
  }
}
