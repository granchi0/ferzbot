"""Selezione visiva e montaggio verticale dei filmati."""
import io
import json
import logging
import os
import httpx
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import errors
from src.stock_footage import collect, download, probe, relevance
from src.video_editor import _escape_ffmpeg_filter_path

log=logging.getLogger(__name__)
MODELS=("gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemini-3.8-flash")

def frame_at(path, t):
    cmd=["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",str(path),"-frames:v","1",
         "-vf","scale=320:200:force_original_aspect_ratio=decrease",
         "-f","image2pipe","-vcodec","png","pipe:1"]
    data=subprocess.run(cmd,capture_output=True,check=True,timeout=45).stdout
    return Image.open(io.BytesIO(data)).convert("RGB")

def contact_sheet(options):
    sheet=Image.new("RGB",(660,len(options)*232),(23,29,39))
    draw=ImageDraw.Draw(sheet)
    for i,opt in enumerate(options):
        draw.text((8,i*232+3),f"Clip {i} | frame iniziale / finale",fill="white")
        for j,t in enumerate((opt["start"]+.2,opt["start"]+opt["span"]-.2)):
            frame=frame_at(opt["path"],t)
            sheet.paste(frame,(j*330+(330-frame.width)//2,i*232+24+(200-frame.height)//2))
    buf=io.BytesIO()
    sheet.save(buf,format="JPEG",quality=88)
    return buf.getvalue()

def inspect(scene, options):
    key=os.environ.get("GEMINI_API_KEY","")
    if not key:
        raise RuntimeError("GEMINI_API_KEY necessaria per verificare le riprese.")
    client=genai.Client(api_key=key,http_options={"timeout":45000,"retry_options":{"attempts":1}})
    sheet=contact_sheet(options)
    prompt=f"""Esamina i fotogrammi iniziale e finale di ogni clip numerata nella tavola.
La narrazione italiana è: {scene["text"]}
Approva solo riprese che mostrano davvero il soggetto o un processo direttamente
pertinente. Rifiuta riprese generiche, contraddittorie, con watermark, loghi,
scritte sovrapposte, titoli o bande. Valuta anche se il soggetto resta visibile
in un ritaglio verticale 9:16. Per ogni clip approvata indica il centro
orizzontale e verticale del soggetto nei due fotogrammi originali in percentuale
(0-100). Le etichette numerate della tavola sono aggiunte solo per la verifica.
Valuta ogni indice, anche quelli rifiutati, e indica un breve reason.\nRestituisci JSON {{"clips":[{{"index":0,"clean":true,"relevance":5,"reason":"...",
"start_x":50,"start_y":50,"end_x":50,"end_y":50}}]}}.
relevance va da 0 a 5. Se nessuna clip è adatta restituisci una lista vuota.
"""
    last=None
    for model in MODELS:
        try:
            response=client.models.generate_content(model=model,
                contents=[genai.types.Part.from_bytes(data=sheet,mime_type="image/jpeg"),prompt],
                config={"response_mime_type":"application/json","max_output_tokens":2000})
            data=json.loads(response.text or "")
            approved=[]
            seen=set()
            for row in data.get("clips",[]):
                log.warning("Ripresa %s: pulita=%s pertinenza=%s motivo=%s",row.get("index"),row.get("clean"),row.get("relevance"),str(row.get("reason",""))[:160])
                idx=row.get("index")
                if type(idx) is not int or not 0<=idx<len(options) or idx in seen:
                    continue
                if row.get("clean") is not True or float(row.get("relevance",0))<4:
                    continue
                coords=[float(row.get(k,50)) for k in ("start_x","start_y","end_x","end_y")]
                if not all(0<=v<=100 for v in coords):
                    continue
                seen.add(idx)
                approved.append({**options[idx],"focus":coords,"score":float(row["relevance"])})
            return sorted(approved,key=lambda x:x["score"],reverse=True)
        except (errors.APIError,ValueError,TypeError,KeyError,TimeoutError,httpx.HTTPError) as exc:
            last=exc
            log.warning("Verifica visiva non riuscita con %s",model)
    raise RuntimeError("Verifica visiva non disponibile. Riprova più tardi.") from last

def crop_geometry(width,height):
    if width/height >= 9/16:
        h=height//2*2
        w=min(width//2*2,round(h*9/16)//2*2)
    else:
        w=width//2*2
        h=min(height//2*2,round(w*16/9)//2*2)
    return max(2,w),max(2,h)

def crop_clip(opt, span, target):
    w,h=crop_geometry(opt["width"],opt["height"])
    x1,y1,x2,y2=[v/100 for v in opt["focus"]]
    # Limita il movimento del ritaglio per evitare panoramiche brusche.
    x2=max(x1-.18,min(x1+.18,x2))
    y2=max(y1-.12,min(y1+.12,y2))
    duration=max(.1,span)
    x=f"max(0,min(iw-ow,iw*({x1:.4f}+({x2-x1:.4f})*min(t/{duration:.4f},1))-ow/2))"
    y=f"max(0,min(ih-oh,ih*({y1:.4f}+({y2-y1:.4f})*min(t/{duration:.4f},1))-oh/2))"
    vf=f"crop={w}:{h}:x='{x}':y='{y}',scale=720:1280:flags=bicubic,setsar=1,fps=24,format=yuv420p"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{opt['start']:.3f}",
        "-i",str(opt["path"]),"-t",f"{span:.3f}","-vf",vf,"-an",
        "-c:v","libx264","-preset","veryfast","-crf","23","-threads","2",str(target)],check=True)

def prepare(scene, candidates, folder, used):
    options=[]
    for item in candidates[:9]:
        if str(item["id"]) in used:
            continue
        try:
            path=download(item,folder/"sources")
            length,w,h=probe(path)
            span=min(7.5,length-.3)
            if span<1.6:
                continue
            fractions=(.15,.62) if length>22 else (.22,)
            for fraction in fractions:
                start=max(0,(length-span)*fraction)
                options.append({"item":item,"path":path,"start":start,"span":span,
                                "width":w,"height":h})
                if len(options)>=5:
                    return options
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
            log.warning("Ripresa non utilizzabile: %s",exc)
    return options

def render_visual(scenes,durations,audio,subtitles,output,folder):
    folder.mkdir(parents=True,exist_ok=True)
    candidates=collect(scenes)
    cuts=[]
    credits={}
    used=set()
    for i,(scene,seconds,items) in enumerate(zip(scenes,durations,candidates)):
        ranked=sorted(items,key=lambda c:relevance(c,scene),reverse=True)
        approved=[]
        for batch in (ranked[:5],ranked[5:10],ranked[10:18]):
            options=prepare(scene,batch,folder,used)
            if not options:
                continue
            approved.extend(inspect(scene,options))
            if sum(o["span"] for o in approved)>=seconds:
                break
        if not approved:
            raise RuntimeError(f"Nessuna ripresa pertinente e pulita per la scena {i+1}")
        approved.sort(key=lambda o:o["score"],reverse=True)
        remaining=seconds
        for opt in approved:
            if remaining<=.04:
                break
            span=min(opt["span"],remaining)
            target=folder/f"cut_{len(cuts):03d}.mp4"
            crop_clip(opt,span,target)
            cuts.append(target)
            item=opt["item"]
            used.add(str(item["id"]))
            credits[str(item["id"])]={k:item.get(k,"") for k in ("title","page","license","artist")}
            remaining-=span
        if remaining>.04:
            raise RuntimeError(f"Riprese pertinenti e pulite insufficienti per la scena {i+1}. Riprova.")
    listing=folder/"concat.txt"
    listing.write_text("".join("file '"+p.name+"'\n" for p in cuts),encoding="utf-8")
    output.parent.mkdir(parents=True,exist_ok=True)
    ass=_escape_ffmpeg_filter_path(subtitles)
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),
        "-i",str(audio),"-vf",f"tpad=stop_mode=clone:stop_duration=1,ass='{ass}'",
        "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","23",
        "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",
        "-shortest",str(output)],check=True)
    return list(credits.values())
