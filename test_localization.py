import unittest
from localization import LANGUAGES, TABLE, KEYS, translate
class LocalizationTests(unittest.TestCase):
    def test_languages(self):
        self.assertEqual(len(LANGUAGES),14)
        for lang in LANGUAGES:
            if lang!='hu': self.assertEqual(set(TABLE[lang]),set(KEYS))
    def test_fallback(self): self.assertEqual(translate('xx','Stop'),'Stop')

def test_english_fallback():
    from localization import translate
    assert translate('de','Online borítókép') == 'Online-Cover'
    assert translate('hu','Online borítókép') == 'Online borítókép'

class FallbackTests(unittest.TestCase):
    def test_extended_keys(self):
        test_english_fallback()
        for lang in LANGUAGES:
            for key in KEYS:
                self.assertTrue(translate(lang,key))

class NativeLegacyTests(unittest.TestCase):
    def test_native_legacy_rows(self):
        from localization import LEGACY_KEYS, LEGACY_ROWS
        self.assertEqual(set(LEGACY_ROWS), set(LANGUAGES)-{"hu","en"})
        for lang in LEGACY_ROWS:
            for key in LEGACY_KEYS:
                self.assertNotEqual(translate(lang,key),translate("en",key))

class InterfaceTranslationTests(unittest.TestCase):
    def test_ui_rows(self):
        from localization import UI_KEYS, UI_ROWS
        self.assertEqual(set(UI_ROWS), set(LANGUAGES)-{'hu'})
        for lang in LANGUAGES:
            for key in UI_KEYS:
                self.assertTrue(translate(lang,key))
                if lang!='hu': self.assertNotEqual(translate(lang,key),key)
            self.assertIn('42',translate(lang,'Várakozik: {count}').format(count=42))

class SettingsHeaderTests(unittest.TestCase):
    def test_header_all_languages(self):
        from localization import SETTINGS_HEADER_KEY, SETTINGS_HEADER_ROWS
        self.assertEqual(set(SETTINGS_HEADER_ROWS), set(LANGUAGES)-{'hu'})
        self.assertEqual(translate('hu','Settings'), 'Beállítások')
        for lang in LANGUAGES:
            self.assertEqual(translate(lang,'Settings'), translate(lang,'Beállítások'))
            self.assertEqual(translate(lang, SETTINGS_HEADER_KEY), SETTINGS_HEADER_ROWS.get(lang, SETTINGS_HEADER_KEY))
