import unittest
from src.stock_footage import license_ok, plain
from src.footage_story import validate_scenes

class StockTests(unittest.TestCase):
    def test_licenses(self):
        def meta(lic, short):
            return {"License":{"value":lic},"LicenseShortName":{"value":short}}
        self.assertTrue(license_ok(meta("cc-zero","CC0")))
        self.assertTrue(license_ok(meta("pd-usgov","Public domain")))
        self.assertFalse(license_ok(meta("cc-by-sa-4.0","CC BY-SA 4.0")))
        self.assertFalse(license_ok(meta("cc-by-4.0","CC BY 4.0")))
        self.assertFalse(license_ok({}))

    def test_custom_words(self):
        source=[{"text":"La Luna brilla."}]
        rows=validate_scenes({"scenes":[{"queries":["moon surface","lunar landscape"]}]},source)
        self.assertEqual(rows[0]["text"],source[0]["text"])

    def test_plain(self):
        self.assertEqual(plain("<p>Test &amp; prova</p>"),"Test & prova")

if __name__ == "__main__":
    unittest.main()
