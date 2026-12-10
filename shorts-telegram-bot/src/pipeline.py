"""Pipeline principale eseguita da GitHub Actions o da riga di comando."""

import argparse
import os
from pathlib import Path
import requests

from src.story_generator import generate_story
from src.tts_subtitles import DEFAULT_VOICE, synthesize_voice_and_subtitles
from src.video_editor import render_short_video, resolve_gameplay_video


def send_video_to_telegram(video_path: Path, chat_id: str, caption: str) -> None:
    """Invia il video generato alla chat Telegram tramite Bot API."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN non impostato.")

    url = f"https://api.telegram.org/bot{token}/sendVideo"
    with video_path.open("rb") as video_file:
        resp = requests.post(
            url,
            data={
                "chat_id": chat_id,
                "caption": caption[:1024],
                "supports_streaming": "true",
                "width": 1080,
                "height": 1920,
            },
            files={"video": (video_path.name, video_file, "video/mp4")},
            timeout=180,
        )
    resp.raise_for_status()


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera un YouTube Short con gameplay e voce.")
    parser.add_argument("--topic", default="una curiosità assurda ma vera sullo spazio", help="Argomento della storia")
    parser.add_argument("--script", default="", help="Testo personalizzato (salta la generazione AI)")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="Voce edge-tts (es. it-IT-DiegoNeural)")
    parser.add_argument("--chat-id", default="", help="Chat ID Telegram a cui inviare il video")
    parser.add_argument("--output", default="output/short.mp4", help="Percorso file video finale")
    args = parser.parse_args()

    work_dir = Path("tmp")
    work_dir.mkdir(parents=True, exist_ok=True)

    story_text = args.script.strip() or generate_story(args.topic)
    print(f"Storia ({len(story_text.split())} parole):\n{story_text}\n")

    audio_path = work_dir / "voice.mp3"
    ass_path = work_dir / "subtitles.ass"
    synthesize_voice_and_subtitles(story_text, audio_path, ass_path, voice=args.voice)

    gameplay_path = resolve_gameplay_video(Path("assets/gameplay"), work_dir)
    output_path = Path(args.output)
    render_short_video(gameplay_path, audio_path, ass_path, output_path)
    print(f"Video generato con successo: {output_path}")

    if args.chat_id:
        preview = story_text[:180] + ("..." if len(story_text) > 180 else "")
        caption = f"Ecco il tuo Short!\n\n{preview}"
        send_video_to_telegram(output_path, args.chat_id, caption)
        print(f"Video inviato su Telegram (chat_id={args.chat_id}).")


if __name__ == "__main__":
    main()
