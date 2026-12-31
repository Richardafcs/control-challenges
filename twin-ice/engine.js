'use strict';
// Twin Ice. All positions and nominal distances are centimetres. Positive y is down.
const Ice = (() => {
  const W=1000, H=424, R=17, GRID=8, MAX=1240, PROBE=260;
  const rad=Math.PI/180, eps=1e-8;
  const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
  function rng(seed) {
    let a=seed>>>0;
    return () => {
      a=(a+0x6D2B79F5)>>>0;
      let t=Math.imul(a^(a>>>15),1|a);
      t=(t+Math.imul(t^(t>>>7),61|t))^t;
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  function make(seed,stage=1,iceSeed=(Math.imul(seed,0x9e3779b1)+0x3c6ef35f)>>>0) {
    if(![seed,iceSeed].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=4294967295)||![1,2,3].includes(stage))
      throw new Error('Invalid seed or stage');
    const r=rng(seed), pick=(a,b)=>Math.round(a+(b-a)*r()), sign=()=>r()<.5?-1:1;
    const start={x:pick(102,134),y:pick(189,235)}, goal={x:pick(818,867),y:pick(166,258)};
    const rocks=[];
    if(stage===2) {
      const x=pick(420,503);
      const y=Math.round(start.y+(goal.y-start.y)*(x-start.x)/(goal.x-start.x));
      rocks.push({x,y:y+sign()*pick(20,42),r:pick(33,45)});
    } else if(stage===3) {
      const side=sign();
      rocks.push({x:pick(425,610),y:212+side*pick(129,149),r:pick(40,53)});
      rocks.push({x:pick(435,565),y:212-side*pick(-18,16),r:pick(48,62)});
    }
    const board={stage,W,H,R,start,goal,rocks,radius:[0,56,43,36][stage],banks:stage===3?1:0,
                 grid:GRID,probeLimit:PROBE,limit:MAX};
    // Benchmarks choose a separate iceSeed, independent of the geometry.
    const z=rng(iceSeed);
    const side=z()<.5?-1:1;
    const twins=[{gain:.74+.17*z(),yaw:side*(5.5+8*z())},
                 {gain:1.09+.20*z(),yaw:-side*(5.5+8*z())}];
    if(z()<.5)twins.reverse();
    return {board,twins};
  }
  function command(c,limit=MAX) {
    if(!c||!Number.isFinite(c.d)||!Number.isFinite(c.a)||c.d<0||c.d>limit||Math.abs(c.a)>76)
      throw new Error('Invalid command (d in [0,'+limit+'], a in [-76,76])');
    return {d:c.d,a:c.a};
  }
  function move(b,start,c,ice,allowed=0) {
    // v0 = sqrt(2 a0 d), |dv/dt| = a0 / gain. Exact distance is gain*d.
    // Reflect velocity on a permitted horizontal cushion. Intersect swept disks analytically.
    let left=c.d*ice.gain, theta=(c.a+ice.yaw)*rad, vx=Math.cos(theta),vy=Math.sin(theta);
    let p={...start},points=[p],hit=null,banks=0,travel=0;
    while(left>eps) {
      const tx=Math.abs(vx)<eps?Infinity:((vx>0?b.W-b.R:b.R)-p.x)/vx;
      const ty=Math.abs(vy)<eps?Infinity:((vy>0?b.H-b.R:b.R)-p.y)/vy;
      let t=Math.min(tx,ty),event=tx<=ty?'end':'side';
      for(const o of b.rocks) {
        const x=p.x-o.x,y=p.y-o.y, dot=vx*x+vy*y;
        const h=(o.r+b.R)**2-(x*vy-y*vx)**2;
        if(dot<0&&h>=-eps) {
          const near=-dot-Math.sqrt(Math.max(0,h));
          if(near<t) {t=Math.max(0,near);event='rock'}
        }
      }
      if(t>left+eps) { t=left;event=null }
      t=clamp(t,0,left);
      p={x:p.x+t*vx,y:p.y+t*vy}; points.push(p);travel+=t;left-=t;
      if(!event)break;
      if(event==='side'&&banks<allowed&&left>eps) {vy=-vy;banks++}
      else {hit=event;break}
    }
    return {points,stop:p,travel,hit,banks};
  }
  function observe(p) {
    return {x:Math.round(p.x/GRID)*GRID,y:Math.round(p.y/GRID)*GRID};
  }
  function probe(world,action) {
    const b=world.board,c=command(action,b.probeLimit);
    const paths=world.twins.map(t=>move(b,b.start,c,t,0));
    const seen=paths.map(p=>c.d===0?{...b.start}:observe(p.stop));
    return {action:c,paths,seen,failed:paths.some(p=>p.hit)};
  }
  function finish(world,first,actions) {
    const b=world.board;
    if(first.failed)return {win:false,score:0,paths:[],reason:'probe'};
    if(!Array.isArray(actions)||actions.length!==2)throw new Error('Two final commands are required');
    const paths=world.twins.map((t,i)=>{
      const p=move(b,first.paths[i].stop,command(actions[i]),t,b.banks);
      const error=dist(p.stop,b.goal);
      const reason=p.hit||(p.banks!==b.banks?'bank':error>b.radius+eps?'miss':null);
      return {...p,error,reason,ok:!reason};
    });
    const win=paths.every(p=>p.ok),worst=Math.max(...paths.map(p=>p.error));
    return {paths,win,worst,score:win?Math.round(100-40*worst/b.radius):0,
            reason:paths.find(p=>p.reason)?.reason||null};
  }
  function play(world,policy) {
    // Fresh JSON copies prevent an accidental mutation of the evaluator's data.
    const copy=x=>JSON.parse(JSON.stringify(x));
    const first=probe(world,policy.probe(copy(world.board)));
    const actions=first.failed?null:policy.shoot(copy(world.board),copy(first.action),copy(first.seen));
    const result=finish(world,first,actions);
    return {first,actions,result};
  }
  function at(path,f) {
    // Arc length for dry friction. f is elapsed time / free stopping time.
    return byLength(path,path.travel*(2*f-f*f));
  }
  function byLength(path,s) {
    const pts=path.points;
    for(let i=1;i<pts.length;i++){
      const p=pts[i-1],q=pts[i],d=dist(p,q);
      if(s<=d&&d>eps)return {x:p.x+(q.x-p.x)*s/d,y:p.y+(q.y-p.y)*s/d};
      s-=d;
    }
    return path.stop;
  }
  return {make,move,probe,finish,play,command,dist,clamp,at,byLength,observe,rad};
})();
if(typeof module!=='undefined')module.exports=Ice;
