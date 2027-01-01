// Render the packaged bytes in a headless test browser, with networking disabled.
const {launch}=require("./common.cjs"), fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
(async()=>{
 const root=path.resolve(process.argv[2]||path.resolve(__dirname,".."));
 const html=fs.readFileSync(path.join(root,"media/one-return.html"),"utf8");
 const snapshot=process.env.SNAPSHOT;
 const browser=await launch(), failures=[];
 try{
  for(const width of [1240,390,340,803]){
   const page=await browser.newPage({viewport:{width,height:width===340?732:850},reducedMotion:"reduce",offline:true});
   page.on("pageerror",e=>failures.push(String(e)));
   page.on("request",r=>failures.push(r.url().slice(0,100)));
   await page.setContent(html);
   const click=id=>page.locator("#"+id).click();
   const text=id=>page.locator("#"+id).innerText();
   const photo=async name=>{
    if(snapshot&&[1240,390].includes(width))await page.screenshot({path:path.join(snapshot,width+"-"+name+".jpg"),quality:93});
   };
   await photo("start");
   for (const [action,name,cleared] of [["","只挪球拍",false],["move","照搬动作",false],["tilt","只转拍面",true],["move","两项都改",true]]){
    if(action)await click(action);
    assert.equal(await text("mode"),name);
    assert.equal(await text("status"),"触拍前一瞬");
    await click("out");
    assert.equal(await text("status"),cleared?"整球已过窗":"停在窗前");
    if(action==="move"&&cleared)await photo("both");
    if(action==="tilt")await photo("roll");
    if(action==="")await photo("move");
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),width);
   }
   await page.locator("summary").click();
   await click("player");await click("out");
   assert.equal(await text("mode"),"完整视觉控制器");
   assert.match(await text("read"),/29.73/);
   await click("move");await click("touch");
   assert.equal(await text("mode"),"只转拍面");
   await page.evaluate(()=>{const s=document.getElementById("time");s.value=0;s.dispatchEvent(new Event("input"));});
   await click("play");
   await page.waitForFunction(()=>document.querySelector("#status").textContent==="整球已过窗",null,{timeout:16000});
   await page.close();
   console.log("All choices and playback OK",width);
  }
  assert.deepEqual(failures,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
