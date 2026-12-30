"""Portrait HipPy explainer. Run from the project directory."""
import math, sys, subprocess
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from hippy_motion import HipModel, drive_from_poses

# One running stride at 180 steps/min, simulated at 120 Hz.
t=np.arange(80)/80
a=2*np.pi*t
pos=np.column_stack((.017*np.cos(a),-.034*np.cos(2*a-.35),0*t))
R=Rotation.from_euler('yz',np.c_[.10*np.sin(a+.6),.052*np.cos(a)]).as_matrix()
drives=drive_from_poses(pos,R,120,loop=True)
models=[HipModel(side,adult=True) for side in 'LR']
ctrl=np.array([v for m in models for v in m.rest.values()])
D=np.array([[v for m in models for v in m.step(1/120,d).values()] for d in drives*4])[-80:]

# Regular quadrilateral display surface, interpolated from 38 control points.
def mesh(rows,cols):
    u,b=np.meshgrid(np.linspace(-1,1,cols),np.linspace(-1,1,rows))
    theta=u*1.66
    w=.187-.032*np.maximum(b,0)**1.5-.018*np.maximum(-b,0)**2
    x=w*np.sin(theta)
    y=-.034+.15*b+.017*np.cos(2*np.pi*u)*(b**2-.8)+.022*np.maximum(-b,0)**3*np.exp(-(x/.043)**2)
    z=.098*np.cos(theta)+.005
    z+=.067*np.exp(-((abs(x)-.094)/.087)**2-((y+.045)/.11)**2)
    z-=.037*np.exp(-(x/.016)**2-((y+.082)/.093)**2)
    z-=.021*np.exp(-((y+.171)/.026)**2-((abs(x)-.086)/.076)**2)
    p=np.stack([x,y,-z],axis=-1).reshape(-1,3)
    wts=np.exp(-np.sum((p[:,None]-ctrl)**2,axis=2)/(.042**2*2))
    wts/=wts.sum(1)[:,None]+.12
    wts*=np.clip((.123-p[:,1])/.082,0,1)[:,None]*np.clip((-p[:,2]+.005)/.085,0,1)[:,None]
    j=np.arange(len(p)).reshape(rows,cols)[:-1,:-1].ravel()
    faces=np.array([j,j+1,j+cols+1,j+cols]).T
    return p,wts,faces
