import tempfile
from pathlib import Path
from src.volcano_visuals import render
import json
import subprocess

def main():
    with tempfile.TemporaryDirectory() as folder:
        for mode in ("lava","chamber","plume","plates","structure"):
            path=Path(folder)/(mode+".mp4")
            render(mode,.25,path)
            data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
            stream=data["streams"][0]
            assert stream["width"]==720 and stream["height"]==1280
    print("Illustrazioni verticali operative")

if __name__=="__main__":
    main()
