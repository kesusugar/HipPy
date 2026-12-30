import numpy as np,sys
sys.path.insert(0,'.')
from swing import hand_mesh,origin,orientation
from scipy.sparse import csr_matrix
v,f=hand_mesh()
v=(v-origin)@orientation
v[:,2]=-v[:,2]-.016
# Extend the existing wrist into the lower forearm.
k=np.clip((-v[:,1]-.062)/.013,0,1)
v[:,1]-=.78*k**2
v[:,0]*=1+1.05*k**2
v[:,2]*=1+.9*k**2
a=csr_matrix((np.ones(f.size),(f.flatten(),np.roll(f,1,axis=1).flatten())),shape=(len(v),len(v)))
a=a+a.T
for i in range(4):v=.48*v+.52*(a@v)/np.asarray(a.sum(1))
x,y,z=v.T
for i,(base,l,s) in enumerate([(-.031,.079,-.012),(-.010,.089,-.003),(.011,.083,.006),(.031,.063,.015)]):
 t=(y-.032)/l
 dx=x-base-s*t
 for j in [0,.46,.73]:
  z+=.002*np.exp(-(dx/.008)**2-((t-j)/.072)**2)
 z+=.0016*np.exp(-(dx/.003)**2-((y-.003)/.032)**2)*(z>.006)
print(len(v))
with open('web/public/rhythm/hand.dat','wb') as out:
 np.array([len(v)],'<u4').tofile(out)
 v.astype('<f4').tofile(out)
 f.astype('<u2').tofile(out)
