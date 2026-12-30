import unittest
import numpy as np
from solid import grid,full,reduce,drive
from hippy_motion.modal import ModalHip
from analyze import simulate,landmarks

class SolidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g=grid()
        cls.id=landmarks(cls.g[0])
        cls.model=ModalHip(adult=True)

    def test_rest(self):
        d=np.zeros((12,9))
        d[:,1]=-9.80665
        u,j=full(self.g,d)
        self.assertEqual(j,1)
        self.assertLess(abs(u).max(),1e-13)
        self.assertEqual(abs(simulate(self.model,d)).max(),0)

    def test_partition_and_affine(self):
        X,T,G,*_=self.g
        np.testing.assert_allclose(G.sum(1),0,atol=1e-10)
        A=X[T].transpose(0,2,1)@G
        np.testing.assert_allclose(A,np.broadcast_to(np.eye(3),A.shape),atol=1e-10)

    def test_basis(self):
        B,k,L=reduce(self.g)
        self.assertGreater(k.min(),0)
        phi=B.reshape(-1,len(k))
        gram=phi.T@(np.repeat(self.g[-2],3)[:,None]*phi)
        np.testing.assert_allclose(gram,np.eye(len(k)),atol=1e-9)
        self.assertEqual(len(np.unique(self.id)),38)
        np.testing.assert_allclose(self.model.rest.reshape(38,3),self.g[0][self.id])

    def test_dynamic(self):
        d=drive('run')[2][:31]
        u,j=full(self.g,d)
        self.assertGreater(j,.3)
        self.assertEqual(abs(u[:,self.g[-1]]).max(),0)
        q=simulate(self.model,d)
        lite=(q@self.model.basis.T).reshape(len(d),38,3)
        self.assertLess(np.sqrt(np.mean(np.sum((lite-u[:,self.id])**2,2))),.003)
        self.assertGreater(abs(u).max(),.01)

    def test_replay(self):
        d=drive('shift')[2]
        self.model.reset()
        self.model.prime(d[0])
        pred=np.array([self.model.step(1/120,row) for row in d[1:]])
        expected=np.loadtxt('shift.csv',skiprows=1,delimiter=',')[1:,-114:].reshape(-1,38,3)
        np.testing.assert_allclose(pred.reshape(-1,38,3),expected,atol=1e-7)

    def test_inputs(self):
        with self.assertRaises(ValueError):self.model.step(.01,[1]*8)
        with self.assertRaises(ValueError):full(self.g,np.ones((2,8)))
        with self.assertRaises(ValueError):ModalHip(adult=False)
