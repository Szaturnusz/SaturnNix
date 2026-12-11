import unittest
from player import FREQUENCIES
class PlayerTests(unittest.TestCase):
    def test_bands(self): self.assertEqual(len(FREQUENCIES),10)
    def test_order(self): self.assertEqual(sorted(FREQUENCIES),list(FREQUENCIES))

class EqualizerTests(unittest.TestCase):
    def test_profiles(self):
        from player import PRESETS,safe_preamp
        for values in PRESETS.values():
            self.assertEqual(len(values),10)
            self.assertLessEqual(safe_preamp(values,12)+max(values),0)
    def test_backend(self):
        from player import Player
        from unittest.mock import Mock
        p=Player.__new__(Player); p.eq=Mock(); p.player=Mock()
        p.configure_eq([2]*10,-2,False)
        self.assertEqual(p.eq.set_amp_at_index.call_count,10)
        from player import native_preamp
        p.eq.set_preamp.assert_called_once_with(native_preamp(-2.))
        p.player.set_equalizer.assert_called_once_with(None)
    def test_neutral_bypasses_filter(self):
        from player import Player
        from unittest.mock import Mock
        p=Player.__new__(Player); p.eq=Mock(); p.player=Mock()
        p.configure_eq([0]*10,0,True)
        p.player.set_equalizer.assert_called_with(None)
        self.assertTrue(p.eq_enabled)
        p.configure_eq([2]+[0]*9,-2,True)
        p.player.set_equalizer.assert_called_with(p.eq)
        p.configure_eq([0]*10,0,True)
        p.player.set_equalizer.assert_called_with(None)
        p.configure_eq([0]*10,3,True)
        p.player.set_equalizer.assert_called_with(p.eq)

    def test_native_gain_compensation(self):
        from player import native_preamp, safe_preamp, PRESETS
        self.assertAlmostEqual(10**(native_preamp(0)/20)*0.25, 1.0)
        for values in PRESETS.values():
            gain=safe_preamp(values,0)
            self.assertAlmostEqual(10**(native_preamp(gain)/20)*0.25,10**(gain/20))
        self.assertEqual(native_preamp(12),20)
