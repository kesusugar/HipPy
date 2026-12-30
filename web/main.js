import * as T from 'three'
import bytes from './mesh.bin'
const $=id=>document.getElementById(id), canvas=$('screen'),V=T.Vector3
const clamp=T.MathUtils.clamp
let byte=0
function read(ctor,len){
 const data=new ctor(bytes.buffer.slice(byte,byte+len*ctor.BYTES_PER_ELEMENT)); byte+=data.byteLength;return data
}
const [N,K]=read(Uint32Array,2), indices=read(Uint16Array,K)
const models=[0,1].map(()=>{
 const p=read(Float32Array,N*3),eig=read(Float32Array,36),scale=read(Float32Array,36)
 const B=Float32Array.from(read(Int16Array,N*108),(v,i)=>v*scale[i%36])
 return {p,eig,B}
})
function createRenderer(){
 try {return new T.WebGLRenderer({canvas,alpha:true,antialias:true})}
 catch(error){
  const msg=document.createElement('p')
  msg.style.cssText='position:absolute;inset:38% 10% auto;text-align:center;line-height:2'
  msg.textContent='3D表示には WebGL 2 が必要です。Safari または Chrome で開き、ハードウェアアクセラレーションを有効にしてください。'
  canvas.after(msg)
  throw error
 }
}
const renderer=createRenderer()
const camera=new T.OrthographicCamera(-1,1,1,-1,.01,10)
camera.position.z=2;camera.updateMatrixWorld()
const scene=new T.Scene(),geo=new T.BufferGeometry()
geo.setIndex(new T.BufferAttribute(indices,1))
const pos=new T.BufferAttribute(new Float32Array(3*N),3)
pos.setUsage(T.DynamicDrawUsage);geo.setAttribute('position',pos)
geo.setAttribute('ref',new T.BufferAttribute(models[0].p,3))
const U={look:{value:0},point:{value:new V(10,0,0)},radius:{value:.048}}
const material=new T.ShaderMaterial({side:T.DoubleSide,uniforms:U,vertexShader:`
 attribute vec3 ref;
 varying vec3 n,r,q;
 void main(){r=ref;q=position;n=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}
`,fragmentShader:`
 varying vec3 n,r,q;
 uniform int look;
 uniform vec3 point;
 uniform float radius;
 void main(){
 vec3 N=normalize(n); if(N.z<0.)N=-N;
 float angle=atan(r.x,r.z+.075);
 vec2 uv=vec2(angle*6.4,(r.y+.156)*36.);
 vec2 cells=floor(uv);
 vec2 d=abs(fract(uv)-.5);
 vec2 span=max(fwidth(uv),vec2(.0001));
 float edge=clamp(min((.5-d.x)/span.x,(.5-d.y)/span.y),0.,.5);
 float checker=mod(cells.x+cells.y,2.);
 vec3 base=mix(vec3(.51,.58,.74),vec3(.78,.83,.93),mix(.5,checker,edge*2.));
 float k=mod(cells.x+2.*cells.y,5.);
 vec3 ink=k<1.?vec3(.91,.32,.46):k<2.?vec3(.1,.44,.91):k<3.?vec3(1.,.72,.12):k<4.?vec3(.03,.67,.62):vec3(.68,.33,.88);
 float dist=max(min(d.x,d.y)-.035,max(d.x,d.y)-.13);
 base=mix(base,ink,1.-smoothstep(-.017,.03,dist));
 if(look==2)base=vec3(.61,.69,.9);
 float light=max(0.,dot(N,normalize(vec3(-.52,.74,.71))));
 float rim=pow(1.-max(0.,N.z),3.);
 float spec=pow(max(0.,dot(N,normalize(vec3(-.32,.48,1.)))),24.);
 vec3 col=base*(.34+.62*light+.16*N.z)+vec3(.26,.39,.55)*rim+.095*spec;
 if(look==1){
  vec2 grid=vec2(angle*13.,(r.y+.156)*78.);
  vec2 gap=abs(fract(grid-.5)-.5)/max(fwidth(grid),vec2(.0001));
  float line=1.-smoothstep(.09,1.04,min(gap.x,gap.y));
  col=vec3(.06,.10,.17)+.042*light+vec3(.40,.63,.87)*(.6+.5*light)*line+vec3(.22,.38,.52)*rim;
 }
 col*=1.-.55*exp(-abs(r.x)*96.)*smoothstep(.012,.06,r.z)*(1.-smoothstep(.0,.122,r.y));
 float a=distance(q,point)/radius;
 col=mix(col,vec3(.73,.95,1.),(.19*(1.-smoothstep(.1,.95,a))+.8*(1.-smoothstep(.005,.025,abs(a-1.)))));
 gl_FragColor=vec4(col,1.);
 }`})
