'use strict';
const Art = (() => {
 const colors=['#007eaf','#df512f'],light=['#16c8ed','#ff7846'];
 const pt=p=>p.x+','+p.y;
 const group=(p,content)=>`<g transform="translate(${p.x} ${p.y})">${content}</g>`;
 const circle=(p,r,fill,opts='')=>`<circle cx="${p.x}" cy="${p.y}" r="${r}" fill="${fill}" ${opts}/>`;
 const line=(a,b,color,width=2,dash='')=>`<path d="M${pt(a)}L${pt(b)}" fill="none" stroke="${color}" stroke-width="${width}" stroke-dasharray="${dash||'none'}" stroke-linecap="round"/>`;
 const dot=(r,fill,opts)=>circle({x:0,y:0},r,fill,opts);
 const text=(x,y,str,size,fill,bold=700)=>`<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${bold}" text-anchor="middle">${str}</text>`;
 const defs=`
 <linearGradient id="steel" x2="0" y2="1">
  <stop stop-color="#b4d5e1"/><stop offset=".45" stop-color="#e0f5f8"/><stop offset="1" stop-color="#8fbcce"/>
 </linearGradient>
 <linearGradient id="rail" x2=".1" y2="1">
   <stop stop-color="#30566f"/><stop offset="1" stop-color="#6288a1"/>
 </linearGradient>
 <linearGradient id="ice" x1=".22" y1="0" x2=".65" y2="1">
  <stop stop-color="#bfe2f1"/><stop offset=".32" stop-color="#e0f6fa"/><stop offset=".68" stop-color="#d2eef5"/><stop offset="1" stop-color="#acd5e8"/>
 </linearGradient>
 <linearGradient id="rim" x2="0" y2="1">
  <stop stop-color="#4e7688" stop-opacity=".36"/><stop offset=".06" stop-color="#7fbed6" stop-opacity="0"/>
  <stop offset=".92" stop-color="#c6f7ff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".45"/>
 </linearGradient>
 <radialGradient id="cone" cx=".04" cy=".5" r="1">
  <stop stop-color="#177fa7" stop-opacity=".27"/><stop offset="1" stop-color="#318fc0" stop-opacity=".06"/>
 </radialGradient>
 <radialGradient id="puck" cx=".4" cy=".28" r=".72">
   <stop stop-color="white"/><stop offset=".6" stop-color="#f6fbfd"/><stop offset=".9" stop-color="#9fbccd"/><stop offset="1" stop-color="#143b56"/>
 </radialGradient>
 <linearGradient id="duo" x1=".5" y1="0" x2=".5" y2="1"><stop stop-color="#00b8ed"/><stop offset=".5" stop-color="#0670a7"/><stop offset=".5" stop-color="#fa7943"/><stop offset="1" stop-color="#ffac6f"/></linearGradient>
 <pattern id="grid" x="0" y="12" width="50" height="50" patternUnits="userSpaceOnUse">
  <path d="M0 0H50V50" stroke="#498bb2" stroke-opacity=".13" fill="none" stroke-width="1"/>
  <circle cx="0" cy="0" r="2" fill="#5c9dc4" opacity=".26"/>
 </pattern>
 <pattern id="pad" width="32" height="18" patternUnits="userSpaceOnUse">
  <path d="M0 0h28l-6 18H-6Z" fill="#f8ce5a"/>
 </pattern>
 <clipPath id="sheet"><rect width="1000" height="424" rx="14"/></clipPath>
 <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>`;

 function fixed() {
  let seed=1709;
  const rand=()=>((seed=(seed*16807)%2147483647)/2147483647);
  let scratches='';
  for(let i=0;i<570;i++){
    const x=rand()*1000|0,y=rand()*424|0,dx=Math.round((rand()-.5)*200),dy=Math.round((rand()-.5)*87);
    scratches+=`M${x} ${y}q${dx*.5} ${dy*.6} ${dx} ${dy}`;
  }
  let ruler='',bolts='';
  for(let i=0;i<99;i++) {
    const x=10+i*10,l=x%100===0?14:x%50===0?9:5;
    ruler+=`M${x} 3v${l}M${x} 421v-${l}`;
  }
  for(let i=0;i<=9;i++) {
    for(const y of [-10,434])bolts+=group({x:50+100*i,y},dot(3.3,'#476c83')+dot(1.6,'#d4f3fa'));
    if(i>0)bolts+=text(i*100,32,i+' m',11,'#53869e',500);
  }
  let badge='';
  for(let i=0;i<6;i++)badge+=`<path d="M0-8V-41M-10-34 0-24 10-34" stroke="#6aabc4" stroke-width="5" fill="none" transform="rotate(${i*60})"/>`;
  return `
    <rect x="-22" y="-16" width="1044" height="462" rx="35" fill="#071d31"/>
    <rect x="-21" y="-21" width="1042" height="464" rx="33" fill="url(#rail)" stroke="#071f33" stroke-width="2"/>
    <rect x="-18" y="-18" width="1036" height="459" rx="30" fill="url(#steel)" stroke="#daedf5" stroke-width="2"/>
    <rect x="-5" y="-5" width="1010" height="434" rx="18" fill="#3c7089"/>
    <g clip-path="url(#sheet)">
     <rect width="1000" height="424" fill="url(#ice)"/>
     <path opacity=".18" fill="#fff" d="M50 424 333 0h113L152 424Zm143 0L475 0h22L225 424ZM604 424 900 0h105L707 424Z"/>
     <path d="${scratches}" fill="none" stroke="#fff" stroke-width="1.4" opacity=".36"/>
     <rect width="1000" height="424" fill="url(#grid)"/>
     <path d="M65 0V424M929 0V424" stroke="#2c88b2" stroke-opacity=".32" stroke-width="6"/>
     <path d="M207 0V424M763 0V424" stroke="#258abe" stroke-opacity=".29" stroke-width="4"/>
     <path d="M500 0V154M500 270V424" stroke="#cd6277" stroke-width="3" opacity=".5"/>
     <g opacity=".31" transform="translate(500 212)">
      ${dot(58,'none','stroke="#7baec0" stroke-width="2"')}
      ${dot(52,'none','stroke="#7baec0" stroke-width="1.2" stroke-dasharray="4 4"')}
      ${badge}
     </g>
     <path d="M0 212H1000" stroke="#4389a4" opacity=".43" stroke-width="1.4" stroke-dasharray="6 6"/>
     <rect width="1000" height="424" fill="url(#rim)"/>
     <path d="${ruler}" stroke="#618fa5" opacity=".62" stroke-width="1.5"/>
    </g>
    ${bolts}
    <g fill="#6194ad">
     <path d="M-18 75h13v45h-13ZM-18 304h13v45h-13ZM1005 75h13v45h-13ZM1005 304h13v45h-13Z"/>
    </g>`;
 }
 const plate=fixed();

 function rock(o) {
  return group(o,`<g transform="scale(${o.r/50})">
    <ellipse cx="2" cy="8" rx="51" ry="49" fill="#154666" filter="url(#soft)" opacity=".4"/>
    ${dot(50,'#275675','stroke="#173e56" stroke-width="2"')}
    <path d="M-45-19-21-42 9-48 33-34 46-11 45 14 25 34-3 40-32 33-48 10Z" fill="#438bad"/>
    <path d="M-32 33-27 5 6-4 25 34-3 40ZM45 14 6-4 33-34 46-11Z" fill="#377399"/>
    <path d="M-27 5-21-42 9-48 33-34 6-4Z" fill="#9ddeef"/>
    <path d="M-48 10-45-19-21-42-27 5ZM-21-42 9-48 21-38-4-20-27 5Z" fill="#cff9ff"/>
    <path d="M-45-19-21-42 7-48M-21-42-4-20 6-4 45 14M-27 5 6-4 33-34" fill="none" stroke="#eafeff" stroke-width="2" opacity=".75"/>
    <path d="M-16-13-9-23 9-24 4-19-3-14Z" fill="#fff" opacity=".65"/>
  </g>`);
 }
 function board(b) {
  const r=b.radius;
  let target=dot(r+16,'none','stroke="#247a9e" opacity=".61" stroke-dasharray="3 5" stroke-width="2"');
  target+=dot(r+2.8,'#fff')+dot(r,'#2379b4')+dot(r*.72,'#f5fcfc')+
    dot(r*.48,'#ee5747')+dot(r*.22,'#f6fbfb')+dot(3.1,'#225075');
  for(let i=0;i<4;i++)target+=`<path d="M0-${r+8}v-18" stroke="#2e748e" stroke-width="2.4" transform="rotate(${90*i})"/>`;
  target+='<g class="targetTitle">'+text(0,-r-36,'靶心',17,'#225572')+'</g>';
  const pads=b.banks?`<g fill="url(#pad)"><rect x="13" y="-17" width="974" height="11" rx="3"/><rect x="13" y="430" width="974" height="10" rx="3"/></g>`:'';
  return plate+pads+group(b.goal,target)+group(b.start,dot(29,'#b1d5e4','stroke="#629db5" stroke-dasharray="4 4" stroke-width="2"')+
     text(0,58,'起点',16,'#326988'))+b.rocks.map(rock).join('');
 }
 function stone(p,i,spin=0,large=false) {
  const color=i===2?'url(#duo)':light[i],border=i===2?'#163e5a':colors[i];
  return group(p,`<g transform="scale(${large?1.37:1})">
    <ellipse cy="5" rx="18" ry="17" fill="#092838" filter="url(#soft)" opacity=".5"/>
    ${dot(17.6,'#163a50')}
    <g transform="translate(0 -1.6) rotate(${spin})">
     ${dot(17,'url(#puck)')+dot(13.3,color,`stroke="${border}" stroke-width="1"`)}
     <path d="M-11-4Q-7-15 5-10" stroke="#fff" stroke-width="2" opacity=".67" fill="none"/>
     <path d="M-9 1H7" stroke="#12334f" stroke-width="7" stroke-linecap="round"/>
     <path d="M-9-1H7" stroke="#f6fafa" stroke-width="4.6" stroke-linecap="round"/>
     <path d="M-8-1H4" stroke="${border}" stroke-width="2.6" stroke-linecap="round"/>
    </g>
  </g>`);
 }
 function tag(p,i,other=null) {
   const close=other&&Ice.dist(p,other)<85;
   const dx=close?(i===0?-34:34):0,dy=close?(i===0?-33:33):p.y>58?-39:39;
   const q={x:Ice.clamp(p.x+dx,17,983),y:Ice.clamp(p.y+dy,18,406)};
   return line(p,q,colors[i],2)+group(q,dot(13.7,colors[i],'stroke="#fff" stroke-width="1.7"')+text(0,5,i?'B':'A',15,'white',800));
 }
 function pair(points,order=[0,1],labels=true) {
   let s='';
   const overlap=Ice.dist(points[0],points[1])<29;
   if(labels)for(const i of [0,1])s+=tag(points[i],i,points[1-i]);
   for(const i of order)s+=stone(points[i],i,i?15:-15);
   if(overlap) {
     for(const i of [0,1])s+=circle(points[i],17,'none','stroke="'+colors[i]+'" stroke-width="2"');
     for(const i of [0,1])s+=circle(points[i],4.3,colors[i],'stroke="white" stroke-width="1.5"');
   }
   return s;
 }
 function trail(path,i,width=4,alpha=.75,dashed='') {
   if(!path||path.points.length<2)return '';
   return `<g opacity="${alpha}"><polyline points="${path.points.map(pt).join(' ')}" fill="none" stroke="${colors[i]}" stroke-width="${width}" stroke-dasharray="${dashed||'none'}" stroke-linecap="round" stroke-linejoin="round"/>${path.points.slice(1,-1).map(p=>circle(p,6,'#fff',`stroke="${colors[i]}" stroke-width="3"`)).join('')}</g>`;
 }
 function mark(p,col,s=1) {
   return group(p,`<g transform="scale(${s})">${dot(12,'white',`stroke="${col}" stroke-width="2.8"`)}${dot(5,col)}</g>`);
 }
 function cross(p,col) {
   return group(p,`<path d="M-8-8 8 8M8-8-8 8" stroke="white" stroke-width="8" stroke-linecap="round"/><path d="M-8-8 8 8M8-8-8 8" stroke="${col}" stroke-width="4" stroke-linecap="round"/>`);
 }
 function first(b,c) {
   const a=c.a*Ice.rad,x=b.start.x,y=b.start.y;
   const rel=(turn,d)=>({x:x+Math.cos(a+turn*Ice.rad)*d,y:y+Math.sin(a+turn*Ice.rad)*d});
   const p=rel(0,c.d),l=rel(-13.5,c.d*1.29),r=rel(13.5,c.d*1.29),radius=c.d*1.29;
   const t=rel(0,Math.max(0,c.d-32));
   const arrow=group(t,`<path d="M-9-9 0 0-9 9" transform="rotate(${c.a})" fill="none" stroke="#174e69" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`);
   let s=`<g clip-path="url(#sheet)"><path d="M${x} ${y}L${pt(l)}A${radius} ${radius} 0 0 1 ${pt(r)}Z" fill="url(#cone)" stroke="#5297ab" stroke-width="1.8" stroke-dasharray="5 5" opacity=".78"/>`;
   s+=line(b.start,p,'#184c63',3.6,'10 8')+(c.d>85?arrow:'')+mark(p,'#15435d',1.2)+'</g>';
   if(c.d>114&&p.y>45&&p.y<379)s+=group(p,`<rect x="-51" y="-64" width="102" height="34" rx="17" fill="#12344c"/>${text(0,-41,Math.round(c.d)+' cm',17,'#fff',700)}`);
   return s;
 }
 return {defs,board,stone,tag,pair,trail,mark,cross,first,line,circle,text,colors,light,group};
})();
