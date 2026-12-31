'use strict';
const I=require('../engine'),C=require('../coach');
const levels=[3,5,8,10];
const labels=['base','swapAB','order','tails','same','center','grid16','gain','yaw',
  ...levels.flatMap(v=>['static'+v,'after'+v]),'nonlinear','gainFree','yawFree'];
function condition(src,id,row){
  let board=src.board,pre=src.twins,post=pre;
  function remap(t) {
    const slow=t.gain<1;
    const u=slow?(t.gain-.74)/.17:(t.gain-1.09)/.20;
    const v=(Math.abs(t.yaw)-5.5)/8,s=Math.sign(t.yaw);
    if(id==='tails')return {gain:slow?.74+.017*u:1.27+.020*u,yaw:s*(12.7+.8*v)};
    if(id==='same')return {gain:pre[0].gain<1?.74+.17*u:1.09+.20*u,yaw:Math.sign(pre[0].yaw)*(5.5+8*v)};
    if(id==='gain'||id==='gainFree')return {gain:slow?.70+.03*u:1.30+.05*u,yaw:t.yaw};
    return {gain:t.gain,yaw:s*(15.5+2*v)};
  }
  if(id==='swapAB')pre=post=[pre[1],pre[0]];
  if(id==='order'){
    if(board.stage!==3)return null;
    board={...board,rocks:board.rocks.slice().reverse()};
  }
  if(id==='center'){
    if(board.stage!==2)return null;
    const o=board.rocks[0],p=board.start,g=board.goal;
    const y0=Math.round(p.y+(o.x-p.x)*(g.y-p.y)/(g.x-p.x));
    const offset=Math.sign(o.y-y0)*Math.round((Math.abs(o.y-y0)-20)*10/22);
    board={...board,rocks:[{...o,y:y0+offset}]};
  }
  if(id==='grid16')board={...board,grid:16};
  if(['tails','same','gain','yaw','gainFree','yawFree'].includes(id))pre=post=pre.map(remap);
  if(id.startsWith('static')||id.startsWith('after')){
    const rate=Number(id.replace(/\D/g,''))/100;
    post=pre.map((t,j)=>({gain:t.gain*(1+row[3+j]*rate),yaw:t.yaw}));
    if(id.startsWith('static'))pre=post;
  }
  return {board,pre,post,id};
}
function effective(scene,c,i,final) {
  const t=(final?scene.post:scene.pre)[i];
  return scene.id==='nonlinear'?{gain:t.gain*(1-.08*c.d/scene.board.limit),yaw:t.yaw}:t;
}
function attempt(s,c) {
  const b=s.board;
  const f=I.probe({board:b,twins:[effective(s,c,0,false),effective(s,c,1,false)]},c);
  if(b.grid!==8&&c.d>0)f.seen=f.paths.map(p=>({
    x:Math.round(p.stop.x/b.grid)*b.grid,y:Math.round(p.stop.y/b.grid)*b.grid
  }));
  return f;
}
function finish(s,f,actions) {
  const twins=f.failed?s.post:[effective(s,actions[0],0,true),effective(s,actions[1],1,true)];
  return I.finish({board:s.board,twins},f,actions);
}
function solve(s) {
  const b=s.board, c=C.probe(b), f=attempt(s,c);
  let shots=null;
  if(!f.failed) {
    if(!s.id.endsWith('Free'))shots=C.shoot(b,c,f.seen);
    else shots=f.seen.map(p=>C.plan(b,p,{
      gain:Math.hypot(p.x-b.start.x,p.y-b.start.y)/c.d,
      yaw:Math.atan2(p.y-b.start.y,p.x-b.start.x)*180/Math.PI-c.a
    }));
  }
  return {c,f,shots,result:finish(s,f,shots)};
}
// A feasibility witness may use privileged state. Never used by the actual policy.
function witness(s,trial) {
  function tryOne(f) {
    if(f.failed)return false;
    const shots=s.post.map((ice,i)=>{
      const planned=C.plan(s.board,f.paths[i].stop,ice);
      if(s.id==='nonlinear'){
        const k=.08/s.board.limit;
        planned.d=Math.min(s.board.limit,2*planned.d/(1+Math.sqrt(1-4*k*planned.d)));
      }
      return planned;
    });
    return finish(s,f,shots).win;
  }
  if(tryOne(trial.f))return 'same';
  for(const d of [135,180,95,220,50,260,0]){
    for(const a of [trial.c.a,0,25,-25,45,-45,63,-63,12,-12]){
      if(tryOne(attempt(s,{a,d})))return 'other';
      if(d===0)break;
    }
  }
  return 'unknown';
}
module.exports={condition,solve,witness,labels};
