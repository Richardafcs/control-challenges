'use strict';
// No packages required. Node 18+. A controller must be trusted local code.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const I=require('./engine'), C=require('./coach');
const root=__dirname;
const file=s=>path.join(root,s);
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
function makeCases(n=1000) {
  // Independent geometry / material draws. No filtering on outcome or solvability.
  const u32=()=>crypto.randomBytes(4).readUInt32LE();
  return [1,2,3].flatMap(stage=>Array.from({length:n},()=>[stage,u32(),u32()]));
}
const controllers={
  guess:{
    probe:C.probe,
    shoot(b,c) {
      // A fixed, plausible pair. No use of measured stop coordinates.
      return [{gain:1.19,yaw:-9.5},{gain:.825,yaw:9.5}].map(t=>{
        const stop=I.move(b,b.start,c,t).stop;
        return C.plan(b,stop,t);
      });
    }
  },
  short:{probe:b=>({...C.probe(b),d:50}),shoot:C.shoot},
  straight:{probe:()=>({a:0,d:260}),shoot:C.shoot},
  adaptive:C
};
function score(cases,policy) {
  const tally=[1,2,3].map(stage=>({stage,n:0,wins:0,points:0,reasons:{},firstFailure:null}));
  for(const [stage,s,z] of cases){
    const t=tally[stage-1],w=I.make(s,stage,z);
    const {result:r}=I.play(w,policy);
    t.n++;t.points+=r.score;
    if(r.win)t.wins++;
    else{
      t.reasons[r.reason]=(t.reasons[r.reason]||0)+1;
      if(!t.firstFailure)t.firstFailure=[stage,s,z];
    }
  }
  return tally;
}
function report(cases) {
  const out={};
  for(const [name,p] of Object.entries(controllers))out[name]=score(cases,p);
  return out;
}
function main(args) {
  const sample=file('results/cases.json'),summary=file('results/summary.json');
  if(args[0]==='--sample'){
    const n=Number(args[1]||1000);
    if(!Number.isInteger(n)||n<1||n>100000)throw Error('Choose 1 to 100000 cases per stage');
    process.stdout.write(JSON.stringify(makeCases(n))+'\n');return;
  }
  const idx=args.indexOf('--cases');
  const input=fs.readFileSync(idx===-1?sample:args[idx+1]),cases=JSON.parse(input.toString());
  const p=args.indexOf('--policy');
  if(p>=0){console.log(JSON.stringify(score(cases,require(path.resolve(args[p+1]))),null,2));return}
  const obj={sourceHashes:Object.fromEntries(['engine.js','coach.js','bench.js'].map(f=>[f,sha(fs.readFileSync(file(f)))])),
    sampleHash:sha(input),results:report(cases)};
  if(args.includes('--json')){console.log(JSON.stringify(obj,null,2));return}
  console.table(Object.fromEntries(Object.entries(obj.results).map(([name,rows])=>[name,{
    open:rows[0].wins,rock:rows[1].wins,bank:rows[2].wins,wins:rows.reduce((a,t)=>a+t.wins,0),
    trials:cases.length,meanScore:(rows.reduce((a,t)=>a+t.points,0)/cases.length).toFixed(2)
  }])));
  if(args.includes('--verify')){
    require('node:assert/strict').deepEqual(obj,JSON.parse(fs.readFileSync(summary)));
    console.log('Source, cases, per-stage scores, failures and first misses reproduced.');
  }
}
if(require.main===module)main(process.argv.slice(2));
module.exports={score,report,makeCases};
