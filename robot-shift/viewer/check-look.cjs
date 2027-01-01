// Compare the browser's actual pixels, control states and paired lamps to
// independent readings of the per-run score file. Offline, no dev server.
const { launch } = require("./common.cjs");
const fs = require("node:fs"), path = require("node:path");
const { createHash } = require("node:crypto"), assert = require("node:assert/strict");
(async()=>{
 const root=path.resolve(process.argv[2]||path.resolve(__dirname,".."));
 const read=p=>fs.readFileSync(path.join(root,p),"utf8");
 const html=read("media/one-look.html"), seeds=JSON.parse(read("results/look/plan.json")).seeds;
 const rows=read("results/look/trials.jsonl").trim().split("\n").map(line=>JSON.parse(line));
 const index=new Map(rows.map(r=>[r.seed+"/"+r.condition+"/"+Number(r.flip),r]));
 const truth=k=>seeds.map(s=>[0,1].every(w=>index.get(s+"/"+k+"/"+w).clear_ms!==null));
 const px=JSON.parse(html.match(/<script id="source"[^>]*>(.*?)<\/script>/s)[1]);
 const snaps=process.env.SNAPSHOT,browser=await launch(),failures=[];
 try{
  for(const width of [1280,390,320,803,679,691,1024]){
   const page=await browser.newPage({viewport:{width,height:width===320?684:842},offline:true,reducedMotion:"reduce"});
   page.on("pageerror",e=>failures.push(String(e)));
   page.on("request",r=>failures.push(r.url().slice(0,100)));
   await page.setContent(html);
   const id=n=>page.locator("#"+n);
   const checkFit=async()=>{
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   };
   const snap=async tag=>{
    if(snaps&&[1280,390,320,691].includes(width))await page.screenshot({path:path.join(snaps,width+"-"+tag+".png"),fullPage:true});
   };
   const validate=async i=>{
    const key=i===9?"full":String(i), plan=px.runs[key], selected=plan.frames[plan.closest];
    assert.equal(await id("level").inputValue(),String(i));
    assert.equal((await id("state").textContent()).includes("过窗"),i!==1);
    assert.equal(Number(await id("ball").getAttribute("cx")),selected.x);
    assert.equal(Number(await id("ball").getAttribute("cy")),selected.y);
    assert.equal(Number(await id("ball").getAttribute("r")),selected.r);
    const lights=await page.locator("#field i").evaluateAll(els=>els.map(el=>getComputedStyle(el).backgroundColor==="rgb(138, 237, 207)"));
    assert.deepEqual(lights,truth(key));
    assert.equal(await id("score").textContent(),String(lights.filter(Boolean).length));
    await checkFit();
    if(width===1280){
     for(const [n,name] of ["front","top"].entries()){
      const rgb=await id(name).evaluate(async im=>{
       await im.decode();
       const c=document.createElement("canvas");
       c.width=224;c.height=160;
       const cx=c.getContext("2d");
       cx.drawImage(im,0,0);
       const pixels=cx.getImageData(0,0,224,160).data;
       return btoa(Array.from(pixels).filter((x,k)=>k%4!==3).map(x=>String.fromCharCode(x)).join(""));
      });
      assert.equal(createHash("sha256").update(Buffer.from(rgb,"base64")).digest("hex"),px.images[plan.stamp][n].sha);
     }
    }
   };
   await validate(0);
   await snap("0");
   for(const [button,i] of [["one",1],["five",5],["all",9],["prev",8],["next",9],["none",0]]){
    await id(button).click();await validate(i);
    if([1,5].includes(i))await snap(i);
   }
   await id("level").focus();
   for(let k=1;k<=9;k++){await page.keyboard.press("ArrowRight");await validate(k);}
   await id("one").click();
   await id("slow").click();
   if(width===390||width===1280){
    await page.waitForFunction(()=>document.querySelector("#state").textContent==="× 判停");
    await validate(1);
   }
   await id("five").click();
   await validate(5);
   await page.locator("#guess summary").click();
   assert.equal(await id("actual").getAttribute("visibility"),"hidden");
   await id("up").click();
   assert.equal(await id("actual").getAttribute("visibility"),"visible");
   assert.match(await id("answer").textContent(),/这次更靠近下方/);
   assert.equal(await page.locator("#observed circle").count(),26);
   await id("again").click();
   assert.equal(await id("actual").getAttribute("visibility"),"hidden");
   await id("down").click();
   assert.match(await id("answer").textContent(),/猜对了/);
   await snap("answer");
   await page.locator("details:not(#guess) summary").click();
   await checkFit();
   await page.close();
   console.log("Cutoff choices, pairing and aperture OK at",width);
  }
  assert.deepEqual(failures,[]);
 }finally{await browser.close();}
})().catch(err=>{ console.error(err);process.exitCode=1; });
