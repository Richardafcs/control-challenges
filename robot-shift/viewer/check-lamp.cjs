// Exercise the actual file with no network and verify every end state.
const {launch}=require("./common.cjs");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
(async()=>{
 const root=path.resolve(process.argv[2]||path.resolve(__dirname,".."));
 const read=p=>fs.readFileSync(path.join(root,p),"utf8");
 const source=read("media/one-more.html"), table=JSON.parse(read("docs/one-more.json"));
 const archive=JSON.parse(source.match(/<script id="records"[^>]*>(.*?)<\/script>/s)[1]);
 assert.deepEqual(archive.meta,table);
 const snaps=process.env.SNAPSHOT,browser=await launch(),errors=[];
 try{
  for(const width of [1280,390,320,760,880,710,1024]){
    const page=await browser.newPage({viewport:{width,height:width<360?676:849},offline:true,reducedMotion:"reduce"});
    page.on("pageerror",e=>errors.push(String(e)));
    page.on("request",r=>errors.push(r.url().slice(0,115)));
    page.setDefaultTimeout(8000);
    await page.setContent(source);
    const id=k=>page.locator("#"+k);
    const snap=async(tag)=>{
      if(snaps&&[1280,390,320,760].includes(width))
        await page.screenshot({path:path.join(snaps,"lamp-"+width+"-"+tag+".png"),fullPage:true});
    };
    const check=async k=>{
      const selected=table.runs[k];
      const state=await page.evaluate(()=>{
        const g=n=>document.getElementById(n);
        const xy=id=>{const m=g(id).transform.baseVal.getItem(0).matrix;return [m.e,m.f]};
        return {
          score:[...document.querySelectorAll("[data-bit]")].reduce((a,b)=>a+(b.getAttribute("aria-pressed")==="true"?Number(b.dataset.bit):0),0),
          count:g("clock").max,index:g("clock").value,word:g("stamp").textContent,
          orb:xy("orb"),gate:xy("rail"),w:document.documentElement.scrollWidth
        };
      });
      assert.equal(state.score,k);assert.equal(state.w,width);
      assert.equal(state.word,selected.clear?"过窗":"判停");
      assert.equal(state.index,state.count);
      assert.equal(+state.index,(selected.end_ms-650)/2);
      const row=archive.frames[k].at(-1);
      assert.ok(Math.abs(state.orb[0]-(660+row[0]*1640))<.001);
      assert.ok(Math.abs(state.orb[1]-(858-row[2]*1640))<.001);
      assert.ok(Math.abs(state.gate[1]-(858-row[10]*1640))<.001);
      if([0,1,4,7].includes(k))await snap(String(k));
    };
    await check(0);
    let k=0;
    for(const bit of [1,2,1,4,1,2,1]){
      await page.locator('[data-bit="'+bit+'"]').click();
      await check(k^=bit);
    }
    await id("play").click();
    await page.waitForFunction(()=>document.querySelector("#play span").textContent==="暂停");
    await id("play").click();
    await id("clock").press("Home");
    assert.equal(await id("stamp").textContent(),"来球");
    await id("clock").press("End");
    await check(4);
    await id("reset").click();await check(0);
    await page.locator("summary").click();
    assert.equal(await page.locator("#rows tr").count(),8);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    await snap("facts");await page.close();
    console.log(width,"OK");
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
