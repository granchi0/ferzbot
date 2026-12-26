"""Anteprima cloud con verifica visiva e ritaglio verticale."""
from pathlib import Path
from src.scene_audio import synthesize_scenes
from src.visual_montage import render_visual

if __name__ == "__main__":
    scenes=[
        {"text":"Durante un'eruzione vulcanica la lava può scorrere lungo i fianchi del vulcano.",
         "queries":["volcanic lava flow","volcano eruption"]},
        {"text":"Quando si raffredda, la superficie della lava si solidifica e forma una crosta.",
         "queries":["cooling lava crust","lava flow cooling"]},
    ]
    audio,ass,durations=synthesize_scenes(scenes,"it-IT-DiegoNeural",Path("tmp/preview_audio"))
    render_visual(scenes,durations,audio,ass,Path("output/preview.mp4"),Path("tmp/preview_visual"))
