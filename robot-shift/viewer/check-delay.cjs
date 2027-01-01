// Run with project-local Chromium and no network. Rendering the photographs
// belongs to viewer.stills. This checks the delivered clocks and pixels.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { launch } = require("./common.cjs");

const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const filename = path.join(path.resolve(process.argv[2] || path.join(__dirname,"..")), "media/delay.html");
const html = fs.readFileSync(filename, "utf8");
const read = name => JSON.parse(html.split('<script type="application/json" id="'+name+'">')[1].split("</script>")[0]);
const reel = read("reel"), samples = read("record");
const errors = [];

async function pageCheck(p, width){
  const overflow = await p.evaluate(()=>Array.from(document.querySelectorAll("main,header,footer,.show,.row,.jump,.transport,figcaption,#second,#test,.story"))
    .filter(el=>el.offsetWidth && el.scrollWidth>el.clientWidth+1)
    .map(el=>[el.tagName,el.id,el.className,el.scrollWidth,el.clientWidth]));
  assert.deepEqual(overflow,[],width+" horizontal overflow "+JSON.stringify(overflow));
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert(await p.locator("#fallback").isHidden());
  if(width>800){
    const tops=await p.locator("#nowPlate,#thenPlate,#raw .marks").evaluateAll(set=>set.map(e=>e.getBoundingClientRect().top));
    assert(Math.max(...tops)-Math.min(...tops)<1,width+" alignment "+tops);
  }
  assert(await p.evaluate(()=>{
    const [a,b] = ["nowPlate","thenPlate"].map(t=>document.getElementById(t).getBoundingClientRect());
    return Math.abs(a.width-b.width)<1 && a.right<b.left && a.top===b.top && a.width>132;
  }));
}

async function checkPictures(p){
  assert.equal(reel.pictures.length,81);
  assert.equal(samples.sensors.length,15);
  for(const [i,[ms,hash,data]] of reel.pictures.entries()){
    assert.equal(ms,i*2+500);
    assert.equal(hash,digest(Buffer.from(data,"base64")));
  }
  // For every stop, independently decode both expected photographs. Confirm
  // the full 624x728 frame matches the canvas, including exposure repeats.
  const witnesses=await p.evaluate(async()=>{
    const by=id=>document.getElementById(id);
    const frames=JSON.parse(by("reel").textContent).pictures;
    const output=[];
    const scratch=document.createElement("canvas");
    const temp=scratch.getContext("2d",{willReadFrequently:true});
    const probe=async (canvas,t)=>{
      const img=new Image();
      img.src="data:image/webp;base64,"+frames[(t-500)/2][2];
      await img.decode();
      const w=img.naturalWidth, h=img.naturalHeight;
      if(w!==624 || h!==728)throw Error("plate dimensions");
      scratch.width=w;scratch.height=h;
      temp.drawImage(img,0,0);
      const actual=new Uint32Array(canvas.getContext("2d").getImageData(0,0,w,h).data.buffer);
      const mismatch=ctx=>{
        const expected=new Uint32Array(ctx.getImageData(0,0,w,h).data.buffer);
        for(let i=0;i<actual.length;i++)if(actual[i]!==expected[i])return i;
        return -1;
      };
      // Chromium may move the display canvas from GPU to CPU after the first
      // readbacks. The two WebP YUV conversion paths round differently. Require
      // an exact match to a complete frame from one path, with no tolerance.
      const cpu=mismatch(temp);
      if(cpu>=0){
        const fresh=document.createElement("canvas");
        fresh.width=w;fresh.height=h;
        const direct=fresh.getContext("2d",{willReadFrequently:false});
        direct.drawImage(img,0,0);
        const gpu=mismatch(direct);
        if(gpu>=0)throw Error("Wrong photograph at "+t+", first different pixels "+cpu+" / "+gpu);
      }
    };
    const raw=async im=>{
      await im.decode();
      const w=im.naturalWidth,h=im.naturalHeight;
      if(w!==224||h!==160) throw Error("sensor dimensions");
      scratch.width=w;scratch.height=h;
      temp.drawImage(im,0,0);
      const rgba=temp.getImageData(0,0,w,h).data;
      let rgb="";
      for(let i=0;i<rgba.length;i+=4)rgb+=String.fromCharCode(rgba[i],rgba[i+1],rgba[i+2]);
      return btoa(rgb);
    };
    for(let now=520;now<=660;now+=2){
      const then=10*Math.floor(now/10)-20;
      const slider=by("scrub");
      slider.value=String(now);slider.dispatchEvent(new Event("input"));
      for(let wait=0;wait<160 && by("now").textContent!==(now/1000).toFixed(3)+" s";wait++)
        await new Promise(r=>setTimeout(r,5));
      if(by("now").textContent!==(now/1000).toFixed(3)+" s" ||
         by("earlier").textContent!==(then/1000).toFixed(3)+" s")throw Error("Display clocks "+now);
      await probe(by("nowPlate"),now);
      await probe(by("thenPlate"),then);
      if(now%10===0){
        output.push([await raw(by("front")),await raw(by("above"))]);
      }else{
        const k=Math.floor((now-520)/10);
        if(by("front").src!==inputs.sensors[k].stills[0].src ||
           by("above").src!==inputs.sensors[k].stills[1].src)throw Error("Input changed between exposures");
      }
    }
    return output;
  });
  for(const [i,images] of witnesses.entries()){
    assert.deepEqual(images.map(b=>digest(Buffer.from(b,"base64"))),
                     samples.sensors[i].stills.map(im=>im.sha));
  }
}

