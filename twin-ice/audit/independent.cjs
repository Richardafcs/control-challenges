'use strict';
// Independent acceptance check. No engine calls. Replace the single bounce by a
// reflection of the destination and project obstacles onto straight segments.
function safe(b,p,q) {
  const dx=q.x-p.x,dy=q.y-p.y;
  return b.rocks.every(o=>{
    const frac=((o.x-p.x)*dx+(o.y-p.y)*dy)/(dx*dx+dy*dy||1);
    const u=Math.max(0,Math.min(1,frac));
    return (p.x+u*dx-o.x)**2+(p.y+u*dy-o.y)**2>(b.R+o.r)**2;
  });
}
function through(s,p,c,i,final) {
  const b=s.board,t=final?s.post[i]:s.pre[i];
  let length=c.d*t.gain;
  if(s.id==='nonlinear')length-=.08*c.d*c.d*t.gain/1240;
  const t1=(t.yaw+c.a)*Math.PI/180;
  const q={x:p.x+length*Math.cos(t1),y:p.y+length*Math.sin(t1)};
  if(q.x<=b.R||q.x>=b.W-b.R)return null;
  const inside=y=>y>b.R&&y<b.H-b.R;
  if(!final||!b.banks)return inside(q.y)&&safe(b,p,q)?q:null;
  if(inside(q.y))return null;
  const edge=q.y<=b.R?b.R:b.H-b.R;
  const hit={x:p.x+(q.x-p.x)*(edge-p.y)/(q.y-p.y),y:edge};
  q.y=2*edge-q.y;
  return inside(q.y)&&safe(b,p,hit)&&safe(b,hit,q)?q:null;
}
function check(s,t) {
  const b=s.board,r=t.result;
  let worst=0,ok=true,badProbe=false;
  for(let i=0;i<2;i++) {
    const p=through(s,b.start,t.c,i,false);
    if(!p){badProbe=true;ok=false;continue}
    const seen=t.f.seen[i];
    if(seen.x!==b.grid*Math.floor(p.x/b.grid+.5)||seen.y!==b.grid*Math.floor(p.y/b.grid+.5))
      throw Error('Observation mismatch');
    if(!t.shots)continue;
    const q=through(s,p,t.shots[i],i,true);
    if(!q){ok=false;continue}
    const error=Math.hypot(q.x-b.goal.x,q.y-b.goal.y);
    if(error>b.radius)ok=false;
    worst=Math.max(worst,error);
  }
  const score=ok?Math.round(100-40*worst/b.radius):0;
  if(badProbe!==t.f.failed||ok!==r.win||score!==r.score)
    throw Error('Independent check failed for '+s.id+' '+JSON.stringify({s,t,ok,score,badProbe}));
}
module.exports={check};
