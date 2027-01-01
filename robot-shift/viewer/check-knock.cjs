/* Exercise the fictional call-and-response without requesting a microphone.
 * Check the actual times supplied to the Web Audio nodes, not the UI timer.
 */
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {launch} = require("./common.cjs");

async function soundcheck(page) {
  await page.evaluate(()=>{
    window.scheduled=[];
    const start=AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start=function(time,...args) {
      const outputHz=this.context.sampleRate;
      scheduled.push({time,length:this.buffer.length,rate:this.playbackRate.value,outputHz});
      return start.call(this,time,...args);
    };
  });
}

async function play(page,large=true) {
  await page.waitForFunction(()=>document.getElementById("grille").children.length===4);
  const widths=await page.locator("#grille img").evaluateAll(async a=>{
    await Promise.all(a.map(i=>i.decode()));
    return a.map(i=>[i.naturalWidth,i.naturalHeight]);
  });
  for (const dims of widths) {
    assert.deepEqual(dims,widths[0]);
    if(large) assert.deepEqual(dims,[1536,686]);
  }
  const entry=page.locator("#grille");
  await entry.focus();
  await page.keyboard.down("Space");
  await page.keyboard.down("Space");
  await page.keyboard.up("Space");
  assert.equal(await page.locator("#alley [data-side]").count(),1);
  await page.locator("#undo").click();
  assert.equal(await page.locator("#alley [data-side]").count(),0);
  await page.evaluate(()=>{scheduled.length=0;});
  for(let i=0;i<5;i++) {
    await entry.press(i%2 ? "Space":"Enter");
    if(i!==4) await page.waitForTimeout([172,365,286,145][i]);
  }
  await page.waitForFunction(()=>document.getElementById("address").textContent==="明早见。");
  const rows=await page.evaluate(()=>scheduled);
  assert.equal(rows.length,10,JSON.stringify(rows));
  for(let i=0;i<5;i++) {
    for(const s of [rows[i],rows[i+5]]) assert.equal(s.length,5280);
    assert(rows[i].rate<1);
    assert.equal(rows[i+5].rate,1);
    const first=rows[i].time-rows[0].time, second=rows[i+5].time-rows[5].time;
    assert(Math.abs(first-second)<1 / rows[i].outputHz);
  }
  assert(Math.abs(rows[5].time-rows[4].time-.695)<.00001);
  assert.equal(await page.locator("#alley i").evaluateAll(
    els=>els.map(i=>i.dataset.side).join("")),"RLRLR");
  await page.locator("#hush").click();
  assert.equal(await page.locator("#hush").getAttribute("aria-pressed"),"true");
  await entry.click();
  assert.equal(await page.locator('#alley [data-side="outside"]').count(),1);
  await page.locator("#hush").click();
  console.log("Paired lights, keyboard, retry, mute and all four Web Audio intervals OK.");
}

async function main() {
  const pagePath=path.resolve(process.argv[2]||path.join(__dirname,".."),"media/after-hours.html");
  const html=fs.readFileSync(pagePath,"utf8");
  const browser=await launch();
  const errors=[];
  try {
    for(const mobile of [false,true]) {
      const page=await browser.newPage({offline:true,isMobile:mobile,hasTouch:mobile});
      page.on("pageerror",e=>errors.push(String(e)));
      page.on("request",r=>{if(!r.url().startsWith("data:"))errors.push(r.url().slice(0,100));});
      if(!mobile) await soundcheck(page);
      else {
        await page.emulateMedia({reducedMotion:"reduce"});
        await page.evaluate(()=>{window.AudioContext=window.webkitAudioContext=null;});
      }
      await page.setContent(html);
      const sizes=mobile?[[320,568],[768,1024],[640,320],[393,840]]:[[1280,720],[960,900],[1440,1024]];
      for(const [width,height] of sizes) {
        await page.setViewportSize({width,height});
        const q=await page.evaluate(()=>{
          const r=document.getElementById("grille").getBoundingClientRect();
          return [innerWidth,document.documentElement.scrollWidth,r.width,r.height];
        });
        assert.equal(q[0],q[1]);
        assert(q[2]>270 && Math.abs(q[2]/q[3]-1536/686)<.001);
      }
      if(!mobile) {
        await play(page,!process.argv.includes("--proxy"));
      } else {
        assert(await page.locator("#hush").isHidden());
        for(let i=0;i<5;i++) {
          await page.locator("#grille").tap();
          if(i<4) await page.waitForTimeout(120);
        }
        await page.waitForFunction(()=>document.querySelectorAll('#alley [data-side="R"]').length===3);
        assert.equal(await page.locator("#grille img").evaluateAll(
          a=>a.slice(1).reduce((v,i)=>v+Number(getComputedStyle(i).opacity),0)),0);
        console.log("Touchscreen and quiet visual-only fallback OK.");
      }
      await page.close();
    }
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
}
if(require.main===module) main().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={soundcheck,play};
