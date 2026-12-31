import {ranks,rankFor} from './ranks.mjs'
import {palms} from './palms.js'
import * as T from 'three'
import {createIcons,Activity,Footprints,CircleHelp} from 'lucide'
createIcons({icons:{Activity,Footprints,CircleHelp}})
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
 const res=await fetch(url,{mode:'same-origin',credentials:'omit',redirect:'error'})
 if(!res.ok)throw Error(url)
 return url.endsWith('.bin')?new Response(res.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer():res.arrayBuffer()
}
async function start(){
 const [buf,foot,hand,handData]=await Promise.all(['data.bin','foot.wav','B.wav','hand.dat'].map(load))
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
 const hands=palms(scene,handData),targets=[...document.querySelectorAll('.target')],arrows=[...document.querySelectorAll('.arrow')]
 let sx,sy,dirty=true,mode='ready',pace=1,events=[],playing=new Set()
 const now=()=>ac.currentTime
 const endX=.09,endY=.121
 const place=(el,x,y)=>{el.style.left=(50+x*50/sx)+'%';el.style.top=(50-y*50/sy)+'%'}
 function layout(){
  const w=canvas.clientWidth,h=canvas.clientHeight
  renderer.setPixelRatio(Math.min(1.75,devicePixelRatio));renderer.setSize(w,h,false)
  sy=Math.max(.355*h/Math.max(120,h-72),.295*h/w);sx=sy*w/h
  Object.assign(camera,{left:-sx,right:sx,top:sy,bottom:-sy});camera.updateProjectionMatrix()
  hands.forEach((a,i)=>{
   a.x=a.homeX=a.sign*Math.min(.31,sx*.68);a.y=a.homeY=-Math.min(.225,sy*.42)
   a.id=null;a.release=-1
   place(targets[i],a.sign*endX,endY)
   targets[i].style.width=targets[i].style.height=(.094*w/(sx*2))+'px'
   place(arrows[i],a.homeX*.77,a.homeY+.16)
  })
  dirty=true
 }
 layout();new ResizeObserver(layout).observe(canvas)
 let startAt,next,previous,beat,score,tries,good,perfect,combo,best,errors,paceTime,lastUpdate,used,feedback
 function goal(t){return 1+3*Math.min(1,Math.max(0,(t-3)/24))}
 function uiPace(t){
  const g=goal(t)
  $('marker').style.left='calc('+((g-.5)/4.5*100)+'% + '+(8-16*(g-.5)/4.5)+'px)'
  $('goal').value=g.toFixed(1)+' 回/秒'
  $('speed').style.color=Math.abs(g-pace)<=.35?'#83e8dc':'#ffab84'
 }
 function play(kind,at){
  const node=ac.createBufferSource()
  node.buffer=audio[kind?1:0];node.connect(master);node.start(at,kind?.041:.013)
  playing.add(node);node.onended=()=>playing.delete(node)
  events.push({kind,t:at})
  dirty=true
 }
 function tick(){
  if(mode!=='run')return
  const t=now(),age=t-startAt
  if(age>=30){finish();return}
  if(Math.abs(pace-goal(age))<=.35)paceTime+=t-lastUpdate
  lastUpdate=t
  if(t>=next){
   if(!scheduled)play(0,t);previous=next;beat++;next+=1/pace
   if(next<t)next=t+1/pace
   scheduled=false
  }
  if(!scheduled&&next<=t+.10&&next<startAt+30){play(0,next);scheduled=true}
 }
 let scheduled=false
 setInterval(tick,16)
 $('pace').oninput=()=>{
  tick()
  const v=+$('pace').value,t=now()
  if(mode==='run'&&!scheduled)next=t+(next-t)*pace/v
  pace=v;$('speed').value=v.toFixed(1)+' 回/秒';uiPace(mode==='run'?t-startAt:0)
 }
 function resetHands(){
  for(const a of hands){a.id=null;a.x=a.homeX;a.y=a.homeY;a.release=-1}
  dirty=true
 }
 function begin(){
  ac.resume();resetHands()
  startAt=now();lastUpdate=startAt;next=startAt+.95;previous=-100;scheduled=false;mode='run'
  beat=score=tries=good=perfect=combo=best=errors=paceTime=feedback=0;used=new Set()
  $('score').textContent='0';$('combo').textContent='0 COMBO'
  $('auto').textContent='一時停止';$('foot').classList.add('active')
  $('msg').textContent='輪が重なる瞬間にスワイプ'
 }
 function pause(){
  if(mode!=='run')return
  mode='pause';ac.suspend();resetHands()
  $('auto').textContent='再開';$('msg').textContent='一時停止中'
 }
 function resume(){
  ac.resume();mode='run';$('auto').textContent='一時停止'
 }
 $('foot').onclick=()=>mode==='run'?pause():mode==='pause'?resume():begin()
 document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()})
 function strike(a,dist){
  const t=now();tick();if(mode!=='run')return
  play(a.sign===1?1:2,t)
  const early=next-t<t-previous,err=t-(early?next:previous),key=(beat+Number(early))+'/'+a.sign
  const tolerance=Math.min(.17,.40/pace)
  const dup=used.has(key),ok=!dup&&Math.abs(err)<=tolerance
  const precise=ok&&Math.abs(err)<=tolerance*.54&&dist<.045
  tries++;errors+=Math.abs(err)
  let delta=-30
  if(ok){
   used.add(key);good++;combo++;best=Math.max(combo,best)
   if(precise)perfect++
   delta=(precise?120:75)+(Math.abs(pace-goal(t-startAt))<=.35?30:0)+Math.min(combo-1,8)*5
  }else combo=0
  score+=delta
  $('score').textContent=score;$('combo').textContent=combo+' COMBO'
  $('reward').textContent=ok?'+'+delta+' ❤️':'−30 💔'
  $('reward').animate([{opacity:1,transform:'translateY(9px)'},{opacity:1,offset:.7},{opacity:0,transform:'translateY(-8px)'}],{duration:650})
  $('msg').textContent=(precise?'PERFECT':ok?'GOOD':dup?'同じ拍です':err<0?'少し早い':'少し遅い')+'　'+Math.round(Math.abs(err)*1000)+' ms'
  feedback=t+.72
 }
 function point(e){
  const b=canvas.getBoundingClientRect()
  return [((e.clientX-b.left)/b.width*2-1)*sx,(1-2*(e.clientY-b.top)/b.height)*sy]
 }
 canvas.onpointerdown=e=>{
  if(mode!=='run')return
  const [x,y]=point(e),a=hands[+(x>0)]
  if(a.id!==null||Math.abs(x-a.homeX)>.118||Math.abs(y-a.homeY)>.151)return
  canvas.setPointerCapture(e.pointerId)
  a.id=e.pointerId;a.release=-1;a.x0=x;a.y0=y;a.x=a.homeX;a.y=a.homeY
 }
 function release(a){
  a.id=null;a.release=now();a.rx=a.x;a.ry=a.y
 }
 function move(e){
  const a=hands.find(h=>h.id===e.pointerId)
  if(!a)return
  const [x,y]=point(e),tx=a.sign*endX,ty=endY
  // Sweep the segment so fast swipes cannot jump across the target.
  const dx=x-a.x,dy=y-a.y
  const u=T.MathUtils.clamp(((tx-a.x)*dx+(ty-a.y)*dy)/(dx*dx+dy*dy||1),0,1)
  const dist=Math.hypot(a.x+u*dx-tx,a.y+u*dy-ty)
  a.x=x;a.y=y
  if(dist<.046&&Math.hypot(x-a.x0,y-a.y0)>.075){
   a.x=tx;a.y=ty;a.hit=now();release(a);strike(a,dist)
  }
 }
 canvas.onpointermove=move
 canvas.onpointerup=e=>{move(e);cancel(e)}
 function cancel(e){const a=hands.find(h=>h.id===e.pointerId);if(a)release(a)}
 canvas.onpointercancel=canvas.onlostpointercapture=cancel
 for(const rank of ranks){
  const row=document.createElement('div')
  row.dataset.rank=rank.letter
  row.style.setProperty('--ink',rank.color)
  const label=document.createElement('b')
  label.textContent=rank.letter+'　'+rank.title
  row.append(label,document.createElement('br'),rank.rule)
  $('rules').append(row)
 }
 let result=false
 function modal(caption,title,total,stats,comment,label){
  for(let [id,text] of Object.entries({caption,title,total,stats,comment,ok:label}))$(id).textContent=text
  $('rank').hidden=$('guide').hidden=!result
  $('guide').open=false
  $('dialog').showModal()
  $('dialog').scrollTop=0
 }
 $('help').onclick=()=>{
  pause();result=false
  modal('HOW TO PLAY','輪を合わせて、手をスワイプ','','','足で開始すると自動で拍が刻まれます。ピンクの輪が白い輪に重なる瞬間に、手を同じ側の輪へ。片手でも両手でも、好きな拍だけ狙えます。正確なら120点、許容内なら75点。▼にペースを合わせると30点追加。連続成功で最大40点追加。拍のずれや同じ手での重複は30点減点です。変位はFEMの計算結果を重ねた近似で、得点はリズムの評価です。','閉じる')
 }
 $('ok').onclick=()=>{$('dialog').close();if(result)begin()}
 function finish(){
  mode='ready';result=true
  for(const n of playing)n.stop()
  events=[];resetHands()
  const rate=tries?good/tries:0,follow=Math.round(100*paceTime/30)
  const rank=rankFor({good,rate,follow,pace,perfect,best})
  const {title}=rank
  $('rank').textContent=rank.letter
  $('rank').style.setProperty('--ink',rank.color)
  $('rank').setAttribute('aria-label',rank.letter+'ランク')
  for(const row of $('rules').children)row.classList.toggle('earned',row.dataset.rank===rank.letter)
  const note=tries?'拍との平均のずれは約'+Math.round(errors/tries*1000)+'ミリ秒でした。'+
    (rate<.7?'まずは毎拍を追わず、2〜3拍おきに輪が重なる瞬間を狙いましょう。':follow<70?'打撃のタイミングは安定しています。次は▼の移動に合わせ、ペースを少しずつ上げてみましょう。':'拍とペースの両方をよく捉えています。次は左右を交互に使い、精度を保てるか確かめましょう。'):
    '今回は手の接触がありませんでした。画面下の手から同じ側の輪まで、指を離さずに動かしてみましょう。'
  modal('30 SEC  /  RESULT',title,score+' 点','成功 '+good+' / '+tries+'　最大連続 '+best+'　ペース一致 '+follow+'%',note,'もう一度プレイ')
  $('foot').classList.remove('active');$('auto').textContent='足でスタート　·　30秒'
  $('clock').textContent='00:00';$('bar').style.width='0%';$('pace').value=1;$('pace').oninput()
  $('msg').textContent='もう一度挑戦できます'
 }
 function animateHands(t){
  const run=mode==='run'
  if(run){
   let age=t-startAt
   $('clock').textContent='00:'+String(Math.ceil(Math.max(0,30-age))).padStart(2,'0')
   $('bar').style.width=Math.max(0,100-age*100/30)+'%'
   uiPace(age)
   if(t>feedback)$('msg').textContent=Math.abs(goal(age)-pace)>.35?(pace<goal(age)?'ペースを上げよう ↗':'ペースを下げよう ↘'):'輪が重なる瞬間にスワイプ'
  }
  hands.forEach((a,i)=>{
   const d=t-a.release,reach=a.id!==null
   if(a.release>=0){
    const f=T.MathUtils.smoothstep(d,.06,.3)
    a.x=a.rx+(a.homeX-a.rx)*f;a.y=a.ry+(a.homeY-a.ry)*f
    if(d>=.3)a.release=-1
   }
   const impact=Math.max(0,1-Math.abs(t-(a.hit??-2)-.033)*12)
   a.model.position.set(a.x,a.y,.30-.118*impact)
   a.model.rotation.set(-.22+.20*impact,-a.sign*.14,-a.sign*(-.42-.18*impact))
   const scale=.89+.08*Number(reach)-.05*impact
   a.model.scale.set(scale*a.sign,scale,scale)
   arrows[i].hidden=reach||a.release>=0||run&&t-startAt>3
   targets[i].style.opacity=impact>0?'.12':'1'
   const ring=targets[i].firstChild
   ring.style.transform='scale('+(run?t-previous<.045?1:1+Math.max(0,next-t)*pace*.88:1.32)+')'
   ring.style.opacity=run?1-Math.min(1,(next-t)*pace)*.69:.55
   targets[i].style.background=run&&t-previous<.09?'#ff8ca993':'transparent'
  })
 }
 function draw(){
  requestAnimationFrame(draw)
  if(!dirty&&!events.length&&mode!=='run')return;tick();animateHands(now())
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
  mesh.rotation.set(.12,0,0);mesh.position.z=-travel;mesh.position.y=-travel*.45
  renderer.render(scene,camera)
 }
 $('msg').textContent='手を同じ側の輪へスワイプ';$('foot').disabled=false;draw()
}
start().catch(err=>{console.error(err);$('msg').textContent='読み込みに失敗しました。Safariで再読み込みしてください。'})
