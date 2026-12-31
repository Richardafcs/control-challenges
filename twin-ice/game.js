'use strict';
(() => {
const $=id=>document.getElementById(id);
const rink=$('rink'),A=Art,I=Ice;
const clamp=I.clamp,rad=I.rad;
const directions=['A','B'],reasons={rock:'撞上冰礁',end:'撞到端线',side:'碰边违规',bank:'少一次反弹',miss:'未进圈'};
const stats=/*DATA*/null;
const rescueCase=stats.adaptive[1].firstFailure;
let level=1,seed=235,world,b,phase,trial,first,cmds,sel,visited,result,busy=false,demo=false,serial=0,rescue=null,drag=false;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const text=(id,str)=>{$(id).textContent=str};
const dirText=a=>Math.abs(a)<.05?'水平':(a<0?'上偏 ':'下偏 ')+Math.abs(a).toFixed(1)+'°';
const spot=i=>first.seen[i];
const localIce=i=>Coach.measure(b,first.action,spot(i));
const command=()=>phase==='test'?trial:cmds[sel];
function normAim(p,q) {
  return {a:clamp(Math.atan2(q.y-p.y,q.x-p.x)/rad,-76,76),d:clamp(I.dist(p,q),0,b.limit)};
}
function initialAim(p) {
  const q={...b.goal};
  if(b.banks)q.y=2*(b.rocks[0].y>212?b.R:b.H-b.R)-q.y;
  return normAim(p,q);
}
function setup(next=level,number=seed,asDemo=false) {
  ++serial; level=next;seed=number;busy=false;drag=false;demo=asDemo;
  if(level===4)world=I.make(rescueCase[1],rescueCase[0],rescueCase[2]);
  else world=I.make(seed,level);
  b=world.board;
  phase='test';result=null;first=null;cmds=null;sel=0;visited=false;rescue=null;
  trial={a:0,d:220};
  if(level===4&&!asDemo) {
    $('aid').checked=true;rescue=I.play(world,Coach);
    first=rescue.first;cmds=rescue.actions.map(v=>({...v}));trial={...first.action};
    phase='aim';sel=1;visited=true;
  }
  $('surface').innerHTML=A.board(b);
  document.querySelectorAll('[data-level]').forEach(btn=>btn.setAttribute('aria-pressed',+btn.dataset.level===level));
  text('objective',level===4?'接手 B 壶 · 进圈半径 43 cm':
     ['','两壶中心都停在蓝圈内 · 半径 56 cm','两壶都要避开冰礁 · 半径 43 cm','终推各借黄边反弹一次 · 半径 36 cm'][level]);
  text('seed',level===4?'失手  1 / 3,000':'# '+String(seed).padStart(4,'0'));
  $('new').hidden=level===4;
  $('announce').hidden=true;
  render();
}
function newSeed() {
  const pick=crypto.getRandomValues(new Uint32Array(1))[0]%10000;
  setup(level,pick===seed?(seed+1)%10000:pick);
}
function statusTitle() {
  if(phase==='test')return ['','先试一推','先选绕行方向','先找到反弹路线'][b.stage];
  return rescue?'救回这 1.34 厘米':'瞄准 '+directions[sel]+' 壶';
}
function guidance() {
  if(phase==='test')return ['',
    '两块冰面滑度不同，推杆也有偏角。先用同一推，看看两只壶会停在哪儿。',
    '试推后不会回到起点。选好绕行的一侧，给最后一推留出空间。',
    '先避开冰礁，试推不能碰边。最后再让两壶各从上沿或下沿反弹一次。'][b.stage];
  if(rescue)return 'A 已锁定。红叉是 B 上次的落点。修正这一推，试试能否拿到最高的 88 分。';
  if(!$('aid').checked)return '预测线已关。白圈表示按标准冰面出手的落点，注意补偿滑距和偏角。';
  return b.banks?'彩色虚线要碰一次黄边，再落进靶圈。调好两只壶后同时出手。':
    '调整角度和滑距，让彩色虚线落进靶圈。两只壶会同时出手。';
}
function render() {
  const aim=phase==='aim',done=phase==='done';
  $('panel').dataset.phase=phase;
  rink.classList.toggle('locked',done||busy);
  rink.classList.toggle('aiming',phase!=='test');
  const step=done?2:aim?1:0;
  document.querySelectorAll('[data-step]').forEach((v,i)=>{
    v.classList.toggle('active',step===i);v.classList.toggle('done',step>i);
  });
  $('controls').hidden=done;$('outcome').hidden=!done;$('replay').hidden=!done;
  $('twins').hidden=!aim;$('aidWrap').hidden=!aim;
  $('go').disabled=busy;
  $('demo').disabled=busy;
  document.querySelectorAll('#controls input,#controls button').forEach(el=>el.disabled=busy);
  $('blue').disabled=busy||!!rescue;
  $('panel').style.setProperty('--accent',!aim?'var(--blue)':sel?'var(--b)':'var(--a)');
  if(!done){
    text('heading',statusTitle());text('guide',guidance());
    if(aim) {
      ['blue','orange'].forEach((id,i)=>{
        const t=localIce(i),val=trial.d<12?'未测得':('×'+t.gain.toFixed(2));
        $(id).setAttribute('aria-pressed',sel===i);
        $(id).querySelector('span').innerHTML=(rescue&&!i?'已锁定':val)+'<small>'+
          (rescue&&!i?'已进圈':trial.d<12?'按标准冰面':dirText(t.yaw))+'</small>';
      });
    }
    $('length').max=aim?b.limit:b.probeLimit;
    $('go').querySelector('span').textContent=busy?(demo?'机器人试打中':'滑行中…'):
      !aim?'同步试推':rescue?'提交修正':!visited?'接着调 B 壶':'双壶出手';
    text('dragTip',aim?'在冰面上拖动微调，或用滑杆':'拖动冰面瞄准，或直接试推');
    text('note',rescue?'红叉是上次的失误，彩色圆点是按试推读数估计的落点。':
      !aim?'试推只有一次。两只壶将从各自的停点继续，互不碰撞。':
      '滑距倍数和偏角来自试推估计。测量精度为 8 cm，预测会有误差。');
    tune();
  }else {
    fillResult();draw();
    $('go').querySelector('span').textContent=demo?(level===4?'接手 B 壶':'我来试试'):
      !result.win?(level===4?'再救一次':'重试本局'):rescue&&result.score<88?'再挑战 88 分':level<=2?'进入下一关':level===3?'挑战救场局':'再玩一局';
    text('dragTip',first.failed?'试推碰撞，本局提前结束':'实线是最终轨迹，虚线是试推轨迹');
    text('note',demo?'演示使用和你相同的试推预算，机器人只读取按 8 cm 取整的停点。':
      '只有两壶都合格才得分。偏得更远的那只壶决定最终分数。');
  }
}
function fillResult() {
 const title=demo?(result.win?'机器人过关':'机器人失手了'):result.win?(rescue?'救场成功！':'双壶入圈！'):first.failed?'试推碰撞':'这次没过关';
 const rows=first.failed?first.paths:result.paths;
 const caption=first.failed?'试着缩短第一推，或换个方向。':
   rescue&&result.score===88?'A 壶已锁定，你拿到了这局的最高分！':
   rescue&&result.win?'救回来了。再试一次，看看能不能拿到 88 分。':
   result.win?'最远的壶心偏差 '+result.worst.toFixed(2)+' cm。':
   level===4&&demo?'B 壶超出蓝圈 1.34 cm，轮到你来救场。':
   result.reason==='rock'?'冰礁会挡住路线。第一推可以用来绕开它。':
   result.reason==='bank'?'终推需要恰好一次反弹。':
   result.reason==='miss'?'试推太短会放大测量误差，也可以试着调整出手角度。':'试着减小滑距，避开场地边缘。';
 $('outcome').innerHTML=`<div><h2>${title}</h2><p>${caption}</p></div><div class="points">${result.score}<small>分</small></div>
 <section>${rows.map((r,i)=>{
    const reason=first.failed?r.hit:r.reason;
    const val=first.failed?'试推':r.hit?'终推':'偏差 '+r.error.toFixed(2)+' cm';
    return `<div class="stat"><b class="${i?'b':'a'}">${directions[i]}</b>${val}<em class="${reason?'negative':''}">${reasons[reason]||(first.failed?'安全':'进圈')}</em></div>`;
 }).join('')}</section>`;
}
function tune() {
  const c=command();
  $('angle').value=c.a;$('length').value=c.d;
  for(const el of [$('angle'),$('length')])el.style.setProperty('--fill',(el.value-el.min)/(el.max-el.min)*100+'%');
  text('av',Math.abs(c.a)<.05?'0°':dirText(c.a));
  $('dv').innerHTML=Math.round(c.d)+' <small>cm</small>';
  $('angle').setAttribute('aria-valuetext',dirText(c.a));
  $('length').setAttribute('aria-valuetext',Math.round(c.d)+' 厘米');
  draw();
}
function draw() {
  let paths='',stones='';
  if(phase==='test'){
    paths=A.first(b,trial);stones=A.stone(b.start,2,-20,true);
    text('hint','试推上限 260 cm · 途中不能碰边或撞礁');
  } else {
    const aiming=phase==='aim';
    const live=aiming?first.seen:(first.failed?first.paths:result.paths).map(p=>p.stop);
    first.paths.forEach((p,i)=>{
      const trace=aiming?{points:[b.start,live[i]]}:p;
      paths+=A.trail(trace,i,3.5,.71,'5 7');
    });
    if(aiming) {
      const aid=$('aid').checked;
      for(const i of [1-sel,sel]){
        const p=spot(i),c=cmds[i],ice=aid?localIce(i):{gain:1,yaw:0};
        const pred=I.move(b,{x:p.x,y:clamp(p.y,b.R,b.H-b.R)},c,ice,b.banks);
        const active=i===sel,col=aid?A.colors[i]:'#405d76';
        const issue=pred.hit||(pred.banks!==b.banks?'bank':null);
        paths+=`<g opacity="${active?1:.4}">`;
        if(aid)paths+=A.trail(pred,i,active?4:3,.95,'11 8');
        else paths+=`<polyline points="${pred.points.map(v=>v.x+','+v.y).join(' ')}" stroke="#405d76" stroke-width="3.5" fill="none" stroke-dasharray="9 7"/>`;
        paths+=pred.hit?A.cross(pred.stop,'#bf2544'):A.mark(pred.stop,col,active?1:.8);
        paths+='</g>';
        if(active) {
          const cm=I.dist(pred.stop,b.goal);
          text('hint',!aid?'标准冰面预估':issue?'预计'+reasons[issue]:'预计偏差 '+cm.toFixed(1)+' cm');
          const u={x:p.x+54*Math.cos(c.a*rad),y:p.y+54*Math.sin(c.a*rad)};
          paths+=A.line(p,u,'#16334c',3.4)+A.circle(u,4,'white','stroke="#16334c" stroke-width="2"');
        }
      }
      if(rescue)paths+=A.cross(rescue.result.paths[1].stop,'#c02a50');
    }else {
      result.paths.forEach((p,i)=>{
        paths+=A.trail(p,i,4.5,.91)+A.circle(p.points[0],7,'white',`stroke="${A.colors[i]}" stroke-width="3"`);
      });
    }
    stones+=A.pair(live,[1-sel,sel]);
  }
  $('paths').innerHTML=paths;$('stones').innerHTML=stones;
}
function frames(id,duration,fn) {
  return new Promise(resolve=>{
    let start;
    function animate(t) {
      if(id!==serial)return resolve(false);
      if(start===undefined)start=t;
      const f=reduced.matches?1:Math.min(1,(t-start)/duration);
      fn(f);
      if(f===1)resolve(true);else requestAnimationFrame(animate);
    }
    requestAnimationFrame(animate);
  });
}
function slide(id,paths,actions,final) {
  // Time of a full stroke under constant dry friction is proportional to gain*sqrt(d).
  // Use incident speed up to a collision, then hold the marker at impact.
  const clocks=world.twins.map((ice,i)=>{
    const c=actions[i];
    const d=ice.gain*c.d,ratio=d===0?1:Math.min(1,paths[i].travel/d);
    const T=Math.sqrt(c.d)*ice.gain*55;
    return {d,T,stop:T*(1-Math.sqrt(Math.max(0,1-ratio)))};
  });
  const dur=Math.max(250,...clocks.map(v=>v.stop));
  const base=final?first.paths.map((p,i)=>A.trail(p,i,3.5,.75,'5 7')).join(''):'';
  return frames(id,dur,f=>{
    let ink=base,stones='';
    paths.forEach((path,i)=>{
      const clock=clocks[i],t=clock.T?Math.min(1,f*dur/clock.T):1;
      const s=f>=1?path.travel:Math.min(path.travel,clock.d*(2*t-t*t));
      const pos=I.byLength(path,s);
      const pts=[path.points[0]];
      if(path.banks&&s>=I.dist(path.points[0],path.points[1]))pts.push(path.points[1]);
      pts.push(pos);
      ink+=A.trail({points:pts},i,4,.86,final?'':'6 7');
      stones+=A.stone(pos,i,(i?1:-1)*(s*.45+25));
    });
    $('paths').innerHTML=ink;$('stones').innerHTML=stones;
  });
}
function banner(str=''){$('announce').hidden=!str;text('announce',str)}
async function probe() {
  const id=++serial;busy=true;drag=false;render();
  first=I.probe(world,trial);
  banner('同一推 · 两块冰面');
  if(!await slide(id,first.paths,[trial,trial],false))return;
  banner();busy=false;
  if(first.failed){result=I.finish(world,first,null);phase='done'}
  else{phase='aim';sel=0;visited=false;cmds=first.seen.map(initialAim)}
  render();
}
async function shoot() {
  const id=++serial;busy=true;drag=false;render();
  result=I.finish(world,first,cmds);
  banner(rescue?'救场挑战':'双壶出手');
  if(!await slide(id,result.paths,cmds,true))return;
  busy=false;phase='done';banner();render();
}
async function autoplay(isReplay=false) {
  const savedTrial=trial,savedCmds=cmds,wasBot=demo,wasRescue=rescue;
  setup(level,seed,true);
  const id=serial;busy=true;
  if(isReplay)demo=wasBot;
  trial=isReplay?savedTrial:Coach.probe(b);
  render();banner(isReplay?'回放 · 同步试推':'机器人 · 同步试推');
  if(!await frames(id,480,()=>{}))return;
  first=I.probe(world,trial);
  if(!await slide(id,first.paths,[trial,trial],false))return;
  if(!first.failed){
    phase='aim';visited=true;cmds=isReplay?savedCmds:Coach.shoot(b,trial,first.seen);
    if(isReplay&&wasRescue){rescue=wasRescue;sel=1}
    render();banner(isReplay?'回放 · 双壶出手':'按试推落点计算角度与滑距');
    if(!await frames(id,1140,()=>{}))return;
    result=I.finish(world,first,cmds);
    banner('双壶出手');
    if(!await slide(id,result.paths,cmds,true))return;
  }else result=I.finish(world,first,null);
  busy=false;phase='done';banner();render();
}
function choose(i) {
  if(busy||phase!=='aim'||(rescue&&i===0))return;
  sel=i;if(i===1)visited=true;render();
}
$('go').onclick=()=>{
  if(busy)return;
  if(phase==='test')return probe();
  if(phase==='aim')return visited?shoot():choose(1);
  if(demo||!result.win||rescue&&result.score<88)return setup();
  if(level<4)return setup(level+1);
  setup(1);
};
$('retry').onclick=()=>setup();
$('new').onclick=newSeed;
$('demo').onclick=()=>autoplay();
$('replay').onclick=()=>autoplay(true);
$('blue').onclick=()=>choose(0);$('orange').onclick=()=>choose(1);
$('aid').onchange=()=>render();
document.querySelectorAll('[data-level]').forEach(el=>el.onclick=()=>setup(+el.dataset.level));
function change(field,value) {
  if(busy||phase==='done')return;
  command()[field]=field==='a'?clamp(Math.round(value*10)/10,-76,76):
       clamp(Math.round(value),0,phase==='test'?b.probeLimit:b.limit);
  tune();
}
$('angle').oninput=e=>change('a',+e.target.value);
$('length').oninput=e=>change('d',+e.target.value);
document.querySelectorAll('[data-adjust]').forEach(el=>el.onclick=()=>{
  const [k,op]=el.dataset.adjust;
  change(k,command()[k]+(k==='a'?.5:1)*(op==='+'?1:-1));
});
function aimAt(e) {
  if(!drag||busy||phase==='done')return;
  const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(rink.getScreenCTM().inverse());
  const p=phase==='test'?b.start:spot(sel);
  const cursor=phase==='test'?pt:{
    x:drag.q.x+pt.x-drag.start.x,y:drag.q.y+(pt.y-drag.start.y)*drag.sign
  };
  const c=normAim(p,cursor);
  if(c.d<6)return;
  const dest=command();
  dest.a=Math.round(c.a*10)/10;
  dest.d=Math.min(phase==='test'?b.probeLimit:b.limit,Math.round(c.d));
  tune();
}
rink.addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0||busy||phase==='done')return;
  drag={};rink.setPointerCapture(e.pointerId);
  if(phase==='test')return aimAt(e);
  // Relative aiming avoids a jump when grabbing a marker on a non-standard ice sheet.
  const p=spot(sel),c=cmds[sel],ice=$('aid').checked?localIce(sel):{gain:1,yaw:0};
  drag.start=new DOMPoint(e.clientX,e.clientY).matrixTransform(rink.getScreenCTM().inverse());
  drag.q={x:p.x+c.d*Math.cos(c.a*rad),y:p.y+c.d*Math.sin(c.a*rad)};
  drag.sign=I.move(b,p,c,ice,b.banks).banks?-1:1;
});
rink.addEventListener('pointermove',e=>{if(e.isPrimary)aimAt(e)});
for(const type of ['pointerup','pointercancel','lostpointercapture'])rink.addEventListener(type,e=>{if(e.isPrimary)drag=false});
function modal(lab) {
 text('mtitle',lab?'机器人试打记录':'怎么玩');
 if(lab) {
  const rows=Object.entries(stats).map(([k,v],i)=>
   `<tr><td>${['固定猜冰况','只推 50 cm','水平推满','选方向再推'][i]}</td>${v.map(t=>'<td>'+t.wins+'</td>').join('')}<td>${v.reduce((a,t)=>a+t.wins,0)}</td></tr>`).join('');
  $('copy').innerHTML=`<p>每关各取 1,000 局，四种策略使用相同的 3,000 组随机局面。下表只统计<b>双壶都成功</b>的局数。</p>
  <table><thead><tr><th>策略</th><th>开阔</th><th>绕礁</th><th>反弹</th><th>合计</th></tr></thead><tbody>${rows}</tbody></table>
  <p>机器人用试推的方向和停点反推滑距倍数、推杆偏角。它在第二关先斜着推，同时测量和绕障，再分别计算两只壶的第二推。</p>
  <p><strong>唯一的失手</strong> 出在第二关。B 壶预计偏差 33.08 cm，实际偏差 44.34 cm，比进圈线多了 1.34 cm。你可以接手 B 壶。A 壶的偏差固定为 12.47 cm，所以这局最高能拿 88 分。</p>
  <p>这是本地二维仿真。程序没有读取冰况真值，没有使用示范数据，统计也不包含重试。</p>`;
 } else {
  $('copy').innerHTML=`<p><b>01　同步试推</b><br>蓝壶和橙壶处在两块叠放显示的冰面上，彼此不会碰撞。冰面的滑度不同，推杆各有偏角。第一推共用同一个角度和标准滑距，停下后不复位。</p>
  <p><b>02　分开瞄准</b><br>点 A、B 分别调角度和滑距。也可以在冰面上按住拖动微调。向右为 0°，点角度的 − 往上调，+ 往下调。滑距是标准冰面上的距离，实际会乘上各自的倍数。黑短线表示出手方向，彩色虚线表示预计轨迹。</p>
  <p><b>03　同时出手</b><br>预测只靠试推停点估算，读数按 8 cm 取整。让两只壶的中心都停在蓝色外圈或以内。碰到冰礁或越界就输。第三关终推时每只壶必须在黄边反弹一次。</p>
  <p><strong>怎样得高分</strong>　两只壶都合格才有分。以偏差较大的那只为准，压线 60 分，两只都在正中是 100 分。可以重来练习，也可以让机器人试打当前局面。</p>`;
 }
 text('okay',lab?'接手救场局':'开始玩');
 $('okay').onclick=()=>{$('modal').close();if(lab)setup(4)};
 $('modal').showModal();
}
$('help').onclick=()=>modal(false);
$('lab').onclick=()=>modal(true);
$('close').onclick=()=>$('modal').close();
$('modal').onclick=e=>{if(e.target===$('modal')){
  const r=e.target.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close();
}};
$('art').innerHTML=A.defs;
setup();
})();
