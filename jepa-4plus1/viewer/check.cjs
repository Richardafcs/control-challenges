const {chromium}=require('playwright-core');
const fs=require('node:fs');

const assert=require('node:assert/strict');
process.chdir(__dirname);
const dir='../work/viewer/';
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,
 args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
 page.setDefaultTimeout(90000);
 const errors=[];
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text());if(m.type()!=='log')console.log(m.type(),m.text().slice(0,300))});
 page.on('pageerror',e=>{console.log(e);errors.push(e.message)});
 const requests=[];page.on('request',req=>{if(!req.url().startsWith('blob:'))requests.push(req.url())});
 await page.setContent(fs.readFileSync('../media/replay.html','utf8'));
 await page.waitForSelector('body[data-ready=yes]',{timeout:60000});
 const snap=async(name)=>{await page.screenshot({path:dir+name+'.png',fullPage:true,timeout:60000})};
 await snap('desktop');
 console.log(await page.locator('#time').textContent());
 if(fs.existsSync('../results/summary.json')){
  assert(await page.isVisible('#experiment'));
  for(const [id,file] of [['source','../sim/policy.py'],['bundle',dir+'evaluation.zip']]){
   const result=await page.locator('#'+id).evaluate(async a=>{
    const bytes=new Uint8Array(await (await fetch(a.href)).arrayBuffer());
    const chunks=[];
    for(let i=0;i<bytes.length;i+=8192)chunks.push(String.fromCharCode(...bytes.subarray(i,i+8192)));
    return btoa(chunks.join(''));
   });
   assert(fs.readFileSync(file).equals(Buffer.from(result,'base64')));
  }
  assert.equal(await page.locator('#primaryRows tbody tr').count(),5);
  assert.equal(await page.locator('#stressRows tbody tr').count(),2);
  const r=JSON.parse(fs.readFileSync('../results/summary.json','utf8'));
  const rev=r.stress.double_reverse;
  assert((await page.locator('#stressRows').textContent()).includes(rev.release.passed+' / '+rev.release.n));
 }
 const gotoTime=async(t)=>{await page.locator('#bar').evaluate((b,v)=>{b.value=v;b.dispatchEvent(new Event('input'))},t);
 await page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok))))};
 await gotoTime(285);await snap('move');
 if(process.argv.includes('--short'))return;
 await gotoTime(1000);assert.match(await page.locator('#overlay').textContent(),/超时.*通过/);
 await page.locator('#moments button').nth(1).click();await page.click('#play');
 await gotoTime(286);await snap('side');
 await page.locator('#moments button').last().click();
 await page.click('#miss');await gotoTime(1000);await snap('regression');
 assert.match(await page.locator('#overlay').textContent(),/通过.*超时/);
 await page.locator('#clips button').nth(1).click();await gotoTime(1000);
 assert.match(await page.locator('#overlay').textContent(),/姿态不合格.*超时/);
 await page.click('#primary');await page.click('[data-view=close]');
 for(let i=0;i<5;i++){
  await page.locator('#clips button').nth(i).click();
  await gotoTime(i===3?670:585);
  await page.click('[data-view=close]');await snap('task'+i);
  await gotoTime(1000);assert.match(await page.locator('#overlay').textContent(),/通过/);
 }
 await page.click('#stress');
 for(let i=0;i<5;i++){
  await page.locator('#clips button').nth(i).click();await gotoTime(1000);
  assert.match(await page.locator('#overlay').textContent(),/通过/);
  assert.equal(await page.locator('.panel').count(),2);
 }
 await page.click('#jump');await page.click('#play');
 await page.click('[data-view=top]');
 await page.setViewportSize({width:390,height:844}); await page.waitForTimeout(300);
 await snap('phone');
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.click('#primary');await gotoTime(1000);await snap('phone-task');
 await page.click('#miss');await gotoTime(1000);
 assert.match(await page.locator('#overlay').textContent(),/通过.*超时/);
 await page.setViewportSize({width:320,height:760});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 assert.deepStrictEqual(errors,[]);assert.deepStrictEqual(requests,[]);
 console.log('12 clips, outcomes, timeline, controls, 3 viewports, no remote requests: OK');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
