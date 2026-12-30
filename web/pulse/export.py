# Run from HipPy with python web/pulse/export.py
import sys
sys.path.insert(0,'.')
from thigh_movie import p,posed,skin,X,s,c,shape,marching_cubes,np,cKDTree
h=.009
grid=np.ogrid[-.234:.235:h,-.441:.217:h,-.216:.208:h]
v,f,*_=marching_cubes(shape(*grid),0,spacing=(h,)*3)
v-=[.234,.441,.216]
idx=cKDTree(p).query(v)[1]
from scipy.sparse import csr_matrix
a=csr_matrix((np.ones(f.size),(f.flatten(),np.roll(f,1,axis=1).flatten())),shape=(len(v),len(v)))
a=a+a.T
P=posed[idx].copy()
for _ in range(3): v=.55*v+.45*(a@v)/np.asarray(a.sum(1))
for _ in range(3): P=.55*P+.45*(a@P)/np.asarray(a.sum(1))
P+=[0,.105,.012]
P[:,2]*=-1
mir=cKDTree(X).query(X*[-1,1,1])[1]
b=np.load('bilateral.npz')
foot=b['u'][104:400:4][:,b['restore']]
foot[:,X[:,0]<0,0]*=-1
hand=np.load('thigh1.npz')['u'][120:416:4]
with open('web/public/pulse/model.bin','wb') as out:
 np.array([len(v),f.size,len(hand)],'<u4').tofile(out)
 np.c_[P,v].astype('<f4').tofile(out)
 f.astype('<u2').tofile(out)
 M=skin[idx]
 for j,clip in enumerate((foot,hand,hand[:,mir])):
  if j==2:clip[:,:,0]*=-1
  for k,u in enumerate(clip):
   x,y,z=(M@u).T
   r=np.c_[x,c[idx]*y-s[idx]*z,-s[idx]*y-c[idx]*z]
   np.clip(np.round(r*3200),-127,127).astype('i1').tofile(out)
 print(len(v),f.size,len(hand))
