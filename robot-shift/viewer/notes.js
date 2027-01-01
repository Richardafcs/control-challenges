import { titles } from "./stage.js";
export const info = {
  weigh: {
    tag: "FORCE SENSING",
    brief: "同时举起两个一样的箱子，把重箱放进绿框，轻箱放回原处。",
    twin: "换重量",
    labels: ["左爪载荷", "右爪载荷"],
    unit: "N",
    jump: "定位称重时刻",
    event: () => 1.7,
    comparison: "A、B 交换两个箱子的重量。压力测试把质量差缩小到 6–17 克。",
    rule: "参考策略在抬稳后取载荷中位数，扣除空载偏差。两箱的落点误差都不能超过 9 毫米。",
    masked: "对照不看载荷，固定把左箱放进绿框。下方仍记录夹爪读数。",
  },
  gate: {
    tag: "COORDINATION",
    brief: "一只手压住按钮，另一只手把货物推过闸门。松开后，闸门要复位。",
    twin: "换传动比",
    labels: ["测得闸高", "实际闸高"],
    unit: "mm",
    jump: "定位过闸时刻",
    event: (r) => Math.min(r.enter_s ?? 2, r.seconds),
    comparison: "A、B 换了传动比。压力测试让两个传动比区间相距更远，弹簧也更硬。",
    rule: "闸顶要降到滑道面以下才能通过。策略把闸高控制在 14 毫米左右，压到 4 毫米以下会判负。",
    masked: "对照只给出固定 58 毫米的下压指令。传动比低会挡住货物，传动比高则可能压过头。",
  },
  beam: {
    tag: "DISTURBANCE REJECTION",
    brief: "只能压两端的绿垫控制倾角。先把球带进目标带，受推后再稳住它。",
    twin: "反向推",
    labels: ["读数偏差", "实际偏差"],
    unit: "mm",
    jump: "定位受推时刻",
    event: (r) => Math.min(r.kick_s + 0.1, r.seconds),
    comparison: "A、B 在同一时刻受到方向相反的推力。压力测试把传感器延迟从 20 增至 50 毫秒。",
    rule: "原版根据延迟位置和最近的倾角指令估计球速。结束前 0.5 秒，偏差要在 ±12 毫米内，速度低于 35 毫米/秒。",
    masked: "对照从 2.30 秒开始把读数替换为目标位置。下图仍记录带延迟的传感器读数和实际位置。",
    braking: "急刹版先向内预留最多 7 毫米。观察到球突然向外滚后，它反向压板 120 毫秒，再回到普通反馈。",
  },
};
export const modes = { reference: "原版", masked: "关闭反馈", braking: "急刹版", custom: "我的策略" };
export function fmt(n, d = 1) {
  const v = n.toFixed(d);
  return Number(v) === 0 ? Math.abs(n).toFixed(d) : v;
}
export function details(rec, t, s) {
  const r = rec.score,
    v = s.v;
  if (r.mode === "custom") {
    if (s.ended) return "自写策略在 " + fmt(r.seconds, 2) + " 秒结束，本局判定为" + s.phase + "。";
    if (rec.task === "weigh") return "左右箱抬升量分别为 " + fmt(v[2]) + " 和 " + fmt(v[3]) + " 毫米。";
    if (rec.task === "gate")
      return "当前按钮行程 " + fmt(v[2]) + " 毫米。过闸时闸顶高度须在 4–20 毫米之间。";
    return "当前球速 " + fmt(Math.abs(v[2])) + " 毫米/秒，板面倾角 " + fmt(v[3]) + "°。";
  }
  if (s.ended && !r.passed && !r.masked && rec.task !== "beam")
    return "原版在 " + fmt(r.seconds, 2) + " 秒结束，判定为" + s.phase + "。";
  if (rec.task === "weigh") {
    if (t < 1.11) return "两只箱子外观相同。先记录空爪读数，用它校正左右传感器的偏差。";
    if (t < 1.83)
      return (
        "两箱抬升 " +
        fmt(v[2]) +
        " 和 " +
        fmt(v[3]) +
        " 毫米。" +
        (r.masked ? "这里的载荷不参与决策。" : "浅绿时间窗内的载荷决定送哪一箱。")
      );
    const a = "去偏后的载荷为左 " + fmt(r.loads_N[0], 2) + " N、右 " + fmt(r.loads_N[1], 2) + " N。";
    const b = s.ended
      ? r.passed
        ? "两箱最大落点误差 " + fmt(Math.max(...r.error_mm)) + " 毫米。"
        : "应送右箱，实际送出左箱。"
      : r.masked
        ? "策略仍然固定选左箱。"
        : (r.loads_N[0] > r.loads_N[1] ? "左" : "右") + "箱更重，送往绿框。";
    return a + b;
  }
  if (rec.task === "gate") {
    if (s.ended) {
      if (!r.passed)
        return r.reason === "jam"
          ? "闸顶仍高于 20 毫米，货物撞上闸门。这一局在碰撞后终止。"
          : "闸顶低于 4 毫米的安全下限。这一局在货物过闸前终止。";
      return (
        "过闸的 " +
        r.crossing_ms +
        " 毫秒内始终按住按钮。货物停在离目标 " +
        fmt(r.error_mm) +
        " 毫米处，闸门已复位。"
      );
    }
    return (
      "按钮实际下压 " +
      fmt(Math.max(0, v[2])) +
      " 毫米。" +
      (v[1] <= 20 && v[1] >= 4
        ? "闸门已降到允许通过的区间。"
        : t >= 2.94
          ? "货物已通过，正在松开按钮。"
          : "过闸时，闸顶应在桌面以上 4–20 毫米。")
    );
  }
  if (s.ended) {
    if (r.reason === "end_stop")
      return "球在 " + fmt(r.events.end_stop, 3) + " 秒时碰到端挡，判负。回放停在本局最后一个控制周期。";
    if (!r.passed) return "结束前不能连续保持 0.5 秒的规定位置和速度，判负。";
    return (
      "从施力到连续稳定 400 毫秒共用 " +
      fmt(r.settled_s, 2) +
      " 秒。末尾半秒最大位置偏差 " +
      fmt(r.final_max_mm) +
      " 毫米。"
    );
  }
  if (t < r.kick_s)
    return (
      "绿色目标带为 ±12 毫米。正值表示球在中心右侧。球位读数延迟 " +
      (r.stress ? 50 : 20) +
      " 毫秒，控制器不知道施力时刻。"
    );
  return (
    "球在 " +
    fmt(r.kick_s, 2) +
    " 秒受到向" +
    (r.nominal_dv_mm_s > 0 ? "右" : "左") +
    "的推力。当前球速 " +
    fmt(Math.abs(v[2])) +
    " 毫米/秒，板面倾角 " +
    fmt(v[3]) +
    "°。"
  );
}
export function renderScores(d, $) {
  const match = (list, task, level, mode) =>
    list.find((g) => (!task || g.task === task) && g.level === level && g.mode === mode);
  $("scores").innerHTML = Object.keys(info)
    .map((task, k) => {
      const bars = ["standard", "stress"]
        .map((lv, i) => {
          const row = match(d.groups, task, lv, "reference");
          return `<div class="row"><span>${i ? "压力" : "常规"}</span><b>${row.both} / ${row.pairs}</b></div><div class="bar"><div class="${row.both < row.pairs ? "warn" : ""}" style="width:${(row.both / row.pairs) * 100}%"></div></div>`;
        })
        .join("");
      return `<article class="score"><h3><span class="eyebrow">0${k + 1}</span>${titles[task]}</h3><p>${info[task].comparison}</p>${bars}</article>`;
    })
    .join("");
  const removed = d.groups.filter((g) => g.mode === "masked").reduce((a, g) => a + g.both, 0);
  const order = d.groups.filter((g) => g.mode === "permuted").reduce((a, g) => a + g.different_records, 0);
  $("control").textContent =
    `固定选左箱、固定下压行程或在受推前关闭球位反馈，三种对照合计有 ${removed} 对同时通过两局。反转工位和带侧别的传感器列表后，有 ${order} 条原版评分记录发生变化。`;
  const old = match(d.confirmation, null, "stress", "reference"),
    brake = match(d.confirmation, null, "stress", "braking");
  $("followup").innerHTML =
    `<b>另抽 ${old.pairs} 对稳球布局</b>　压力条件下，原版通过 <b>${old.both} 对</b>，急刹版通过 <b>${brake.both} 对</b>。新版救回 ${brake.pairs_gained} 对，丢失 ${brake.pairs_lost} 对，仍有 ${brake.failures.end_stop} 局撞到端挡。上面的回放可以查看两版都失手的开发样例。`;
}
