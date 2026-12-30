"""Finite strain solver and a mass-normalized reduced model."""
import ctypes as ct
import itertools
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.spatial.transform import Rotation
from hippy_motion import drive_from_poses

DAMP=16.
def shape(x,y,z):
    def ell(a,b,c,i,j,k):
        return (((x-a)/i)**2+((y-b)/j)**2+((z-c)/k)**2)**.5*min(i,j,k)-min(i,j,k)
    def join(a,b,r):
        return np.minimum(a,b)-np.maximum(r-abs(a-b),0)**2/(4*r)
    body=join(ell(0,.012,0,.185,.158,.118),ell(0,.208,.01,.125,.30,.092),.050)
    body=join(body,ell(0,.36,.014,.176,.17,.118),.04)
    for s in [-1,1]:
        leg=ell(.096*s,-.17,.005,.095,.345,.105)
        hip=ell(.091*s,-.043,-.067,.106,.123,.108)
        body=join(body,join(leg,hip,.037),.031)
    return body

def grid(h=.02, lower=-.20, upper=.10):
    # Mirrored Kuhn split so both sides have matching connectivity.
    coords=np.mgrid[0:.205:h,lower:upper+.009:h,-.20:-.001:h].reshape(3,-1).T
    centers=coords+h/2
    x,y,z=centers.T
    cubes=coords[(shape(x,y,z)<0)&(z<-.02)&(y<upper)]
    pattern=np.array([np.vstack(([0,0,0],np.eye(3)[list(p)].cumsum(0))) for p in itertools.permutations(range(3))])
    nodes=(cubes[:,None,None,:]+h*pattern).reshape(-1,3)
    X,T=np.unique(np.round(np.concatenate([nodes,nodes*[-1,1,1]]),9),axis=0,return_inverse=True)
    T=T.reshape(-1,4).astype('i4')
    x,y,z=X.T
    fixed=(z>=z.max()-1e-7)|(y==y.min())|(y==y.max())|((abs(x)<.012)&(z>-.105))
    M=np.concatenate([np.ones((*T.shape,1)),X[T]],axis=2)
    G=np.ascontiguousarray(np.linalg.inv(M)[:,1:,:].transpose(0,2,1))
    vol=abs(np.linalg.det(M))/6
    deep=X[T].mean(1)[:,2]>-.08
    muV=vol*np.where(deep,4900.,2100.)
    lamV=muV*4
    mass=np.bincount(T.ravel(),np.repeat(vol*1000/4,4))
    return X,T,G,muV,lamV,mass,fixed

def full(g,d,fps=120,steps=40,contact=None,damping=DAMP,contact_scale=1.,mirror_x=False):
    X,T,G,mu,lam,m,fixed=g
    if X.dtype!=np.float64 or T.dtype!=np.int32 or T.shape[1:]!=(4,) or G.shape!=(len(T),4,3): raise ValueError("invalid grid")
    inp=np.array(d,dtype=float,order="C",copy=True)
    if inp.ndim!=2 or inp.shape[1]!=9 or len(inp)==0 or not np.isfinite(inp).all() or fps<=0 or not isinstance(steps,int) or steps<=0: raise ValueError("invalid drive or timestep")
    inp[:,1]+=9.80665
    out=np.zeros((len(inp),len(X),3))
    fun=ct.CDLL(str(Path(__file__).with_name('half.so' if mirror_x else 'engine.so'))).solve
    fun.argtypes=[ct.c_int]*4+[ct.c_double]*2+[np.ctypeslib.ndpointer(flags='C_CONTIGUOUS')]*8+[ct.c_void_p]*3+[ct.c_double]
    ptr=[None]*3
    if contact is not None:
        gap,hand,reaction=contact
        for a,size in zip(contact,[len(X),len(inp),len(inp)]):
            if a.shape!=(size,) or a.dtype!=np.float64 or not a.flags.c_contiguous or not np.isfinite(a).all():
                raise ValueError("bad contact buffer")
        reaction.fill(0)
        ptr=[a.ctypes.data for a in contact]
    fun.restype=ct.c_double
    j=fun(len(X),len(T),len(inp),steps,1/(steps*fps),damping,X,T,G,mu,lam,(~fixed)/m,inp,out,*ptr,contact_scale)
    if j<=0 or not np.isfinite(out).all(): raise ArithmeticError('element inversion or unstable step')
    return out,j

def reduce(g,levels=3):
    X,T,G,mu,lam,m,fixed=g
    if X.dtype!=np.float64 or T.dtype!=np.int32 or T.shape[1:]!=(4,) or G.shape!=(len(T),4,3): raise ValueError("invalid grid")
    # Rest tangent of compressible neo-Hookean energy.
    outer=G[:,:,None,:,None]*G[:,None,:,None,:]
    blocks=lam[:,None,None,None,None]*outer+mu[:,None,None,None,None]*(
        outer.swapaxes(3,4)+(G@G.transpose(0,2,1))[:,:,:,None,None]*np.eye(3))
    ids=(3*T[:,:,None]+np.arange(3)).reshape(-1,12)
    ij=np.broadcast_arrays(ids[:,:,None],ids[:,None,:])
    K=sparse.coo_matrix((blocks.transpose(0,1,3,2,4).ravel(),tuple(i.ravel() for i in ij)),shape=(3*len(X),)*2).tocsc()
    free=np.repeat(~fixed,3)
    K=K[free][:,free]
    mass=np.repeat(m[~fixed],3)
    solve=splu(K).solve
    # Block inverse iteration on affine acceleration fields.
    L=np.kron(np.c_[np.ones(len(X)),X],np.eye(3))[free]
    V=L
    basis=[]
    for i in range(levels):
        V=solve(mass[:,None]*V)
        Q=np.linalg.qr(np.sqrt(mass[:,None])*np.column_stack(basis+[V]))[0]
        V=Q/np.sqrt(mass[:,None])
        basis=[V]
        V=V[:,-12:]
    V=basis[0]
    eig,U=np.linalg.eigh(V.T@(K@V))
    Phi=np.zeros((len(free),len(eig)))
    Phi[free]=V@U
    return Phi.reshape(len(X),3,-1),eig,Phi[free].T@(mass[:,None]*L)

def drive(kind):
    t=np.arange(481)/120
    a=2*np.pi*t
    if kind=='run':
        x=.017*np.cos(1.5*a); y=-.035*np.cos(3*a); z=0*t
        angles=np.c_[0*t,.12*np.sin(1.5*a),.065*np.cos(1.5*a)]
    elif kind=='shift':
        x=.079*np.sin(1.65*a);y=.012*np.sin(3.3*a);z=.017*np.cos(1.65*a)
        angles=np.c_[.05*np.sin(a),.22*np.cos(1.65*a),.13*np.sin(1.65*a)]
    else:
        def pulse(c,w): return np.exp(-((t-c)/w)**2)
        y=.15*pulse(2.2,.19)-.082*pulse(1.88,.115)-.082*pulse(2.51,.093)
        x=z=t*0
        angles=np.c_[.28*pulse(2.54,.17),x,x]
    pos=np.c_[x,y,z]
    R=Rotation.from_euler('xyz',angles).as_matrix()
    return pos,R,np.array(drive_from_poses(pos,R,120))
