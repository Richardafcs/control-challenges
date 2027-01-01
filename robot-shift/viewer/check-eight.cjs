// Read the independent score file, then sample the pixels actually drawn
// at every lamp centre, on every beat. Exercise the standalone copy offline.
const {launch}=require("./common.cjs");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
(async()=>{
 const root=path.resolve(process.argv[2]||path.resolve(__dirname,".."));
 const content=file=>fs.readFileSync(path.join(root,file),"utf8");
 const data=content("results/rally/trials.jsonl").trim().split("\n").map(x=>JSON.parse(x));
 const mode=s=>["standard","stress","shift"].indexOf(s);
 const keys=["transfer","player"].map(k=>data.filter(x=>x.goal===8&&x.control===k)
  .sort((a,b)=>mode(a.mode)-mode(b.mode)||a.seed-b.seed||Number(a.flip)-Number(b.flip)));
 for(let i=0;i<1536;i++){
  const left=keys[0][i],right=keys[1][i];
  for(const k of ["seed","mode","flip"])assert.equal(left[k],right[k]);
 }
 const html=content("media/eight.html"),browser=await launch(), failures=[];
 try{
  for(const width of [1280,390,320,811,684]){
   const page=await browser.newPage({viewport:{width,height:width<681?844:818},reducedMotion:"reduce",offline:true});
   page.on("pageerror",err=>failures.push(String(err)));
   page.on("request",r=>failures.push(r.url().slice(0,120)));
   await page.setContent(html);
   const id=k=>page.locator("#"+k);
   const click=k=>id(k).click();
   const text=k=>id(k).innerText();
   const check=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   const snapshot=async name=>{
    if(process.env.SNAPSHOT&&[1280,390,320].includes(width)){
     await page.screenshot({path:path.join(process.env.SNAPSHOT,width+"-"+name+".png"),fullPage:true});
    }
   };
   for(const group of (width===1280?[1,0,2,1]:[1])){
   await page.locator("#groups button").nth(group).click();
   const ix=group*512;
   if(await text("beat")==="第八拍")await click("next");
   for(let step=1;step<=8;step++){
    if(step>1)await click("next");
    if([1,2,3,8].includes(step)&&group===1)await snapshot(step);
    await check();
    const lights=await page.evaluate(()=>["ta","tb"].map(key=>{
     const c=document.getElementById(key),raw=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
     return Array.from({length:512},(_,i)=>{
       const index=((15+Math.floor(i/32)*30)*c.width+20+40*(i%32))*4;
       return raw[index+1]>100;
     });
    }));
    for(let z=0;z<2;z++){
     assert.deepEqual(lights[z],keys[z].slice(ix,ix+512).map(row=>row.completed>=step));
     const count=lights[z].filter(x=>x).length;
     assert.equal(await text(["a","b"][z]),String(count));
    }
   }
   }
   await click("next");assert.equal(await text("beat"),"第一拍");
   await click("play");await click("play");assert.equal(await id("play").getAttribute("aria-pressed"),"false");
   await page.locator(".rack button").nth(1).click();
   await id("tb").focus();await page.keyboard.press("Enter");
   assert.match(await text("key"),/8300406382957/);
   assert.match(await text("replay"),/0.806/);
   await click("mate");assert.match(await text("replay"),/0.812/);
   await click("miss");assert.match(await text("fresh"),/窗前判停/);
   await check();await snapshot("miss");
   await click("hero");assert.equal(await id("slot").inputValue(),"60");
   await id("ta").click({position:{x:2,y:2}});
   assert.equal(await id("slot").inputValue(),"1");
   await page.locator("#ledger summary").click();await check();
   await page.close();
   console.log("All lights, choices and records OK",width);
  }
  assert.deepEqual(failures,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
