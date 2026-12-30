import unittest
import numpy as np
from presets import PRESETS
from solid import grid

class Presets(unittest.TestCase):
    def test_identity(self):
        g=grid()
        for old,new in zip(g,PRESETS['standard'].volume(g)):
            np.testing.assert_allclose(old,new)

    def test_rest_geometry(self):
        g=grid()
        x,t,grad,mu,lam,m,fixed=PRESETS['full'].volume(g)
        self.assertGreater(m.sum(),g[-2].sum())
        self.assertTrue(np.all(m>0))
        def signed(X):
            return np.linalg.det(X[t[:,1:]]-X[t[:,0,None]])
        self.assertTrue(np.all(signed(g[0])*signed(x)>0))
        np.testing.assert_allclose(grad.sum(1),0,atol=1e-10)
        self.assertTrue(np.allclose(x[:,0].max(),-x[:,0].min()))
