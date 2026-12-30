from compare import *
from swing import origin,orientation
from scipy.interpolate import PchipInterpolator
from math import sin,cos,radians,sqrt

clips=[dict(np.load('swing%d.npz'%i)) for i in range(2)]
hp,hf=clips[0]['hp'],clips[0]['hf']
def normals(q,f):
    a,b,c=f.T
    n=np.cross(q[b]-q[a],q[c]-q[a])
    return np.column_stack([sum(np.bincount(i,weights=v,minlength=len(q)) for i in f.T) for v in n.T])
hn=normals(hp,hf)
def R(axis,angle):return Rotation.from_euler(axis,angle,degrees=True).as_matrix()
def unit(v):return v/np.linalg.norm(v)
def ease(t,a,b):return float(smooth((t-a)/(b-a)))
V=np.array
Xaxis,Yaxis,Zaxis=np.eye(3)
W,H=1280,720
target=ctx.simple_framebuffer((W*2,H*2))
target.use()
shader=ctx.program(vertex_shader="""#version 330
in vec3 pos,normal,ref;
in float code;
out vec3 n,r;
flat out int m;
uniform vec2 scale;
void main(){
gl_Position=vec4(pos.xy*scale,-pos.z*.45,1.);
n=normal;r=ref;m=int(code);}
""",fragment_shader="""#version 330
in vec3 n,r;
flat in int m;
out vec4 color;
void main(){
vec3 N=normalize(n);if(N.z<0.)N=-N;
vec3 base=vec3(.72,.77,.82);
if(m==1)base=vec3(.245,.36,.475);
if(m==2)base=vec3(.16,.24,.33);
if(m==3)base=vec3(.90,.60,.43);
if(m==4)base=vec3(.38,.56,.64);
if(m==5)base=vec3(.95,.66,.42);
if(m==6)base=vec3(.13,.205,.27);
if(m==7){
float a=atan(r.x,-r.z);
vec2 uv=vec2(a*6.2,(r.y+.045)*36.);
vec2 cell=floor(uv);
vec2 d=abs(fract(uv)-.5);
base=mix(vec3(.56,.62,.67),vec3(.82,.85,.88),mod(cell.x+cell.y,2.));
float k=mod(cell.x+2.*cell.y,5.);
vec3 ink=k<1.?vec3(.94,.23,.34):k<2.?vec3(.10,.44,.89):k<3.?vec3(1.,.73,.08):k<4.?vec3(.03,.68,.62):vec3(.71,.29,.86);
float mark=(1.-smoothstep(.023,.05,min(d.x,d.y)))*(1.-smoothstep(.104,.147,max(d.x,d.y)));
base=mix(base,ink,mark);
if(r.y>.078)base=vec3(.16,.245,.32);
if(abs(r.y-.085)<.0025)base=vec3(.40,.78,.84);
base*=1.-.37*exp(-abs(r.x)*90.)*(1.-smoothstep(-.06,.05,r.y));
}
float shade=.44+.65*max(0.,dot(N,normalize(vec3(-.50,.76,.65))))+.10*N.z;
float rim=pow(1.-N.z,3.);
float spec=pow(max(0.,dot(N,normalize(vec3(-.32,.52,1.)))),23.);
vec3 col=base*shade+vec3(.22,.31,.38)*rim+.085*spec;
color=vec4(col,1.);}
""")
verts=ctx.buffer(reserve=12000000,dynamic=True)
faces=ctx.buffer(reserve=12000000,dynamic=True)
scene=ctx.vertex_array(shader,[(verts,'3f 3f 3f 1f','pos','normal','ref','code')],faces)
def add(q,n,idx,mat,ref=None):
    global count
    vs.append(np.column_stack((q,n,ref if ref is not None else q,np.full(len(q),mat))))
    fs.append(idx+count)
    count+=len(q)
N=32
phi=np.arange(N)*2*np.pi/N
cs,sn=np.cos(phi),np.sin(phi)
@lru_cache(None)
def strips(r):
    j=np.arange(N*(r-1))
    k=j+1-(j%N==N-1)*N
    return np.vstack([np.array([j,k,j+N]).T,np.array([k,k+N,j+N]).T])
def rings(q,mat):
    n=np.cross(np.roll(q,-1,axis=1)-np.roll(q,1,axis=1),np.gradient(q,axis=0))
    add(q.reshape(-1,3),n.reshape(-1,3),strips(len(q)),mat)
def oval(o,r,mat,rot=np.eye(3)):
    a=np.linspace(-1.56,1.56,23)[:,None]
    q=np.stack((np.cos(a)*cs,np.sin(a)+cs*0,np.cos(a)*sn),axis=-1)
    rings((q*r)@rot.T+o,mat)
