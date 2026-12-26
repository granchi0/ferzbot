"""Montaggio di scene illustrate con FFmpeg."""
from bisect import bisect_right
from pathlib import Path
import math
import subprocess
from PIL import Image
from src.illustration import ScenePainter, W, H
from src.scene_art import DirectedPainter
from src.video_editor import _escape_ffmpeg_filter_path

def render_scenes(scenes, durations, audio_path: Path, ass_path: Path, output_path: Path):
    if not scenes or len(scenes) != len(durations):
        raise ValueError("Scene e durate non corrispondono")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fps = 24
    starts = [0.0]
    for duration in durations:
        starts.append(starts[-1] + duration)
    painters = [DirectedPainter(s, i, len(scenes)) if s.get("art") else ScenePainter(s, i, len(scenes))
                for i,s in enumerate(scenes)]
    ass = _escape_ffmpeg_filter_path(ass_path)
    filters = f"scale=720:1280:flags=bicubic,setsar=1,ass='{ass}'"
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
           "-s",f"{W}x{H}","-r",str(fps),"-i","pipe:0","-i",str(audio_path),
           "-vf",filters,"-map","0:v:0","-map","1:a:0","-c:v","libx264",
           "-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-c:a","aac",
           "-b:a","128k","-movflags","+faststart","-shortest",str(output_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    previous = None
    last_index = -1
    try:
        for frame in range(math.ceil(starts[-1]*fps)):
            t = frame/fps
            idx = min(len(scenes)-1, bisect_right(starts,t)-1)
            local = t-starts[idx]
            if idx != last_index:
                if last_index >= 0:
                    previous = painters[last_index].frame(durations[last_index], 1)
                last_index = idx
            image = painters[idx].frame(local, min(1,local/durations[idx]))
            if previous is not None and local < .25:
                image = Image.blend(previous, image, min(1, local/.25))
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg non ha completato il rendering")
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    return output_path
