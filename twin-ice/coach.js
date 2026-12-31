'use strict';
// The robot uses only the board, its previous command and two rounded stops.
const Coach = (() => {
  const rad=Math.PI/180;
  const dist=(p,q)=>Math.hypot(p.x-q.x,p.y-q.y);
  const dir=(p,q)=>Math.atan2(q.y-p.y,q.x-p.x)/rad;
  const clip=(v,l,h)=>Math.min(h,Math.max(l,v));

  function probe(b) {
    const p=b.start,g=b.goal,o=b.rocks[0],a=dir(p,g);
    if(b.stage===1)return {a,d:b.probeLimit};
    const side=Math.sign(a-dir(p,o))||1;
    if(b.stage===3)return {a:side*27,d:190};
    // The first stroke should create clearance as well as measure the ice.
    // Bound the most slippery, most deflected trajectory by the near cushion.
    const room=(side>0?b.H-p.y:p.y)-b.R-2;
    const tilt=46;
    return {a:tilt*side,d:Math.min(b.probeLimit,room/1.29/Math.sin((tilt+13.5)*rad))};
  }
  function measure(b,c,p) {
    if(c.d<12)return {gain:1,yaw:0};
    return {gain:clip(dist(b.start,p)/c.d,.74,1.29),
            yaw:clip(dir(b.start,p)-c.a,-13.5,13.5)};
  }
  function space(b,p,q) {
    let s=Infinity;
    const dx=q.x-p.x,dy=q.y-p.y;
    for(const o of b.rocks) {
      const t=clip(((o.x-p.x)*dx+(o.y-p.y)*dy)/(dx*dx+dy*dy||1),0,1);
      s=Math.min(s,Math.hypot(p.x+t*dx-o.x,p.y+t*dy-o.y)-o.r-b.R);
    }
    return s;
  }
  function plan(b,p,ice) {
    let best=Infinity,shot;
    const walls=b.banks?[b.R,b.H-b.R]:[null];
    for(const wall of walls) {
      for(let i=0;i<=24;i++) {
        const dy=Math.ceil(i/2)*(i%2?1:-1)*b.radius/13;
        const q={x:b.goal.x,y:b.goal.y+dy};
        const image={x:q.x,y:wall===null?q.y:2*wall-q.y};
        const raw={a:dir(p,image)-ice.yaw,d:dist(p,image)/ice.gain};
        const c={a:clip(raw.a,-76,76),d:clip(raw.d,0,b.limit)};
        let clearance=space(b,p,q);
        if(wall!==null) {
          const k=(wall-p.y)/(image.y-p.y);
          const bounce={x:p.x+k*(q.x-p.x),y:wall};
          clearance=Math.min(space(b,p,bounce),space(b,bounce,q));
        }
        const penalty=Math.abs(dy)+3*Math.max(0,15-clearance)
          +Math.abs(raw.d-c.d)+12*Math.abs(raw.a-c.a)+.001*c.d;
        if(penalty<best){best=penalty;shot=c}
      }
    }
    return shot;
  }
  function shoot(b,c,seen) {
    return seen.map(p=>plan(b,p,measure(b,c,p)));
  }
  return {probe,shoot,measure,plan};
})();
if(typeof module!=='undefined')module.exports=Coach;
