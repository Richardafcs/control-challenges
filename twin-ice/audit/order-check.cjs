'use strict';
// Post-hoc attribution, separated from the original controller and reported scores.
// Read physical geometry, not the incidental order in which rocks are serialized.
const I=require('../engine'),C=require('../coach'),{load}=require('./sample.cjs');
const crypto=require('node:crypto'),fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const assert=require('node:assert/strict');
function reorder(b){
  if(b.stage!==3)return b;
  const off=o=>Math.abs(o.y-b.H/2);
  return {...b,rocks:b.rocks.slice().sort((p,q)=>off(q)-off(p)||p.x-q.x||p.y-q.y||p.r-q.r)};
}
const geometry={probe:b=>C.probe(reorder(b)),shoot:C.shoot};
const stat={};
function compare(rows){
  const tall={n:0,original:0,reversed:0,geoOriginal:0,geoReversed:0,changedFirst:0,
    lost:0,gained:0,rockLoss:0,otherLoss:0,invarianceErrors:0};
  for(const [,g,z] of rows){
    const w=I.make(g,3,z),rev={...w,board:{...w.board,rocks:w.board.rocks.slice().reverse()}};
    const a=I.play(w,C),b=I.play(rev,C),p=I.play(w,geometry),q=I.play(rev,geometry);
    tall.n++;tall.original+=+a.result.win;tall.reversed+=+b.result.win;
    tall.geoOriginal+=+p.result.win;tall.geoReversed+=+q.result.win;
    tall.changedFirst+=+(a.first.action.a!==b.first.action.a);
    if(a.result.win&&!b.result.win){
      tall.lost++;
      if(b.result.reason==='rock')tall.rockLoss++;else tall.otherLoss++;
    }
    if(!a.result.win&&b.result.win)tall.gained++;
    if(JSON.stringify(p)!==JSON.stringify(q))tall.invarianceErrors++;
    assert.equal(a.first.action.a,p.first.action.a);
    assert.equal(a.result.score,p.result.score);
    // Replaying the known successful commands on the reversed list gives the same score.
    const same=I.finish(rev,I.probe(rev,a.first.action),a.actions);
    assert.equal(same.score,a.result.score);
  }
  assert.equal(tall.invarianceErrors,0);
  return tall;
}
const file=n=>path.join(__dirname,n);
if(require.main===module){
  const rows=load().rows.filter(row=>row[0]===3);
  const held=file('order-holdout.csv.gz');
  if(process.argv.includes('--draw')){
    const raw=crypto.randomBytes(8*20000),extra=['stage,geometry,material'];
    for(let i=0;i<raw.length;i+=8)extra.push([3,raw.readUInt32LE(i),raw.readUInt32LE(i+4)].join(','));
    fs.writeFileSync(held,zlib.gzipSync(extra.join('\n')+'\n'),{flag:'wx'});
  }
  const extra=zlib.gunzipSync(fs.readFileSync(held)).toString().trim().split('\n').slice(1).map(s=>s.split(',').map(Number));
  const used=new Set(rows.map(r=>r.slice(0,3).join(',')));
  for(const r of require('../results/cases.json'))used.add(r.join(','));
  assert.equal(extra.length,20000);
  for(const row of extra){assert(!used.has(row.join(',')));used.add(row.join(','))}
  stat.initial=compare(rows);
  stat.holdout=compare(extra);
  const out=file('order.json');
  if(process.argv.includes('--draw'))fs.writeFileSync(out,JSON.stringify(stat,null,2)+'\n',{flag:'wx'});
  else assert.deepEqual(stat,JSON.parse(fs.readFileSync(out)));
  console.log(stat);
}
module.exports={reorder,geometry};
