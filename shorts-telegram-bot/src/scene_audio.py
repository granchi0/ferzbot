"""Voce italiana con prosodia per frase e sottotitoli sincronizzati."""
import asyncio
import re
import subprocess
import wave
from pathlib import Path
import edge_tts
from src.tts_subtitles import WordTiming, _write_ass_file

def phrases(text):
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+",text.strip()) if s.strip()]

def prosody(text, index, total):
    question=text.rstrip().endswith("?")
    length=len(text.split())
    rate=-4 if length>19 else (-1 if length<9 else -2)
    if question:
        return f"{rate:+d}%", "+3Hz"
    if index==total-1:
        return f"{rate-1:+d}%", "-2Hz"
    return f"{rate:+d}%", "+1Hz" if index%2==0 else "+0Hz"

async def _speak(text, voice, path, rate, pitch):
    for attempt in range(3):
        words=[]
        try:
            communicate=edge_tts.Communicate(text,voice,rate=rate,pitch=pitch,boundary="WordBoundary")
            with path.open("wb") as out:
                async for part in communicate.stream():
                    if part["type"]=="audio":
                        out.write(part["data"])
                    elif part["type"]=="WordBoundary":
                        start=part["offset"]/10_000_000
                        words.append(WordTiming(part["text"],start,start+max(.08,part["duration"]/10_000_000)))
            if path.stat().st_size:
                return words
        except Exception:
            if attempt==2:
                raise
        await asyncio.sleep(1+attempt*2)
    raise RuntimeError("Sintesi vocale non disponibile")

def _restore_punctuation(words,text):
    tokens=text.split()
    if len(tokens)==len(words):
        for word,token in zip(words,tokens):
            if re.sub(r"\W","",word.text).casefold()==re.sub(r"\W","",token).casefold():
                word.text=token
    return words

def synthesize_scenes(scenes,voice,folder: Path):
    folder.mkdir(parents=True,exist_ok=True)
    words,durations=[],[]
    offset=0.0
    total_parts=sum(len(phrases(s["text"])) for s in scenes)
    phrase_index=0
    combined=folder/"voice.wav"
    with wave.open(str(combined),"wb") as dst:
        dst.setparams((1,2,24000,0,"NONE","not compressed"))
        for index,scene in enumerate(scenes):
            scene_start=offset
            parts=phrases(scene["text"])
            for part_index,text in enumerate(parts):
                rate,pitch=prosody(text,phrase_index,total_parts)
                phrase_index+=1
                mp3=folder/f"voice_{index}_{part_index}.mp3"
                wav=folder/f"voice_{index}_{part_index}.wav"
                timing=asyncio.run(_speak(text,voice,mp3,rate,pitch))
                subprocess.run(["ffmpeg","-v","error","-y","-i",str(mp3),"-ac","1","-ar","24000",
                                "-c:a","pcm_s16le",str(wav)],check=True)
                with wave.open(str(wav),"rb") as src:
                    frames=src.readframes(src.getnframes())
                    duration=src.getnframes()/src.getframerate()
                if duration<=0:
                    raise RuntimeError("Sintesi vocale vuota")
                if not timing:
                    raw=text.split()
                    step=duration/max(1,len(raw))
                    timing=[WordTiming(w,i*step,(i+1)*step) for i,w in enumerate(raw)]
                for word in _restore_punctuation(timing,text):
                    start=min(duration,word.start)
                    end=min(duration,max(start+.01,word.end))
                    if end>start:
                        words.append(WordTiming(word.text,offset+start,offset+end))
                pause=.13 if part_index<len(parts)-1 else (.20 if index<len(scenes)-1 else .25)
                dst.writeframes(frames)
                dst.writeframes(b"\0\0"*round(pause*24000))
                offset+=duration+pause
            durations.append(offset-scene_start)
    ass=folder/"subtitles.ass"
    _write_ass_file(words,ass,fontsize=72,alignment=2,margin_v=230,outline=5,shadow=2)
    return combined,ass,durations
