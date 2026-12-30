"""Isolated posterior soft tissue response to repeated distributed compression."""
import numpy as np
from scipy.optimize import brentq
from solid import grid,shape,full,Rotation,drive_from_poses

from presets import PRESETS
def simulate(name="standard"):
    preset=PRESETS[name]
    g=grid()
    X=g[0]
    gap=np.full(len(X),2.)
    # Paired broad loading patches sampled on the posterior surface.
    for i in np.unique(X[:,:2],axis=0,return_index=True)[1]:
        x,y,z=X[i]
        r2=((abs(x)-.086)/.07)**2+((y+.066)/.086)**2
        if r2>1 or z>-.10 or shape(x,y,-.08)>0: continue
        gap[i]=brentq(lambda z:shape(x,y,z),-.24,-.08)+.009*r2
    if name!='standard':
        selected=gap<1
        surface=X[selected].copy()
        surface[:,2]=gap[selected]
        gap[selected]=preset.deform(surface)[:,2]
        g=preset.volume(g)
    t=np.arange(-240,4801)/240
    position=np.zeros_like(t)
    travel=np.full_like(t,-.221-.175*(preset.depth-1))
    centers=[]
    center=.46
    while center<19.92:
        centers.append(center)
        rate=1.12+2.62*(center/20)**2.35
        width=min(.104,.186/rate)
        travel+=(.064+.005*center/20)*np.exp(-((t-center)/width)**2)
        position+=.033*np.exp(-((t-center-.63*width)/(1.37*width))**2)
        center+=1/rate
    print(len(centers),centers[-4:],flush=True)
    pos=np.c_[0*t,.10*position,position]
    rot=Rotation.from_euler('x',34,degrees=True).as_matrix()
    drives=drive_from_poses(pos,[rot]*len(t),240)
    reaction=np.zeros_like(t)
    u,j=full(g,drives,240,20,contact=(gap,travel,reaction),damping=preset.damping)
    assert np.count_nonzero(np.diff((reaction>0).astype(int))==1)==len(centers)
    print('minimum J',j,'peak displacement',np.linalg.norm(u,axis=2).max())
    np.savez('ramp.npz' if name=='standard' else 'ramp-'+name+'.npz',u=u[240:].astype('f4'),pos=pos[240:],rot=rot)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--preset',choices=PRESETS,default='standard')
    simulate(parser.parse_args().preset)
