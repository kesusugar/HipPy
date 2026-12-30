import * as T from 'three'
export function palms(scene,buf){
 const n=new Uint32Array(buf,0,1)[0],geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(new Float32Array(buf,4,3*n),3))
 geo.setIndex(new T.BufferAttribute(new Uint16Array(buf,4+n*12),1))
 geo.computeVertexNormals()
 const material=new T.ShaderMaterial({side:T.DoubleSide,
 vertexShader:`varying vec3 p,n;
 void main(){p=position;n=normalMatrix*normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
 fragmentShader:`varying vec3 p,n;
 void main(){
 vec3 N=normalize(n);if(N.z<0.)N=-N;
 float d=dot(N,normalize(vec3(-.42,.65,.78)));
 vec3 col=mix(vec3(.49,.223,.177),vec3(.935,.696,.56),smoothstep(-.65,1.,d));
 float y=p.y;
 float joint=0.;
 for(int i=0;i<4;i++){
 vec3 a=i==0?vec3(-.031,.079,-.012):i==1?vec3(-.010,.089,-.003):i==2?vec3(.011,.083,.006):vec3(.031,.063,.015);
 float t=(y-.032)/a.y;
 float dx=p.x-a.x-t*a.z;
 float dist=min(abs(t-.46),abs(t-.73));
 joint+=exp(-pow(abs(dx)/.008,2.))*(.13*exp(-dist*16.)+.10*exp(-abs(t)*9.)+.18*exp(-dist*68.)*(.5+.5*cos(dist*320.)));
 }
 col*=1.-joint*vec3(.42,.86,1.);
 col+=vec3(.09,.07,.06)*pow(max(0.,dot(N,normalize(vec3(-.35,.42,.91)))),17.);
 col+=vec3(.19,.16,.22)*pow(1.-N.z,3.);
 col*=1.-.45*smoothstep(.034,.18,-y);
 gl_FragColor=vec4(col,1.);
 }`})
 const nails=new T.MeshStandardMaterial({color:0xe5ac9b,roughness:.36})
 const light=new T.DirectionalLight(0xfff4ed,1.8);light.position.set(-2,4,5)
 scene.add(light,new T.AmbientLight(0xffeee8,1.4))
 return [-1,1].map(sign=>{
  const model=new T.Group()
  model.add(new T.Mesh(geo,material))
  for(const [x,y,z,rz,w] of [[-.042,.11,.006,.15,1],[-.013,.12,.006,.034,1],[.016,.114,.006,-.072,1],[.045,.094,.005,-.24,.84],[-.072,.034,.001,.51,1.13]]){
   const nail=new T.Mesh(new T.SphereGeometry(1,16,10),nails)
   nail.position.set(x,y,z);nail.scale.set(.0056*w,.0075*w,.0017);nail.rotation.set(-.13,0,rz)
   model.add(nail)
  }
  scene.add(model)
  return {model,sign,x:0,y:0,id:null,release:-1}
 })
}
