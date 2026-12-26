"""Sintesi per scena con tempi riferiti all'audio effettivo."""
import asyncio
import re
import subprocess
import wave
from pathlib import Path
import edge_tts
from src.tts_subtitles import WordTiming, _write_ass_file

async def _speak(text, voice, path):
    words = []
    communicate = edge_tts.Communicate(text, voice, rate="-3%", boundary="WordBoundary")
    with path.open("wb") as out:
        async for part in communicate.stream():
            if part["type"] == "audio":
                out.write(part["data"])
            elif part["type"] == "WordBoundary":
                start = part["offset"] / 10_000_000
                words.append(WordTiming(part["text"], start, start + max(.08, part["duration"]/10_000_000)))
    return words

def _restore_punctuation(words, text):
    tokens = text.split()
    if len(tokens) == len(words):
        for word, token in zip(words, tokens):
            if re.sub(r"\W", "", word.text).casefold() == re.sub(r"\W", "", token).casefold():
                word.text = token
    return words

def synthesize_scenes(scenes, voice: str, folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    words, durations = [], []
    offset = 0.0
    combined = folder / "voice.wav"
    with wave.open(str(combined), "wb") as dst:
        dst.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        for index, scene in enumerate(scenes):
            mp3, wav = folder / f"voice_{index}.mp3", folder / f"voice_{index}.wav"
            timing = asyncio.run(_speak(scene["text"], voice, mp3))
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(mp3),"-ac","1","-ar","24000",
                            "-c:a","pcm_s16le",str(wav)], check=True)
            with wave.open(str(wav), "rb") as src:
                frames = src.readframes(src.getnframes())
                duration = src.getnframes()/src.getframerate()
            if duration <= 0:
                raise RuntimeError("Sintesi vocale vuota")
            if not timing:
                raw = scene["text"].split()
                step = duration/max(1,len(raw))
                timing = [WordTiming(w,i*step,(i+1)*step) for i,w in enumerate(raw)]
            timing = _restore_punctuation(timing, scene["text"])
            for word in timing:
                start = min(duration, word.start)
                end = min(duration, max(start+.01, word.end))
                if end > start:
                    words.append(WordTiming(word.text, offset+start, offset+end))
            pause = .16 if index < len(scenes)-1 else .25
            dst.writeframes(frames)
            dst.writeframes(b"\0\0" * round(pause*24000))
            durations.append(duration+pause)
            offset += duration+pause
    ass = folder / "subtitles.ass"
    _write_ass_file(words, ass, fontsize=72, alignment=2, margin_v=230, outline=5, shadow=2)
    return combined, ass, durations
