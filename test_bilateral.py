from bilateral import *
import unittest
class Symmetry(unittest.TestCase):
    def test_mirror(self):
        g=symmetric_volume()
        h,restore=half_grid(g)
        _,d,stroke,_,_=drive()
        sl=slice(100,170)
        u=[]
        for cut,geo in enumerate((g,h)):
            f=np.zeros(70)
            v,_=full(geo,d[sl],480,20,contact=(loads(geo[0]),stroke[sl],f),damping=13.,contact_scale=.25,mirror_x=bool(cut))
            if cut:
                v=v[:,restore]
                v[:,g[0][:,0]<0,0]*=-1
            u.append(v)
        self.assertGreater(np.max(np.abs(u[0])),.01)
        np.testing.assert_allclose(u[0],u[1],atol=1e-9)