large=mesh(29,45)
small=mesh(15,21)
bg='#0d171c'
white='#f0f5fa'
grey='#a9beca'
orange='#ffa93f'
gold='#ffdc6a'
blue='#62adff'
S=2
@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size*S,index=0)
def label(x,y,txt,size,col=white,bold=True):
    img=caption(txt,size,col,bold)
    dr._image.paste(img,(x*S-img.width//2,y*S-img.height//2),img)
@lru_cache(None)
def caption(txt,size,col,bold):
    f=font(size,bold)
    img=Image.new("RGBA",(int(f.getlength(txt))+30,size*S*2))
    ImageDraw.Draw(img).text((img.width//2,img.height//2),txt,fill=col,font=f,anchor="mm")
    return img
def line(pts,col,width=5):
    dr.line([(int(x*S),int(y*S)) for x,y in pts],fill=col,width=int(width*S),joint='curve')
def surface(cx,cy,scale,angle,idx,mini=False,marks=False):
    p,wts,faces=small if mini else large
    q=(p+wts@D[idx])@R[idx].T+pos[idx]
    q[:,2]+=.062
    s,c=math.sin(angle),math.cos(angle)
    ox,oy,depth=(-c*q[:,0]-s*q[:,2]),-q[:,1],s*q[:,0]-c*q[:,2]
    pts=np.column_stack((cx+scale*ox,cy+scale*oy))*S
    screen=np.rint(pts).astype(int)
    order=np.argsort(depth[faces].mean(axis=1))
    shades=np.clip(((depth[faces].mean(axis=1)+.14)*290+86),80,191).astype(int)
    polys=screen[faces].reshape(-1,8).tolist()
    for k in order:
        v=int(shades[k])
        dr.polygon(polys[k],fill=(15,26,33))
        dr.line(polys[k]+polys[k][:2],fill=(v-17,v,v+11),width=2 if mini else 3)
    if marks:
        for j in (0,19):
            k=np.argmin(((p-ctrl[j])**2).sum(axis=1))
            xx,yy=screen[k]
            dr.ellipse((xx-11,yy-11,xx+11,yy+11),fill=gold)
def cycle(seq):
    return CubicSpline(np.arange(9)/8,seq+[seq[0]],bc_type='periodic')
thigh=cycle([25,3,-18,-12,12,42,59,48])
knee=cycle([39,28,28,63,104,111,82,47])
foot=cycle([0,5,46,79,77,48,15,-5])
def runner(idx):
    phase=idx/80
    hip=np.array([288,629-420*pos[idx,1]])
    def joint(origin,length,angle):
        r=math.radians(angle)
        return origin+length*np.array([-math.sin(r),math.cos(r)])
    shoulder=hip+[-47,-220]
    neck=shoulder+[-10,-36]
    head=neck+[0,-51]
    def limbs(t,col):
        k=joint(hip,180,thigh(t))
        ankle=joint(k,181,thigh(t)-knee(t))
        heel=joint(ankle,36,-foot(t)-31)
        toe=joint(heel,96,90-foot(t))
        line([hip,k,ankle,heel,toe,ankle],col,6)
        swing=math.cos(2*math.pi*(t+.21))
        elbow=joint(shoulder,133,-13-54*swing)
        hand=joint(elbow,127,74-55*swing)
        line([shoulder,elbow,hand],col,6)
    limbs((phase+.5)%1,blue)
    line([hip,neck],grey,6)
    xx,yy=head*S
    dr.ellipse((xx-94,yy-94,xx+94,yy+94),outline=grey,width=10)
    surface(288,629,420,math.pi/2,idx,True)
    limbs(phase,orange)

def frame(i):
    global dr
    im=Image.new('RGB',(1080*S,1920*S),bg)
    dr=ImageDraw.Draw(im)
    idx=(i*2)%80
    if i<165:
        angle=1.24*math.cos(math.pi*i/164)
        surface(540,650,2000,angle,idx)
        label(540,1230,'走ると、お尻はどう揺れる？',66)
        label(540,1338,'HipPy  |  3Dモデルのしくみ',53,orange)
        label(540,1518,'成人アバター用の試作モデル',36,grey,False)
        label(540,1580,'左右各19点の変位をメッシュに反映',36,grey,False)
    else:
        label(540,141,'骨盤の動きから揺れを計算',63)
        label(920,252,'0.5 ×  再生',31,grey,False)
        runner(idx)
        label(284,1128,'①  ランニング',47,orange)
        label(284,1209,'骨盤の移動と回転を取得',33,grey,False)
        if i>=267:
            line([(467,705),(529,705)],gold,9)
            dr.polygon([(555*S,705*S),(521*S,688*S),(521*S,722*S)],fill=gold)
            surface(813,667,1280,.91+.24*math.cos((i-267)*.031),idx,marks=True)
            label(806,1128,'②  臀部の揺れ',47,gold)
            label(806,1209,'慣性で動きが遅れる',33,grey,False)
        if i>=342:
            label(540,1415,'着地後、骨盤が上がり始めても、',47)
            label(540,1491,'臀部は少し遅れて上向きに動きます。',47)
        if i>=429:
            label(540,1650,'ばねの力で戻り、減衰で揺れが収まる',46,orange)
            label(540,1764,'HipPy   /   ばね・減衰モデルによる試算',31,grey,False)
    return im.reduce(2)
if __name__=='__main__':
    if 'test' in sys.argv:
        for i in [0,80,203,302,460,470,480,490]:
            frame(i).resize((324,576)).save(f'/tmp/sh{i:03}.png')
    else:
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-threads','3','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','../HipPy-Study.mp4'],stdin=subprocess.PIPE)
        for i in range(534):pipe.stdin.write(frame(i).tobytes())
        pipe.stdin.close()
        assert pipe.wait()==0
