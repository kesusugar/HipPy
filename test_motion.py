import unittest
import math
from hippy_motion import HipModel, drive_from_poses

REST = (0,-9.80665,0,0,0,0,0,0,0)
TURN = REST[:-2]+(10,0)


class Motion(unittest.TestCase):
    def setUp(self):
        self.model = HipModel("L", adult=True)

    def test_still(self):
        r = ((1,0,0),(0,1,0),(0,0,1))
        for d in drive_from_poses([(0,0,0)]*5, [r]*5, 60, loop=True):
            self.assertEqual(self.model.positions(self.model.step(1/60,d)), self.model.rest)

    def test_mirror(self):
        left = self.model.step(1/60, TURN)
        right = HipModel("R", adult=True).step(1/60, REST[:-2]+(-10,0))
        self.assertEqual(len(left),19)
        for key,(x,y,z) in left.items():
            self.assertEqual(right[key],(-x,y,z))

    def test_decay(self):
        first = self.model.step(1/60, TURN)
        self.assertGreater(first["H00"][2],0)
        for _ in range(180):
            last = self.model.step(1/60, REST)
        self.assertLess(math.hypot(*last["H00"]),1e-9)
        self.model.reset()
        self.assertEqual(first, self.model.step(1/60,TURN))

    def test_limit(self):
        for p in self.model.step(1, (1000,)*9).values():
            self.assertLessEqual(math.hypot(*p),0.045)

    def test_frame_rate(self):
        def run(fps):
            self.model.reset()
            for _ in range(fps//10):
                result = self.model.step(1/fps, TURN)
            return result
        self.assertEqual(run(30),run(120))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.model.step(0, REST)
        with self.assertRaises(ValueError):
            HipModel("L", adult=False)
