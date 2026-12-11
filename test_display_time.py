import unittest
from visualizer import display_time
class DisplayTimeTests(unittest.TestCase):
    def test_interpolation_pause_seek(self):
        s,t=display_time(None,10,100,True)
        s,t=display_time(s,10,100.1,True)
        self.assertAlmostEqual(t,10.092)
        s,t=display_time(s,3,100.2,True)
        self.assertEqual(t,3)
        self.assertEqual(display_time(s,3,101,False),(None,3))

    def test_coarse_timestamps_never_reverse(self):
        s=None; last=0
        for i in range(120):
            now=i/30; raw=int(now*4)/4
            s,t=display_time(s,raw,now,True)
            self.assertGreaterEqual(t,last)
            self.assertLess(abs(t-now),.4)
            last=t
