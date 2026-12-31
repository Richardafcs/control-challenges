'use strict';
// An independent pass/fail geometry check. Unfold the bank and project each rock
// onto each segment. Only scenario generation and the robot itself are shared.
const assert=require('node:assert/strict');
const I=require('../engine'),C=require('../coach');
const cases=require('../results/cases.json'),summary=require('../results/summary.json');
function clear(b,p,q) {
 const dx=q.x-p.x,dy=q.y-p.y;
 return b.rocks.every(o=>{
   const t=((o.x-p.x)*dx+(o.y-p.y)*dy)/(dx**2+dy**2||1);
   const u=Math.max(0,Math.min(1,t));
   return Math.hypot(p.x+u*dx-o.x,p.y+u*dy-o.y)>b.R+o.r;
 });
}
function stroke(b,p,c,t,bank) {
 const theta=(t.yaw+c.a)*Math.PI/180,range=c.d*t.gain;
 const q={x:p.x+range*Math.cos(theta),y:p.y+range*Math.sin(theta)};
 if(q.x<=b.R||q.x>=b.W-b.R)return null;
 const inside=y=>y>b.R&&y<b.H-b.R;
 if(!bank)return inside(q.y)&&clear(b,p,q)?q:null;
 if(inside(q.y))return null;
 const border=q.y<=b.R?b.R:b.H-b.R;
 const hit={x:p.x+(q.x-p.x)*(border-p.y)/(q.y-p.y),y:border};
 q.y=2*border-q.y;
 return inside(q.y)&&clear(b,p,hit)&&clear(b,hit,q)?q:null;
}
const totals=[0,0,0],wins=[0,0,0],failures=[];
for(const row of cases){
 const [level,s,z]=row,{board:b,twins}=I.make(s,level,z);
 const first=C.probe(b);
 const actual=twins.map(t=>stroke(b,b.start,first,t,false));
 if(actual.includes(null)){failures.push(row);continue}
 const seen=actual.map(p=>({x:8*Math.floor(p.x/8+.5),y:8*Math.floor(p.y/8+.5)}));
 const cmds=C.shoot(b,first,seen);
 const errs=twins.map((t,i)=>{
   const p=stroke(b,actual[i],cmds[i],t,b.banks);
   return !p?Infinity:Math.hypot(p.x-b.goal.x,p.y-b.goal.y);
 });
 const e=Math.max(...errs);
 if(e>b.radius){failures.push(row);continue}
 wins[level-1]++;totals[level-1]+=Math.round(100-40*e/b.radius);
}
const expected=summary.results.adaptive;
assert.deepEqual(failures,[expected[1].firstFailure]);
assert.deepEqual(wins,expected.map(t=>t.wins));
assert.deepEqual(totals,expected.map(t=>t.points));
console.log('Independent projection check passed.',{cases:cases.length,wins,totals,failures});
