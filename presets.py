"""Reusable synthetic material and rest-geometry presets for the ramp demo."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Preset:
    width: float
    depth: float
    stiffness: float
    damping: float

    def deform(self,points):
        out=points.copy()
        x,y,z=points.T
        band=np.exp(-((y+.043)/.133)**2)
        out[:,0]=x*(1+(self.width-1)*band)
        out[:,2]=z*(1+(self.depth-1)*band*(.58+.42*np.exp(-((np.abs(x)-.092)/.074)**2)))
        return out

    def volume(self,g):
        X,T,G,mu,lam,m,fixed=g
        X=self.deform(X)
        M=np.concatenate([np.ones((*T.shape,1)),X[T]],axis=2)
        G=np.ascontiguousarray(np.linalg.inv(M)[:,1:,:].transpose(0,2,1))
        vol=np.abs(np.linalg.det(M))/6
        m=np.bincount(T.ravel(),np.repeat(vol*1000/4,4))
        mu=vol*np.where(g[0][T].mean(1)[:,2]>-.08,4900.,2100.)*self.stiffness
        return X,T,G,mu,4*mu,m,fixed

PRESETS={'standard':Preset(1,1,1,16.),'full':Preset(1.13,1.25,1.65,12.)}
