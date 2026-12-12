"""Regression: FFmpeg loudnorm must not feed a 192000-sample block to FLAC."""
import json
import pathlib
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from engine import convert


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg needed')
class FlacNormalizationTests(unittest.TestCase):
    def test_normalized_flac_uses_valid_sample_rate(self):
        with tempfile.TemporaryDirectory() as d:
            source = pathlib.Path(d) / 'source.wav'
            with wave.open(str(source), 'wb') as f:
                f.setparams((1, 2, 44100, 0, 'NONE', 'not compressed'))
                f.writeframes(struct.pack('<h', 4096) * 44100)
            result = convert(source, d, 'FLAC', normalize=True, log=lambda _: None)
            probe = json.loads(subprocess.check_output([
                'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(result)
            ]))
            self.assertEqual(probe['streams'][0]['codec_name'], 'flac')
            self.assertEqual(int(probe['streams'][0]['sample_rate']), 48000)