async function checkPaths(p){
  const result=await p.evaluate(()=>{
    const by=id=>document.getElementById(id), slider=by("through");
    const m=el=>el.transform.baseVal.getItem(0).matrix;
    return Array.from({length:459},(_,i)=>{
      const ms=520+i*2;
      slider.value=String(ms);
      slider.dispatchEvent(new Event("input"));
      const [a,b]=ms<=1076?[by("one"),by("one")]:[by("ballA"),by("ballB")];
      const pts=[a,b].map(n=>{
        if(n.style.display==="none")throw Error("Missing ball");
        return [m(n).e-308,537-m(n).f];
      });
      return [ms,...pts,by("testTime").textContent];
    });
  });
  for(const [i,[ms,a,b,stamp]] of result.entries()){
    assert.equal(stamp,(ms/1000).toFixed(3)+" s");
    for(const [pos,key] of [[a,"full"],[b,"closed"]])
      for(let j=0;j<2;j++)assert(Math.abs(pos[j]-samples[key][i][j])<.0002,"path "+key+" "+ms);
  }
}

async function screen(browser,width){
  const w=width, p=await browser.newPage({offline:true,viewport:{width:w,height:w<400?792:830},reducedMotion:"reduce"});
  p.on("pageerror",e=>errors.push(String(e)));
  p.on("request",r=>errors.push(r.url().slice(0,100)));
  await p.setContent(html);
  await p.waitForSelector("#line:not(:empty)");
  await pageCheck(p,w);
  if(w===1280)await checkPictures(p);
  const to=async t=>{
    await p.locator('#first [data-t="'+t+'"]').click();
    await p.waitForFunction(t=>document.getElementById("now").textContent===(t/1000).toFixed(3)+" s",t);
  };
  await to(596);
  assert.match(await p.locator("#remark").textContent(),/26 毫秒/);
  await to(610);
  assert.match(await p.locator("#line").textContent(),/两个方向/);
  await p.keyboard.press("ArrowRight");
  assert.equal(await p.locator("#scrub").inputValue(),"612");
  await p.keyboard.press("ArrowLeft");
  assert.equal(await p.locator("#scrub").inputValue(),"610");
  await to(630);
  assert.match(await p.locator("#line").textContent(),/升起来/);
  await p.locator("#scrub").press("ArrowLeft");
  assert.equal(await p.locator("#scrub").inputValue(),"628");
  await p.locator("#mute").click();
  assert.equal(await p.locator("#mute").getAttribute("aria-pressed"),"true");
  await p.locator("#reveal").click();
  assert(await p.locator("#second").isVisible());
  assert.equal(await p.locator("#second .play").getAttribute("aria-pressed"),"false");
  assert.equal(await p.locator("#scrub").inputValue(),"520");
  await p.locator('#second [data-t="980"]').click();
  assert.match(await p.locator("#resultTitle").textContent(),/红拍/);
  const gap=await p.evaluate(()=>{
    const bats=Array.from(document.querySelectorAll("#bats g"),g=>g.transform.baseVal.getItem(0).matrix);
    return bats[3].e-bats[1].e;
  });
  assert(gap>32,"Right bats should already be separated by over one diameter");
  await p.keyboard.press("ArrowLeft");
  assert.equal(await p.locator("#through").inputValue(),"978");
  await p.locator('#second [data-t="1078"]').click();
  assert.match(await p.locator("#resultTitle").textContent(),/红拍/);
  assert(await p.locator("#ballB.near").isVisible());
  if(w===1280)await checkPaths(p);
  await p.locator('#second [data-t="1436"]').click();
  assert.match(await p.locator("#result").textContent(),/二十四/);
  await p.evaluate(()=>document.querySelectorAll("details").forEach(n=>n.open=true));
  await pageCheck(p,w);
  if(w===390||w===1280){
    await p.locator("#top").click();
    await p.locator("#mute").click();
    await p.locator("#first .play").click();
    await p.waitForFunction(()=>document.getElementById("now").textContent==="0.660 s");
    await p.locator("#second .play").click();
    await p.waitForFunction(()=>document.getElementById("testTime").textContent==="1.436 s");
    assert(await p.locator("#fallback").isHidden());
  }
  await p.close();
  console.log("Two clocks and the interruption checked at "+w+" px");
}
(async()=>{
  const browser=await launch();
  try{
    for(const w of [1280,390,320,650,800,801,900,965,1040,1600])await screen(browser,w);
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
