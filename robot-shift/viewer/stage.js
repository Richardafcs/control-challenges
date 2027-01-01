import { library, makeRig, disposeRig, setTime, camera, view, makeRenderer } from "./world.js";

export const titles = { weigh: "盲盒称重", gate: "弹簧闸门", beam: "跷跷板稳球" };
export const latin = { weigh: "WEIGH", gate: "INTERLOCK", beam: "BALANCE" };
export const phases = {
  align: "对准工位",
  lower: "下降",
  grip: "夹紧箱子",
  lift: "同时抬起",
  weigh: "测量载荷",
  sort: "分流",
  place: "放下",
  release: "松开夹爪",
  retreat: "收手",
  press: "按下按钮",
  push: "推送货物",
  clear: "离开滑道",
  reset: "闸门复位",
  steer: "引导入区",
  catch: "纠偏",
  hold: "保持位置",
  brake: "急刹",
  custom: "运行中",
};
export const outcome = {
  pass: "通过",
  no_contact: "没有双侧接触",
  wrong_contact: "接触违规",
  arm_collision: "机械臂碰撞",
  no_lift: "未能举起",
  brief_lift: "举起不足",
  dropped: "失手掉落",
  tipped: "物体翻倒",
  height: "高度超差",
  unsettled: "未落稳",
  interlock: "互锁不足",
  lifted_cargo: "货物离开滑道",
  not_reset: "未复位",
  derailed: "球偏离轨道",
  fall: "球掉落",
  unstable_solver: "求解异常",
  wrong_box: "送错箱子",
  overtravel: "下压过深",
  jam: "货物撞闸",
  unstable: "未能稳住",
  end_stop: "撞到端挡",
  excursion: "偏离过大",
  early_drift: "提前漂移",
  placement: "落点超差",
};
export function at(rec, t) {
  const f = Math.max(0, Math.min(rec.count - 1, Math.floor(t * 100 + 0.00001)));
  const state = rec.phases.filter((p) => p[0] <= f).at(-1)[1];
  const r = rec.score;
  const ended = t >= r.seconds - 0.000001;
  const hit = rec.task === "beam" && t >= r.kick_s && t < r.kick_s + 0.32;
  const push = r.nominal_dv_mm_s < 0 ? "向左推" : "向右推";
  let phase = ended
    ? outcome[r.reason] || r.reason
    : hit && state !== "brake"
      ? push
      : phases[state] || "运行中";
  if (r.masked && rec.task === "weigh" && state === "weigh") phase = "忽略载荷";
  if (r.masked && rec.task === "beam" && t >= 2.3 && !ended && !hit) phase = "位置反馈关闭";
  return { f, v: rec.series[f], ended, hit, state, phase, pass: r.passed };
}

export class Stage {
  constructor(canvas, data, film = false) {
    this.gl = makeRenderer(canvas, film);
    this.lib = library(data.meshes);
    this.data = data;
    this.keys = [];
    this.rigs = [];
    this.width = 0;
    this.height = 0;
    this.orbit = { yaw: 0, pitch: 0, zoom: 1 };
  }
  select(keys) {
    if (keys.join() === this.keys.join()) return;
    this.rigs.forEach(disposeRig);
    this.keys = [...keys];
    this.rigs = keys.map((k) => makeRig(this.data.clips[k], this.lib));
  }
  resize(width, height) {
    width = Math.max(2, Math.round(width / 2) * 2);
    height = Math.max(2, Math.round(height / 2) * 2);
    if (width !== this.width || height !== this.height) {
      this.width = width;
      this.height = height;
      this.gl.setSize(width, height, false);
    }
  }
  render(t, kind = "auto", custom = null) {
    const { width, height, gl, rigs, orbit, data } = this;
    const w = width / rigs.length,
      aspect = w / height;
    gl.setScissorTest(true);
    rigs.forEach((rig, i) => {
      const seconds = Math.max(0, Math.min(t, rig.rec.score.seconds));
      setTime(rig, seconds, data.rate, data.scale);
      const aim = custom ? custom(rig.rec, i, aspect) : view(rig.rec, aspect, kind);
      aim.yaw += orbit.yaw;
      aim.pitch = Math.min(1.5698, Math.max(0.09, aim.pitch + orbit.pitch));
      aim.span *= orbit.zoom;
      camera(rig, aspect, aim);
      gl.setViewport(i * w, 0, w, height);
      gl.setScissor(i * w, 0, w, height);
      gl.clear(true, true, true);
      gl.render(rig.scene, rig.camera);
    });
    gl.setScissorTest(false);
  }
}
