import tempfile
import unittest
import wave
from pathlib import Path
from src.story_generator import MOTIFS, custom_plan, validate_plan
from src.illustration import ScenePainter
from src.tts_subtitles import WordTiming, _write_ass_file, _format_ass_time
from src.animated_video import render_scenes

class IllustratedTests(unittest.TestCase):
    def test_custom_preserves_words(self):
        text = "La Luna orbita intorno alla Terra. La luce arriva dal Sole."
        scenes = custom_plan(text)
        self.assertEqual(" ".join(s["text"] for s in scenes), text)

    def test_invalid_plan(self):
        with self.assertRaises(ValueError):
            validate_plan({"scenes": [{"text": "ciao", "motif": "missing", "label": "x"}]*3})

    def test_all_motifs_draw(self):
        for motif in MOTIFS:
            with self.subTest(motif=motif):
                scene = {"text": "Una scena.", "motif": motif, "label": "Una scena"}
                painter = ScenePainter(scene, 0, 1)
                self.assertEqual(painter.frame(.1, .2).size, (540,960))

    def test_subtitle_time_and_tags(self):
        self.assertEqual(_format_ass_time(59.999), "0:01:00.00")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"s.ass"
            _write_ass_file([WordTiming("Ciao",0,.4)], p)
            text = p.read_text(encoding="utf-8")
            self.assertIn(r"\c&H0000FFFF&", text)
            self.assertIn("CIAO", text)

    def test_render_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            audio=root/"a.wav"
            with wave.open(str(audio),"wb") as w:
                w.setparams((1,2,24000,0,"NONE","not compressed"))
                w.writeframes(bytes(24000))
            ass=root/"s.ass"
            _write_ass_file([WordTiming("Ciao",0,.4)],ass)
            output=root/"out.mp4"
            render_scenes([{"text":"Ciao","motif":"space","label":"Luna"}],
                          [.5],audio,ass,output)
            self.assertGreater(output.stat().st_size, 1000)

if __name__ == "__main__":
    unittest.main()
