/* Exercise the local double feature without a browser file permission or server.
 * Play the source bytes from local blobs. Validate all relative links on disk. */
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {launch} = require("./common.cjs");
const encore = require("./check-knock.cjs");
const argument = name => process.argv.includes(name) ? process.argv[process.argv.indexOf(name)+1] : null;
const root = path.resolve(argument("--root") || path.join(__dirname,".."));
const snap = argument("--snap");
const rush = argument("--rush"); // A private copy of the same edit at proxy resolution.
const isBundle = fs.existsSync(path.join(root,"lab.html"));
const read = rel => fs.readFileSync(path.join(root,rel));
const html = read("index.html").toString();
const assets = [...new Set([...html.matchAll(/\s(?:poster|src)="([^"]+)"/g)].map(x => x[1]))];
const type = {".jpg":"image/jpeg",".mp4":"video/mp4",".m4a":"audio/mp4"};
const errors = [];

function locate(rel) {
  assert(!rel.includes("://") && !rel.startsWith("/") && !rel.includes(".."),rel);
  if (rush && rel.endsWith("borrowed-light.mp4")) return rush;
  return path.join(root,rel);
}

async function offline(page) {
  let src = html;
  for (const rel of assets) {
    const file = locate(rel);
    const bytes = fs.readFileSync(file);
    const step = 3*1024*1024;
    for (let p=0;p<bytes.length;p+=step) {
      await page.evaluate(s=>{
        if (!window.parts) window.parts=[];
        parts.push(Uint8Array.fromBase64 ? Uint8Array.fromBase64(s) : Uint8Array.from(atob(s), c=>c.charCodeAt(0)));
      },bytes.subarray(p,p+step).toString("base64"));
    }
    const url = await page.evaluate(mime=>{
      const u=URL.createObjectURL(new Blob(parts,{type:mime}));
      window.parts=[];
      return u;
    },type[path.extname(file)]);
    src = src.replaceAll('src="'+rel+'"','src="'+url+'"').replaceAll('poster="'+rel+'"','poster="'+url+'"');
  }
  await page.setContent(src);
  const links = await page.locator("a").evaluateAll(set => set.map(a => a.getAttribute("href")));
  assert.ok(links.length>=11);
  for (const link of links) {
    const [rel,hash] = link.split("#");
    if (!rel) {
      assert(await page.locator("#"+hash).count());
      continue;
    }
    const dest = locate(rel);
    assert(fs.statSync(dest).isFile(),dest);
    if (hash) assert(fs.readFileSync(dest,"utf8").includes('id="'+hash+'"'),link);
  }
  assert(links.includes(isBundle ? "lab.html#tasks" : "#foyer"));
  const base = isBundle ? "robot-shift/" : "";
  assert(links.includes(base+"media/twelve.mp4") && links.includes(base+"book.html#last-hit"));
}
async function main() {
  const browser=await launch();
  try {
    const page=await browser.newPage({offline:true, viewport:{width:1376,height:850}});
    page.on("pageerror",e=>errors.push(String(e)));
    page.on("request",r=>{ if(!/^(blob:|data:)/.test(r.url()))errors.push(r.url().slice(0,120)); });
    page.setDefaultTimeout(40000);
    const id=k=>page.locator("#"+k);
    const click=k=>id(k).click();
    const wait=(fn,x)=>page.waitForFunction(fn,x);
    await encore.soundcheck(page);
    await offline(page);
    assert.equal(await id("picture").getAttribute("src"),null);
    assert(await id("choose").isVisible());
    assert(await id("cc").isHidden());
    await click("toggle");
    await wait(()=>!pair.paused && pair.videoWidth===1280);
    await click("run");
    await wait(()=>pair.paused);
    const feature=locate((isBundle?"robot-shift/":"")+"media/borrowed-light.mp4");
    if (!rush && !fs.existsSync(feature)) {
      for (const width of [1376,820,393,320]) {
        await page.setViewportSize({width,height:800});
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      }
      assert.deepEqual(errors,[]);
      console.log("Public edition: comparison, disk links and layouts work without the optional feature.");
      return;
    }
    await id("localFilm").setInputFiles(feature);
    await wait(()=>picture.readyState>=1 && bill.firstElementChild.naturalWidth===2560);
    const state=await id("picture").evaluate(f=>[f.paused,f.muted,f.duration,f.videoWidth,f.videoHeight]);
    assert(state[0] && !state[1]);
    assert(Math.abs(state[2]-2530/24)<.04);
    if (!rush) assert.deepEqual(state.slice(3),[2048,858]);
    assert.equal(await id("picture").evaluate(f=>f.textTracks.length),2);
    async function snapshot(file,fullPage=false) {
      if (snap) {
        fs.mkdirSync(snap,{recursive:true});
        await page.screenshot({path:path.join(snap,file+".jpg"),fullPage,quality:88,type:"jpeg"});
      }
    }
    const layouts=[[1376,850],[1024,768],[820,1180],[744,973],[568,320],[460,820],[393,840],[375,667],[320,680]];
    for (const [width,height] of layouts) {
      await page.setViewportSize({width,height});
      const q = await page.evaluate(()=>{
        const rect = sel=>document.querySelector(sel).getBoundingClientRect();
        return [document.documentElement.scrollWidth,rect("#bill").height,rect("#house").width,
                rect("nav").x-rect(".club").right,rect(".ccbox").x-rect("#toggle").right,
                rect("#bill").bottom,rect(".ccbox").height];
      });
      assert.equal(q[0],width,JSON.stringify([width,q]));
      assert(Math.abs(q[1]/q[2]-858/2048)<.001 && q[3]>=0 && q[4]>1 && q[6]>30,JSON.stringify([width,q]));
      const follow = await page.evaluate(()=>{
        const rect = s => document.querySelector(s).getBoundingClientRect();
        const links = Array.from(document.querySelectorAll(".links a"),a=>a.getBoundingClientRect());
        return [
          links.length===4 && links.every(a=>a.height>=36 && a.right<=innerWidth),
          innerWidth>800 || (rect("#compare").bottom < rect("#split").top &&
                             rect(".pair figure").bottom <= rect(".next").top),
          links[1].left >= links[0].right && links[3].left >= links[2].right &&
            links[2].top >= links[0].bottom
        ];
      });
      assert(follow.every(Boolean),JSON.stringify([width,follow]));
      if ([1376,393,320,568].includes(width)) await snapshot("room-"+width,true);
    }
    await page.setViewportSize({width:1280,height:800});
    await id("cc").selectOption("en");
    await click("bill");
    await wait(()=>!picture.paused && picture.currentTime>.08 && picture.readyState>=2);
    assert.deepEqual(await id("picture").evaluate(v=>[v.controls,v.muted,v.volume]),[true,false,1]);
    await id("picture").evaluate(v=>{v.pause();v.currentTime=43.52});
    await wait(()=>!picture.seeking && picture.textTracks[1].activeCues?.length>0);
    const cue = ()=>id("picture").evaluate(v=>Array.from(v.textTracks,t=>[t.mode,t.activeCues?.[0]?.text||""]));
    let active=await cue();
    assert(active[1][1].includes("sight") && active[0][0]==="disabled");
    await wait(()=>line.textContent.includes("sight") && !line.hidden);
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await snapshot("english");
    await id("cc").selectOption("zh-CN");
    await wait(()=>picture.textTracks[0].activeCues?.length>0);
    active=await cue();
    assert(active[0][1].includes("十二秒") && active[1][0]==="disabled");
    await page.setViewportSize({width:393,height:840});
    await wait(()=>line.textContent.includes("十二秒") && !line.hidden);
    await snapshot("chinese");
    async function captionAt(time,count,label,word) {
      await id("picture").evaluate((v,n)=>{v.currentTime=n},time);
      await wait(()=>!picture.seeking);
      await wait(x=>line.textContent.includes(x.label) &&
          line.querySelectorAll(".score b:not([hidden])").length===x.count,{count,label});
      const measure=await id("line").evaluate(node=>{
        const notes=Array.from(node.querySelectorAll(".score b:not([hidden])"));
        const rect=node.getBoundingClientRect();
        let edge=rect.left;
        for(const note of notes) {
          const r=note.getBoundingClientRect();
          if(r.top<rect.top-.6 || r.bottom>rect.bottom+.6 || r.left<=edge || r.right>rect.right) {
            return [node.outerHTML,rect.width,rect.height,r.x,r.y,r.width,r.height];
          }
          edge=r.right;
        }
        return notes.map(n=>n.textContent).join("");
      });
      assert.equal(measure,word);
    }
    await captionAt(77.10,1,"球拍","咚");
    await captionAt(78.17,3,"球拍","咚嗒咚");
    await snapshot("score-mobile");
    await captionAt(79.04,5,"球拍","咚嗒咚嗒咚");
    await captionAt(86.57,1,"按键","当");
    await captionAt(88.46,5,"按键","当叮当叮当");
    await snapshot("echo-mobile");
    await captionAt(87.28,2,"按键","当叮");
    await page.setViewportSize({width:320,height:650});
    await id("cc").selectOption("en");
    await captionAt(88.42,5,"Keys","tonktinktonktinktonk");
    await snapshot("echo-english-small");
    await page.setViewportSize({width:1280,height:800});
    await captionAt(79.11,5,"Ball","tockticktockticktock");
    await snapshot("score-desktop");
    await captionAt(87.91,4,"Keys","tonktinktonktink");
    await snapshot("echo-desktop");
    await id("cc").selectOption("");
    await page.setViewportSize({width:393,height:840});
    await id("picture").evaluate(v=>{v.currentTime=43.52});
    await wait(()=>!picture.seeking && !line.querySelector(".score"));
    await wait(()=>Array.from(picture.textTracks,t=>t.mode).every(m=>m==="disabled"));
    await click("toggle");
    await wait(()=>!picture.paused && picture.currentTime>43.6);
    await wait(()=>line.hidden);
    await click("watch");
    await wait(()=>picture.paused && !pair.paused && pair.videoWidth===1280);
    await click("run");
    await wait(()=>pair.paused);
    await id("slider").evaluate(s=>{s.value="7.60";s.dispatchEvent(new Event("input"));});
    await wait(()=>!pair.seeking && sentence.textContent.includes("倾角"));
    await snapshot("split");
    await click("run");
    await wait(()=>!pair.paused);
    await page.locator("#post summary").click();
    assert(await id("alley").isHidden());
    await click("listen");
    await wait(()=>!echo.paused && echo.currentTime>.285 && pair.paused);
    await click("listen");
    await wait(()=>echo.paused);
    await click("listen");
    await wait(()=>echo.currentTime>2.30 && echo.currentTime<3.08);
    assert.equal(await page.locator("i.on").count(),5);
    await wait(()=>echo.ended && !found.hidden);
    assert.equal(await page.locator("i.on").count(),10);
    await snapshot("after",true);
    await encore.play(page,!rush);
    await click("listen");
    await wait(()=>!echo.paused && !document.querySelector("#alley [data-side]"));
    await click("grille");
    await wait(()=>echo.paused && document.querySelector("#alley [data-side]")!==null);
    await page.locator("#post summary").click();
    await wait(()=>!post.open && !document.querySelector("#alley [data-side]"));
    assert(await id("alley").isHidden());
    await page.evaluate(()=>{picture.currentTime=picture.duration-.33});
    await click("toggle");
    await wait(()=>picture.ended && !bill.hidden && !picture.controls);
    await click("bill");
    await wait(()=>!picture.paused && picture.currentTime<2 && picture.currentTime>0);
    await click("toggle");
    await wait(()=>picture.paused);
    assert.deepEqual(errors,[]);
    console.log("Local screening passes in",isBundle?"anthology":"standalone tree",rush?"(proxy)":"(full film)");
    console.log("Both caption tracks, poster, sound pair, single-player focus, replay, disk links, nine layouts.");
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1});
