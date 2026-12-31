'use strict';
const fs=require('node:fs'),path=require('node:path');
const read=n=>fs.readFileSync(path.join(__dirname,n),'utf8');
const data=JSON.parse(read('results/summary.json')).results;
let html=read('template.html');
for(const [marker,value] of Object.entries({
  '/*STYLE*/':read('ice.css'),'<!--SKY-->':read('sky.svg'),
  '/*ENGINE*/':read('engine.js'),'/*COACH*/':read('coach.js'),
  '/*ART*/':read('art.js'),'/*GAME*/':read('game.js').replace('/*DATA*/null',JSON.stringify(data))
})) {
  if(!html.includes(marker))throw Error(marker);
  html=html.replace(marker,()=>value);
}
fs.writeFileSync(process.argv[2]||path.join(__dirname,'index.html'),html);