def seg(a,b,r,s,mat):
    v=unit(b-a)
    u=unit(np.cross(v,Yaxis if abs(v[1])<.96 else Xaxis))
    w=np.cross(v,u)
    q=[]
    for t,d in [(-.98,.17),(-.83,.56),(-.55,.835),(-.25,.968),(0,1)]:
        q.append((a+v*r*t,r*d))
    q.extend([(a+(b-a)*.35,r*.72+s*.32),(a+(b-a)*.75,r*.26+s*.75)])
    for t,d in [(0,1),(.25,.968),(.55,.835),(.83,.56),(.98,.17)]:
        q.append((b+v*s*t,s*d))
    rings(np.array([o+radius*(cs[:,None]*u+sn[:,None]*w) for o,radius in q]),mat)
def torso(o,M,m,scale=1):
    profile=V([[0,.126,.099],[.06,.134,.105],[.14,.153,.117],[.22,.167,.124],[.295,.181,.111],[.33,.177,.091],[.363,.12,.075],[.386,.068,.064],[.399,.042,.045]])
    a=np.linspace(0,.399,30)
    dims=PchipInterpolator(profile[:,0],profile[:,1:])(a)
    q=V([np.stack((w*cs,y+sn*0,d*sn),axis=1) for y,(w,d) in zip(a,dims)])
    rings(q*scale@M.T+o,m)
    seg(o+M[:,1]*.356*scale,o+M[:,1]*.456*scale,.062,.056,0)
def head(base,M):
    oval(base,[.087,.119,.094],0,M)
    oval(base+M@V([0,-.042,.028]),[.075,.078,.079],0,M)
    oval(base+M@V([0,-.017,.096]),[.015,.025,.018],0,M)
    for sign in (-1,1):
        oval(base+M@V([sign*.084,-.014,-.005]),[.012,.025,.017],0,M)
def arm(s,w,pole,mat,r=.051):
    delta=w-s
    length=np.linalg.norm(delta)
    perp=unit(pole-delta*np.dot(pole,delta)/length**2)
    elbow=s+delta*.53+perp*sqrt(max(0,.304**2-(length*.53)**2))
    seg(s,elbow,r*1.24,r*.88,mat)
    seg(elbow,w,r*.91,.029,mat)
    cuff=w*.77+elbow*.23
    seg(cuff,w*.84+elbow*.16,.038,.036,6)
def palm(w,M,mat):
    local=(hp-origin)@orientation
    q=(local+[0,.065,.034])@M.T+w
    add(q,hn@orientation@M.T,hf,mat)
def build(k,j):
    global count,vs,fs
    count=0;vs=[];fs=[]
    t=j/480
    clip=clips[k]
    impact=.79 if k else .565
    elapsed=t-impact
    shift=ease(elapsed,0,.175)*(1-ease(elapsed,.18,.73))
    bob=(.054 if k else .009)*shift
    O=V([0,bob*.36,bob])
    tilt=R('x',22-7*shift*k)
    # Blend the thighs into the tilted pelvic block, fixing their distal ends.
    q=p+weights@clip['u'][j]
    mix=smooth((p[:,1]+.285)/.21)[:,None]
    q=q+(q@tilt.T+O-q)*mix
    keep=(p[f,1].mean(1)<.141)
    add(q,adj@np.cross(q[B]-q[A],q[C]-q[A]),f[keep],7,p)
    for sign in (-1,1):
        l=sign*.094
        seg(V([l,-.265,0]),V([l,-.461,.019]),.090,.062,2)
        seg(V([l,-.465,.019]),V([l,-.88,-.045]),.062,.043,2)
    torsoM=R('x',(55 if k else 60)-17*shift*k)
    root=O+tilt[:,1]*.11
    torso(root,torsoM,4)
    neck=root+torsoM[:,1]*.423
    head(neck+V([.012,.092,.05]),R('x',22)@R('y',46 if not k else 18))
    for sign in (-1,1):
        shoulder=root+torsoM@V([.165*sign,.298,0])
        wrist=V([sign*.197,-.209,.614])
        arm(shoulder,wrist,V([sign*.18,0,-1]),4,.045)
        palm(wrist,R('x',130),0)
    # Standing mannequin. The arm swings toward the near hip in the reference view.
    depth=clip['hand'][j]
    reach=ease(depth,-.52,-.183)
    wind=ease(t,.015,.42)*(1-ease(t,.59,.798)) if k else (1-ease(t,.03,.53))
    release=ease(t,impact+(.05 if k else .31),impact+(.34 if k else .68))
    stance=V([-.32,.057,-.426 if not k else -.49])
    M=R('y',66-17*reach)@R('x',9+9*k+6*reach)@R('z',wind*11-7*reach)
    torso(stance,M,1,1.1)
    oval(stance-[0,.092,0],[.183,.157,.13],2,M)
    for side in (-1,1):
        leg=stance+M[:,0]*side*.102-[0,.105,0]
        seg(leg,leg+[.038,-.44,-side*.105],.096,.065,2)
    head(stance+M[:,1]*.46+[.052,.112,.016],R('y',46)@R('x',25))
    pos=origin+V([0,0,depth])
    extra=V([-.025-wind*.11,.055+wind*(.218 if k else -.11)-.38*release,-.095-wind*(.49 if k else .36)+.04*release])
    extra[0]+=.14*sin(np.pi*wind)
    handM=R('y',54*wind)@R('z',(69 if k else -18)*wind-49*release)@R('x',17*wind)
    H=tilt@handM
    center=O+tilt@pos+(1-reach)*extra
    ht=(hp-origin)@H.T+center
    add(ht,hn@H.T,hf,3)
    wrist=center+H@orientation@V([0,-.063,-.033])
    arm(stance+M@V([.191,.338,0]),wrist,V([.15,-.6,-1]),1)
    other=stance+M@V([-.191,.338,0])
    if k:
        back=root+torsoM@V([-.025,.144,-.139])
        rr=torsoM@R('z',-24)
        w2=back+rr@V([0,-.065,-.034])
        arm(other,w2,V([-.3,-.3,-1]),1)
        palm(w2,rr,0)
    else:
        w2=other+V([.12,-.56,.08])
        arm(other,w2,V([-.6,0,1]),1)
        palm(w2,R('x',168),0)
    return np.vstack(vs).astype('f4'),np.vstack(fs).astype('i4')