const mesh=new T.Mesh(geo,material);scene.add(mesh)
const contacts=new Map(), pointers=new Map()
const q=new Float64Array(36),speed=q.slice(),goal=q.slice()
const local=new Float32Array(N*3),dest=local.slice(),velocity=local.slice()
let model,mid,mode='grab',yaw=32,pitch=-11,zoom=1,width,height,px,dirty=true,awake=false,peak=0,last=0
const sliders=[['radius','操作半径',25,85,48,' mm'],['stiffness','硬さ',40,200,100,'%'],['damping','減衰',25,200,100,'%']]
for(const [key,label,min,max,val,unit] of sliders){
 $('ranges').insertAdjacentHTML('beforeend','<div class="range"><div class="row"><label for="'+key+'">'+label+'</label><output id="'+key+'out"></output></div><input id="'+key+'" type="range" min="'+min+'" max="'+max+'" value="'+val+'"></div>')
 const el=$(key)
 el.oninput=()=>{el.style.setProperty('--val',100*(el.value-min)/(max-min)+'%');$(key+'out').textContent=el.value+unit;U.radius.value=+$('radius').value/1000;dirty=true}
 el.oninput()
}
function mark(id,v){for(const b of $(id).children){
 const on=b.dataset.v==v;b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on))}}
function group(id,fn){for(const b of $(id).children)b.onclick=()=>{mark(id,b.dataset.v);fn(b.dataset.v)}}
function endAll(){
 contacts.clear();pointers.clear();hover(null);status()
}
function resetModel(i){
 endAll();mid=+i;model=models[mid];$('presetName').textContent=mid?'FULL':'STANDARD'
 for(const arr of [q,speed,goal,local,dest,velocity])arr.fill(0)
 pos.array.set(model.p);refresh();awake=false;peak=0;history.fill(0);mark('model',mid)
}
function refresh(){
 pos.needsUpdate=true;geo.computeVertexNormals();geo.computeBoundingSphere();dirty=true
}
function tool(v){
 endAll();mode=v;mark('tool',v)
 $('hint').textContent={grab:'モデルをドラッグしてつかみ、動かします。離すと自然に元の形に戻ります。',press:'押したまま下へドラッグすると、表面に垂直な方向へ深く押し込みます。',pinch:'つまみたい場所から下へドラッグすると、左右から挟み込めます。'}[v]
}
function view(){
 mesh.rotation.set(pitch*Math.PI/180,yaw*Math.PI/180,0,'YXZ')
 mesh.updateMatrixWorld();mark('view',yaw);dirty=true;drawAxis()
}
function resize(){
 width=canvas.clientWidth;height=canvas.clientHeight
 renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));renderer.setSize(width,height,false)
 px=Math.min(width/.59,height/.51)*zoom
 Object.assign(camera,{left:-width/2/px,right:width/2/px,top:height/2/px,bottom:-height/2/px})
 camera.updateProjectionMatrix();dirty=true
}
function home(){yaw=32;pitch=-11;zoom=1;view();resize()}
function scale(v){zoom=clamp(v,.55,2.3);resize()}
function drawAxis(){
 const a=$('axis').getContext('2d');a.clearRect(0,0,176,176);a.font='bold 20px sans-serif';a.textAlign='center';a.textBaseline='middle'
 ;[new V(1,0,0),new V(0,1,0),new V(0,0,1)].forEach((vec,i)=>{
  vec.applyQuaternion(mesh.quaternion);const x=vec.x*58,y=-vec.y*58
  a.fillStyle=a.strokeStyle=['#f18d9b','#72dfbd','#92b3ff'][i];a.lineWidth=3
  a.beginPath();a.moveTo(88,88);a.lineTo(88+x*.78,88+y*.78);a.stroke()
  a.fillText('XYZ'[i],88+x,88+y)
 })
}
function status(){
 $('status').textContent=contacts.size?({grab:'つかみ中',press:'圧迫中',pinch:'挟み込み中'}[mode]):'リアルタイム'
 $('status').classList.toggle('active',contacts.size>0)
}
function hover(hit){
 U.point.value.copy(hit?hit.pt:new V(10,0,0));dirty=true
}
const ray=new T.Raycaster()
function pick(e){
 let rect=canvas.getBoundingClientRect()
 ray.setFromCamera({x:2*(e.clientX-rect.left)/width-1,y:1-2*(e.clientY-rect.top)/height},camera)
 const hit=ray.intersectObject(mesh)[0]
 if(!hit)return null
 const pt=mesh.worldToLocal(hit.point.clone())
 let n=hit.normal.clone().normalize()
 if(n.clone().applyQuaternion(mesh.quaternion).z<0)n.negate()
 return {pt,n,id:hit.face.a}
}
function handle(e){
 const p=pointers.get(e.pointerId);if(!p)return
 const h=contacts.get(e.pointerId)
 if(h){
  const x=(e.clientX-h.x)/px,y=(e.clientY-h.y)/px
  if(mode==='grab')h.delta.set(x,-y,-.003).clampLength(0,.087).applyQuaternion(mesh.quaternion.clone().invert())
  else h.delta.copy(h.n).multiplyScalar(-clamp(.013+y*.52,.002,.056))
  awake=true
 }
}
canvas.onpointerdown=e=>{
 e.preventDefault();canvas.setPointerCapture(e.pointerId)
 const h=e.button===0&&!e.shiftKey?pick(e):null
 if(h&&contacts.size<2&&contacts.size===pointers.size){
  Object.assign(h,{x:e.clientX,y:e.clientY,delta:new V(),base:new V().fromArray(model.p,h.id*3)})
  contacts.set(e.pointerId,h);hover(h)
 }
 pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});handle(e);status();canvas.style.cursor='grabbing'
}
canvas.onpointermove=e=>{
 const ptr=pointers.get(e.pointerId)
 if(!ptr){
  if(!pointers.size&&e.pointerType==='mouse'){const hit=pick(e);hover(hit);canvas.style.cursor=hit?'grab':'move'}
  return
 }
 if(contacts.size)handle(e)
 else if(pointers.size===2){
  const other=[...pointers.values()].find(o=>o!==ptr)
  scale(zoom*Math.hypot(other.x-e.clientX,other.y-e.clientY)/Math.max(1,Math.hypot(other.x-ptr.x,other.y-ptr.y)))
 }else{
  yaw=clamp(yaw+(e.clientX-ptr.x)*.42,-97,97);pitch=clamp(pitch+(e.clientY-ptr.y)*.42,-70,70);view()
 }
 ptr.x=e.clientX;ptr.y=e.clientY
}
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>{
 pointers.delete(e.pointerId);contacts.delete(e.pointerId);hover(null);status();canvas.style.cursor='grab'
}
canvas.onpointerleave=()=>{if(!pointers.size)hover(null)}
canvas.oncontextmenu=e=>e.preventDefault()
canvas.onwheel=e=>{e.preventDefault();scale(zoom*Math.exp(-e.deltaY*.0012))}
// Compliance-weighted point forces on the mass-normalized modes. A local
// correction supplies smaller spatial features than the 36 modes resolve.
function targets(){
 dest.fill(0);goal.fill(0)
 const {p,B,eig}=model,r=U.radius.value
 const horizontal=new V(1,0,0).applyQuaternion(mesh.quaternion.clone().invert())
 for(const h of contacts.values()){
  const d=h.delta.clone().multiplyScalar(Math.sqrt(100/+$('stiffness').value))
  const at=h.id*108
  let sum=0
  const load=new Float64Array(36)
  for(let m=0;m<36;m++){
   const dot=B[at+m]*d.x+B[at+36+m]*d.y+B[at+72+m]*d.z
   load[m]=dot/eig[m];sum+=dot*load[m]
  }
  const factor=.38*d.lengthSq()/Math.max(sum,1e-10)
  for(let m=0;m<36;m++)goal[m]+=load[m]*factor
  for(let i=0;i<p.length;i+=3){
   const x=p[i]-h.base.x,y=p[i+1]-h.base.y,z=p[i+2]-h.base.z
   const w=Math.exp(-(x*x+y*y+z*z)/(1.7*r*r))
   const squeeze=mode==='pinch'?-Math.tanh((x*horizontal.x+y*horizontal.y+z*horizontal.z)/(.58*r))*d.length()*.77:0
   for(let k=0;k<3;k++)dest[i+k]+=w*(d.getComponent(k)*.62+squeeze*horizontal.getComponent(k))
  }
 }
}
function tick(dt){
 if(!awake)return
 targets()
 const {B,p,eig}=model
 const stiff=+$('stiffness').value/100, damp=(mid?12:16)*$('damping').value/100
 const steps=Math.ceil(dt*400),h=dt/steps
 for(let s=0;s<steps;s++){
  for(let m=0;m<36;m++){
   const drag=contacts.size?Math.sqrt(eig[m]*stiff)*1.8:damp
   speed[m]+=(stiff*eig[m]*(goal[m]-q[m])-drag*speed[m])*h
   q[m]+=speed[m]*h
  }
 }
 const k=3200*stiff,drag=contacts.size?1.75*Math.sqrt(k):damp*1.35
 let vmax=0,max=0,dist=0
 for(let i=0;i<p.length;i++){
  let u=local[i],v=velocity[i]
  for(let s=0;s<steps;s++){v+=h*(k*(dest[i]-u)-drag*v);u+=h*v}
  local[i]=u;velocity[i]=v
  let dx=u
  for(let m=0;m<36;m++)dx+=B[i*36+m]*q[m]
  const val=.11*Math.tanh(dx/.11)
  vmax=Math.max(vmax,Math.abs(p[i]+val-pos.array[i]))
  pos.array[i]=p[i]+val;dist+=val*val
  if(i%3===2){max=Math.max(max,dist);dist=0}
 }
 peak=Math.sqrt(max)*1000
 if(!contacts.size&&peak<.02&&vmax<.00001){
  awake=false;peak=0;pos.array.set(p);for(const arr of [q,speed,local,velocity])arr.fill(0)
 }
 for(const h of contacts.values())U.point.value.fromArray(pos.array,h.id*3)
 refresh()
}
const history=new Float32Array(121),graph=$('plot').getContext('2d')
let stamp=0
function plot(t){
 const gap=Math.min(121,Math.floor((t-stamp)*.03))
 if(gap<1)return
 stamp=gap===121?t:stamp+gap*1000/30
 history.copyWithin(0,gap);history.fill(peak,121-gap)
 $('mm').textContent=peak.toFixed(1)
 graph.clearRect(0,0,560,120);graph.strokeStyle='#30394b';graph.lineWidth=1.5
 graph.beginPath()
 for(let i=0;i<=4;i++){graph.moveTo(i*139,8);graph.lineTo(i*139,110)}
 for(let i=0;i<=3;i++){graph.moveTo(0,8+i*34);graph.lineTo(556,8+i*34)}graph.stroke()
 graph.beginPath();graph.strokeStyle='#74ddc4';graph.lineWidth=3
 for(let i=0;i<=120;i++)graph.lineTo(i*4.63,110-Math.min(102,history[i]*1.14))
 graph.stroke()
 graph.lineTo(556,110);graph.lineTo(0,110);graph.fillStyle='#74ddc41c';graph.fill()
}
function loop(t){
 tick(Math.min(.04,(t-last)/1000));last=t;plot(t)
 if(dirty){renderer.render(scene,camera);dirty=false}
 requestAnimationFrame(loop)
}
function style(v){U.look.value=+v;mark('style',v);dirty=true}
group('model',resetModel);group('tool',tool);group('style',style);group('view',v=>{yaw=+v;pitch=v==0?0:-11;view()})
$('plus').onclick=()=>scale(zoom*1.15);$('minus').onclick=()=>scale(zoom/1.15)
$('home').onclick=home;$('help').onclick=()=>$('about').showModal();$('close').onclick=()=>$('about').close()
$('reset').onclick=()=>{
 for(const [id,,,,val] of sliders){$(id).value=val;$(id).oninput()}
 resetModel(1);style(0);tool('grab');home()
}
window.addEventListener('blur',endAll)
new ResizeObserver(resize).observe(canvas)
$('reset').click();requestAnimationFrame(loop)
