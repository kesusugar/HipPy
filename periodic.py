"""Isolated posterior soft tissue response to repeated distributed compression."""
import numpy as np
from scipy.optimize import brentq
from solid import grid,shape,full,Rotation,drive_from_poses

def simulate():
    g=grid()
    X=g[0]
    gap=np.full(len(X),2.)
    # Paired broad loading patches sampled on the posterior surface.
    for i in np.unique(X[:,:2],axis=0,return_index=True)[1]:
        x,y,z=X[i]
        r2=((abs(x)-.086)/.07)**2+((y+.066)/.086)**2
        if r2>1 or z>-.10 or shape(x,y,-.08)>0: continue
        gap[i]=brentq(lambda z:shape(x,y,z),-.24,-.08)+.009*r2
    t=np.arange(-240,1441)/240
    position=np.zeros_like(t)
    travel=np.full_like(t,-.221)
    for j,center in enumerate([.47,1.22,1.97,2.72,3.29,3.86,4.43,5.0]):
        speed=1 if j<4 else .84
        travel+=(.063 if j<4 else .070)*np.exp(-((t-center)/(.096*speed))**2)
        position+=.034*np.exp(-((t-center-.064)/(.135*speed))**2)
    pos=np.c_[0*t,.10*position,position]
    rot=Rotation.from_euler('x',34,degrees=True).as_matrix()
    drives=drive_from_poses(pos,[rot]*len(t),240)
    reaction=np.zeros_like(t)
    u,j=full(g,drives,240,20,contact=(gap,travel,reaction))
    assert np.count_nonzero(np.diff((reaction>0).astype(int))==1)==8
    print('minimum J',j,'peak displacement',np.linalg.norm(u,axis=2).max())
    np.savez('periodic.npz',u=u[240:].astype('f4'),pos=pos[240:],rot=rot)
if __name__=='__main__':simulate()
