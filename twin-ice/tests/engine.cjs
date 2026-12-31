'use strict';
const assert=require('node:assert/strict'),I=require('../engine'), C=require('../coach');
const equal=(a,b)=>assert(Math.abs(a-b)<1e-6, a+' vs '+b);
let tests=0;
function test(name,fn){fn();console.log('ok',++tests,'-',name)}
const w=I.make(235), b=w.board, plain={gain:1,yaw:0}, c={a:0,d:220},p={x:100,y:220};
test('same board, independent ice, deterministic replay',()=>{
 const u=I.make(235,1,390);
 assert.deepEqual(w.board,u.board);assert.notDeepEqual(w.twins,u.twins);
 assert.deepEqual(w,I.make(235));assert.deepEqual(I.play(w,C),I.play(w,C));
});
test('constant deceleration, half runtime covers 75 percent of path',()=>{
 const r=I.move(b,p,c,plain); equal(r.stop.x,320); equal(I.at(r,.5).x,265);
});
test('angular and distance changes compose',()=>{
 const r=I.move(b,p,{a:24,d:120},{gain:1.2,yaw:6});
 equal(r.stop.y,292); equal(r.stop.x,100+72*Math.sqrt(3));
});
test('rock swept collision, tangency and near miss',()=>{
 const z={...b,rocks:[{x:200,y:220,r:33}]};
 const r=I.move(z,p,c,plain); equal(r.stop.x,150);assert.equal(r.hit,'rock');
 assert.equal(I.move(z,{x:100,y:170},c,plain).hit,'rock');
 assert.equal(I.move(z,{x:100,y:169.99},c,plain).hit,null);
});
test('unfolding the rail gives the same stop, second contact loses',()=>{
 const q={x:100,y:160},a={a:-45,d:270*Math.SQRT2};
 const r=I.move(b,q,a,plain,1);
 equal(r.stop.x,370);equal(r.stop.y,144);equal(r.points[1].y,17);
 assert.equal(r.banks,1);assert.equal(r.hit,null);
 assert.equal(I.move(b,q,a,plain,0).hit,'side');
 assert.equal(I.move(b,q,{a:-45,d:830},plain,1).hit,'side');
});
test('hit after reflection is detected',()=>{
 const z={...b,rocks:[{x:380,y:137,r:25}]};
 const r=I.move(z,p,{a:-45,d:600},plain,1);
 assert.equal(r.banks,1);assert.equal(r.hit,'rock');
});
test('non-finite, over-budget or malformed inputs fail closed',()=>{
 for(const d of [-1,261,NaN,Infinity,'250',null])assert.throws(()=>I.probe(w,{a:0,d}));
 assert.throws(()=>I.probe(w,{a:77,d:1}));assert.throws(()=>I.finish(w,I.probe(w,c),[c]));
 assert.throws(()=>I.make(-1));assert.throws(()=>I.make(1,4));
});
test('sensors are rounded while the second push starts from the real stop',()=>{
 const f=I.probe(w,c);
 assert.notDeepEqual(f.seen[0],f.paths[0].stop);
 assert(f.seen.every(v=>v.x%8===0&&v.y%8===0));
 const r=I.finish(w,f,[c,c]);assert.deepEqual(r.paths[0].points[0],f.paths[0].stop);
});
test('no probe reset, one stone alone or wrong bank cannot win',()=>{
 const v={board:{...b,start:p,goal:{x:320,y:220}},twins:[plain,plain]};
 const q=I.probe(v,{a:0,d:0});
 assert.equal(I.finish(v,q,[c,c]).score,100);
 assert.equal(I.finish(v,q,[c,{d:0,a:0}]).score,0);
 assert.equal(I.finish({...v,board:{...v.board,banks:1}},q,[c,c]).reason,'bank');
 assert.equal(I.finish(v,q,[{a:0,d:276},c]).win,true);
});
test('a failed probe terminates before a policy can shoot',()=>{
 const v={board:{...b,start:{x:100,y:25}},twins:[plain,plain]};
 const r=I.play(v,{probe:()=>({a:-30,d:100}),shoot(){throw Error('unexpected second shot')}});
 assert.equal(r.result.reason,'probe');
});
test('policy receives no private fields, board inputs are independent copies',()=>{
 const orig=JSON.stringify(w);
 I.play(w,{
  probe(board){assert(!('twins' in board||'seed' in board));board.start.x=9;return c},
  shoot(board,cmd,seen){assert.deepEqual(board,b);assert.deepEqual(cmd,c);
   assert.deepEqual(Object.keys(seen[0]),['x','y']);seen[0].x=-1;return [c,c]}
 });assert.equal(JSON.stringify(w),orig)
});
test('differential check of time-of-impact against small distance steps',()=>{
 for(let s=1;s<=80;s++){
   const B=I.make(s,1+s%3).board,shot={d:500+s*7,a:s%2?-s*.62:s*.71};
   const r=I.move(B,B.start,shot,plain,B.banks);
   let {x,y}=B.start, dx=Math.cos(shot.a*I.rad),dy=Math.sin(shot.a*I.rad),bank=0;
   for(let j=0;j<shot.d*10;j++){
     x+=dx*.1;y+=dy*.1;
     if(B.rocks.some(o=>Math.hypot(x-o.x,y-o.y)<=o.r+B.R)||x>=B.W-B.R)break;
     if(y<B.R||y>B.H-B.R){
       if(bank>=B.banks)break;
       bank++;y=2*(y<B.R?B.R:B.H-B.R)-y;dy=-dy;
     }
   }
   assert(Math.hypot(x-r.stop.x,y-r.stop.y)<.101);
 }
});
