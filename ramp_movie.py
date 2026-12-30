"""Simultaneous material and wire-grid views from one FEM time series."""
from compare import *
from pathlib import Path
from presets import PRESETS
preset_name=sys.argv[sys.argv.index('--preset')+1] if '--preset' in sys.argv else 'standard'
preset=PRESETS[preset_name]
tag='' if preset_name=='standard' else preset_name.title()+'-'

sel=(p[f,1].max(1)<.1081)&(p[f,1].min(1)>-.1981)&(p[f,2].max(1)<.0021)
nodes,local=np.unique(f[sel],return_inverse=True)
faces=local.reshape(-1,3).astype('i4')
a,b,c=faces.T
smooth_norm=csr_matrix((np.ones(faces.size,dtype='f4'),(faces.flatten(),np.repeat(np.arange(len(faces)),3))),shape=(len(nodes),len(faces)))
skin=weights[nodes].astype('f4')
rest=p[nodes].astype('f4')
program=ctx.program(vertex_shader="""#version 330
in vec3 pos,normal,ref; out vec3 n,r;
void main(){ gl_Position=vec4(pos.xy*3.8,-pos.z,1.); n=normal;r=ref;}
""",fragment_shader="""#version 330
in vec3 n,r;
layout(location=0) out vec4 check;
layout(location=1) out vec4 mesh;
void main(){
vec3 N=normalize(n);if(N.z<0.)N=-N;
float x=r.x,y=r.y,z=r.z;
float angle=atan(x,-z);
vec2 uv=vec2(angle*6.2,(y+.045)*36.);
vec2 cell=floor(uv);
vec2 d=abs(fract(uv)-.5);
float checker=mod(cell.x+cell.y,2.);
vec2 delta=max(fwidth(uv),vec2(.0001));
float edge=clamp(min((.5-d.x)/delta.x,(.5-d.y)/delta.y),0.,.5);
vec3 base=mix(vec3(.57,.62,.66),vec3(.8,.83,.86),mix(.5,checker,edge*2.));
float k=mod(cell.x+2.*cell.y,5.);
vec3 ink=k<1.?vec3(.94,.23,.34):k<2.?vec3(.10,.44,.89):k<3.?vec3(1.,.73,.08):k<4.?vec3(.03,.68,.62):vec3(.71,.29,.86);
float dist=max(min(d.x,d.y)-.038,max(d.x,d.y)-.135);
base=mix(base,ink,1.-smoothstep(-.017,.038,dist));
float lit=max(0.,dot(N,normalize(vec3(-.53,.68,.72))));
float shade=.38+.60*lit+.14*N.z;
float rim=pow(1.-N.z,3.);
float spec=pow(max(0.,dot(N,normalize(vec3(-.32,.52,1.)))),18.);
vec3 col=base*shade+vec3(.28,.38,.45)*rim+.09*spec;
col*=1.-.48*exp(-abs(x)*87.)*smoothstep(.0,.10,-z)*(1.-smoothstep(-.04,.08,y));
check=vec4(col,1.);
vec2 grid=vec2(angle*13.,(y+.198)*78.);
vec2 span=max(vec2(.0001),fwidth(grid));
vec2 g=abs(fract(grid-.5)-.5)/span;
float line=1.-smoothstep(.12,1.02,min(g.x,g.y));
line*=1.-smoothstep(.36,1.5,max(span.x,span.y));
float border=1.-smoothstep(.0002,.001,max(0.,min(.108-y,y+.198)));
vec3 net=vec3(.34,.44,.51)*(.65+.5*lit+.2*N.z);
mesh=vec4(vec3(.047,.086,.109)+.028*lit+net*max(line,border)+vec3(.17,.22,.24)*rim,1.);
}
""")
target=ctx.framebuffer([ctx.renderbuffer((720,720)) for _ in range(2)],ctx.depth_renderbuffer((720,720)))
target.use()
vbo=ctx.buffer(reserve=len(nodes)*36)
surface=ctx.vertex_array(program,[(vbo,'3f 3f 3f','pos','normal','ref')],ctx.buffer(faces.tobytes()))
d=dict(np.load('ramp.npz' if not tag else 'ramp-'+preset_name+'.npz'))
cam=Rotation.from_euler('yx',[145,14],degrees=True).as_matrix()
rot=(cam@d['rot']).astype('f4')
base=(preset.deform(rest)-[0,-.042,-.075-.085*(preset.depth-1)])@rot.T
base=base.astype('f4')
offset=((d['pos']-[0,0,.012])@cam.T+[-.022-.014*bool(tag),.013,0]).astype('f4')
offset[:,1]*=-1
base[:,1]*=-1
rot[1]*=-1
grad=np.array([[13,20,26]+np.array([89,112,124])*(1-i/720)**1.28 for i in range(720)],dtype='u1')
back=Image.fromarray(np.repeat(grad[:,None],720,axis=1))
def draw(i):
    q=base+offset[i]+(skin@d['u'][i])@rot.T
    norm=smooth_norm@np.cross(q[b]-q[a],q[c]-q[a])
    norm[:,1]*=-1
    vbo.write(np.column_stack((q,norm,rest)).tobytes())
    target.clear(.05098,.0902,.11,0)
    surface.render()
    checker=Image.frombytes('RGBA',target.size,target.read(components=4))
    frame=back.copy()
    frame.paste(checker,(0,0),checker)
    return frame,Image.frombytes('RGB',target.size,target.read(attachment=1))
def encoder(name):
    opts=['-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart']
    return subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x720','-r','30','-i','-','-filter_complex','[0:v]split[slow][a];[a]select=not(mod(n\\,2)),settb=1/120,setpts=N/(60*TB)[fast]','-map','[slow]',*opts,f'../HipPy-{tag}{name}-slow.mp4','-map','[fast]','-r','60',*opts,f'../HipPy-{tag}{name}.mp4'],stdin=subprocess.PIPE)
if __name__=='__main__':
    if 'test' in sys.argv:
        for j,im in enumerate(draw(4520)):im.save(f'/tmp/material{j}.png')
    else:
        pipes=[encoder('Checker'),encoder('Wire')]
        for i in range(0,4800,2):
            for proc,im in zip(pipes,draw(i)):proc.stdin.write(im.tobytes())
        for proc in pipes:
            proc.stdin.close()
            assert proc.wait()==0
