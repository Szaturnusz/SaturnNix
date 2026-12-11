import unittest
from engine import download_progress
class ProgressTests(unittest.TestCase):
    def test_known(self):
        fraction,label=download_progress(dict(total_bytes=100,downloaded_bytes=25,speed=1048576,eta=3))
        self.assertEqual(fraction,.25)
        self.assertIn('1.00 MiB/s',label)
    def test_unknown(self):
        self.assertEqual(download_progress({})[0],0)
    def test_clamp(self):
        self.assertEqual(download_progress(dict(total_bytes_estimate=10,downloaded_bytes=20))[0],1)
