'use strict';
const {load}=require('./sample.cjs'),{condition,solve}=require('./conditions.cjs');
const {geometry}=require('./order-check.cjs'),I=require('../engine');
const fs=require('node:fs'),path=require('node:path');
const root=n=>path.join(__dirname,n),read=n=>fs.readFileSync(root(n),'utf8');
const metrics=require('./metrics.json'),order=require('./order.json');
const assert=require('node:assert/strict');
const cases=[];
for(const row of load().rows){
  if(row[0]!==3)continue;
  const w=I.make(row[1],3,row[2]);
  const base=solve(condition(w,'base',row)),flip=solve(condition(w,'order',row));
  if(!base.result.win||flip.result.win)continue;
  const rev={...w,board:{...w.board,rocks:w.board.rocks.slice().reverse()}};
  const fixed=I.play(rev,geometry);
  assert.deepEqual(fixed.result,base.result);
  const record=t=>({a:t.c.a,probe:t.f.paths,end:t.result.paths,score:t.result.score,reason:t.result.reason});
  cases.push({row,board:w.board,base:record(base),flip:record(flip)});
  if(cases.length===8)break;
}
assert.deepEqual(cases[0].row,metrics.results.find(t=>t.id==='order').firstLoss);
function rate(id) {
  const a=metrics.results.filter(d=>d.id===id);
  return a.reduce((s,t)=>s+t.wins,0)*100/a.reduce((s,t)=>s+t.n,0);
}
const drift=[3,5,8,10].map(k=>[k,rate('static'+k),rate('after'+k)]);
const data={cases,drift,order};
const html=read('compare-template.html')
  .replace('/*ART*/',()=>read('../art.js'))
  .replace('/*DATA*/null',()=>JSON.stringify(data));
assert(!html.includes('/*DATA*/'));
fs.writeFileSync(root('compare.html'),html);
