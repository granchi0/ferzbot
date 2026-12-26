"""Genera un video illustrato su un runner cloud e lo invia a Telegram."""
import argparse
import json
import os
from pathlib import Path
import requests
from src.story_generator import generate_plan, custom_plan, illustrate_custom
from src.scene_audio import synthesize_scenes
from src.animated_video import render_scenes
from src.tts_subtitles import DEFAULT_VOICE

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
                "width": 720,
                "height": 1280,
            },
            files={"video": (video_path.name, video_file, "video/mp4")},
            timeout=180,
        )
    resp.raise_for_status()


def main():
    parser = argparse.ArgumentParser(description="Genera uno Short illustrato.")
    parser.add_argument("--topic", default="una curiosità sullo spazio")
    parser.add_argument("--script", default="")
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--chat-id", default="")
    parser.add_argument("--output", default="output/short.mp4")
    args = parser.parse_args()
    if args.script.strip():
        scenes, notes = illustrate_custom(custom_plan(args.script)), []
    else:
        scenes, notes = generate_plan(args.topic)
    if args.voice == "it-IT-GiuseppeNeural":
        args.voice = DEFAULT_VOICE
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    Path(output.parent / "storyboard.json").write_text(
        json.dumps({"scenes": scenes, "references": notes}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    audio, subtitles, durations = synthesize_scenes(scenes, args.voice, Path("tmp/scene_audio"))
    render_scenes(scenes, durations, audio, subtitles, output)
    print(f"Video generato: {output}")
    if args.chat_id:
        send_video_to_telegram(output, args.chat_id, "Il tuo video illustrato è pronto.")

if __name__ == "__main__":
    main()