background=Image.new('RGB',(W,H))
for y0 in range(H):
    a=(1-y0/H)**1.27
    ImageDraw.Draw(background).line((0,y0,W,y0),fill=tuple(int(b+a*d) for b,d in zip((15,24,35),(60,76,82))))
def render_frame(k,j,close=False):
    vert,idx=build(k,j)
    target.clear(0,0,0,0)
    yaw=radians((35 if k else 17) if not close else (46 if k else 30))
    cam=R('x',7)@V([[sin(yaw),0,cos(yaw)],[0,1,0],[cos(yaw),0,-sin(yaw)]])
    origin0=V([0,.24,-.073]) if not close else V([0,.031,-.035])
    scale=604 if not close else 1375
    vert[:,:3]=(vert[:,:3]-origin0)@cam.T
    vert[:,3:6]=vert[:,3:6]@cam.T
    shader['scale'].value=(scale*2/W,scale*2/H)
    verts.write(vert.tobytes())
    faces.write(idx.tobytes())
    scene.render(vertices=idx.size)
    img=Image.frombytes('RGBA',target.size,target.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).reduce(2)
    im=background.copy()
    im.paste(img,(0,0),img)
    dr=ImageDraw.Draw(im)
    def label(x,y,txt,size,col=white):
        a=caption(txt,size,col)
        im.paste(a,(x,y-size),a)
    color=gold if k else sky
    dr.rounded_rectangle((36,27,254,87),13,fill='#112131')
    label(49,55,('02    強く叩く' if k else '01    弱く叩く'),28,color)
    dr.rectangle((0,650,W,H),fill='#101b28')
    label(32,683,'HipPy',30)
    label(149,683,'FEM    /    8,964 要素',21,muted)
    label(1078,683,'0.25 ×   スロー' if close else '1.0 ×   通常速度',21)
    iscontact=clips[k]['force'][j]>0
    label(425,683,'接触中' if iscontact else ('反発・減衰' if j>410 else '接触前'),22,color if iscontact else white)
    dr.line((572,685,1028,685),fill='#415164',width=3)
    hit=np.flatnonzero(clips[k]['force']>0)
    dr.line((572+hit[0]*.475,685,572+hit[-1]*.475,685),fill=color,width=6)
    xx=572+j*.475
    dr.ellipse((xx-6,679,xx+6,691),fill=white)
    return im
if __name__=='__main__':
    if 'test' in sys.argv:
        for k in range(2):
            for a,j in enumerate([130,240 if not k else 345,310 if not k else 394,465,600]):
                render_frame(k,j).save(f'/tmp/a{k}{a}.jpg',quality=94)
            render_frame(k,394 if k else 310,True).save(f'/tmp/a{k}5.jpg',quality=94)
    else:
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','60','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-Two-Takes.mp4'],stdin=subprocess.PIPE)
        for close in (False,True):
            for k in range(2):
                seq=range(0,960,8) if not close else range(240 if k else 160,800 if k else 720,2)
                for j in seq:pipe.stdin.write(render_frame(k,j,close).tobytes())
        pipe.stdin.close()
        assert pipe.wait()==0
