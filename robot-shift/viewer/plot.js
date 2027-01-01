const colors = ["#008168", "#ce661d"];
const fixed = (n) => n.toFixed(2);
export function plot(chart, rec, duration) {
  const beam = rec.task === "beam",
    weigh = rec.task === "weigh";
  const points = rec.series.flatMap((p) => p.slice(0, 2));
  const outer = Math.max(150, ...points.map(Math.abs)) * 1.04;
  const [min, max] = weigh
    ? [Math.min(-0.2, ...points) - 0.02, Math.max(1.45, ...points) + 0.02]
    : beam
      ? [-outer, outer]
      : [0, 80];
  const x = (k) => 8 + (296 * k) / (duration * 100);
  const y = (v) => 5 + 83 * (1 - Math.min(1, Math.max(0, (v - min) / (max - min))));
  const band = weigh
    ? [
        x(Math.min(155, duration * 100)),
        4,
        x(Math.min(183, duration * 100)) - x(Math.min(155, duration * 100)),
        85,
      ]
    : beam
      ? [8, y(12), 296, y(-12) - y(12)]
      : [8, y(20), 296, y(4) - y(20)];
  const paths = colors.map((c, i) =>
    rec.series.map((v, k) => (k ? "L" : "M") + fixed(x(k)) + "," + fixed(y(v[i]))).join(""),
  );
  const lines = colors
    .map(
      (color, i) =>
        `<path d="${paths[i]}" stroke="${color}" stroke-linejoin="round" fill="none" stroke-width="${i === 1 ? 1.55 : 1.7}" />`,
    )
    .reverse()
    .join("");
  chart.innerHTML = `<defs><clipPath id="past"><rect width="0" height="94" id="clip"/></clipPath></defs>
    <rect x="0" y="0" width="312" height="94" rx="7" fill="#f6f8f9"/>
    <rect x="${band[0]}" y="${band[1]}" width="${band[2]}" height="${band[3]}" fill="#d5f2e7"/>
    <path d="M8 5H304M8 46H304M8 88H304" stroke="#dce6e7" stroke-width="1" fill="none"/>
    <path d="M8 ${y(0)}H304" stroke="#9bb0b4" stroke-dasharray="3 4"/>
    <g opacity=".26">${lines}</g><g clip-path="url(#past)">${lines}</g>
    <line id="cursor" x1="8" x2="8" y1="3" y2="91" stroke="#132e43" stroke-width="1.2"/>
    ${colors.map((c, i) => `<circle id="dot${i}" r="3.1" fill="${c}" stroke="#fff" stroke-width="1.2"/>`).join("")}`;
  const q = (id) => chart.querySelector("#" + id);
  const clip = q("clip"),
    cursor = q("cursor"),
    dots = [q("dot0"), q("dot1")];
  return (item) => {
    const pos = x(item.f);
    clip.setAttribute("width", pos);
    for (let k of ["x1", "x2"]) cursor.setAttribute(k, pos);
    dots.forEach((o, i) => {
      o.setAttribute("cx", pos);
      o.setAttribute("cy", y(item.v[i]));
    });
  };
}
