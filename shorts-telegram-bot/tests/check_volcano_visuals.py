import tempfile
from pathlib import Path
from src.volcano_visuals import render
from src.desert_visuals import render as render_desert
import json
import subprocess

def main():
    with tempfile.TemporaryDirectory() as folder:
        for mode in ("dunes","wind","rock","oasis","heat"):
            path=Path(folder)/("desert_"+mode+".mp4")
            render_desert(mode,.25,path)
            data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
            assert data["streams"][0]["width"]==720 and data["streams"][0]["height"]==1280
        for mode in ("lava","chamber","plume","plates","structure"):
            path=Path(folder)/(mode+".mp4")
            render(mode,.25,path)
            data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
            stream=data["streams"][0]
            assert stream["width"]==720 and stream["height"]==1280
    print("Illustrazioni verticali operative")

if __name__=="__main__":
    main()
