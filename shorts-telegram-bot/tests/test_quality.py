import unittest
from src.visual_montage import crop_geometry
from src.scene_audio import prosody, phrases

class QualityTests(unittest.TestCase):
    def test_portrait_crop(self):
        for w,h in [(1920,1080),(1080,1920),(1280,720),(720,1280),(1080,1080)]:
            x,y=crop_geometry(w,h)
            self.assertLessEqual(x,w)
            self.assertLessEqual(y,h)
            self.assertAlmostEqual(x/y,9/16,places=2)

    def test_prosody(self):
        self.assertEqual(len(phrases("Davvero? Ecco perché.")),2)
        self.assertEqual(prosody("Davvero?",0,2)[1],"+3Hz")
        self.assertEqual(prosody("Ecco perché.",1,2)[1],"-2Hz")

if __name__ == "__main__":
    unittest.main()
