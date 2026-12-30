import * as T from 'three'
import {createIcons,Activity,Footprints,Hand,RotateCcw} from 'lucide'
createIcons({icons:{Activity,Footprints,Hand,RotateCcw}})
const $=id=>document.getElementById(id), canvas=document.querySelector('canvas')
const vertexShader=`
attribute vec3 ref;
attribute float magnitude;
varying vec3 n,r;
varying float mag;
void main(){
 r=ref;mag=magnitude;n=normalMatrix*normal;
 gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
}`
const fragmentShader=`
varying vec3 n,r;varying float mag;
void main(){
 vec3 N=normalize(n);if(N.z<0.)N=-N;
 float x=r.x,y=r.y,z=r.z;
 float leg=smoothstep(.116,.265,-y);
 float u=mix(atan(x,-z)*6.55,atan(x-sign(x)*.096,.005-z)*3.93+sign(x)*3.55,leg);
 vec2 g=vec2(u*2.,y*74.);
 vec2 d=abs(fract(g-.5)-.5)/max(fwidth(g),vec2(.0001));
 float line=1.-smoothstep(.05,1.,min(d.x,d.y));
 vec3 h=mix(vec3(.105,.24,.36),vec3(.05,.66,.72),smoothstep(0.,.004,mag));
 h=mix(h,vec3(.99,.82,.22),smoothstep(.004,.014,mag));
 h=mix(h,vec3(1.,.21,.09),smoothstep(.014,.032,mag));
 float light=max(0.,dot(N,normalize(vec3(-.62,.76,.59))));
 float ao=1.-.46*exp(-abs(x)*87.)*smoothstep(.0,.09,-z)*(1.-smoothstep(-.04,.08,y));
 gl_FragColor=vec4((h*(.58+.49*light)+vec3(.26,.39,.43)*line*.65+vec3(.21,.39,.46)*pow(1.-N.z,3.))*ao,1.);
}`
async function load(url){
 const res=await fetch(url)
 if(!res.ok)throw Error(url)
 return url.endsWith('.bin')?new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer():res.arrayBuffer()
}
async function start(){
 const [buf,foot,hand]=await Promise.all(['data.bin','foot.wav','B.wav'].map(load))
 const ac=new (window.AudioContext||window.webkitAudioContext)({latencyHint:'interactive'})
 const audio=await Promise.all([foot,hand].map(x=>ac.decodeAudioData(x)))
 const master=ac.createGain(),limiter=ac.createDynamicsCompressor()
 limiter.threshold.value=-5;limiter.ratio.value=12;limiter.knee.value=4
 master.connect(limiter).connect(ac.destination)
 function volume(){master.gain.value=$('vol').value/100;$('level').value=$('vol').value+'%'}
 $('vol').oninput=volume;volume()
 const [N,K,L]=new Uint32Array(buf,0,3),stride=N*3
 const input=new Float32Array(buf,12,N*6),base=new Float32Array(stride),ref=base.slice()
 for(let i=0;i<N;i++){
  base.set(input.subarray(i*6,i*6+3),3*i)
  ref.set(input.subarray(i*6+3,i*6+6),3*i)
 }
 const pos=base.slice(),mag=new Float32Array(N),disp=new Float32Array(stride)
 const geo=new T.BufferGeometry()
 geo.setIndex(new T.BufferAttribute(new Uint16Array(buf,12+N*24,K),1))
 const frames=new Int8Array(buf,12+N*24+K*2)
 for(let [name,v,k] of [['position',pos,3],['magnitude',mag,1],['ref',ref,3]])geo.setAttribute(name,new T.BufferAttribute(v,k))
 const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,10)
 camera.position.z=2
 const mesh=new T.Mesh(geo,new T.ShaderMaterial({vertexShader,fragmentShader,side:T.DoubleSide}))
 scene.add(mesh)
 let angle=.34,drag=null,dirty=true
 new ResizeObserver(()=>{
  const w=canvas.clientWidth,h=canvas.clientHeight
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.setSize(w,h,false)
  let sy=Math.max(.374*h/Math.max(100,h-85),.27*h/w),sx=sy*w/h
  Object.assign(camera,{left:-sx,right:sx,top:sy,bottom:-sy});camera.updateProjectionMatrix();dirty=true
 }).observe(canvas)
 canvas.onpointerdown=e=>{drag=e.clientX;canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=e=>{if(drag!==null){angle=T.MathUtils.clamp(angle+(e.clientX-drag)*.009,-1.38,1.38);drag=e.clientX;dirty=true}}
 canvas.onlostpointercapture=()=>drag=null
 $('reset').onclick=()=>{angle=.34;dirty=true}
 let running=false,pace=2,next=0,flash,events=[],pending=new Set()
 const now=()=>ac.currentTime
 function hit(kind,at=now()){
  const node=ac.createBufferSource()
  node.buffer=audio[kind?1:0];node.connect(master);node.start(at,kind ? .041 : .013)
  pending.add(node);node.onended=()=>pending.delete(node)
  events.push({kind,t:at,node})
  if(events.length>16)events.shift()
  dirty=true
 }
 function tick(){
  if(!running)return
  const t=now()
  if(next<t)next=t
  if(next<t+.11){hit(0,next);next+=1/pace}
 }
 setInterval(tick,18)
 $('pace').oninput=()=>{
  const value=+$('pace').value
  const t=now()
  if(running)next=t+Math.max(0,next-t)*pace/value
  pace=value;$('speed').value=pace.toFixed(1)+' 回/秒'
 }
 function toggle(){
  running=!running
  $('foot').setAttribute('aria-pressed',running)
  $('auto').textContent=running?'自動停止':'自動開始'
  $('state').textContent=running?'AUTO':'READY'
  if(running){next=now();tick()}
  else events=events.filter(e=>{
   if(e.t<=now())return true
   e.node.stop();return false
  })
 }
 function bind(id,fn){
  const b=$(id)
  function fire(){if(ac.state!=='running')ac.resume();fn()}
  b.onpointerdown=e=>{if(e.button===0&&!b.disabled)fire()}
  b.onclick=e=>{if(!e.detail)fire()}
  b.disabled=false
 }
 bind('foot',toggle)
 bind('hand',()=>{
  hit(Math.random()<.5?1:2);$('hand').classList.add('flash')
  clearTimeout(flash);flash=setTimeout(()=>$('hand').classList.remove('flash'),115)
 })
 document.addEventListener('visibilitychange',()=>{
  if(document.hidden){if(running)toggle();events=[];dirty=true;for(const n of pending)n.stop()}
 })
 function draw(){
  requestAnimationFrame(draw)
  if(!dirty&&!events.length)return
  dirty=false;disp.fill(0)
  let travel=0,t=now()
  events=events.filter(e=>(t-e.t)*120<L-1)
  for(let e of events){
   // Start on contact. Compress the longer bilateral stroke for rapid playback.
   const age=(t-e.t)*120
   if(age<0)continue
   const frame=e.kind?2+age:4+age*1.8
   if(frame>=L-1)continue
   const j=Math.floor(frame),q=frame-j,o=(e.kind*L+j)*stride
   const gain=Math.min(1,(L-1-frame)/12)/3200
   if(!e.kind)travel+=.012*Math.exp(-(((frame-24)/22)**2))
   for(let i=0;i<stride;i++)disp[i]+=gain*((1-q)*frames[o+i]+q*frames[o+stride+i])
  }
  for(let j=0,i=0;j<N;j++,i+=3){
   const d=Math.sqrt(disp[i]**2+disp[i+1]**2+disp[i+2]**2)
   const k=d>.038?.038/d:1
   mag[j]=d*k
   for(let m=i;m<i+3;m++)pos[m]=base[m]+disp[m]*k
  }
  geo.attributes.position.needsUpdate=geo.attributes.magnitude.needsUpdate=true
  geo.computeVertexNormals()
  mesh.rotation.set(.12,angle,0);mesh.position.z=-travel;mesh.position.y=-travel*.45
  renderer.render(scene,camera)
 }
 $('hint').hidden=true;$('state').textContent='READY';draw()
}
start().catch(err=>{console.error(err);$('hint').textContent='読み込みに失敗しました。Safariで再読み込みしてください。'})
