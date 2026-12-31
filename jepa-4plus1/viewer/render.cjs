// Produce a frame cache with the same renderer, colors and sampling as replay.html.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {chromium}=require('playwright-core'),esbuild=require('esbuild');
process.chdir(__dirname);
const dir='../work/film';
const plan=JSON.parse(fs.readFileSync(process.argv[2]||dir+'/shots.json','utf8'));
const script=esbuild.buildSync({absWorkingDir:__dirname,entryPoints:['film.js'],bundle:true,platform:'browser',format:'iife',target:'es2021',minify:true,write:false}).outputFiles[0].text;
const json=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const data=json('../work/viewer/clips.json');data.meshes=json('meshes.json');
for (const shot of plan.frames)if(!data.clips[shot.clip])throw Error('export missing '+shot.clip);
const blob=zlib.gzipSync(Buffer.from(JSON.stringify(data)),{level:2}).toString('base64');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,
  args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:plan.width,height:plan.height}});
  page.on('pageerror',e=>console.error(e));
  await page.setContent('<!doctype html><canvas></canvas>');
  await page.addScriptTag({content:script});
  await page.evaluate(([s,w,h])=>window.init(s,w,h),[blob,plan.width,plan.height]);
  const start=performance.now();
  let total=0;
  for(let shot of plan.frames){
   const p=path.join(dir,shot.name);
   if(fs.existsSync(p+'.json')&&fs.existsSync(p+'.jpg')) continue;
   const {image,projected}=await page.evaluate(s=>window.frame(s),shot);
   fs.writeFileSync(p+'.jpg',Buffer.from(image,'base64'));
   fs.writeFileSync(p+'.json',JSON.stringify(projected));
   if(!(++total%25)||total<5)console.log(shot.name,total,'of',plan.frames.length,'average ms',Math.round((performance.now()-start)/total));
  }
  console.log(total,'frames complete');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
