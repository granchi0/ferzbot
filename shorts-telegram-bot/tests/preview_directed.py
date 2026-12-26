"""Anteprima cloud con geometrie dimostrative di un vulcano."""
from pathlib import Path
from src.scene_audio import synthesize_scenes
from src.animated_video import render_scenes

def obj(shape, points, role, motion="still", width=2):
    return dict(shape=shape, points=points, role=role, motion=motion, width=width)

def sample_scenes():
    backdrop = [
        obj("ellipse",[[65,12],[82,22]],"warm","pulse"),
        obj("poly",[[0,55],[26,38],[51,56],[78,40],[100,54],[100,75],[0,75]],"mid"),
        obj("line",[[0,75],[100,75]],"accent"),
    ]
    base = [
        obj("poly",[[4,86],[23,64],[37,32],[44,23],[57,23],[65,39],[78,65],[96,86]],"mid"),
        obj("poly",[[4,86],[23,64],[43,55],[76,63],[96,86]],"ink"),
        obj("poly",[[23,64],[37,42],[61,40],[78,65],[44,59]],"accent"),
        obj("poly",[[37,42],[44,23],[57,23],[65,39],[50,44]],"mid"),
        obj("ellipse",[[42,20],[59,27]],"dark"),
        obj("poly",[[39,76],[46,66],[48,42],[46,27],[54,27],[55,45],[57,68],[63,76]],"warm","pulse"),
        obj("ellipse",[[35,70],[66,88]],"warm","pulse"),
        obj("line",[[12,83],[29,68],[39,48]],"light","still",2),
        obj("line",[[60,44],[70,62],[88,80]],"light","still",2),
    ]
    plume = [
        obj("ellipse",[[39,10],[61,23]],"warm","rise"),
        obj("ellipse",[[34,2],[49,14]],"accent","rise"),
        obj("ellipse",[[51,4],[68,16]],"mid","drift"),
    ]
    flow = [
        obj("poly",[[56,25],[62,29],[68,42],[75,51],[82,68],[75,65],[65,52],[59,40]],"warm","drift"),
        obj("ellipse",[[77,62],[90,69]],"warm","pulse"),
    ]
    texts = [
        "Sotto molti vulcani il magma può accumularsi in profondità. La pressione dei gas contribuisce a spingerlo verso la superficie.",
        "Quando il magma risale, la pressione diminuisce. I gas si espandono e possono frammentare il materiale fuso.",
        "Se la lava scorre lungo il fianco, perde calore. La sua viscosità dipende anche dalla composizione e dalla temperatura.",
    ]
    return [{"text": t, "label": label, "motif": "volcano", "palette": "history",
             "shot": shot, "art": base+extra, "backdrop": backdrop}
            for t,label,shot,extra in zip(texts,["Camera magmatica","Gas in espansione","La colata"],
                                          ["wide","close","right"],[[],plume,flow])]

if __name__ == "__main__":
    scenes = sample_scenes()
    audio, ass, durations = synthesize_scenes(scenes,"it-IT-DiegoNeural",Path("tmp/preview"))
    render_scenes(scenes,durations,audio,ass,Path("output/preview.mp4"))
