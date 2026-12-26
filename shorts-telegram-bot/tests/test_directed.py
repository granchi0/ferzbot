import unittest
from src.scene_art import DirectedPainter, validate_objects
from src.story_generator import validate_plan
from preview_directed import sample_scenes

class DirectedTests(unittest.TestCase):
    def test_art_validation(self):
        for s in sample_scenes():
            self.assertEqual(len(validate_objects(s["art"],8,24)),len(s["art"]))
            self.assertEqual(len(validate_objects(s["backdrop"],3,10)),3)
        with self.assertRaises(ValueError):
            validate_objects([{"shape":"poly","role":"warm","points":[[200,0],[1,1],[2,2]]}]*5)

    def test_directed_frames(self):
        for i,s in enumerate(sample_scenes()):
            painter=DirectedPainter(s,i,3)
            self.assertEqual(painter.frame(.5,.2).size,(540,960))
            self.assertNotEqual(painter.frame(.1,.1).tobytes(),painter.frame(.9,.9).tobytes())

    def test_duplicate_art_rejected(self):
        samples=sample_scenes()
        scenes=[dict(samples[0],text="Una spiegazione interessante sui vulcani e sulla pressione. "*4,
                     shot="wide" if i%2 else "close") for i in range(4)]
        with self.assertRaises(ValueError):
            validate_plan({"palette":"history","scenes":scenes})

if __name__ == "__main__":
    unittest.main()
