'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const file=path.join(__dirname,'fresh.csv.gz');
const N=20000;
function create() {
  const entropy=crypto.randomBytes(9*N*3);
  const rows=['stage,geometry,material,signA,signB'];
  for(let k=0;k<N*3;k++) {
    const i=9*k,bits=entropy[i+8];
    rows.push([1+Math.floor(k/N),entropy.readUInt32LE(i),entropy.readUInt32LE(i+4),
      bits&1?1:-1,bits&2?1:-1].join(','));
  }
  fs.writeFileSync(file,zlib.gzipSync(rows.join('\n')+'\n'),{flag:'wx'});
}
function load() {
  const data=fs.readFileSync(file),sha=crypto.createHash('sha256').update(data).digest('hex');
  const rows=zlib.gunzipSync(data).toString().trim().split('\n').slice(1).map(s=>s.split(',').map(Number));
  const used=new Set(require('../results/cases.json').map(row=>row.join(',')));
  if(rows.length!==N*3)throw Error('Unexpected row count');
  for(const [k,[lev,g,t,a,b]] of rows.entries()) {
    if(lev!==1+Math.floor(k/N)||![g,t].every(v=>Number.isSafeInteger(v)&&v>=0&&v<=4294967295)
      ||![a,b].every(v=>Math.abs(v)===1))throw Error('Invalid row '+k);
    const id=[lev,g,t].join(',');
    if(used.has(id))throw Error('Duplicate episode '+id);
    used.add(id);
  }
  return {rows,sha};
}
if(require.main===module){
  if(process.argv.includes('--create'))create();
  const {rows,sha}=load();
  console.log('New distinct episodes',rows.length,sha);
  console.log('Sign combinations',rows.reduce((a,r)=>{const k=r.slice(3).join(',');a[k]=(a[k]||0)+1;return a},{}));
}
module.exports={load};
