"""Reduced FEM dynamics for the adult avatar. Requires only NumPy."""
from pathlib import Path
import numpy as np

class ModalHip:
    def __init__(self, *, adult, data=None):
        if adult is not True:
            raise ValueError("adult=True required")
        with np.load(data or Path(__file__).with_name('modal.npz')) as z:
            self.eig,self.load,self.basis,self.rest,self.damping=[z[k] for k in ('eig','load','basis','rest','damping')]
        self.reset()

    def reset(self):
        self.q=np.zeros_like(self.eig)
        self.v=self.q.copy()
        self.previous=None

    def _force(self,drive):
        d=np.asarray(drive,dtype=float)
        if d.shape!=(9,) or not np.isfinite(d).all():
            raise ValueError("Expected nine finite values and 0 < dt <= 0.1")
        x,y,z=d[6:]
        w=d[3:6]
        A=np.array([[0,z,-y],[-z,0,x],[y,-x,0]])+np.dot(w,w)*np.eye(3)-np.outer(w,w)
        return self.load@np.r_[d[:3]+[0,9.80665,0],A.T.ravel()]

    def prime(self,drive):
        """Set the starting load at t=0 without advancing time."""
        self.previous=self._force(drive)

    def step(self,dt,drive):
        """Advance one interval and return [left/right, point, xyz] in metres."""
        if not 0<dt<=.1:
            raise ValueError("Expected 0 < dt <= 0.1")
        force=self._force(drive)
        if self.previous is None:self.previous=force
        n=int(np.ceil(dt*600))
        h=dt/n
        for i in range(n):
            f=self.previous+(force-self.previous)*((i+.5)/n)
            self.v+=h*(f-self.eig*self.q-self.damping*self.v)
            self.q+=h*self.v
        self.previous=force
        return (self.basis@self.q).reshape(2,19,3)
