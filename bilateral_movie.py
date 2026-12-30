"""Two real-time angles followed by an eighth-speed replay."""
import numpy as np
from thigh_movie import frame,encoder,X
from pathlib import Path
import sys

data=dict(np.load('bilateral.npz'))
negative=X[:,0]<0
def render(j,angle):
    u=data['u'][j,data['restore']]
    u[negative,0]*=-1
    return frame(u,angle,data['move'][j],(1,))[0]
if __name__=='__main__':
    if 'test' in sys.argv:
        for j,t in enumerate([.34,3.5,data['centers'][-1],5.92]):
            for k,az in enumerate([52,0,27]):
                render(round(t*480),az).resize((248,310)).save(f'/tmp/map{j}{k}.png')
    else:
        pipe=encoder('Bilateral-Map')
        for az,seq in [(52,range(0,2880,8)),(0,range(0,2880,8)),(27,range(2160,2880))]:
            for j in seq:pipe.stdin.write(render(j,az).tobytes())
        pipe.stdin.close()
        assert pipe.wait()==0
