"""Scarica un video YouTube, trova i momenti migliori con Gemini e crea clip 9:16 sottotitolate."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

from faster_whisper import WhisperModel
from google import genai
from google.genai import errors

from src.pipeline import send_video_to_telegram
from src.story_generator import FALLBACK_MODELS
from src.tts_subtitles import WordTiming, _write_ass_file
from src.video_editor import _escape_ffmpeg_filter_path


def download_youtube_video(url: str, work_dir: Path) -> Path:
    """Scarica il video YouTube in MP4 (max 1080p) usando yt-dlp."""
    output_tpl = str(work_dir / "source.%(ext)s")
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "--extractor-args",
        "youtube:player_client=android,web",
        "-f",
        "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b",
        "--merge-output-format",
        "mp4",
        "-o",
        output_tpl,
    ]

    cookies_content = os.environ.get("YOUTUBE_COOKIES", "").strip()
    if cookies_content:
        cookies_path = work_dir / "cookies.txt"
        cookies_path.write_text(cookies_content + "\n", encoding="utf-8")
        cmd.extend(["--cookies", str(cookies_path)])

    cmd.append(url)
    subprocess.run(cmd, check=True)
    video_path = work_dir / "source.mp4"
    if not video_path.exists():
        matches = list(work_dir.glob("source.*"))
        if not matches:
            raise FileNotFoundError("Download YouTube fallito: nessun file trovato.")
        video_path = matches[0]
    return video_path


def transcribe_video(video_path: Path) -> tuple[list[dict], list[WordTiming]]:
    """Trascrive l'audio con faster-whisper e restituisce segmenti + parole con timestamp."""
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments_gen, _ = model.transcribe(
        str(video_path),
        word_timestamps=True,
        vad_filter=True,
    )

    segments: list[dict] = []
    words: list[WordTiming] = []
    for seg in segments_gen:
        seg_text = (seg.text or "").strip()
        if seg_text:
            segments.append(
                {
                    "start": round(float(seg.start), 2),
                    "end": round(float(seg.end), 2),
                    "text": seg_text,
                }
            )
        for w in seg.words or []:
            w_text = (w.word or "").strip()
            if w_text:
                words.append(
                    WordTiming(
                        text=w_text,
                        start=float(w.start),
                        end=max(float(w.end), float(w.start) + 0.1),
                    )
                )

    if not segments:
        raise RuntimeError("Nessun parlato rilevato nel video.")
    return segments, words


def pick_best_clips(segments: list[dict], max_clips: int = 3) -> list[dict]:
    """Chiede a Gemini di selezionare i momenti migliori (30-55s) dalla trascrizione."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY non impostata.")

    transcript_lines = [
        f"[{s['start']:.1f} - {s['end']:.1f}] {s['text']}"
        for s in segments
    ]
    transcript_text = "\n".join(transcript_lines)

    prompt = f"""Analizza questa trascrizione con timestamp (in secondi) di un video YouTube.
Seleziona fino a {max_clips} momenti autonomi più interessanti, divertenti, curiosi o virali
adatti a diventare YouTube Shorts.

Regole:
1. Ogni clip deve durare tra 25 e 55 secondi (end - start tra 25 e 55).
2. I tagli devono iniziare e finire su frasi complete (non a metà frase).
3. Non sovrapporre le clip.
4. Restituisci SOLO un array JSON valido, senza testo extra o markdown, con questo formato:
[{{"start": 12.5, "end": 54.0, "title": "Titolo breve della clip"}}]

Trascrizione:
{transcript_text}"""

    client = genai.Client(api_key=api_key)
    last_error: Exception | None = None
    for candidate in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                )
                raw = (resp.text or "").strip()
                raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                clips = json.loads(raw)
                valid = [
                    {
                        "start": float(c["start"]),
                        "end": float(c["end"]),
                        "title": str(c.get("title", "Clip")),
                    }
                    for c in clips
                    if float(c["end"]) - float(c["start"]) >= 10.0
                ]
                if valid:
                    return valid[:max_clips]
            except (errors.ServerError, errors.ClientError) as exc:
                last_error = exc
                if getattr(exc, "status_code", None) in (429, 503) and attempt == 0:
                    time.sleep(3)
                    continue
                break
            except (ValueError, KeyError, TypeError) as exc:
                last_error = exc
                break

    raise RuntimeError(f"Impossibile selezionare le clip con Gemini: {last_error}")


def render_clip(
    source_video: Path,
    words: list[WordTiming],
    start: float,
    end: float,
    output_path: Path,
    work_dir: Path,
    index: int,
) -> Path:
    """Taglia una clip, applica zoom centrato 9:16 e sottotitoli sincronizzati."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    duration = min(end - start, 59.5)

    clip_words = [
        WordTiming(
            text=w.text,
            start=max(0.0, w.start - start),
            end=min(duration, w.end - start),
        )
        for w in words
        if w.end > start and w.start < start + duration
    ]

    ass_path = work_dir / f"clip_{index}.ass"
    _write_ass_file(
        clip_words,
        ass_path,
        fontsize=56,
        alignment=2,
        margin_v=280,
        outline=4,
        shadow=2,
    )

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
        "-ss",
        f"{start:.2f}",
        "-i",
        str(source_video),
        "-t",
        f"{duration:.2f}",
        "-vf",
        video_filter,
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
        str(output_path),
    ]
    subprocess.run(cmd, check=True)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Estrae clip verticali sottotitolate da YouTube.")
    parser.add_argument("--url", required=True, help="Link del video YouTube")
    parser.add_argument("--max-clips", type=int, default=3, help="Numero massimo di clip")
    parser.add_argument("--chat-id", default="", help="Chat ID Telegram a cui inviare le clip")
    args = parser.parse_args()

    work_dir = Path("tmp_clip")
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir = Path("output/clips")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Scarico video: {args.url}")
    source_video = download_youtube_video(args.url, work_dir)

    print("Trascrivo audio con faster-whisper...")
    segments, words = transcribe_video(source_video)

    print("Seleziono i momenti migliori con Gemini...")
    clips = pick_best_clips(segments, max_clips=args.max_clips)
    print(f"Trovate {len(clips)} clip: {clips}")

    for idx, clip in enumerate(clips, start=1):
        clip_path = out_dir / f"clip_{idx}.mp4"
        render_clip(
            source_video=source_video,
            words=words,
            start=clip["start"],
            end=clip["end"],
            output_path=clip_path,
            work_dir=work_dir,
            index=idx,
        )
        print(f"Clip {idx} generata: {clip_path}")

        if args.chat_id:
            caption = f"Clip {idx}/{len(clips)}: {clip['title']}"
            send_video_to_telegram(clip_path, args.chat_id, caption)
            print(f"Clip {idx} inviata su Telegram.")


if __name__ == "__main__":
    main()
