import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { toCreasedNormals, mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const PI=Math.PI;
const ivory=0xf1eee6, charcoal=0x223039, steel=0xb7c7c7, hot=0xff5632;
const hues=[0x63b7ff,0x4fe4aa,0xff674b,0xffce48];
const robot={gray_mat:ivory,light_gray_mat:0xe3ecee,light_medium_gray_mat:steel,
 dark_gray_mat:0x25313b,darker_gray_mat:0x19232e,red_mat:hot,
 black_mat:0x111820,white_mat:ivory,light_blue:0x87b7c9};
const v3=(...v)=>new T.Vector3(...v);
const mats=new Map();
function mat(c,rough=.62,metal=.05){
 const key=[c,rough,metal].join();
 if(!mats.has(key))mats.set(key,new T.MeshStandardMaterial({color:c,roughness:rough,metalness:metal}));
 return mats.get(key);
}
const flat=(color,opacity=1)=>new T.MeshBasicMaterial({color,opacity,transparent:opacity<1,depthWrite:opacity===1});
function bytes(str){
 let s=atob(str),a=new Uint8Array(s.length);
 for(let i=0;i<a.length;i++)a[i]=s.charCodeAt(i);
 return a;
}
export async function unpack(str){
 let stream=new Blob([bytes(str)]).stream().pipeThrough(new DecompressionStream('gzip'));
 return new Response(stream).json();
}
function draw(parent,shape,material,p=[0,0,0],q,cast=true){
 let o=new T.Mesh(shape,material);
 o.position.set(...p);
 if(q)o.quaternion.set(q[1],q[2],q[3],q[0]);
 o.castShadow=cast;o.receiveShadow=true;
 parent.add(o);
 return o;
}
function box(parent,dims,c,p,r=.001,q,cast=true){
 const geo=r?new RoundedBoxGeometry(...dims,1,Math.min(r,.47*Math.min(...dims))):new T.BoxGeometry(...dims);
 return draw(parent,geo,c.isMaterial?c:mat(c),p,q,cast);
}
function cyl(parent,rad,z,c,p){
 let o=draw(parent,new T.CylinderGeometry(rad,rad,z,48),c.isMaterial?c:mat(c),p);
 o.rotateX(PI/2);
 return o;
}
function texture(w,h,fn){
 let canvas=document.createElement('canvas'); canvas.width=w;canvas.height=h;
 fn(canvas.getContext('2d'),w,h);
 let t=new T.CanvasTexture(canvas);
 t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;
 return t;
}
function gridMap(letters){
 return texture(2340,1350,(c,w,h)=>{
  // The upper surface covers exactly the 1.56 m by 0.90 m collision table.
  c.fillStyle='#294553'; c.fillRect(0,0,w,h);c.translate(w/2,h/2);
  c.lineWidth=1;
  for(let x=-15;x<=15;x++){
   c.strokeStyle=x%2?'#34515e':'#405b65';
   c.beginPath();c.moveTo(x*75,-h/2);c.lineTo(x*75,h/2);c.stroke();
  }
  for(let y=-9;y<=9;y++){
   c.strokeStyle=y%2?'#34515e':'#405b65';
   c.beginPath();c.moveTo(-w/2,y*75);c.lineTo(w/2,y*75);c.stroke();
  }
  c.fillStyle='#84a2a8';
  for(let x=-7;x<=7;x++)for(let y=-4;y<=4;y++){
   c.fillRect(x*150-4,y*150,9,1.5);c.fillRect(x*150,y*150-4,1.5,9);
  }
  if(letters){
   for(let i=0;i<4;i++){
    let x=(i-1.5)*.079*1500,y=.112*1500;
    c.fillStyle='rgba(152,212,211,.08)';c.fillRect(x-50,y-66,100,132);
    c.strokeStyle='#92bcc5';c.lineWidth=2.8;
    for(let a of [-1,1])for(let b of [-1,1]){
     c.beginPath();c.moveTo(x+37*a,y+66*b);c.lineTo(x+50*a,y+66*b);c.lineTo(x+50*a,y+53*b);c.stroke();
    }
   }
  }
  c.fillStyle='#93a8aa';c.font='bold 16px monospace';c.textAlign='right';
  c.fillText('P I P E R    /    0 1',w/2-38,h/2-52);
  c.fillRect(w/2-207,h/2-40,168,2);
  for(let i=0;i<6;i++)c.fillRect(-w/2+38+30*i,h/2-60,18,18);
 });
}
function softShadow(){
 let t=texture(96,96,(ctx,w,h)=>{
  let g=ctx.createRadialGradient(w/2,h/2,0,w/2,h/2,w/2);
  g.addColorStop(0,'rgba(0,0,0,1)');g.addColorStop(.6,'rgba(0,0,0,.6)');g.addColorStop(1,'rgba(0,0,0,0)');
  ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
 });
 return t;
}
function makeArm(meshes){
 // Combine parts with the same link and material into one draw call.
 let parts=new Map(),root=Array.from({length:10},()=>new T.Group());
 for(let [id,c,p,f] of meshes){
  const pos=Float32Array.from(new Int16Array(bytes(p).buffer),x=>x/60000);
  const face=new Uint16Array(bytes(f).buffer);
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.BufferAttribute(pos,3));
  g.setIndex(new T.BufferAttribute(face,1));
  const key=id+','+c;
  if(!parts.has(key))parts.set(key,[]);
  parts.get(key).push(toCreasedNormals(g,.68,1e-5));
  g.dispose();
 }
 for(let [k,gs] of parts){
  const [id,c]=k.split(',');
  const mesh=mergeGeometries(gs,false);mesh.userData.shared=true;
  const surface=mat(robot[c]||ivory,.44,c.includes('dark')?.34:.13);
  draw(root[+id],mesh,surface);
 }
 return root;
}
function cube(bodies){
 // A rigid core plus ONE hinged layer. Stickers are visual only.
 let sides=[hot,0xffaf19,0x41c885,0x5199ff,ivory,0xffd940];
 let axis=[v3(1,0,0),v3(-1,0,0),v3(0,1,0),v3(0,-1,0),v3(0,0,1),v3(0,0,-1)];
 let u=.02;
 for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++){
  let p=[i,j,k],face=i===1,o=bodies[face?20:19];
  let center=[face?0:i*u,j*u,k*u];
  box(o,[.0198,.0198,.0198],0x141c22,center,.0015);
  axis.forEach((n,l)=>{
   if(n.dot(v3(...p))!==1)return;
   let side=new T.Vector3().copy(n).multiplyScalar(.01001).add(v3(...center));
   let s=box(o,[.0178,.0178,.00052],sides[l],side.toArray(),.00024,undefined,false);
   s.quaternion.setFromUnitVectors(v3(0,0,1),n);
  });
 }
}
function physicalProps(rig){
 let {rec,bodies,scene}=rig;
 const letters=rec.task.startsWith('jepa');
 box(scene,[1.56,.90,.05],0x101e27,[0,0,-.0252],.009,undefined,false);
 const table=new T.MeshStandardMaterial({map:rig.lib.maps[+letters],roughness:.86});
 draw(scene,new T.PlaneGeometry(1.555,.895),table,[0,0,0],null,false);
 for(let g of rec.geoms){
  let {kind,size,pos,quat,body,name}=g;const group=bodies[body];
  if(name==='table'||name==='core'||name==='slab')continue;
  if(name.startsWith('foot')){
   cyl(group,size[0],size[1]*2,0x1e2b34,pos);
   cyl(group,size[0]+.0003,.005,steel,[pos[0],pos[1],2*pos[2]-.004]);
   cyl(group,size[0]+.0003,.003,hot,[pos[0],pos[1],.009]);
   continue;
  }
  let c=ivory,r=.00075;
  if(body>=1&&body<=18){c=0x212b31;r=.00035}
  else if(name.startsWith('letter')){c=hues[body-19];r=.0009}
  else if(name.match(/^(clip|cap|grip)/)){c=body===19?0x338cff:hot}
  else if(name==='stand'){c=0x697f83}
  else if(name.startsWith('rim')||name==='floor'){c=0x55c3b1}
  else if(name==='earpiece'){c=0xff6840}
  else if(name==='stem'){c=0xffa041}
  else if(name==='band'){c=0x942a12}
  else if(name==='contact'){c=0xca9340}
  else if(name.startsWith('well')||name.startsWith('socket')){c=0x97aaa9;r=0}
  else if(name==='liner'){c=0x2b3e46}
  else if(name==='rest'||name.match(/^(end|side)/)){c=0x6c9eaa}
  if(kind==='box')box(group,size.map(x=>2*x),c,pos,r,quat);
  if(kind==='cylinder'){
   let o=draw(group,new T.CylinderGeometry(size[0],size[0],size[1]*2,40),mat(c),pos,quat);
   o.rotateX(PI/2);
  }
  if(kind==='ellipsoid')draw(group,new T.SphereGeometry(1,36,22),mat(c,.29),pos,quat).scale.set(...size);
 }
 if(rec.task==='rubiks_turn')cube(bodies);
 for(let i=0;i<rec.goals.length;i++){
  if(rec.task==='rubiks_turn')break;
  let m=new T.MeshBasicMaterial({color:0x030e17,transparent:true,depthWrite:false,map:rig.lib.shadow});
  let w=letters?.102:rec.task==='marker_insert'?.16:.057;
  let sh=draw(scene,new T.PlaneGeometry(w,w),m,[0,0,.0004],null,false);
  rig.shadows.push([bodies[19+i],sh]);
 }
}
export function library(meshes){
 return {arm:makeArm(meshes),maps:[gridMap(false),gridMap(true)], shadow:softShadow()};
}
export function makeRig(rec,lib){
 const scene=new T.Scene();
 scene.background=new T.Color(0xced9d7);
 const bodies=[scene];
 for(let i=1;i<=rec.bodies;i++){
  const o=i<=18?lib.arm[1+(i-1)%9].clone():new T.Group();
  bodies.push(o);scene.add(o);
 }
 let rig={rec,lib,scene,bodies,shadows:[],camera:new T.PerspectiveCamera(30,1,.008,10),
          data:new Int16Array(bytes(rec.frames).buffer)};
 physicalProps(rig);
 let amb=new T.HemisphereLight(0xf4faff,0xe4f2fe,1.68);scene.add(amb);
 let key=new T.DirectionalLight(0xfff1d8,2.35);
 key.position.set(-.5,-.65,1.9); key.castShadow=true;
 key.shadow.mapSize.set(1024,1024);
 Object.assign(key.shadow.camera,{left:-.87,right:.87,bottom:-.87,top:.87,near:.12,far:3.3});
 key.shadow.normalBias=.0008; key.shadow.bias=-.00012;key.shadow.radius=2;
 scene.add(key);rig.key=key;
 const fill=new T.DirectionalLight(0xd0eeff,1.12);fill.position.set(.8,.6,.45);scene.add(fill);
 const rim=new T.DirectionalLight(0xffede3,.78);rim.position.set(.15,1,.7);scene.add(rim);
 const floor=draw(scene,new T.PlaneGeometry(50,50),mat(0x86999c,1),[0,0,-.10],null,false);
 floor.receiveShadow=false;
 return rig;
}
const q=new T.Quaternion();
export function setTime(rig,t,rate,scale){
 let {rec,data,bodies}=rig;
 let frame=Math.min(rec.count-1,Math.max(0,t*rate));
 let j=Math.floor(frame),f=frame-j,n=rec.bodies*7;
 let a=j*n,b=Math.min(j+1,rec.count-1)*n;
 for(let i=1;i<bodies.length;i++,a+=7,b+=7){
  const o=bodies[i];
  o.position.set((data[a]*(1-f)+data[b]*f)/scale,(data[a+1]*(1-f)+data[b+1]*f)/scale,(data[a+2]*(1-f)+data[b+2]*f)/scale);
  o.quaternion.set(data[a+4],data[a+5],data[a+6],data[a+3]).normalize();
  q.set(data[b+4],data[b+5],data[b+6],data[b+3]).normalize();
  o.quaternion.slerp(q,f);
 }
 for(let [o,s] of rig.shadows){
  s.position.set(o.position.x,o.position.y,.00016);
  s.material.opacity=.42*Math.exp(-Math.max(0,o.position.z-.006)*22);
 }
}
export function disposeRig(rig){
 rig.scene.traverse(n=>{
  if(n.geometry&&!n.geometry.userData.shared)n.geometry.dispose();
  if(n.material&&![...mats.values()].includes(n.material))n.material.dispose();
  if(n.shadow)n.shadow.dispose();
 });
}
export function camera(rig,aspect,aim){
 const c=rig.camera; c.aspect=aspect;
 c.up.set(0,0,1);
 const {target,yaw,pitch,span}=aim;
 const d=span/(2*Math.tan(c.fov*Math.PI/360));
 c.position.set(Math.sin(yaw)*Math.cos(pitch)*d,-Math.cos(yaw)*Math.cos(pitch)*d,Math.sin(pitch)*d).add(v3(...target));
 c.lookAt(...target);c.updateProjectionMatrix();
}
export function view(rec,aspect,kind){
 let task=rec.task,pitch=1.06,yaw=.13,target=[0,-.04,.075],span=.88,w=.89;
 if(task==='marker_insert'){target=[0,0,.078];w=1.53;span=.70;pitch=.68;yaw=.08}
 if(task==='rubiks_turn'){target=[0,0,.17];w=.88;span=.47;pitch=.47;yaw=.33}
 if(task==='airpods_insert'){target=[.01,-.022,.058];w=.82;span=.45;pitch=.72;yaw=.25}
 if(kind==='top'){pitch=PI/2-.001;yaw=0;target[2]=.012}
 if(kind==='close'){
  if(task==='marker_insert'){w=.81;span=.39;pitch=.53;target=[0,-.02,.078]}
  if(task==='rubiks_turn'){w=.31;span=.176;target=[0,0,.17];pitch=.45;yaw=.49}
  if(task==='airpods_insert'){w=.217;span=.155;target=[.145,-.032,.057];pitch=.485;yaw=1.293}
  if(task.startsWith('jepa')){w=.555;span=.475;target=[0,-.09,.028];pitch=1.31;yaw=0}
 }
 return {target,yaw,pitch,span:Math.max(span,w/aspect)};
}
export function makeRenderer(canvas,high=false){
 let r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:high,alpha:false,powerPreference:'high-performance'});
 r.autoClear=false;
 r.outputColorSpace=T.SRGBColorSpace;
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;
 r.toneMapping=T.ACESFilmicToneMapping;
 r.toneMappingExposure=1.02;
 return r;
}
