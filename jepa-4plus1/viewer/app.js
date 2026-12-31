import {unpack,library,makeRig,disposeRig,setTime,camera,view,makeRenderer} from './world.js';
const $=id=>document.getElementById(id);
const cl=(x,a,b)=>Math.max(a,Math.min(x,b));
const choices={
 regression:['新版退步','这一次，原版更快','P 被推到 J、E 附近。新版试图先拨开 P，却把它翻了个面，没能赶在 38.8 秒前完成。','这是反向双倍推力下，按种子清单顺序出现的第一局原版通过、新版失败。14.83 秒开始拨开 P，17.43 秒时它已背面朝上。第一次翻面后 P 仍然朝下，第二次尝试时所剩时间太短。'],
 bothmiss:['两边都失败','位置接近，仍然未通过','受到反向双倍推力后，P 把 E 挤出了目标区。原版因字母姿态不合格结束，新版反复分离和复位后超时。','按清单顺序，这是两版在反向双倍推力下都失手的第一局。原版位置误差只有 1.029 毫米，但朝向或正反面的检查未通过。新版最后一次接近 P 已经是第 34.19 秒。'],
 sweep:['远端拨回','把够不到的 J 拨回来','J 被推到工作台边缘。改进策略让夹爪斜着伸到字母后方，先拨近，再重新定位抓取。','原版在超出垂直抓取范围后反复抓空。新版以倾斜的夹爪把 J 向内扫过一段距离，再测它的朝向。可跳到扰动，或拖到 9.26 秒观察两边的分歧。'],
 via:['绕开底座','多走一步，避开另一只手臂','抓起字母后直接转回目标区，两臂会相撞。新版让手腕先经过桌面中央上方的一个中间点。','两边在同一时刻遇到外力，原版在转运途中发生碰撞。失败画面停在碰撞处，改进策略继续播放至任务完成。'],
 drag:['底座旁脱困','给夹爪腾出下落空间','J 紧挨着机械臂底座，夹爪无法垂直合拢。斜着按住笔画，让字母滑回可抓区域。','这一局把双倍推力的 Y 分量反向。新版用接触摩擦将 J 从底座旁移开。夹爪收回后，会重新读取姿态再尝试抓取。'],
 flip:['翻面重抓','识别被撞翻的 J','字母背面朝上时，单纯平移无法拼对。新版调整夹持点，在桌面空处翻转、松开，等它落稳后再抓。','观察 18.48 秒之后的动作。翻转依赖这套仿真的接触和落体特性，不能据此假定实物可以安全地这样处理。'],
 separate:['拆开拥挤','先把相互挤压的字母分开','P 撞进了摆好的字母之间。直接抓会同时压到其他字母，先把 P 滑开，再逐个恢复。','这次动作需要根据 P 的轮廓选接触点，向上滑开后重新评估先抓哪一个。最终四个字母都必须在误差容限内。'],
 jepa_arrange:['拼字','把散乱的字母拼成 JEPA','观察两臂分别选择抓取笔画、转动字母并依次松开。','每个字母必须完成双指夹持和举升，落位后检查位置、朝向和正反面。四个字母都要稳定，位置误差不超过 6 毫米。'],
 jepa_perturb:['受扰复位','重新抓回被推开的字母','仿真器在运动中随机施力。每次重新规划时，策略检查哪些字母还没到位。','这里使用标准推力，另加 5 毫米开局偏移。评分器要求受力物体移动至少 25 毫米，并在扰动后重新累计夹持和举升记录。'],
 marker_insert:['双笔入杯','把两支横放的笔竖直插入杯中','左右臂依次拿起自己的笔。转动手腕，让笔竖直，再放入同一个杯子。','两支笔均须直立并接触杯底。两只手分别承担指定的一支，手臂碰杯会判失败。可切换近景检查放笔过程。'],
 airpods_insert:['耳机入盒','让耳机柄落到槽底','夹住耳机外壳，把耳机转为竖直，沿充电盒的窄槽插入并松开。','这一社区环境测试单只耳机。评分包括耳机柄是否接触槽底、位置和朝向误差，以及夹爪是否避开盒壁。近景聚焦充电盒。'],
 rubiks_turn:['魔方转面','两臂配合，把右层转回 90°','左臂稳住核心，右臂转动唯一可动的一层。两手共同分担初始位置偏差。','这是单层旋转任务。支架固定，魔方中心可以移动。评分会检查双手同时夹持的时长、核心稳定性和最终层间角误差。']
};
const terms={ready:'准备',approach:'接近',lower:'下降',grasp:'夹持',lift:'抬起',transfer:'转运',place:'放置',release:'松开',retract:'收爪',return:'返回',recover:'撤回重试',turn:'转面',align:'对齐',center:'居中',done:'稳定检查',via:'经过中间点',sweep:'斜向拨回',flip:'翻面',drag:'按压滑动'};
const trouble=id=>id==='regression'||id==='bothmiss';
const modeFor=id=>trouble(id)?'miss':data.clips[id].length===2?'stress':'primary';
const failure=r=>({'arm collision':'两臂碰撞','letter pose':'姿态不合格','timeout':'超时'})[r.reason]||r.reason;
const focus={
 sweep:[['侧看拨回',9.26,'close'],['重新抓 J',17.15,'home']],
 via:[['绕开底座',3.05,'home']],drag:[['观察按压',13.89,'top']],
 flip:[['翻面重抓',18.48,'home']],separate:[['分开 P',14.81,'close']],
 regression:[['拨动 P',14.83,'close'],['翻面尝试',28.68,'home']],
 bothmiss:[['再次拨开',26.96,'close']],
 jepa_arrange:[['放最后一块',15.88,'close']],jepa_perturb:[['重新抓取',9.26,'close']],
 marker_insert:[['第一支笔',2.45,'close'],['第二支笔',7.55,'close']],
 airpods_insert:[['插入槽底',3.14,'close']],rubiks_turn:[['双臂转面',1.68,'close']]
};
const canvas=$('canvas'),stage=canvas.parentElement;
const mobile=()=>window.matchMedia('(max-width:800px)').matches;
const state={mode:'stress',id:'sweep',t:0,end:0,playing:false,view:'home',yaw:0,pitch:0,zoom:1};
let engine,lib,data,rigs=[],panels=[],lastTime=0,af=0;
const playIcon='<svg viewBox="0 0 24 24"><path d="M7 4L20 12L7 20Z" fill="currentColor"/></svg>';
const pauseIcon='<svg viewBox="0 0 24 24"><path d="M8 5V19M16 5V19" style="stroke-width:4"/></svg>';
function play(toggle){
 state.playing=toggle;
 if(toggle&&state.t>=state.end-.0001)state.t=0;
 $('play').innerHTML=toggle?pauseIcon:playIcon;
 $('play').setAttribute('aria-label',toggle?'暂停':'播放');
 lastTime=performance.now();queue();
}
function tick(ms){
 af=0;
 if(state.playing){
  const dt=Math.max(0,ms-lastTime)/1000;lastTime=ms;
  state.t=Math.min(state.end,state.t+dt*Number($('speed').value));
  if(state.t>=state.end)play(false);
 }
 paint();
 if(state.playing)queue();
}
function queue(){if(!af)af=requestAnimationFrame(tick)}
function setView(k){
 state.view=k;state.zoom=1;state.pitch=0;state.yaw=0;
 document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===k)));
 queue();
}
function label(r,t){
 let s=r.score, k=t*500;
 if(t>=s.seconds-.001)return s.passed?['通过 · '+s.seconds.toFixed(2)+' s','access']:[failure(s)+' · '+s.seconds.toFixed(2)+' s','fail'];
 if(k>=s.push_step&&k<s.push_step+250)return ['外力扰动','fail'];
 const ph=r.phases.findLast(v=>v[0]<=k)||r.phases[0];
 let suffix='';
 if(r.task.startsWith('jepa')&&ph[2]>=0&&ph[1]!=='done')suffix=' · '+'JEPA'[ph[2]];
 return [(terms[ph[1]]||ph[1])+suffix,['via','sweep','drag','flip'].includes(ph[1])?'access':''];
}
function paint(){
 if(!rigs.length)return;
 let w=canvas.width,h=canvas.height,vertical=mobile(),n=rigs.length;
 const cw=Math.floor(w/(vertical?1:n)),ch=Math.floor(h/(vertical?n:1));
 engine.setScissorTest(true);
 rigs.forEach((rig,i)=>{
  const rec=rig.rec;
  const x=vertical?0:i*cw,y=vertical?(n-i-1)*ch:0;
  const t=Math.min(state.t,rec.score.seconds);
  setTime(rig,t,data.rate,data.scale);
  let a=view(rec,cw/ch,state.view);
  if(state.id==='sweep'&&state.view==='close')
   a={target:[-.113,-.207,.058],yaw:-1.33,pitch:.50,span:Math.max(.41,.563*ch/cw)};
  if((state.id==='flip'||state.id==='regression')&&state.view==='home')
   a={target:[-.034,-.052,.14],yaw:.31,pitch:.702,span:Math.max(.86,1.01*ch/cw)};
  if(trouble(state.id)&&state.view==='close')
   a={target:[-.037,-.07,.047],yaw:.035,pitch:.657,span:Math.max(.362,.47*ch/cw)};
  if(state.id==='sweep'&&state.view==='home')a={...a,span:Math.max(a.span,.958),yaw:-.19,pitch:1.028};
  a.yaw+=state.yaw; a.pitch=cl(a.pitch+state.pitch,.16,Math.PI/2-.001); a.span*=state.zoom;
  camera(rig,cw/ch,a);
  engine.setViewport(x,y,cw,ch);
  engine.setScissor(x,y,cw,ch);
  engine.clear(true,true,true);engine.render(rig.scene,rig.camera);
  let [description,kind]=label(rec,t);
  panels[i].textContent=description;
  panels[i].className='tag '+kind;
 });
 engine.setScissorTest(false);
 $('time').innerHTML='<b>'+state.t.toFixed(2)+'</b> / '+state.end.toFixed(2)+' s';
 $('bar').value=Math.round(state.t/state.end*1000);
 $('bar').style.setProperty('--at',100*state.t/state.end+'%');
 $('bar').setAttribute('aria-valuetext',state.t.toFixed(2)+' 秒');
}
function resize(){
 if(!engine)return;
 const dpr=Math.min(1.7,devicePixelRatio);
 const w=2*Math.max(1,Math.round(stage.clientWidth*dpr/2));
 const h=2*Math.max(1,Math.round(stage.clientHeight*dpr/2));
 if(canvas.width!==w||canvas.height!==h)engine.setSize(w,h,false);
 queue();
}
function marker(at,css){
 const x=document.createElement('i');
 x.className='mark '+css;x.style.left=(at/state.end*100)+'%';
 $('bar').parentElement.append(x);
}
function select(id,time=0){
 const meta=choices[id]; const rows=data.clips[id]; const pair=rows.length===2;
 state.id=id;state.mode=modeFor(id);state.t=time;
 state.end=Math.max(...rows.map(x=>x.score.seconds));play(false);setView('home');
 rigs.forEach(disposeRig);
 rigs=rows.map(r=>makeRig(r,lib));
 $('title').textContent=meta[1];$('description').textContent=meta[2];$('note').textContent=meta[3];
 for(const m of ['stress','primary','miss'])$(m).setAttribute('aria-pressed',String(m===state.mode));
 $('clips').replaceChildren();
 Object.entries(choices).filter(([k])=>modeFor(k)===state.mode).forEach(([k,t],idx)=>{
  let b=document.createElement('button');
  b.innerHTML='<span>0'+(idx+1)+'</span>'+t[0];b.setAttribute('aria-pressed',String(id===k));
  b.addEventListener('click',()=>{select(k);play(true)});$('clips').append(b);
 });
 stage.classList.toggle('pair',pair);
 $('overlay').className='layer'+(pair?' split':'');$('overlay').replaceChildren();
 panels=rows.map((r,i)=>{
  const p=document.createElement('div');let our=!pair||i===1;
  p.className='panel';
  p.innerHTML='<div class="id '+(our?'ours':'')+'"><i></i><b>'+(our?'改进策略':'Copula 原版')+'</b><span class="mono">'+(our?'4,897 B':'5,081 B')+'</span></div><div class="tag"></div>';
  $('overlay').append(p);return p.querySelector('.tag');
 });
 const r=rows.at(-1),s=r.score;
 $('metric').textContent=(s.push_mm??s.max_error_mm).toFixed(2)+' mm';
 $('metricLabel').textContent=s.push_mm?'受推后位移':'最终最大误差';
 $('outcome').textContent=s.seconds.toFixed(2)+' s';$('outcomeLabel').textContent=!s.passed?'新版超时':pair?'新版完成用时':'完成用时';
 $('seed').textContent=(pair?(trouble(id)?'留出样本':'开发样本')+' · 双倍推力'+(r.reverse?'，Y 方向反转':'，原方向'):'正式测评 · 开局偏移 5 mm · 首个样本')+' · 种子 '+s.seed;
 $('jump').hidden=s.push_step===undefined;
 document.querySelectorAll('.mark').forEach(x=>x.remove());
 if(s.push_step)marker(s.push_step/500,'');
 r.phases.forEach(([k,ph])=>{if(['sweep','drag','flip','via'].includes(ph))marker(k/500,'action')});
 const line=(...items)=>'<tr>'+items.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
 $('scores').innerHTML='<thead><tr><th>策略</th><th>结果</th><th>用时</th><th>最大误差</th></tr></thead><tbody>'+
 rows.map(({score:x},i)=>line(pair&&!i?'Copula 原版':'改进策略',x.passed?'通过':failure(x),x.seconds.toFixed(2)+' s',x.max_error_mm!==undefined?x.max_error_mm.toFixed(3)+' mm':'—')).join('')+'</tbody>';
 $('moments').replaceChildren();
 const jumps=focus[id].slice();
 if(s.push_step)jumps.unshift(['扰动前',Math.max(0,s.push_step/500-.50),'home']);
 jumps.push(['看结局',state.end,'home']);
 for(const [title,at,kind] of jumps){
  const b=document.createElement('button');
  b.innerHTML=title+'<span class="mono">'+at.toFixed(2)+' s</span>';
  b.onclick=()=>{
   setView(kind);seek(at);play(at<state.end);
   if($('player').getBoundingClientRect().top<0)$('player').scrollIntoView({block:'center'});
  };
  $('moments').append(b);
 }
 $('digest').textContent='策略文件 SHA-256  '+data.sha256;
 resize();paint();
}
function seek(t){
 state.t=cl(t,0,state.end);lastTime=performance.now();queue();
}
$('play').onclick=()=>play(!state.playing);
$('reset').onclick=()=>{seek(0);play(true)};
$('stress').onclick=()=>{if(state.mode!=='stress')select('sweep',4.2)};
$('miss').onclick=()=>{if(state.mode!=='miss')select('regression',9.05)};
$('primary').onclick=()=>{if(state.mode!=='primary')select('jepa_arrange')};
$('jump').onclick=()=>{seek(rigs.at(-1).rec.score.push_step/500-.52);play(true)};
$('bar').oninput=()=>{play(false);seek(Number($('bar').value)/1000*state.end)};
$('screen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await $('player').requestFullscreen()}catch{$('screen').hidden=true}};
if(!document.fullscreenEnabled)$('screen').hidden=true;
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>setView(b.dataset.view));
document.addEventListener('keydown',e=>{
 if(!rigs.length||/INPUT|BUTTON|SELECT|SUMMARY|A/.test(e.target.tagName))return;
 if(e.code==='Space'){e.preventDefault();play(!state.playing)}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();play(false);seek(state.t+(e.key==='ArrowRight'?1:-1))}
});
let drag=null;
canvas.onpointerdown=e=>{
 canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,state.yaw,state.pitch];
};
canvas.onpointermove=e=>{
 if(drag){state.yaw=drag[2]-(e.clientX-drag[0])*.008;state.pitch=cl(drag[3]+(e.clientY-drag[1])*.007,-1.5,1.45);queue()}
};
canvas.onlostpointercapture=canvas.onpointerup=canvas.onpointercancel=()=>drag=null;
canvas.onwheel=e=>{e.preventDefault();state.zoom=cl(state.zoom*Math.exp(e.deltaY*.0012),.36,2.25);queue()};
document.addEventListener('visibilitychange',()=>{if(document.hidden)play(false)});
function totals(r){
 if(!r)return;
 if(r.policy_sha256!==data.sha256)throw Error('results do not match');
 const fraction=v=>v.passed+' / '+v.n;
 function table(id,head,rows){
  $(id).innerHTML='<thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+
   rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody>';
 }
 table('primaryRows',['改进策略','常规','开局偏移 5 mm'],
  Object.entries(r.primary).map(([k,v])=>[choices[k][0],fraction(v.stock),fraction(v.shift5)]));
 $('primaryText').textContent='同一任务两列使用相同的随机开局。控制器在生成测试清单前已冻结。十项通过率中最低的单侧置信下限为 '+(r.primary_min_lower*100).toFixed(2)+'%（Bonferroni 校正，整体置信度至少 95%）。';
 const a=r.stress.double,b=r.stress.double_reverse;
 table('stressRows',['方向','Copula 原版','改进策略','仅新版通过','仅原版通过'],
  [a,b].map((v,i)=>[i?'反转 Y':'原方向',fraction(v.original),fraction(v.release),v.only_release,v.only_original]));
 $('stressText').textContent='仅测试 JEPA 受扰复位，两种方向共用另外 '+a.original.n+' 个开局。两版均失败的局数分别为 '+a.neither+' 和 '+b.neither+'。这个加难实验与五项常规、偏移成绩分开统计。';
 $('experiment').hidden=false;
}
function downloads(){
 if(!data.bundle)return;
 const zip=Uint8Array.from(atob(data.bundle),s=>s.charCodeAt(0));
 $('bundle').href=URL.createObjectURL(new Blob([zip],{type:'application/zip'}));
 $('bundle').textContent='复测包 · '+(zip.length/1e6).toFixed(2)+' MB ↓';
 $('source').href=URL.createObjectURL(new Blob([data.policy],{type:'text/plain;charset=utf-8'}));
 $('source').textContent='策略源码 · '+data.policy_bytes.toLocaleString('en-US')+' B ↓';
 $('downloads').hidden=false;
}
async function boot(){
 data=await unpack($('data').textContent.trim());
 downloads();totals(data.summary);
 engine=makeRenderer(canvas);
 lib=library(data.meshes);
 const id=location.hash.slice(1);
 if(Object.hasOwn(choices,id))select(id,trouble(id)?9.05:0);
 else select('sweep',4.12);
 $('loading').hidden=true;
 new ResizeObserver(resize).observe(stage);
 document.body.dataset.ready='yes';
}
boot().catch(e=>{
 console.error(e);
 $('loading').textContent='无法启动 3D 回放。请用支持 WebGL 2 的新版浏览器打开，或播放随附的 MP4。';
});
