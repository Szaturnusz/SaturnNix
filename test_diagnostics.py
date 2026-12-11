import unittest
from unittest.mock import patch
from diagnostics import report
from update_engine import update
class DiagnosticsTests(unittest.TestCase):
    def test_report(self):
        with patch('diagnostics.shutil.which',return_value=None):
            self.assertIn('ffmpeg: missing',report())
    def test_update_global_rejected(self):
        with patch('update_engine.sys.prefix','global'),patch('update_engine.sys.base_prefix','global'):
            with self.assertRaises(RuntimeError): update(print)
