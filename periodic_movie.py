"""Silent square viewport. Only the posterior checker surface is visible."""
from compare import *
from pathlib import Path
# Use the original checker shader but cut the rest mesh at the pelvic boundaries.
sel=(p[f,1].max(1)<.1081)&(p[f,1].min(1)>-.1981)&(p[f,2].max(1)<.0021)
trim=ctx.vertex_array(prog,[(buf,'3f 3f 3f','pos','rest','normal')],ctx.buffer(f[sel].tobytes()))
target=ctx.simple_framebuffer((1440,1440))
target.use()
back=Image.new('RGB',(720,720))
for i in range(720):
    ImageDraw.Draw(back).line((0,i,720,i),fill=tuple(round(a+b*(1-i/720)**1.28) for a,b in zip((13,20,26),(89,112,124))))
if Path('periodic.npz').exists():
    d=dict(np.load('periodic.npz'))
else:
    d=dict(rot=Rotation.from_euler('x',34,degrees=True).as_matrix(),pos=np.zeros((1,3)),u=np.zeros((1,len(X),3)))
def shot(i,angle):
    cam=Rotation.from_euler('yx',[180-angle,14],degrees=True).as_matrix()
    q=((p+weights@d['u'][i]-[0,-.042,-.075])@d['rot'].T+d['pos'][i]-[0,0,.012])@cam.T
    norm=adj@np.cross(q[B]-q[A],q[C]-q[A])
    q*=1.14
    q[:,0]-=.025
    q[:,1]=.016+q[:,1]*604/540-.043
    buf.write(np.column_stack((q,p,norm)).astype('f4').tobytes())
    target.clear(0,0,0,0)
    trim.render()
    surface=Image.frombytes('RGBA',target.size,target.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).reduce(2)
    im=back.copy()
    im.paste(surface,(0,0),surface)
    return im
if __name__=='__main__':
    if 'test' in sys.argv:
        for k,angle in enumerate([15,35,52]):shot(0,angle).save(f'/tmp/hip{k}.png')
    else:
        assert len(d['u'])==1441
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x720','-r','60','-i','-','-c:v','libx264','-threads','3','-preset','veryfast','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-Periodic.mp4'],stdin=subprocess.PIPE)
        for i in range(0,1440,4):
            proc.stdin.write(shot(i,35).tobytes())
        proc.stdin.close()
        assert proc.wait()==0
