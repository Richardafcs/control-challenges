/* Exercise the reading copy and the corresponding feature timecodes offline.
   The local bytes of the feature and pictures become in-memory blobs.
   --rush <path> takes an identically timed edit at reduced resolution. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {launch} = require("./common.cjs");
const arg = k => process.argv.includes(k) ? process.argv[process.argv.indexOf(k)+1] : null;
const root = path.resolve(arg("--root") || path.join(__dirname,".."));
const snap = arg("--snap");
const proxy = arg("--rush");
const issues = [];
const film = "media/borrowed-light.mp4";
const mime = {".jpg":"image/jpeg",".mp4":"video/mp4",".png":"image/png",".gif":"image/gif"};

function file(name){
  if(name===film && proxy)return proxy;
  assert(!name.includes("..") && !name.startsWith("/") && !name.includes(":"),name);
  return path.join(root,name);
}

async function local(p){
  let markup=fs.readFileSync(file("book.html"),"utf8");
  const paths=new Set([...markup.matchAll(/<(?:img|video) [^>]*?src="([^"]+)"/g)].map(m=>m[1]));
  assert(!paths.has(film) && paths.size>=13);
  for(const rel of paths){
    const bytes=fs.readFileSync(file(rel));
    const size=3*1024*1024;
    for(let offset=0;offset<bytes.length;offset+=size){
      await p.evaluate(s=>{
        window.blocks??=[];
        blocks.push(Uint8Array.fromBase64 ? Uint8Array.fromBase64(s) : Uint8Array.from(atob(s),c=>c.charCodeAt(0)));
      },bytes.subarray(offset,offset+size).toString("base64"));
    }
    const url=await p.evaluate(type=>{
      const src=URL.createObjectURL(new Blob(blocks,{type}));
      blocks=[];
      return src;
    },mime[path.extname(rel)]);
    markup=markup.replaceAll('src="'+rel+'"','src="'+url+'"');
  }
  await p.setContent(markup);
  await p.waitForFunction(()=>document.documentElement.classList.contains("ready"));
  await p.evaluate(()=>document.fonts.ready);
  const links=await p.locator("a").evaluateAll(set=>set.map(a=>a.getAttribute("href")));
  for(const href of links){
    if(/^https?:/.test(href))continue;
    if(href.startsWith("#")){
      assert(await p.evaluate(id=>!!document.getElementById(id),href.slice(1)),href);
    }else{
      assert(fs.existsSync(file(href.split("#")[0])),href);
    }
  }
  console.log("Local images and "+links.length+" links read.");
}

async function main(){
  const b=await launch();
  try{
    const p=await b.newPage({offline:true,viewport:{width:1240,height:950}});
    p.on("pageerror",e=>issues.push(e.message));
    p.on("request",r=>{if(!/^(data:|blob:)/.test(r.url()))issues.push(r.url().slice(0,80))});
    p.on("console",msg=>{if(msg.type()==="error")issues.push(msg.text().slice(0,120))});
    p.setDefaultTimeout(35000);
    await local(p);
    const go=async hash=>{
      await p.evaluate(k=>location.hash=k,hash);
      await p.waitForFunction(id=>!document.getElementById(id).hidden && document.querySelectorAll("article:not([hidden])").length===1,hash.split("--")[0]);
    };
    const save=async name=>{
      if(!snap)return;
      fs.mkdirSync(snap,{recursive:true});
      await p.screenshot({path:path.join(snap,name+".jpg"),type:"jpeg",quality:92});
    };
    const pages=await p.locator("article").evaluateAll(set=>set.map(a=>a.id));
    assert.equal(pages.length,33);
    assert.equal(await p.locator("article:visible").count(),1);
    const layouts=[[1240,950],[820,960],[666,850],[568,328],[393,850],[375,667],[320,720]];
    for(const [width,height] of layouts){
      await p.setViewportSize({width,height});
      await go("borrowed-light");
      if([1240,393,320].includes(width))await save("memo-"+width);
      const spread=p.locator("#last-hit");
      await p.evaluate(()=>location.hash="last-hit");
      await p.waitForFunction(()=>document.activeElement.id==="last-hit");
      const clearsHeader=await spread.evaluate(el=>{
        const y=el.getBoundingClientRect().top;
        return y>=document.querySelector("header").getBoundingClientRect().bottom-.5 && y<innerHeight;
      });
      assert(clearsHeader, "Missing the last shot at width "+width);
      await spread.evaluate(el=>el.scrollIntoView({block:"center"}));
      await spread.locator("img").evaluateAll(images=>Promise.all(images.map(img=>img.decode())));
      await spread.locator(".tab").first().click();
      let height0;
      for(const i of [596,599,600]){
        if(i!==596)await p.keyboard.press("ArrowRight");
        const face=await spread.evaluate(el=>{
          const on=el.querySelector("input:checked");
          const live=[...el.querySelectorAll("img")].filter(img=>getComputedStyle(img).visibility==="visible");
          const tags=[...el.querySelectorAll(".tab")].map(s=>s.getBoundingClientRect().height);
          return [Number(on.value),live.length,live[0].naturalWidth,live[0].naturalHeight,
             live[0].parentNode===on.parentNode,Math.min(...tags),el.clientHeight];
        });
        assert.deepEqual(face.slice(0,5),[i,1,900,1200,true]);
        assert(face[5]>=44);
        if(!height0)height0=face[6];
        assert.equal(face[6],height0);
      }
      assert.equal(await spread.locator("a").getAttribute("href"),"media/twelve.mp4");
      await go("one-return");
      if([1240,393,320].includes(width))await save("trial-"+width);
      if([320,393,1240].includes(width)){
        await p.locator(".strip input").first().focus();
        await p.keyboard.press("ArrowRight");
        assert.equal(await p.locator(".strip input:checked").inputValue(),"adapt");
        await p.locator(".strip").evaluate(el=>el.scrollIntoView({block:"center"}));
        await save("compare-"+width);
        await p.keyboard.press("ArrowLeft");
        await p.click("#menu");
        await save("menu-"+width);
        await p.keyboard.press("Escape");
      }
      const overflow=await p.evaluate(()=>{
        const chapters=[...document.querySelectorAll("article")];
        const prior=chapters.find(d=>!d.hidden);
        for(const d of chapters)d.hidden=false;
        const bad=[...document.querySelectorAll("header nav,article>h1,article>h2,article>p,article>ol,article>ul,.console,.strip,.take,.lost,.lost-steps,figcaption,article footer")].filter(
          d=>d.scrollWidth>d.clientWidth+1
        ).map(d=>[d.id||d.tagName,d.scrollWidth,d.clientWidth]);
        if(document.documentElement.scrollWidth>innerWidth)bad.push(["page",document.documentElement.scrollWidth,innerWidth]);
        for(const d of chapters)d.hidden=d!==prior;
        return bad;
      });
      assert.deepEqual(overflow,[],JSON.stringify({width,overflow}));
    }
    console.log("33 articles at 7 widths, three matched exposures and three last-hit frames, focus and overflow checked.");
    await p.setViewportSize({width:1024,height:818});
    await p.click("#menu");
    await p.fill("#find","手写 视觉");
    const hits=await p.locator("#toc a:visible").count();
    assert(hits>0 && hits<pages.length);
    await p.fill("#find","漫天水果糖");
    assert.equal(await p.locator("#toc a:visible").count(),0);
    await p.fill("#find","触球前的最后几帧");
    await p.locator('#toc a[href="#follow"]').click();
    await p.waitForSelector("article#follow:visible");
    await go("clearance");
    await p.locator('#clearance a[href^="#endurance--"]').click();
    await p.waitForFunction(()=>document.activeElement.id==="endurance--同一批布局能坚持多久");
    const y=await p.evaluate(()=>document.activeElement.getBoundingClientRect().top);
    assert(y>55 && y<250);
    await p.evaluate(()=>history.back());
    await p.waitForSelector("article#clearance:visible");
    for(const k of pages){
      await go(k);
      const data=await p.evaluate(()=>[document.title,document.querySelector("article:not([hidden])").dataset.name]);
      assert(data[0].includes(data[1]),k);
    }
    console.log("Search, index, bookmarks, focus, back and article titles checked.");
    await go("borrowed-light");
    const takes=p.locator(".take");
    assert.equal(await takes.count(),4);
    assert.equal(await p.locator(".take .show:visible").count(),0);
    assert(await p.locator("#open-film").isVisible());
    if(!proxy && !fs.existsSync(file(film))){
      assert.deepEqual(issues,[]);
      console.log("Public edition: stills available without the optional local feature.");
      return;
    }
    await p.locator("#local-film").setInputFiles(file(film));
    await p.waitForFunction(()=>document.documentElement.classList.contains("has-film"));
    const data=[[802,1026],[1074,1406],[1649,1912],[1844,2232]];
    const play=p.locator("#picture");
    for(const [i,[start,stop]] of data.entries()){
      await p.setViewportSize(i%2?{width:393,height:844}:{width:1240,height:864});
      const take=takes.nth(i);
      await take.evaluate(el=>el.scrollIntoView({block:"center"}));
      await take.locator(".show").click();
      await p.waitForFunction(n=>{
        const video=document.querySelector("#picture");
        return !video.paused && !video.seeking && !video.hidden && video.currentTime*24>=n+2;
      },start);
      await take.locator(".show").click();
      const state=await play.evaluate(v=>[v.paused,v.currentTime*24,v.videoWidth,v.duration]);
      assert(state[0] && state[1]<start+54,JSON.stringify(state));
      if(!proxy)assert.equal(state[2],2048);
      assert(Math.abs(state[3]-2530/24)<.05);
      assert.equal(await p.locator("#clock").getAttribute("max"),String(stop-1));
      assert.equal(await p.locator("#clock").getAttribute("min"),String(start));
      await p.locator("#clock").focus();
      await p.keyboard.press("Home");
      await p.keyboard.press("ArrowRight");
      await p.waitForFunction(n=>!picture.seeking && Math.floor(picture.currentTime*24)===n+1,start);
      if(i===3){
        await p.keyboard.press("ArrowRight");
        for(let j=0;j<6;j++)await p.keyboard.press("ArrowRight");
        await p.waitForFunction(()=>document.querySelector(".cue").textContent.includes("五声击球"));
      }
      await save("take-"+i);
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await p.click("#quiet");
      assert.equal(await play.evaluate(v=>v.muted),i%2===0);
      await p.locator("#clock").focus();
      await p.keyboard.press("End");
      for(let j=0;j<6;j++)await p.keyboard.press("ArrowLeft");
      await p.click("#rewatch");
      await p.waitForFunction(n=>picture.paused && !picture.seeking && document.querySelector(".take[data-state=over]") &&
        Math.floor(picture.currentTime*24)===n-1,stop);
      await p.click("#rewatch");
      await p.waitForFunction(n=>!picture.paused && !picture.seeking && Math.floor(picture.currentTime*24)>=n+1 && picture.currentTime*24<n+54,start);
      await go("one-return");
      assert(await play.evaluate(v=>v.paused && v.parentNode.id==="deck"));
      await go("borrowed-light");
    }
    assert.deepEqual(issues,[]);
    console.log("Each excerpt checked for playback, seeking, last frame, mute, replay and stopping on page change. No external requests.");
  }catch(e){console.error(issues);throw e}finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
