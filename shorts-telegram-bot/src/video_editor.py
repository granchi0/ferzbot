"""Composizione video verticale 9:16 con FFmpeg (gameplay + voce + sottotitoli)."""

from pathlib import Path
import json
import os
import random
import subprocess
import requests


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}


def get_media_duration(path: Path) -> float:
    """Restituisce la durata in secondi usando ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def resolve_gameplay_video(gameplay_dir: Path, cache_dir: Path) -> Path:
    """Seleziona un video gameplay locale oppure lo scarica da GAMEPLAY_URL."""
    candidates = [
        p for p in gameplay_dir.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    ] if gameplay_dir.exists() else []

    if candidates:
        return random.choice(candidates)

    gameplay_url = os.environ.get("GAMEPLAY_URL", "").strip()
    if gameplay_url:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cached_file = cache_dir / "gameplay_downloaded.mp4"
        if not cached_file.exists():
            with requests.get(gameplay_url, stream=True, timeout=120) as resp:
                resp.raise_for_status()
                with cached_file.open("wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
        return cached_file

    raise FileNotFoundError(
        "Nessun video gameplay trovato in assets/gameplay/ e GAMEPLAY_URL non impostato."
    )


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Esegue l'escaping di un path per il filtro ass= di FFmpeg."""
    posix = path.resolve().as_posix()
    return posix.replace(":", r"\:").replace("'", r"\'")


def render_short_video(
    gameplay_path: Path,
    audio_path: Path,
    ass_path: Path,
    output_path: Path,
) -> Path:
    """Unisce gameplay, voce e sottotitoli in un video MP4 verticale 1080x1920."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    audio_duration = get_media_duration(audio_path)
    target_duration = min(audio_duration + 0.5, 59.5)  # Limite YouTube Shorts < 60s
    gameplay_duration = get_media_duration(gameplay_path)

    max_start = max(0.0, gameplay_duration - target_duration - 1.0)
    start_offset = random.uniform(0.0, max_start) if max_start > 1.0 else 0.0

    escaped_ass = _escape_ffmpeg_filter_path(ass_path)
    video_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "setsar=1,"
        f"ass='{escaped_ass}'"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-ss",
        f"{start_offset:.2f}",
        "-i",
        str(gameplay_path),
        "-i",
        str(audio_path),
        "-t",
        f"{target_duration:.2f}",
        "-vf",
        video_filter,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "26",
        "-maxrate",
        "4500k",
        "-bufsize",
        "9000k",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(output_path),
    ]

    subprocess.run(cmd, check=True)
    return output_path
