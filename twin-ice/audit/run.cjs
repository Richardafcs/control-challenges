'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const assert=require('node:assert/strict'),crypto=require('node:crypto');
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const {load}=require('./sample.cjs'),{condition,solve,witness,labels}=require('./conditions.cjs');
const {check}=require('./independent.cjs');
const C=require('../coach'),I=require('../engine');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const hashes=require('../results/summary.json').sourceHashes;
const codes={probe:'P',rock:'R',end:'E',side:'S',bank:'B',miss:'M'};
const file=n=>path.join(__dirname,n);
for(const f of ['engine.js','coach.js','bench.js'])assert.equal(sha(fs.readFileSync(file('../'+f))),hashes[f]);
function paired(){return {lost:0,gained:0}}
function diff(d,a,b) {
  if(a&&!b)d.lost++;
  if(b&&!a)d.gained++;
}
function same(a,b){return a.a===b.a&&a.d===b.d}
function col(id,stage) {
  let ref=null;
  if(id.startsWith('after'))ref=id.replace('after','static');
  if(id.endsWith('Free'))ref=id.slice(0,-4);
  return {id,stage,n:0,wins:0,points:0,failures:{},witness:{same:0,other:0,unknown:0},
    vsBase:paired(),ref,vsRef:ref?paired():null,changedProbe:0,changedCommands:0,
    firstFailure:null,firstLoss:null,firstGain:null};
}
function processRows(rows,stage) {
  const stats=Object.fromEntries(labels.map(id=>[id,col(id,stage)]));
  const lines=[];
  for(const row of rows) {
    const base=I.make(row[1],stage,row[2]),answers={},flags=[];
    for(const id of labels) {
      const s=condition(base,id,row);
      if(!s){flags.push('-');continue}
      const t=solve(s),r=t.result;
      check(s,t);
      answers[id]=t;
      if(id==='base'){
        const std=I.play(base,C);
        if(std.result.win!==r.win||std.result.score!==r.score||std.result.reason!==r.reason)
          throw Error('Disagrees with v1 on '+row);
      }
      if(id==='order'||id==='swapAB'){
        const src=answers.base;
        if(id==='swapAB'&&(r.win!==src.result.win||r.score!==src.result.score))
          throw Error('A/B label sensitivity: '+row);
        if(id==='order') {
          assert.deepEqual(s.board.rocks.slice().reverse(),base.board.rocks);
          assert.strictEqual(s.pre,base.twins);
        }
      }
      const d=stats[id],original=answers.base;
      d.n++;d.wins+=+r.win;d.points+=r.score;
      if(!same(t.c,original.c))d.changedProbe++;
      if(t.shots&&original.shots&&t.shots.some((q,i)=>!same(q,original.shots[id==='swapAB'?1-i:i])))d.changedCommands++;
      diff(d.vsBase,original.result.win,r.win);
      if(!r.win&&original.result.win&&!d.firstLoss)d.firstLoss=row;
      if(r.win&&!original.result.win&&!d.firstGain)d.firstGain=row;
      if(d.ref)diff(d.vsRef,answers[d.ref].result.win,r.win);
      if(!r.win){
        if(!d.firstFailure)d.firstFailure=row;
        d.failures[r.reason]=(d.failures[r.reason]||0)+1;
        if(id==='order'&&original.result.win)d.witness.other++;
        else d.witness[witness(s,t)]++;
      }
      flags.push(r.win?'W':codes[r.reason]);
    }
    lines.push(flags.join(','));
  }
  for(const d of Object.values(stats)){
    assert.equal(d.n-d.wins,Object.values(d.witness).reduce((a,x)=>a+x,0));
    assert.equal(d.n-d.wins,Object.values(d.failures).reduce((a,x)=>a+x,0));
    if(!d.n)continue;
    assert.equal(d.wins,stats.base.wins-d.vsBase.lost+d.vsBase.gained);
    if(d.ref)assert.equal(d.wins,stats[d.ref].wins-d.vsRef.lost+d.vsRef.gained);
  }
  return {stats:Object.values(stats).filter(t=>t.n),lines};
}
async function main() {
  const {rows,sha:sampleHash}=load();
  const parts=await Promise.all([1,2,3].map(stage=>new Promise((resolve,reject)=>{
    const w=new Worker(__filename,{workerData:{stage,rows:rows.filter(r=>r[0]===stage)}});
    w.once('message',data=>{console.log('Complete stage',stage);resolve(data)});
    w.once('error',reject);
    w.once('exit',n=>{if(n!==0)reject(Error('Stage '+stage+' failed'))});
  })));
  const results=parts.flatMap(p=>p.stats);
  const csv=labels.join(',')+'\n'+parts.flatMap(p=>p.lines).join('\n')+'\n';
  const summary={hashes,sampleHash,outcomesHash:sha(csv),
    nDistinct:rows.length,nEvaluations:results.reduce((a,t)=>a+t.n,0),results};
  if(process.argv.includes('--record')){
    fs.writeFileSync(file('outcomes.csv.gz'),zlib.gzipSync(csv),{flag:'wx'});
    fs.writeFileSync(file('metrics.json'),JSON.stringify(summary,null,2)+'\n',{flag:'wx'});
  }else{
    assert.deepEqual(summary,JSON.parse(fs.readFileSync(file('metrics.json'))));
    assert.equal(csv,zlib.gunzipSync(fs.readFileSync(file('outcomes.csv.gz'))).toString());
  }
  console.table(labels.map(id=>{
    const a=results.filter(t=>t.id===id),sum=f=>a.reduce((s,t)=>s+f(t),0);
    return {id,'1/20k':a.find(x=>x.stage===1)?.wins,'2/20k':a.find(x=>x.stage===2)?.wins,
      '3/20k':a.find(x=>x.stage===3)?.wins,total:sum(t=>t.wins),n:sum(t=>t.n),
      pct:(100*sum(t=>t.wins)/sum(t=>t.n)).toFixed(3),lost:sum(t=>t.vsBase.lost),
      gained:sum(t=>t.vsBase.gained),noWitness:sum(t=>t.witness.unknown)};
  }));
  console.log(summary.nDistinct,'matched cases;',summary.nEvaluations,'evaluations checked.');
}
if(isMainThread)main().catch(e=>{console.error(e);process.exitCode=1});
else parentPort.postMessage(processRows(workerData.rows,workerData.stage));
