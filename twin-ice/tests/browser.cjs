'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const I=require('../engine'),C=require('../coach');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const opt={headless:true};
if(process.env.CHROMIUM||fs.existsSync('/usr/bin/chromium'))opt.executablePath=process.env.CHROMIUM||'/usr/bin/chromium';
(async()=>{
 const browser=await chromium.launch(opt);
 const errors=[],requests=[];
 try {
  const page=await browser.newPage({viewport:{width:1366,height:768},reducedMotion:'reduce'});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',r=>requests.push(r.url()));
  page.setDefaultTimeout(5000);
  await page.setContent(html);
  const click=id=>page.click('#'+id);
  const stage=n=>page.click('[data-level="'+n+'"]');
  const ready=p=>page.waitForSelector('#panel[data-phase="'+p+'"] #go:enabled');
  const text=id=>page.textContent('#'+id);
  const slide=async(id,v)=>{
   const field=page.locator('#'+id);await field.fill(String(v));
   assert.equal(+await field.inputValue(),+v);
  };
  const point=async(x,y)=>page.locator('#rink').evaluate((r,[x,y])=>{
    const p=new DOMPoint(x,y).matrixTransform(r.getScreenCTM());return [p.x,p.y];
  },[x,y]);
  const drag=async(start,end)=>{
   await page.mouse.move(...await point(...start));await page.mouse.down();
   await page.mouse.move(...await point(...end),{steps:5});await page.mouse.up();
  };
  await ready('test');
  assert.equal(await text('seed'),'# 0235');
  await click('help');assert.match(await text('copy'),/同步试推/);await page.keyboard.press('Escape');
  await drag([335,212],[276,107]);assert.match(await text('av'),/上偏/);
  await click('retry');assert.equal(await text('av'),'0°');
  await click('go');await ready('aim');assert.match(await text('heading'),/A 壶/);
  const a=await text('av');await drag([600,180],[600,240]);assert.notEqual(a,await text('av'));
  await page.locator('#aidWrap').click();assert.match(await text('hint'),/标准冰面/);
  await page.locator('#aidWrap').click();await click('go');assert.match(await text('heading'),/B 壶/);
  await click('blue');await click('orange');await click('go');await ready('done');
  const original=await text('outcome');await click('replay');await ready('done');
  assert.equal(await text('outcome'),original);
  console.log('ok - manual controls, nominal view, pointer scaling and replay');
  for(let n=1;n<=3;n++){
    await stage(n);await click('demo');await ready('done');
    const {result}=I.play(I.make(235,n),C);assert(result.win);
    assert.match(await text('outcome'),/机器人过关/);
    assert.equal(await page.textContent('.points'),result.score+'分');
    await click('go');await ready('test');
    // Play the same level through the public input controls with rounded human commands.
    const w=I.make(235,n),v=C.probe(w.board),u={a:+v.a.toFixed(1),d:Math.round(v.d)};
    const f=I.probe(w,u),cmds=C.shoot(w.board,u,f.seen).map(q=>({a:+q.a.toFixed(1),d:Math.round(q.d)}));
    await slide('angle',u.a);await slide('length',u.d);await click('go');await ready('aim');
    for(const command of cmds){
      await slide('angle',command.a);await slide('length',command.d);await click('go');
    }
    await ready('done');
    assert.match(await text('outcome'),/双壶入圈/);
    assert.equal(await page.textContent('.points'),I.finish(w,f,cmds).score+'分');
  }
  console.log('ok - three human clears, all robot scores match standalone engine');
  await stage(1);await slide('angle',-76);await slide('length',260);await click('go');await ready('done');
  assert.match(await text('outcome'),/试推碰撞/);
  await click('replay');await ready('done');assert.match(await text('outcome'),/试推碰撞/);
  await click('lab');assert.match(await text('copy'),/2999/);await click('okay');
  await ready('aim');assert(await page.isDisabled('#blue'));assert.match(await text('hint'),/33.1/);
  await click('demo');await ready('done');assert.match(await text('outcome'),/44.34/);
  await click('go');await ready('aim');await click('go');await ready('done');assert.match(await text('outcome'),/44.34/);
  await click('go');await ready('aim');
  // Explore available settings without using the hidden truth to set the shot.
  let highest=0;
  for(let i=1;i<=12;i++){
    await page.click('[data-adjust="a-"]',{clickCount:1});
    if(i===1)await click('go');else {
      for(let j=1;j<i;j++)await page.click('[data-adjust="a-"]');
      await click('go');
    }
    await ready('done');
    highest=Math.max(highest,parseInt(await page.textContent('.points')));
    if(highest===88)break;
    await click('retry');await ready('aim');
  }
  assert.equal(highest,88);await click('replay');await ready('done');
  assert.match(await text('outcome'),/救场成功/);
  assert.equal(await page.textContent('.points'),'88分');
  console.log('ok - early collision, open challenge, replay the miss and reach maximum rescue score');
  await stage(2);await click('new');assert.notEqual(await text('seed'),'# 0235');
  await page.emulateMedia({reducedMotion:'no-preference'});await click('demo');await click('retry');
  await ready('test');await click('demo');await ready('done');
  assert.match(await text('outcome'),/机器人/);
  await page.emulateMedia({reducedMotion:'reduce'});
  console.log('ok - new seed, cancellable and full-speed animation');
  for(const [width,height] of [[320,650],[360,740],[390,844],[430,932],[600,900],[768,1024],[970,842],[1024,768],[1280,720],[1440,900],[1700,960]]){
    await page.setViewportSize({width,height});
    for(const n of [1,4]){
      await stage(n);
      const issues=await page.evaluate(()=>{
       const errors=[];
       if(document.documentElement.scrollWidth>innerWidth+1)errors.push('horizontal overflow');
       for(const selector of ['.brand','nav','.game','aside','#rink','#go','.range','.glass','.arenaBottom','.progress']){
         const el=document.querySelector(selector);
         if(el.scrollWidth-el.clientWidth>2)errors.push(selector+' content overflow');
         const rect=el.getBoundingClientRect();
         if(rect.x<0||rect.right>innerWidth+1)errors.push(selector+' out of viewport');
       }
       return errors;
      });
      assert.deepEqual(issues,[],'width '+width+' stage '+n+' '+issues);
    }
  }
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  console.log('ok - 11 viewport sizes, no external requests or JS console errors');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
