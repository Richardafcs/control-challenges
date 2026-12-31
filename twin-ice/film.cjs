'use strict';
// Optional silent trailer. Render the same four trials using the exact piecewise paths.
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),{once}=require('node:events');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const output=process.argv[2]||path.join(__dirname,'media/twin-ice.mp4');
const fps=24,frames=132;
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined)});
 const enc=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate',String(fps),'-i','pipe:0','-an','-vcodec','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-threads','3',output],{stdio:['pipe','inherit','inherit']});
 const done=once(enc,'exit');
 try{
  const p=await browser.newPage({viewport:{width:1280,height:720},deviceScaleFactor:1});
  p.on('pageerror',e=>console.error(e.message));
  await p.setContent(html);
  await p.addStyleTag({content:`
    main{width:1180px;padding:18px 0;margin:auto}
    header{margin:0 6px 14px;justify-content:space-between;height:72px}
    .logo{width:65px;height:60px}.brand{gap:8px}h1{font-size:33px}
    .kicker{font-size:11px;margin-top:6px}
    .subtitle,.headerBtns,.navrow,.arenaTop,.arenaBottom,aside,footer{display:none!important}
    .game,.arena{display:block;box-shadow:none;border:0;padding:0;background:none}
    .stage{padding:9px 22px;background:#0a2039d1;border-radius:16px;font-weight:750;font-size:26px;letter-spacing:.03em}
    .stage b{color:#80edfa;font-size:23px;padding-right:15px}
    .captions{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:14px 8px 0;font-size:22px;font-weight:600}
    .captions b{color:var(--cta)}
    .keys{font-size:18px}.keys .a,.keys .b{color:var(--deep);font-size:17px;width:28px;height:28px;margin-right:6px}
    .keys .b{margin-left:16px}
    .targetTitle{display:none}
    `});
  await p.evaluate(()=>{
    const $=id=>document.getElementById(id);
    document.querySelector('header').insertAdjacentHTML('beforeend','<div class="stage"></div>');
    document.querySelector('main').insertAdjacentHTML('beforeend','<div class="captions"><span class="keys"><b class="a">A</b>蓝壶<b class="b">B</b>橙壶</span><span id="line"></span></div>');
    const headers=['同一推，两条轨迹','先斜推，再绕礁','终推各反弹一次','机器人唯一失手的一局'];
    const start=['两只壶共用一次试推，停下后不复位。','第一推既要测出冰况，也要给第二推让路。','试推不能碰边，最后一推要借黄边转向。','在新抽的 3,000 个局面里，程序通过了 2,999 局。'];
    const mid=['根据两条轨迹，分别调整角度和滑距。','两个停点，两条绕行路线。','上下两边都能反弹，冰礁挡住了下方。','B 壶预计偏差 33.08 cm，蓝圈半径 43 cm。'];
    let run,world,index;
    window.renderFrame=({stage,t})=>{
     const I=Ice,A=Art;
     if(stage!==index){
       index=stage;
       world=index===3?I.make(684344655,2,90616356):I.make(235,stage+1);
       run=I.play(world,Coach);
       $('surface').innerHTML=A.board(world.board);
       document.querySelector('.stage').innerHTML='<b>'+(stage===3?'救场挑战':'0'+(stage+1))+'</b>'+headers[index];
     }
     const b=world.board,f=run.first,r=run.result;
     let paths='',stones='',caption=start[index];
     const begin=.6,split=1.60,commit=2.56,stop=4.1;
     if(t<begin){paths=A.first(b,f.action);stones=A.stone(b.start,2,-20,true)}
     else{
       const final=t>=commit;
       const data=final?r.paths:f.paths;
       const times=world.twins.map((ice,i)=>ice.gain*Math.sqrt(final?run.actions[i].d:f.action.d));
       const f0=final?(t-commit)/(stop-commit):(t-begin)/(split-begin);
       const positions=[];
       if(final)paths+=f.paths.map((p,i)=>A.trail(p,i,3.5,.82,'5 7')+A.circle(p.stop,7,'white','stroke="'+A.colors[i]+'" stroke-width="3"')).join('');
       for(const i of [0,1]){
         const progress=Math.min(1,f0*Math.max(...times)/times[i]);
         const pos=I.at(data[i],progress);
         positions.push(pos);
         const pts=[data[i].points[0]];
         if(data[i].banks&&pos.x>data[i].points[1].x)pts.push(data[i].points[1]);
         pts.push(pos);
         paths+=A.trail({points:pts},i,4,.94,final?'':'6 7');
       }
       if(t>=split)caption=mid[index];
       if(t>=stop)caption=r.win?'两壶都进圈，最大偏差 '+r.worst.toFixed(2)+' cm。<b>得分 '+r.score+'</b>':'B 壶超出蓝圈 <b>1.34 cm</b>。接手最后一推，挑战 <b>88 分</b>。';
       stones=A.pair(positions,[0,1],t>=split&&(!final||t>=stop));
     }
     $('paths').innerHTML=paths;$('stones').innerHTML=stones;$('line').innerHTML=caption;
     return (t<begin?'a':t>split&&t<commit?'b':t>stop?'c':String(t));
    };
  });
  for(let stage=0;stage<4;stage++){
    let prev='',buf;
    for(let i=0;i<frames;i++){
      const code=await p.evaluate(options=>window.renderFrame(options),{stage,t:i/fps});
      if(code!==prev)buf=await p.screenshot({type:'jpeg',quality:95});
      prev=code;
      if(!enc.stdin.write(buf))await once(enc.stdin,'drain');
    }
    console.log('Rendered chapter',stage+1);
  }
 }finally{enc.stdin.end();await browser.close()}
 const [code]=await done;
 if(code!==0)throw Error('ffmpeg '+code);
})().catch(e=>{console.error(e);process.exitCode=1});
