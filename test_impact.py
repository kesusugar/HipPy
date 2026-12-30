import unittest
import numpy as np
from solid import grid, full

class ImpactTests(unittest.TestCase):
    def test_unilateral_contact(self):
        g=grid()
        X=g[0]
        i=np.argmin(np.linalg.norm(X-[.08,-.04,-.18],axis=1))
        d=np.zeros((25,9))
        d[:,1]=-9.80665
        gap=np.full(len(X),2.)
        gap[i]=-.18
        hand=np.full(len(d),-.21)
        hand[3:7]=-.179
        force=np.zeros_like(hand)
        u,j=full(g,d,480,10,(gap,hand,force))
        self.assertGreater(j,.5)
        self.assertEqual(force[:3].max(),0)
        self.assertGreater(force.max(),0)
        self.assertEqual(force[8:].max(),0)
        self.assertGreater(u[4,i,2],0)
        self.assertEqual(abs(u[:,g[-1]]).max(),0)
        self.assertTrue(np.all(force>=0))
