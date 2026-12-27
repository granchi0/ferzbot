import unittest
from src.footage_story import validate_scenes

def scene(text):
    return {"text":text,"queries":["volcanic lava flow","volcano crater"]}

class StoryRecoveryTests(unittest.TestCase):
    def test_three_scenes_are_accepted(self):
        text=" ".join(["Il magma risale attraverso le fratture della crosta terrestre."]*5)
        rows=[scene(text),scene(text),scene(text)]
        self.assertEqual(len(validate_scenes({"scenes":rows})),3)

    def test_short_story_rejected_with_count(self):
        with self.assertRaisesRegex(ValueError,"ricevute"):
            validate_scenes({"scenes":[scene("La lava scorre."),scene("Si raffredda.")]})

    def test_malformed_data_rejected(self):
        for value in ([],None,{"scenes":[None]}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_scenes(value)

    def test_custom_text_preserved(self):
        originals=[{"text":"La lava scorre."}]
        rows=validate_scenes({"scenes":[scene("Testo diverso")]},originals)
        self.assertEqual(rows[0]["text"],originals[0]["text"])

if __name__=="__main__":
    unittest.main()
