/* Render only the measured rigid body tracks. No dynamics are computed here. */
import {unpack,library,makeRig,disposeRig,setTime,camera,makeRenderer} from './world.js';

const canvas=document.querySelector('canvas');
const gl=makeRenderer(canvas,true);
let data,lib,previous,rigs=[];
const mix=(a,b,t)=>a+(b-a)*t;
const tween=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t*t*(3-2*t)));
window.init=async (s,w,h)=>{
 data=await unpack(s);lib=library(data.meshes);
 gl.setSize(w,h,false);
};
window.frame=({clip,t,panels=[-1],a,b,mix:progress=0})=>{
 const key=clip+panels.join('/');
 if(key!==previous){
  rigs.forEach(disposeRig);
  rigs=panels.map(i=>makeRig(data.clips[clip].at(i),lib));
  previous=key;
 }
 gl.setScissorTest(true);
 let w=canvas.width/rigs.length,h=canvas.height;
 let [x,y,z,yaw,pitch,span]=b?tween(a,b,progress):a;
 const projected=[];
 rigs.forEach((r,i)=>{
  const seconds=Math.min(t,r.rec.score.seconds);
  setTime(r,seconds,data.rate,data.scale);
  camera(r,w/h,{target:[x,y,z],yaw,pitch,span});
  gl.setViewport(i*w,0,w,h);gl.setScissor(i*w,0,w,h);
  gl.clear(true,true,true);gl.render(r.scene,r.camera);
  const p=r.bodies[19].position.clone().project(r.camera);
  projected.push([i*w+(p.x+1)*w/2,(1-p.y)*h/2]);
 });
 gl.setScissorTest(false);
 return {image:canvas.toDataURL('image/jpeg',.977).split(',')[1],projected};
};
