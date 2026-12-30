"""10 mm continuous posterior FEM across the gluteal region and upper legs."""
from solid import grid,full,shape
from swing import hand_mesh
from scipy.spatial import cKDTree
from scipy.optimize import brentq
import sys,numpy as np

def volume():
    x,t,g,mu,lam,m,fixed=grid(.01,-.37,.14)
    c=x[t].mean(1)
    depth=-shape(*c.T)
    # Continuous depth profile, with a stiffer core and compliant outer bulk.
    soft=np.clip((depth-.015)/.068,0,1)
    mu=(1900.+3550.*soft*soft*(3-2*soft))*1.e-6/6
    return x,t,g,mu,mu*4,m,fixed

def sim(strong,refine=False):
    g=volume()
    X=g[0]
    print('nodes, tets',len(X),len(g[1]),flush=True)
    hp,hf=hand_mesh()
    tree=cKDTree(hp[:,:2])
    gap=np.full(len(X),2.)
    for i in np.unique(X[:,:2],axis=0,return_index=True)[1]:
        x,y,z=X[i]
        if x<=0 or z>-.105:continue
        near=tree.query_ball_point([x,y],.003)
        if not near or shape(x,y,-.08)>0:continue
        front=hp[near,2].max()
        if front>=-.021:gap[i]=brentq(lambda z:shape(x,y,z),-.24,-.08)-front
    t=np.arange(241 if refine else 721)/480
    if strong:hand=-.53+.389*np.exp(-((t-.30)/.104)**2)
    else:
        elapsed=np.maximum(.30-t,0)/.185+np.maximum(t-.55,0)/.21
        hand=-.48+.315*np.exp(-elapsed**2)
    force=np.zeros_like(t)
    d=np.zeros((len(t),9));d[:,1]=-9.80665
    u,j=full(g,d,480,40 if refine else 20,contact=(gap,hand,force),damping=13.,contact_scale=.25)
    hit=t[force>0]
    print('impact',strong,hit.min(),hit.max(),'minJ',j)
    for sel in (X[:,0]>0,X[:,0]<0,X[:,1]<-.2,X[:,1]<-.28):
        print('peak mm',np.linalg.norm(u[:,sel],axis=-1).max()*1000)
    if refine:
        base=np.load('thigh%d.npz'%strong)['u'][:len(t)]
        delta=1000*np.linalg.norm(u-base,axis=-1)
        print('half dt RMS and max (mm)',np.sqrt(np.mean(delta**2)),delta.max())
        return
    np.savez('thigh%d.npz'%strong,u=u.astype('f4'),hand=hand,t=t,force=force,X=X,minJ=j)
if __name__=='__main__':sim(int(sys.argv[1]),'--refine' in sys.argv)
