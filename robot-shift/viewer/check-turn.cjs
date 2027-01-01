// Check the offline camera turn, including the two different front photographs.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { launch } = require("./common.cjs");
const root = path.resolve(process.argv[2] || path.join(__dirname, ".."));
const single = process.argv[3];
const read = file => fs.readFileSync(file, "utf8");
const book = read(path.join(root,"book.html"));
const extract = html => html.split('<script type="application/json" id="window-views">')[1].split('</script>')[0];

async function run(b, html, alone) {
  const page = await b.newPage({offline:true,reducedMotion:"reduce",viewport:{width:393,height:852}});
  page.setDefaultTimeout(30000);
  let problems=[];
  page.on("request",r=>{ if(!r.url().startsWith("data:")) problems.push(r.url().slice(0,150)) });
  page.on("pageerror",err=>problems.push(err.message));
  if(!alone){
    // No file loading privileges. Only this section uses the embedded WebPs.
    // check-book.cjs covers the full reading room with all of its film clips.
    html=html.replace(/(<(?:img|video) [^>]*?)src="[^"]+"/g,"$1");
  }
  await page.setContent(html);
  if(!alone)await page.evaluate(()=>location.hash="borrowed-light--窗前那条缝");
  const port=page.locator("#port");
  const check=async i=>{
    await page.waitForFunction(k=>document.querySelector("#port")?.dataset.plate===String(k),i);
    assert.equal(await page.inputValue("#hand-wheel"),String(Math.min(60,i)));
    assert.equal(await page.innerText("#who-turn"),i===61?"看球调整":"照搬动作");
    assert.equal(await page.locator("#pivot b").innerText(),i<60?"转到正面":i===60?"换成看球调整":"换回照搬动作");
  };
  await port.waitFor({state:"visible"});
  await check(0);
  for(const [width,height] of [[320,666],[375,667],[393,852],[568,320],[740,360],[812,375],[768,1024],[980,636],[1152,864],[1366,768]]){
    await page.setViewportSize({width,height});
    await page.locator("#from-side").click();
    await check(0);
    for(const i of [0,60,61,60]){
      if(i!==0)await page.locator("#pivot").click();
      await check(i);
      const sizes=await port.evaluate(el=>{
        let c=getComputedStyle(el);
        return [document.documentElement.scrollWidth,el.scrollWidth-el.clientWidth,
           document.querySelector("#pivot").getBoundingClientRect().height,
           c.backgroundColor,document.querySelector("#hand-wheel").clientWidth];
      });
      assert(sizes[0]<=width && sizes[1]<=1 && sizes[2]>=44 && sizes[3]==="rgb(12, 34, 37)" && sizes[4]>=76,JSON.stringify({i,width,sizes}));
    }
  }
  await page.setViewportSize({width:1050,height:866});
  await page.locator("#hand-wheel").focus();
  await page.keyboard.press("Home");
  await check(0);
  await page.keyboard.press("ArrowRight");
  await check(1);
  await page.keyboard.press("End");
  await check(60);
  await page.keyboard.press("ArrowLeft");
  await check(59);
  await page.locator("#from-side").click();
  await check(0);
  await port.evaluate(e=>e.scrollIntoView({block:"center"}));
  const box=await page.locator("#port-photo").boundingBox();
  const {x,y,width:w,height:h}=box;
  await page.mouse.move(x+.1*w,y+h/2);
  await page.mouse.down();
  await page.mouse.move(x+.86*w,y+h/2,{steps:10});
  await page.mouse.up();
  await check(60);
  await page.locator("#port-photo").click();
  await check(61);
  await page.locator("#from-side").click();
  await check(0);
  // Exercise motion preference, stopping and reversing a moving turn.
  await page.emulateMedia({reducedMotion:"no-preference"});
  await page.locator("#pivot").click();
  await page.waitForFunction(()=>+document.querySelector("#port").dataset.plate>5);
  await page.locator("#pivot").click();
  const n=+(await port.getAttribute("data-plate"));
  assert(n>0 && n<60,n);
  await check(n);
  await page.locator("#pivot").click();
  await check(60);
  await page.locator("#from-side").click();
  await page.waitForFunction(()=>+document.querySelector("#port").dataset.plate<55);
  await page.locator("#from-front").click();
  await check(60);
  // Compare all delivered frames to fresh decodes in a separate canvas.
  const test=await page.evaluate(async()=>{
    const encoded=JSON.parse(document.querySelector("#window-views").textContent);
    const dip=document.querySelector("#port");
    const slider=document.querySelector("#hand-wheel");
    const image=document.querySelector("#port-photo");
    const other=document.createElement("canvas");
    other.width=1152;other.height=768;
    const control=other.getContext("2d",{alpha:false});
    const errors=[];
    const frame=()=>new Promise(r=>requestAnimationFrame(r));
    for(const [i,raw] of encoded.entries()){
      if(i===61)document.querySelector("#pivot").click();
      else{slider.value=i;slider.dispatchEvent(new Event("input"))}
      const im=new Image();
      im.src="data:image/webp;base64,"+raw;
      await im.decode();
      if(im.naturalWidth!==1152 || im.naturalHeight!==768)errors.push("size "+i);
      for(let j=0;j<120 && +dip.dataset.plate!==i;j++)await frame();
      if(+dip.dataset.plate!==i)errors.push("clock "+i);
      control.drawImage(im,0,0);
      const pixels=c=>new Uint32Array(c.getImageData(0,0,other.width,other.height).data.buffer);
      const got=pixels(image.getContext("2d")),expect=pixels(control);
      let delta=0;
      for(let k=0;k<got.length;k++)delta+=got[k]!==expect[k];
      if(delta>0)errors.push("pixels "+i+" "+delta);
    }
    return [encoded.length,errors];
  });
  assert.deepEqual(test,[62,[]]);
  assert.deepEqual(problems,[]);
  await page.close();
  console.log((alone?"Page":"Book")+": checked 62 photos, mouse, keyboard, reduced motion, reversal, caption and ten viewports offline.");
}
(async()=>{
  const b=await launch();
  try{
    await run(b,book,false);
    if(single){
      const html=read(single);
      assert.equal(extract(html),extract(book));
      await run(b,html,true);
    }
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
