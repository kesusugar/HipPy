import numpy as np, moderngl as gl, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from skimage.measure import marching_cubes
from hippy_motion import HipModel,drive_from_poses
from functools import lru_cache

def ell(a,b,c,i,j,k):
    return (((x-a)/i)**2+((y-b)/j)**2+((z-c)/k)**2)**.5*min(i,j,k)-min(i,j,k)
def union(a,b,r):
    return np.minimum(a,b)-np.maximum(r-abs(a-b),0)**2/(4*r)
x,y,z=np.ogrid[-.24:.241:.005,-.54:.501:.005,-.22:.221:.005]
body=union(ell(0,.015,0,.183,.178,.125),ell(0,.23,.015,.138,.32,.10),.05)
body=union(body,ell(0,.35,.015,.18,.16,.125),.05)
for s in (-1,1):
    leg=ell(.092*s,-.165,.002,.092,.34,.099)
    leg=union(leg,ell(.096*s,-.42,.019,.062,.22,.067),.035)
    hip=ell(.085*s,-.042,-.055,.101,.123,.101)
    body=union(body,union(leg,hip,.042),.038)
p,f,_,_=marching_cubes(body,0,spacing=(.005,)*3)
p=p- [.24,.54,.22]
f=f.astype('i4')
x,y,z=p.T
models=[HipModel(s,adult=True) for s in 'LR']
points=np.array([r for m in models for r in m.rest.values()])
dist=np.sum((p[:,None,:]-points)**2,axis=2)
weights=np.exp(-dist/(2*.031**2))
weights/=weights.sum(1)[:,None]+.055
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
weights*= (smooth((-z-.01)/.07)*smooth(abs(x)/.028)*smooth((.115-y)/.075)*smooth((y+.225)/.09))[:,None]
weights[weights<.001]=0
weights=csr_matrix(weights)
legmask=smooth((-y+.01)/.19)*np.tanh(x/.021)
A,B,C=f.T
adj=csr_matrix((np.ones(f.size),(f.flatten(),np.repeat(np.arange(len(f)),3))),shape=(len(p),len(f)))
ctx=gl.create_standalone_context(backend='egl')
ctx.enable(gl.DEPTH_TEST)
W,H=600,532
fb=ctx.simple_framebuffer((2*W,2*H))
fb.use()
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos,rest,normal;
out vec3 r,n;
void main(){
gl_Position=vec4(pos.x*3.28,(pos.y+.043)*3.28*600./532.,-pos.z,1.);
r=rest;n=normal;}
""",fragment_shader="""#version 330
in vec3 n,r;
out vec4 color;
float line(float a,float w){return 1.-smoothstep(w,w+.00075,abs(a));}
void main(){
vec3 N=normalize(n); if(N.z<0.)N=-N;
float x=abs(r.x), y=r.y, z=r.z;
float belt=y-.062-.012*smoothstep(.0,.15,x);
vec3 col=vec3(.155,.37,.50);
if(belt>0.)col=vec3(.103,.22,.335);
if(belt>.044)col=vec3(.71,.80,.85);
float patch=z+.049+.021*sin(21.*y);
if(x>.12 && patch>0. && belt<0.)col=vec3(.09,.235,.34);
float seam=line(belt+.033-.018*sin(17.*x),.00085)+line(x,.00085);
if(belt<0.)col=mix(col,vec3(.06,.16,.23),min(1.,seam)*.66);
float stripe=max(line(belt-.008,.0012),line(belt-.034,.00065));
if(x>.12 && belt<0.)stripe=max(stripe,line(patch-.009,.003));
col=mix(col,vec3(.25,.89,.82),stripe);
float grid=line(y+.045,.00042)+line(x-.09,.00042);
if(z<-.08 && belt<0.)col+=vec3(.06,.13,.13)*min(1.,grid);
float d=length(vec2(x-.09,y+.045));
if(z<-.105)col=mix(col,vec3(.72,1.,.89),max(line(d-.009,.00085),line(d,.003)));
float shade=.45+.64*max(0.,dot(N,normalize(vec3(-.55,.75,.64))))+.15*N.z;
float rim=pow(1.-N.z,3.);
float spec=pow(max(0.,dot(N,normalize(vec3(-.32,.52,1.)))),14.);
col=col*shade+vec3(.18,.38,.41)*rim+.10*spec;
col*=1.-.32*exp(-x*105.)*smoothstep(.0,.10,-z);
color=vec4(col,1.);}
""")
buf=ctx.buffer(reserve=len(p)*36)
vao=ctx.vertex_array(prog,[(buf,'3f 3f 3f','pos','rest','normal')],ctx.buffer(f.tobytes()))
def render(base,offset,rot):
    q=(base+offset)@rot.T
    norm=adj@np.cross(q[B]-q[A],q[C]-q[A])
    buf.write(np.column_stack((q,p,norm)).astype('f4').tobytes())
    fb.clear(.055,.092,.14)
    vao.render()
    return Image.frombytes('RGB',fb.size,fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((W,H),Image.Resampling.BILINEAR)

def motion(kind):
    t=np.arange(0,6,1/120)
    if kind==2:
        h=CubicSpline([0,.3,.55,.78,.98,1.18,1.30,1.47,1.75,2,3,6],[0,0,-.075,0,.139,0,-.091,-.02,0,0,0,0],bc_type='clamped')(t)
        h[t>=2]=0
        lateral=turn=roll=legs=t*0
        legs=-np.maximum(0,-h)*4
    else:
        a=t*2*np.pi*(1 if kind==0 else 1.5)
        h=(.025 if kind==0 else .038)*np.cos(2*a)
        lateral=.024*np.cos(a)
        turn=.106*np.sin(a)
        roll=.058*np.cos(a)
        legs=(.36 if kind==0 else .55)*np.sin(a)
    pos=np.column_stack((lateral,h,t*0))
    rots=Rotation.from_euler('yz',np.column_stack((turn,roll))).as_matrix()
    drives=drive_from_poses(pos,rots,120)
    for m in models:m.reset()
    deltas=np.array([[v for m in models for v in m.step(1/120,d).values()] for d in drives])
    return pos,rots,legs,deltas
motions=[motion(k) for k in range(3)]
@lru_cache(None)
def font(size):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',size,index=0)
mint='#63e7ce'
white='#edf4ff'
grey='#9baec4'
def frame(scene,i):
    k=min(scene,2)
    pos,rots,legs,ds=motions[k]
    idx=240+i*4 if k<2 else (i*4 if scene==2 else 90+i)
    yaw=[0,32,18,18][scene]
    cam=Rotation.from_euler('y',180+yaw,degrees=True).as_matrix()
    # Follow some of the vertical travel during the jump.
    move=pos[idx].copy()
    if k==2:move[1]*=.55
    a=legs[idx]*(legmask if k!=2 else abs(legmask))
    base=p.copy()
    base[:,1]=y*np.cos(a)-z*np.sin(a)
    base[:,2]=y*np.sin(a)+z*np.cos(a)
    base+=move@rots[idx]
    canvas=Image.new('RGB',(1200,816),'#0a121e')
    dr=ImageDraw.Draw(canvas)
    def label(x,y,s,size,color=white,anchor='lm'):
        dr.text((x,y),s,font=font(size),fill=color,anchor=anchor)
    label(34,39,'HipPy',34,mint)
    label(169,41,'/   MOTION STUDY',17,grey)
    label(600,38,['01   歩行','02   ランニング','03   ジャンプ着地','04   着地リプレイ'][scene],28,white,'mm')
    label(1165,39,'0.25 ×   スロー' if scene==3 else '1.0 ×   通常速度',19,grey,'rm')
    for j in range(2):
        panel=render(base,weights@ds[idx] if j else 0,cam@rots[idx])
        canvas.paste(panel,(600*j,133))
        dr.rectangle((600*j,79,600*j+600,132),fill='#142237')
        label(300+600*j,105,['OFF   /   追加の揺れなし','ON   /   HipPy 標準設定'][j],23,mint if j else white,'mm')
    dr.line((600,80,600,664),fill='#33465d',width=2)
    label(34,710,'左の H00 上下変位',20,grey)
    label(34,758,f'{ds[idx,0,1]*1000:+05.1f} mm',33,mint)
    dr.line((280,738,1160,738),fill='#40556a',width=2)
    vals=ds[max(0,idx-180):idx+1,0,1]
    coords=[(1160-(len(vals)-1-j)*880/180,738-v*1600) for j,v in enumerate(vals)]
    dr.line(coords,fill=mint,width=4)
    xx,yy=coords[-1]
    dr.ellipse((xx-6,yy-6,xx+6,yy+6),fill=mint)
    return canvas
if __name__=='__main__':
    if 'test' in sys.argv:
        for k in range(4):frame(k,38).save(f'/tmp/view{k}.png')
    else:
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1200x816','-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy.mp4'],stdin=subprocess.PIPE)
        for scene,n in enumerate([90,100,75,150]):
            for i in range(n):proc.stdin.write(frame(scene,i).tobytes())
        proc.stdin.close()
        assert proc.wait()==0
