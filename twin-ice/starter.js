'use strict';
// 在此文件写你的策略。每局最多一次试推，之后必须一次给出两条命令。
// 运行 node bench.js --policy ./starter.js
function probe(b) {
  return {a:0,d:200};
}
function shoot(b,first,seen) {
  // 起步策略只修正滑距。还没有补偿偏角、绕开冰礁和处理反弹。
  return seen.map(p=>{
    const x=b.goal.x-p.x,y=b.goal.y-p.y;
    const ratio=first.d?Math.hypot(p.x-b.start.x,p.y-b.start.y)/first.d:1;
    const a=Math.atan2(y,x)*180/Math.PI;
    const d=Math.hypot(x,y)/Math.max(.74,ratio);
    return {a:Math.max(-76,Math.min(76,a)),d:Math.min(d,b.limit)};
  });
}
module.exports={probe,shoot};
