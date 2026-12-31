'use strict';
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined)});
 try{
 const page=await browser.newPage({viewport:{width:1280,height:924},reducedMotion:'reduce'});
 const issues=[];
 page.on('pageerror',e=>issues.push(e.message));page.on('request',r=>issues.push(r.url()));
 page.on('console',m=>{if(m.type()==='error')issues.push(m.text())});
 await page.setContent(fs.readFileSync(path.join(__dirname,'compare.html'),'utf8'));
 const folder=process.argv[2];
 if(folder){fs.mkdirSync(folder,{recursive:true});await page.screenshot({path:path.join(folder,'audit.png'),fullPage:true})}
 for(let i=0;i<8;i++){
   await page.click('#original');
   assert.equal(await page.locator('.fail').count(),1);assert.equal(await page.locator('.pass').count(),1);
   assert.match(await page.textContent('#page'),new RegExp((i+1)+' / 8'));
   await page.click('#fixed');
   assert.equal(await page.textContent('#left .pass'),await page.textContent('#right .pass'));
   assert.equal(await page.textContent('#left strong'),await page.textContent('#right strong'));
   await page.click('#next');
 }
 await page.click('#original');
 assert.match(await page.textContent('#left'),/86 分/);
 assert.match(await page.textContent('#right'),/撞礁/);
 for(let i=0;i<4;i++){
   await page.locator('#shifts button').nth(i).click();
   assert.equal(await page.textContent('#after'),['94.260%','68.505%','34.575%','21.698%'][i]);
 }
 for(const width of [320,375,390,430,770,820,1024,1440]){
   await page.setViewportSize({width,height:848});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
   if(folder&&width===390)await page.screenshot({path:path.join(folder,'audit-mobile.png'),fullPage:true});
 }
 assert.deepEqual(issues,[]);console.log('OK, 8 trace pairs, fixed comparator, four magnitudes, eight widths, offline.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
