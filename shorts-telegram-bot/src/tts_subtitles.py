"""Sintesi vocale con edge-tts e generazione sottotitoli .ass word-by-word."""

from dataclasses import dataclass
from pathlib import Path
import asyncio
import inspect
import edge_tts


DEFAULT_VOICE = "it-IT-GiuseppeNeural"


@dataclass
class WordTiming:
    text: str
    start: float  # secondi
    end: float    # secondi


def _format_ass_time(seconds: float) -> str:
    """Converte secondi in formato ASS H:MM:SS.cc."""
    seconds = max(0.0, seconds)
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(round((seconds - int(seconds)) * 100))
    if centis == 100:
        secs += 1
        centis = 0
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


def _group_words(words: list[WordTiming], max_words: int = 3) -> list[list[WordTiming]]:
    """Raggruppa le parole in brevi blocchi leggibili per formato verticale 9:16."""
    groups: list[list[WordTiming]] = []
    current: list[WordTiming] = []
    for w in words:
        current.append(w)
        ends_sentence = w.text.endswith((".", "!", "?", ",", ";", ":"))
        if len(current) >= max_words or ends_sentence:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def _write_ass_file(
    words: list[WordTiming],
    ass_path: Path,
    fontsize: int = 78,
    alignment: int = 5,
    margin_v: int = 240,
    outline: int = 6,
    shadow: int = 3,
) -> None:
    """Scrive un file .ass con stile Shorts (parola attiva evidenziata)."""
    header = f"""[Script Info]
Title: YouTube Shorts Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{fontsize},&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},{alignment},60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups = _group_words(words, max_words=3)
    events: list[str] = []

    for group in groups:
        for active_idx, active_word in enumerate(group):
            start_t = _format_ass_time(active_word.start)
            # Evita buchi tra parole dello stesso gruppo
            if active_idx + 1 < len(group):
                end_t = _format_ass_time(group[active_idx + 1].start)
            else:
                end_t = _format_ass_time(active_word.end)

            parts: list[str] = []
            for idx, w in enumerate(group):
                safe_text = w.text.replace("{", "").replace("}", "")
                if idx == active_idx:
                    # Giallo brillante (BGR: 00FFFF) + leggero ingrandimento
                    parts.append(r"{\c&H0000FFFF&\fscx110\fscy110}" + safe_text + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(safe_text)

            line = " ".join(parts).upper()
            events.append(f"Dialogue: 0,{start_t},{end_t},Default,,0,0,0,,{line}")

    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


async def _synthesize_async(
    text: str,
    audio_path: Path,
    ass_path: Path,
    voice: str,
) -> list[WordTiming]:
    kwargs = {"text": text, "voice": voice, "rate": "+0%"}
    if "boundary" in inspect.signature(edge_tts.Communicate.__init__).parameters:
        kwargs["boundary"] = "WordBoundary"

    communicate = edge_tts.Communicate(**kwargs)
    words: list[WordTiming] = []

    with audio_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            chunk_type = chunk.get("type")
            if chunk_type == "audio":
                audio_file.write(chunk["data"])
            elif chunk_type == "WordBoundary":
                offset_sec = chunk["offset"] / 10_000_000
                dur_sec = chunk["duration"] / 10_000_000
                words.append(
                    WordTiming(
                        text=chunk["text"],
                        start=offset_sec,
                        end=offset_sec + max(dur_sec, 0.12),
                    )
                )

    if not words:
        # Fallback semplice se il provider TTS non emette WordBoundary
        raw_words = text.split()
        step = 0.35
        words = [
            WordTiming(text=w, start=i * step, end=(i + 1) * step)
            for i, w in enumerate(raw_words)
        ]

    _write_ass_file(words, ass_path)
    return words


def synthesize_voice_and_subtitles(
    text: str,
    audio_path: Path,
    ass_path: Path,
    voice: str = DEFAULT_VOICE,
) -> list[WordTiming]:
    """Genera file audio MP3 e sottotitoli ASS sincronizzati."""
    return asyncio.run(_synthesize_async(text, audio_path, ass_path, voice))
