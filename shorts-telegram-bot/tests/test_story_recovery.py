import unittest
from src.footage_story import validate_scenes
from src.visual_montage import sample_starts
from src.volcano_visuals import mode_for
from src.footage_story import volcano_backup, desert_backup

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

    def test_sample_intervals_do_not_overlap(self):
        starts=sample_starts(50,12,4)
        self.assertTrue(all(b-a>=12 for a,b in zip(starts,starts[1:])))

    def test_volcano_fallback_is_specific(self):
        self.assertIsNone(volcano_backup("vulcani su Marte"))
        self.assertIsNotNone(volcano_backup("approfondimento sui vulcani"))
        self.assertEqual(mode_for("La lava si raffredda."),"lava")
        self.assertIsNone(mode_for("Una stella esplode.","Una stella esplode."))

    def test_desert_backup(self):
        from src.desert_visuals import mode_for as desert_mode
        self.assertIsNotNone(desert_backup("approfondimento sul deserto"))
        self.assertIsNone(desert_backup("deserto polare"))
        self.assertEqual(desert_mode("Il vento sposta la sabbia.","Il Sahara è un deserto."),"wind")
        self.assertIsNone(desert_mode("Il vento soffia.","Sul pianeta Venere."))

    def test_custom_text_preserved(self):
        originals=[{"text":"La lava scorre."}]
        rows=validate_scenes({"scenes":[scene("Testo diverso")]},originals)
        self.assertEqual(rows[0]["text"],originals[0]["text"])

if __name__=="__main__":
    unittest.main()
