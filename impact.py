"""One prescribed open-hand impact on the avatar's left side."""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from solid import grid,shape,full,reduce,DAMP
from analyze import landmarks
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree

orientation=Rotation.from_euler('z',39,degrees=True).as_matrix()
origin=np.array([.092,-.050,0])
def hand_mesh():
    h=.002
    x,y,z=np.ogrid[-.106:.107:h,-.30:.151:h,-.225:.025:h]
    def ell(a,b,c,i,j,k):
        return (((x-a)/i)**2+((y-b)/j)**2+((z-c)/k)**2)**.5*min(i,j,k)-min(i,j,k)
    def join(a,b,r):
        return np.minimum(a,b)-np.maximum(r-abs(a-b),0)**2/(4*r)
    def bone(p,q,r,R):
        i,j,k=p
        dx,dy,dz=np.subtract(q,p)
        t=np.clip(((x-i)*dx+(y-j)*dy+(z-k)*dz)/(dx*dx+dy*dy+dz*dz),0,1)
        return np.sqrt((x-i-t*dx)**2+(y-j-t*dy)**2+(z-k-t*dz)**2)-r-(R-r)*t
    v=ell(0,-.004,-.017,.046,.062,.017)
    v=join(v,ell(0,.023,-.015,.045,.028,.014),.007)
    v=join(v,ell(-.021,-.017,-.014,.022,.037,.016),.008)
    for i,(a,l,s) in enumerate([(-.031,.079,-.012),(-.010,.089,-.003),(.011,.083,.006),(.031,.063,.015)]):
        pts=[(a+s*t,.032+l*t,-.016+.003*t-.003*np.sin(t*np.pi)) for t in (0,.46,.73,1)]
        for j in range(3):
            r=.0104-.0008*j-.001*(i==3)
            v=join(v,bone(pts[j],pts[j+1],r,r-.00055),.004)
    v=join(v,bone((-.028,-.014,-.014),(-.056,.005,-.009),.016,.012),.009)
    v=join(v,bone((-.056,.005,-.009),(-.073,.035,-.006),.012,.009),.005)
    # Tapered forearm, behind the palm plane.
    t=np.clip((-y-.049)/.25,0,1)
    arm=((x/(.028+.021*t))**2+((z+.025+.15*t)/(.021+.024*t))**2-1)*.012
    arm=np.maximum(arm,y+.043)
    v=join(v,arm,.014)
    p,f,_,_=marching_cubes(v,0,spacing=(h,)*3)
    p=p+[-.106,-.30,-.225]
    return p@orientation.T+origin,f.astype('i4')

def simulate():
    g=grid()
    X=g[0]
    hp,hf=hand_mesh()
    tree=cKDTree(hp[:,:2])
    gap=np.full(len(X),2.)
    for i in np.unique(X[:,:2],axis=0,return_index=True)[1]:
        x,y,z=X[i]
        if x<=0 or z>-.105:continue
        nearby=tree.query_ball_point([x,y],.003)
        if not nearby:continue
        front=hp[nearby,2].max()
        if front<-.021 or shape(x,y,-.08)>0:continue
        gap[i]=brentq(lambda z:shape(x,y,z),-.24,-.08)-front
    # 480 Hz output, 4800 Hz integration. Peak palm travel at t=0.5.
    t=np.arange(721)/480
    hand=-.44+.291*np.exp(-((t-.5)/.162)**2)
    force=np.zeros_like(t)
    d=np.zeros((len(t),9));d[:,1]=-9.80665
    u,j=full(g,d,480,10,contact=(gap,hand,force))
    B,e,_=reduce(g)
    c=gap<1
    P=B[c,2,:]
    q=np.zeros_like(e);v=q.copy()
    Q=[q.copy()]
    liteforce=np.zeros_like(t)
    for i in range(1,len(t)):
        speed=(hand[i]-hand[i-1])*480
        for k in range(10):
            depth=hand[i-1]+speed*(k+.5)/4800-gap[c]-P@q
            N=np.where(depth>0,np.maximum(0,1350*depth+.52*(speed-P@v)),0)
            liteforce[i]+=N.sum()/10
            v+=(P.T@N-e*q-DAMP*v)/4800
            q+=v/4800
        Q.append(q.copy())
    lite=(np.array(Q)@B.reshape(-1,len(e)).T).reshape(u.shape)
    ids=landmarks(X)
    for a,r in [(u,force),(lite,liteforce)]:
        hit=t[r>0]
        print(hit.min(),hit.max(),r.max(),a[:,ids[0],2].min(),a[:,ids[0],2].max(),j)
        assert np.isfinite(a).all() and not np.any(a[t<.4])
    np.savez('impact.npz',fem=u.astype('f4'),lite=lite.astype('f4'),hp=hp,hf=hf,hand=hand,t=t,force=force,liteforce=liteforce)
if __name__=='__main__':simulate()
