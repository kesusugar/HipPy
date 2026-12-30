"""Compare changes independently under a shared acceleration pulse."""
from dataclasses import replace
import numpy as np
from presets import PRESETS
from solid import grid,full
from analyze import landmarks
g=grid()
point=landmarks(g[0])[0]
s,f=PRESETS.values()
t=np.arange(241)/240
d=np.zeros((len(t),9))
d[:,1]=-9.80665
d[:,2]=8*np.sin(np.pi*np.minimum(t/.08,1))**2
for label,pr in [('standard',s),('size_only',replace(f,stiffness=1,damping=s.damping)),('full',f)]:
    solid=pr.volume(g)
    u,j=full(solid,d,240,20,damping=pr.damping)
    z=u[:,point,2]*1000
    i=z.argmax()
    k=i+z[i:].argmin()
    print(label,'mm',z[i],z[k],'reversal_ms',(k-i)*1000/240,'J',j,flush=True)
