"""Mirror-symmetric posterior pulsed compression on the extended 10 mm mesh."""
import numpy as np
from thigh import volume,shape,full,brentq
from scipy.spatial import cKDTree

def symmetric_volume():
    # The reference SDF blends the two sides in sequence. Mirror the positive
    # half material field explicitly so the midplane constraint is exact.
    X,T,G,mu,lam,m,fixed=volume()
    half=len(T)//2
    assert np.allclose(X[T[:half]]*[-1,1,1],X[T[half:]])
    mu[half:]=mu[:half]
    return X,T,G,mu,4*mu,m,fixed

def half_grid(g):
    X,T,G,mu,lam,m,fixed=g
    mask=(X[T,0]>=0).all(1)
    take=X[:,0]>=0
    xx=X[take]
    tt=(np.cumsum(take)-1)[T[mask]].astype('i4')
    mm=m[take].copy()
    mm[xx[:,0]==0]*=.5
    positive=X.copy()
    positive[:,0]=abs(positive[:,0])
    dist,restore=cKDTree(xx).query(positive)
    assert dist.max()<1.e-9 and mask.sum()*2==len(T)
    return (xx,tt,G[mask],mu[mask],lam[mask],mm,fixed[take]),restore

def loads(X):
    gap=np.full(len(X),2.)
    for i in np.unique(X[:,:2],axis=0,return_index=True)[1]:
        x,y,z=X[i]
        x=abs(x)
        rr=((abs(x)-.087)/.076)**2+((y+.058)/.085)**2
        if rr>1 or z>-.104:continue
        gap[i]=brentq(lambda a: shape(x,y,a),-.24,-.08)+.009*rr
    return gap

def drive():
    t=np.arange(6*480+1)/480
    stroke=np.full_like(t,-.215)
    move=np.zeros_like(t)
    centers=[];center=.34
    while center<5.44:
        rate=1.5+3.*min(1.,max(0.,(center-.34)/3.5))
        centers.append(center)
        width=.223/rate
        stroke+=.069*np.exp(-((t-center)/width)**2)
        move+=.012*np.exp(-((t-center-.48*width)/(width*1.30))**2)
        center+=1/rate
    d=np.zeros((len(t),9))
    d[:,1]=-9.80665
    d[:,2]=-np.gradient(np.gradient(move,1/480),1/480)
    return t,d,stroke,move,centers

def run():
    g=symmetric_volume();X=g[0]
    half,restore=half_grid(g)
    t,d,stroke,move,centers=drive()
    gap=loads(half[0]);reaction=np.zeros_like(t)
    print(len(centers),centers,'sites per side',sum(gap<1),flush=True)
    u,j=full(half,d,480,20,contact=(gap,stroke,reaction),damping=13.,contact_scale=.25,mirror_x=True)
    assert np.isfinite(u).all()
    print('minJ',j,'max',np.linalg.norm(u,axis=2).max(),flush=True)
    np.savez('bilateral.npz',u=u.astype('f4'),restore=restore,move=move,force=2*reaction,centers=centers,t=t,minJ=j)
if __name__=='__main__':run()
