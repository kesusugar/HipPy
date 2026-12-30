from compare import *
from impact import origin
data=dict(np.load('impact.npz'))
hp,hf=data['hp'],data['hf']
u,v,w=hf.T
ha=csr_matrix((np.ones(hf.size),(hf.flatten(),np.repeat(np.arange(len(hf)),3))),shape=(len(hp),len(hf)))
normal=ha@np.cross(hp[v]-hp[u],hp[w]-hp[u])
hbuf=ctx.buffer(reserve=len(hp)*24)
hprog=ctx.program(vertex_shader="""#version 330
in vec3 pos,normal;
out vec3 n;
void main(){
gl_Position=vec4(pos.x*3.34,(pos.y+.045)*3.34*540./604.,-pos.z,1.);
n=normal;}
""",fragment_shader="""#version 330
in vec3 n;out vec4 color;
void main(){
vec3 N=normalize(n); if(N.z<0.)N=-N;
float shade=.46+.52*max(0.,dot(N,normalize(vec3(-.42,.73,.56))))+.15*N.z;
vec3 col=vec3(.90,.58,.39)*shade+vec3(.17,.18,.19)*pow(1.-N.z,2.)+.11*pow(max(0.,dot(N,normalize(vec3(-.32,.52,1.)))),18.);
color=vec4(col,1.);}
""")
hvao=ctx.vertex_array(hprog,[(hbuf,'3f 3f','pos','normal')],ctx.buffer(hf.tobytes()))
@lru_cache(6)
def still(yaw):
    cam=Rotation.from_euler("y",180+yaw,degrees=True).as_matrix()
    return panel("fem",0,cam)
def panel(model,j,cam):
    z=data['hand'][j]
    away=smooth((-z-.184)/.251)
    center=np.array([.205*away,-.096*away,z])
    rot=Rotation.from_euler('x',-.45*away).as_matrix()
    q=(p+weights@data[model][j])@cam.T
    norm=adj@np.cross(q[B]-q[A],q[C]-q[A])
    buf.write(np.column_stack((q,p,norm)).astype('f4').tobytes())
    fb.clear(0,0,0,0)
    vao.render()
    if away<.999:
        hq=((hp-origin)@rot.T+origin+center)@cam.T
        hbuf.write(np.column_stack((hq,normal@rot.T@cam.T)).astype('f4').tobytes())
        hvao.render()
    return Image.frombytes('RGBA',fb.size,fb.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).reduce(2)

def frame(scene,i):
    j=[8*i,72+i*2,144+i][scene]
    yaw=[-22,-48,-69][scene]
    cam=Rotation.from_euler('y',180+yaw,degrees=True).as_matrix()
    im=bg.copy()
    dr=ImageDraw.Draw(im)
    def label(cx,cy,txt,size,col=white):
        a=caption(txt,size,col)
        im.paste(a,(int(cx-a.width/2),int(cy-a.height/2)),a)
    label(107,52,'HipPy',44)
    label(540,52,'左臀部への手のひらの衝撃',34)
    label(961,52,['1.0 ×','0.25 ×','0.125 ×'][scene],31,muted)
    for k,(model,col,text) in enumerate([('fem',sky,'FEM   /   8,964 要素'),('lite',gold,'軽量版   /   36 成分')]):
        label(270+540*k,133,text,31,col)
        a=still(yaw) if j<110 else panel(model,j,cam)
        im.paste(a,(540*k,172),a)
    dr.line((540,172,540,775),fill='#708897',width=1)
    label(258,820,'左中央の押し込み  (mm)',30)
    state='接触前' if j<217 else ('接触中' if data['force'][j]>0 else '手が離れた後')
    label(800,820,state,30,gold if state=='接触中' else muted)
    def xx(k):return 94+k*935/720
    def yy(val):return 996-4.75*val
    hit=np.flatnonzero(data['force']>0)
    dr.rectangle((xx(hit.min()),852,xx(hit.max()),1037),fill='#423c32')
    for val in (-8,0,15,30):
        label(46,yy(val),str(val),19,muted)
        dr.line((94,yy(val),1029,yy(val)),fill='#506778' if not val else '#27394a')
    for model,col in [('fem',sky),('lite',gold)]:
        values=data[model][:,ids[0],2]*1000
        pts=[(xx(k),yy(t)) for k,t in enumerate(values)]
        if model=='fem':dr.line(pts,fill=col,width=5)
        else:
            for k in range(0,720,12):dr.line(pts[k:k+8],fill=col,width=3)
        a,b=pts[j]
        r=9 if model=='fem' else 5
        dr.ellipse((a-r,b-r,a+r,b+r),fill=col)
    dr.line((xx(j),851,xx(j),1038),fill=white,width=2)
    label(555,1057,'0 〜 1.5 秒   /   着色部は FEM の接触時間   /   白線は再生位置',19,muted)
    return im
if __name__=='__main__':
    if 'test' in sys.argv:
        for k in range(3):
            for i in range(2):
                frame(k,[(24,30),(64,84),(55,96)][k][i]).save(f'/tmp/test{k}{i}.png')
    else:
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1080','-r','60','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-Impact.mp4'],stdin=subprocess.PIPE)
        for k,n in enumerate([90,288,384]):
            for i in range(n):pipe.stdin.write(frame(k,i).tobytes())
        pipe.stdin.close()
        assert pipe.wait()==0
