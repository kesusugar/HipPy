"""Waist and both thighs, oblique rear camera. Surface grid and displacement overlay."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation
from scipy.integrate import cumulative_trapezoid
from skimage.measure import marching_cubes
from pathlib import Path
from thigh import volume,shape
import moderngl as gl
import sys,subprocess
def ease(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)
X=volume()[0]
h=.004
x,y,z=np.ogrid[-.232:.233:h,-.436:.213:h,-.212:.201:h]
p,f,_,_=marching_cubes(shape(x,y,z),0,spacing=(h,)*3)
p=(p- [.232,.436,.212]).astype('f4')
f=f.astype('i4')
x,y,z=p.T
# Integrate a varying tangent along the waist and legs. This keeps the
# thigh axes near vertical while the lumbar region inclines forward.
def theta(y):return np.radians(-6+33*ease((y+.222)/.177)+28*ease((y-.033)/.15))
grid=np.linspace(-.45,.24,1000)
def path(v):
    w=cumulative_trapezoid(v,grid,initial=0)
    return np.interp(y,grid,w)-np.interp(0,grid,w)
s,c=np.sin(theta(y)),np.cos(theta(y))
posed=np.c_[x*(1+.065*ease((-y-.12)/.26)),path(np.cos(theta(grid)))-z*s,path(np.sin(theta(grid)))+z*c].astype('f4')
mask=ease((-.017-z)/.045)*ease((.146-y)/.045)*ease((y+.376)/.055)
keep=np.where(mask>0)[0]
dist,near=cKDTree(X).query(p[keep],24)
weight=np.exp(-.5*(dist/.0073)**2)
weight/=weight.sum(1)[:,None]+1e-6
weight*=mask[keep,None]
skin=csr_matrix((weight.ravel().astype('f4'),(np.repeat(keep,24),near.ravel())),shape=(len(p),len(X)))
a,b,d=f.T
adj=csr_matrix((np.ones(f.size,dtype='f4'),(f.flatten(),np.repeat(np.arange(len(f)),3))),shape=(len(p),len(f)))
W,H=1080,1350
ctx=gl.create_standalone_context(backend='egl')
target=ctx.framebuffer([ctx.renderbuffer((W,H)) for _ in range(2)],ctx.depth_renderbuffer((W,H)))
target.use()
ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos,ref,normal;in float disp;
out vec3 n,r;out float mag;
void main(){gl_Position=vec4(pos.x*3.08,-pos.y*2.464,-pos.z,1.);
n=normal;r=ref;mag=disp;}
""",fragment_shader="""#version 330
in vec3 n,r;in float mag;
layout(location=0) out vec4 mainView;
layout(location=1) out vec4 contour;
void main(){
 vec3 N=normalize(n);if(N.z<0.)N=-N;
 float x=r.x, y=r.y, z=r.z;
 float angle=atan(x,-z);
 float leg=smoothstep(.116,.265,-y);
 float legangle=atan(x-sign(x)*.096,.005-z);
 float u=mix(angle*6.55,legangle*3.93+sign(x)*3.55,leg);
 vec2 uv=vec2(u,(y+.05)*37.);
 vec2 cells=floor(uv);vec2 d=abs(fract(uv)-.5);
 vec2 span=max(fwidth(uv),vec2(.0001));
 float aa=clamp(min((.5-d.x)/span.x,(.5-d.y)/span.y),0.,.5);
 float check=mod(cells.x+cells.y,2.);
 vec3 base=mix(vec3(.53,.60,.69),vec3(.81,.865,.91),mix(.5,check,aa*2.));
 float k=mod(cells.x+2.*cells.y,5.);
 vec3 ink=k<1.?vec3(.98,.19,.34):k<2.?vec3(.08,.41,.94):k<3.?vec3(1.,.73,.08):k<4.?vec3(.02,.65,.57):vec3(.75,.30,.85);
 float sd=max(min(d.x,d.y)-.037,max(d.x,d.y)-.135);
 base=mix(base,ink,1.-smoothstep(-.01,.025,sd));
 float belt=y-.091+.018*exp(-abs(x)*19.);
 if(belt>0.)base=vec3(.135,.215,.303);
 if(abs(belt-.008)<.0016||abs(belt-.033)<.00085)base=vec3(.37,.86,.86);
 if(belt>.043)base=vec3(.29,.404,.515);
 if(y<-.423)base=vec3(.16,.24,.31);
 if(y<-.425&&y>-.427)base=vec3(.4,.77,.83);
 float light=max(0.,dot(N,normalize(vec3(-.62,.76,.59))));
 float shade=.396+.62*light+.135*N.z;
 float rim=pow(1.-N.z,3.);
 float spec=pow(max(0.,dot(N,normalize(vec3(-.36,.52,1.)))),19.);
 float ao=1.-.45*exp(-abs(x)*87.)*smoothstep(.0,.09,-z)*(1.-smoothstep(-.04,.08,y));
 ao*=1.-.26*leg*exp(-abs(x)*37.);
 vec3 col=base*shade+vec3(.23,.36,.44)*rim+.086*spec;
 if(dot(normalize(n),vec3(0,0,1))>0.)col*=.52;
 mainView=vec4(col*ao,1.);
 vec2 g=uv*2.;
 vec2 q=abs(fract(g-.5)-.5)/max(fwidth(g),vec2(.0001));
 float line=1.-smoothstep(.1,1.12,min(q.x,q.y));
 vec3 heat=mix(vec3(.075,.136,.20),vec3(.06,.62,.69),smoothstep(0.,.004,mag));
 heat=mix(heat,vec3(.95,.81,.25),smoothstep(.004,.014,mag));
 heat=mix(heat,vec3(1.,.24,.12),smoothstep(.014,.032,mag));
 contour=vec4((heat*(.6+.46*light)+vec3(.32,.44,.5)*line*.83+vec3(.22,.32,.46)*rim)*ao,1.);
}
""")
vbo=ctx.buffer(reserve=len(p)*40)
vao=ctx.vertex_array(prog,[(vbo,'3f 3f 3f 1f','pos','ref','normal','disp')],ctx.buffer(f.tobytes()))
def frame(u,az=52,travel=0.,attachments=(0,1)):
    from PIL import Image
    ang=np.radians(az)
    camera=Rotation.from_euler('x',7,degrees=True).as_matrix()@np.array([[np.cos(ang),0,np.sin(ang)],[0,1,0],[np.sin(ang),0,-np.cos(ang)]])
    displacement=skin@u
    dx,dy,dz=displacement.T
    q=(posed+np.c_[dx,c*dy-s*(dz+travel),s*dy+c*(dz+travel)]-np.array([0,-.105,-.012],dtype='f4'))@camera.astype('f4').T
    normal=adj@np.cross(q[b]-q[a],q[d]-q[a])
    vbo.write(np.column_stack((q,p,normal,np.linalg.norm(displacement,axis=1))).astype('f4').tobytes())
    target.clear(.055,.091,.125,0.)
    vao.render()
    return [Image.frombytes('RGB',(W,H),target.read(attachment=i)) for i in attachments]
def encoder(filename):
    return subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-'+filename+'.mp4'],stdin=subprocess.PIPE)
if __name__=='__main__':
    if 'test' in sys.argv:
        u=np.load('thigh1.npz')['u'][144] if Path('thigh1.npz').is_file() else np.zeros_like(X,dtype='f4')
        for idx,angle in enumerate([36,49,60]):
            for k,img in enumerate(frame(u,angle)):img.resize((360,450)).save(f'/tmp/pose{idx}{k}.png')
    else:
        clips=[np.load('thigh%d.npz'%n)['u'] for n in range(2)]
        pipes=[encoder('Thighs'),encoder('Thighs-Map')]
        for seq in (range(0,720,8),range(48,624,1)):
            for clip in clips:
                for j in seq:
                    for pipe,img in zip(pipes,frame(clip[j])):pipe.stdin.write(img.tobytes())
        for pipe in pipes:
            pipe.stdin.close()
            assert pipe.wait()==0
