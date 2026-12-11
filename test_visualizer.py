import unittest, math
from visualizer import spectrum
class SpectrumTests(unittest.TestCase):
    def test_silence(self): self.assertEqual(spectrum([0]*1024),[0]*24)
    def test_tone(self):
        values=spectrum([int(20000*math.sin(2*math.pi*64*i/1024)) for i in range(1024)])
        self.assertEqual(len(values),24); self.assertGreater(max(values),0.7)

    def test_waveform(self):
        from visualizer import waveform
        self.assertEqual(waveform([0]*1024),[0.0]*64)
        self.assertEqual(waveform([-32768]*1024),[-1.0]*64)

    def test_timed_block(self):
        import tempfile, wave, array, pathlib
        from visualizer import analyze_block, RATE, FPS
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'pulse.wav'
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,RATE,0,'NONE','not compressed'))
                f.writeframes(array.array('h',[int(20000*math.sin(2*math.pi*100*i/RATE)) if RATE<=i<2*RATE else 0 for i in range(3*RATE)]).tobytes())
            frames=analyze_block(p,0)
            self.assertEqual(frames.shape,(240,24))
            self.assertEqual(float(frames[10].max()),0)
            self.assertGreater(float(frames[45].max()),.7)
            self.assertEqual(float(frames[75].max()),0)
    def test_smoothing(self):
        from visualizer import smooth_bands
        self.assertAlmostEqual(smooth_bands([0],[1])[0],.85)
        self.assertAlmostEqual(smooth_bands([1],[0])[0],.72)
