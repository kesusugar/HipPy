"""Build both sets of display vertices and FEM modes. Run from HipPy."""
import sys
sys.path.insert(0,'.')
from solid import grid,reduce
from presets import PRESETS
from compare import p,f,weights
import numpy as np, base64
sel=(p[f,1].max(1)<.1081)&(p[f,1].min(1)>-.1981)&(p[f,2].max(1)<.0021)
nodes,ix=np.unique(f[sel],return_inverse=True)
assert len(nodes)<65536
print(len(nodes),ix.size)
payload=[np.array([len(nodes),ix.size],dtype='<u4').tobytes(),ix.astype('<u2').tobytes()]
g=grid()
for preset in PRESETS.values():
    B,eig,_=reduce(preset.volume(g))
    basis=weights[nodes]@B.reshape(len(B),-1)
    # Coordinate convention for the web camera: posterior points toward +Z.
    basis=basis.reshape(-1,3,36)*np.array([-1,1,-1])[None,:,None]
    pos=(preset.deform(p[nodes])-[0,-.042,-.075-.085*(preset.depth-1)])*[-1,1,-1]
    scale=np.abs(basis).max(axis=(0,1))/32760
    payload.extend([pos.astype('<f4').tobytes(),eig.astype('<f4').tobytes(),scale.astype('<f4').tobytes(),np.round(basis/scale).astype('<i2').tobytes()])
open("web/mesh.bin","wb").write(b''.join(payload))
