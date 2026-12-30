"""Check sensitivity to the voxel size, including boundary changes."""
import json
from solid import *
from scipy.spatial import cKDTree
from analyze import landmarks
if __name__=='__main__':
    coarse=grid()
    g=grid(.01)
    xyz=coarse[0][landmarks(coarse[0])]
    dist,ids=cKDTree(g[0]).query(xyz)
    d=np.load('run.npz')
    u,j=full(g,d['d'][:121],steps=80)
    ref=d['fem'][:121,landmarks(coarse[0])]
    delta=np.linalg.norm(u[:,ids]-ref,axis=2)*1000
    result=dict(fine_elements=len(g[1]),fine_nodes=len(g[0]),max_distance_mm=dist.max()*1000,
                min_J=j,spatial_rms_mm=np.mean(delta**2)**.5,max_mm=delta.max())
    print(result)
    Path('refinement.json').write_text(json.dumps(result,indent=2))
