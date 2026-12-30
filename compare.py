"""Render FEM and reduced trajectories without rescaling the displacement."""
import sys,subprocess
import numpy as np
import moderngl as gl
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.sparse import csr_matrix
from skimage.measure import marching_cubes
from functools import lru_cache
from solid import shape

vol=np.load('volume.npz')
ids=vol['ids']
X=vol['X']
h=.006
x,y,z=np.ogrid[-.24:.241:h,-.33:.241:h,-.22:.221:h]
p,f,_,_=marching_cubes(shape(x,y,z),0,spacing=(h,)*3)
p-=[.24,.33,.22]
f=f.astype('i4')
x,y,z=p.T
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
dist,near=cKDTree(X).query(p,32)
w=np.exp(-.5*(dist/.016)**2)
w=w/(w.sum(1)[:,None]+1e-6)
mask=smooth((.11-y)/.05)*smooth((y+.21)/.055)*smooth((-z-.017)/.05)
weights=csr_matrix(((w*mask[:,None]).ravel(),near.ravel(),np.arange(len(p)+1)*32),shape=(len(p),len(X)))
weights.eliminate_zeros()
A,B,C=f.T
adj=csr_matrix((np.ones(f.size),(f.flatten(),np.repeat(np.arange(len(f)),3))),shape=(len(p),len(f)))
ctx=gl.create_standalone_context(backend='egl')
ctx.enable(gl.DEPTH_TEST)
W,H=540,604
fb=ctx.simple_framebuffer((W*2,H*2))
fb.use()
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos,rest,normal;
out vec3 r,n;
void main(){
gl_Position=vec4(pos.x*3.34,(pos.y+.045)*3.34*540./604.,-pos.z,1.);
n=normal;r=rest;}
""",fragment_shader="""#version 330
in vec3 n,r;
out vec4 color;
void main(){
vec3 N=normalize(n); if(N.z<0.)N=-N;
float x=r.x,y=r.y,z=r.z;
float angle=atan(x,-z);
vec2 uv=vec2(angle*6.2,(y+.045)*36.);
vec2 cell=floor(uv);
vec2 d=abs(fract(uv)-.5);
float checker=mod(cell.x+cell.y,2.);
vec3 base=mix(vec3(.57,.62,.66),vec3(.8,.83,.86),checker);
float k=mod(cell.x+2.*cell.y,5.);
vec3 ink=k<1.?vec3(.94,.23,.34):k<2.?vec3(.10,.44,.89):k<3.?vec3(1.,.73,.08):k<4.?vec3(.03,.68,.62):vec3(.71,.29,.86);
float mark=(1.-smoothstep(.025,.053,min(d.x,d.y)))*(1.-smoothstep(.117,.15,max(d.x,d.y)));
base=mix(base,ink,mark);
float border=min(.24-y,y+.33);
if(border<.008)base=vec3(.21,.31,.4);
float shade=.38+.60*max(0.,dot(N,normalize(vec3(-.53,.68,.72))))+.14*N.z;
float rim=pow(1.-N.z,3.);
float spec=pow(max(0.,dot(N,normalize(vec3(-.32,.52,1.)))),18.);
vec3 col=base*shade+vec3(.28,.38,.45)*rim+.09*spec;
col*=1.-.48*exp(-abs(x)*87.)*smoothstep(.0,.10,-z)*(1.-smoothstep(-.04,.08,y));
color=vec4(col,1.);}
""")
buf=ctx.buffer(reserve=len(p)*36)
vao=ctx.vertex_array(prog,[(buf,'3f 3f 3f','pos','rest','normal')],ctx.buffer(f.tobytes()))
def render(base,offset,rot):
    q=base+(weights@offset)@rot.T
    norm=adj@np.cross(q[B]-q[A],q[C]-q[A])
    buf.write(np.column_stack((q,p,norm)).astype('f4').tobytes())
    fb.clear(0,0,0,0)
    vao.render()
    return Image.frombytes('RGBA',fb.size,fb.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).reduce(2)

@lru_cache(None)
def font(size):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',size,index=0)
@lru_cache(None)
def caption(txt,size,col):
    ft=font(size)
    im=Image.new('RGBA',(int(ft.getlength(txt))+12,2*size))
    ImageDraw.Draw(im).text((im.width//2,size),txt,font=ft,fill=col,anchor='mm')
    return im
sky='#61defb'
gold='#ffc05f'
white='#f2f7ff'
muted='#abc2d4'
bg=Image.new('RGB',(1080,1080),'#101c29')
for j in range(H):
    t=(1-j/H)**1.3
    ImageDraw.Draw(bg).line((0,172+j,1080,172+j),fill=tuple(int(c+t*d) for c,d in zip((21,32,45),(52,65,71))))
@lru_cache(1)
def load(name):
    with np.load(name+'.npz') as file:
        return dict(file)
def frame(scene,i):
    name=['run','run','shift','jump'][scene]
    data=load(name)
    j=[120+4*i,120+2*i,120+2*i,144+2*i][scene]
    yaw=[0,47*np.sin(np.pi*i/180),-25,58][scene]
    cam=Rotation.from_euler('y',180+yaw,degrees=True).as_matrix()
    rot=cam@data['R'][j]
    move=data['pos'][j]*[.25,.34 if scene==3 else .75,1]
    base=p.copy()
    if scene<2:
        a=.39*np.sin(j*np.pi/40)*smooth((-y-.045)/.22)*np.tanh(x/.021)
        base[:,1]=y*np.cos(a)-z*np.sin(a)
        base[:,2]=y*np.sin(a)+z*np.cos(a)
    base=base@rot.T+move@cam.T
    im=bg.copy()
    dr=ImageDraw.Draw(im)
    def label(cx,cy,txt,size,col=white):
        a=caption(txt,size,col)
        im.paste(a,(int(cx-a.width/2),int(cy-a.height/2)),a)
    label(107,52,'HipPy',44,white)
    label(540,52,['ランニング','ランニング','左右の重心移動','ジャンプ着地'][scene],38)
    label(956,52,'1.0 ×' if scene==0 else '0.5 ×',32,muted)
    for k,(model,col,text) in enumerate([('fem',sky,'FEM   /   8,964 要素'),('lite',gold,'軽量版   /   36 成分')]):
        label(270+540*k,133,text,31,col)
        panel=render(base,data[model][j],rot)
        im.paste(panel,(540*k,172),panel)
    dr.line((540,172,540,775),fill='#708897',width=1)
    axis=0 if scene==2 else 1
    diff=1000*(data['fem'][j,ids]-data['lite'][j,ids])
    rms=np.sqrt(np.mean(np.sum(diff**2,axis=1)))
    label(252,826,'左中央の'+('左右' if axis==0 else '上下')+'変位  (mm)',29)
    label(801,826,'38点の誤差  '+f'{rms:.2f} mm',29)
    for val in (-40,0,40):
        yy=949-2*val
        label(51,yy,str(val),19,muted)
        dr.line((94,yy,1029,yy),fill='#506778' if not val else '#27394a')
    for model,col in [('fem',sky),('lite',gold)]:
        values=data[model][j-120:j+1,ids[0],axis]
        pts=[(94+935*k/120,949-2000*v) for k,v in enumerate(values)]
        if model=='fem':dr.line(pts,fill=col,width=5)
        else:
            for k in range(0,120,3):dr.line(pts[k:k+3],fill=col,width=3)
        xx,yy=pts[-1]
        r=8 if model=='fem' else 5
        dr.ellipse((xx-r,yy-r,xx+r,yy+r),fill=col)
    label(558,1051,'過去 1 秒   •   骨盤基準   /   誤差は各時点の3次元 RMS',19,muted)
    return im
if __name__=='__main__':
    if 'test' in sys.argv:
        for k in range(4):frame(k,64).save(f'/tmp/sample{k}.png')
    else:
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1080','-r','30','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-FEM.mp4'],stdin=subprocess.PIPE)
        for k,n in enumerate([90,180,180,168]):
            for i in range(n):pipe.stdin.write(frame(k,i).tobytes())
        pipe.stdin.close()
        assert pipe.wait()==0
