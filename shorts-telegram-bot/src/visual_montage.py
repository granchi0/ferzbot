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
from src.stock_footage import search, download, probe, relevance
import requests
from src.video_editor import _escape_ffmpeg_filter_path

log=logging.getLogger(__name__)
MODELS=("gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemini-3.8-flash")
_visual_api_unavailable=False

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

def clip_rows(data):
    if isinstance(data,list):
        return data
    if isinstance(data,dict) and isinstance(data.get("clips"),list):
        return data["clips"]
    raise ValueError("Formato della verifica visiva non valido")

def inspect(scene, options, context=""):
    global _visual_api_unavailable
    if _visual_api_unavailable or os.environ.get("FERZVIDEO_LOCAL_VISION")=="1":
        from src.local_vision import review
        return review(scene,options)
    key=os.environ.get("GEMINI_API_KEY","")
    if not key:
        raise RuntimeError("GEMINI_API_KEY necessaria per verificare le riprese.")
    client=genai.Client(api_key=key,http_options={"timeout":45000,"retry_options":{"attempts":1}})
    sheet=contact_sheet(options)
    prompt=f"""Esamina i fotogrammi iniziale e finale di ogni clip numerata nella tavola.
La narrazione italiana è: {scene["text"]}
Contesto completo: {context}
Metadati delle sorgenti per indice: {json.dumps([{"title":o["item"].get("title",""),"description":o["item"].get("description","")[:350]} for o in options],ensure_ascii=False)}
Non attribuire immagini a un evento, luogo o periodo se la fonte indica un
contesto diverso. Per eventi storici rifiuta materiale di altri conflitti o
epoche quando la frase lo presenterebbe come documentazione dell'evento.
Per concetti generali sono accettabili immagini illustrative coerenti.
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
            for row in clip_rows(data):
                if not isinstance(row,dict):
                    continue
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
    _visual_api_unavailable=True
    log.warning("Verifica Gemini non disponibile, uso CLIP e OCR sul runner")
    from src.local_vision import review
    return review(scene,options)

def crop_geometry(width,height):
    if width/height >= 9/16:
        h=height//2*2
        w=min(width//2*2,round(h*9/16)//2*2)
    else:
        w=width//2*2
        h=min(height//2*2,round(w*16/9)//2*2)
    return max(2,w),max(2,h)

def render_image(opt,span,target):
    from PIL import Image
    from src.local_vision import center_vertical
    with Image.open(opt["path"]) as original:
        image=center_vertical(original.convert("RGB"))
        image=image.resize((1080,1920),Image.Resampling.LANCZOS)
        still=target.with_suffix(".png")
        image.save(still)
    try:
        frames=max(1,round(span*24))
        vf=("zoompan=z='min(1.0+0.0003*on,1.08)':"
            "x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
            f"d={frames}:s=720x1280:fps=24,setsar=1,format=yuv420p")
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(still),"-vf",vf,
            "-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast",
            "-crf","23","-threads","2",str(target)],check=True)
    finally:
        still.unlink(missing_ok=True)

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

def overlaps(start, end, intervals):
    return any(start < b - .05 and end > a + .05 for a,b in intervals)

def search_candidates(queries):
    found={}
    for query in queries:
        try:
            for item in search(query):
                found[str(item["id"])]=item
        except (requests.RequestException,ValueError,RuntimeError) as exc:
            log.warning("Ricerca non disponibile per %s: %s",query,exc)
    return found

def suggest_queries(scene, context, previous):
    client=genai.Client(api_key=os.environ["GEMINI_API_KEY"],
        http_options={"timeout":35000,"retry_options":{"attempts":1}})
    prompt=f"""Proponi 4 nuove ricerche brevi in inglese per trovare filmati reali
di pubblico dominio o CC0 che illustrino questa frase italiana.
Frase: {scene["text"]}
Contesto della storia: {context}
Ricerche già tentate: {json.dumps(previous,ensure_ascii=False)}
Cerca soggetti visibili specifici, luoghi, eventi o oggetti storici pertinenti.
Usa sinonimi e dettagli visivi direttamente collegati alla frase. Per temi storici
non suggerire immagini moderne come se fossero documentazione dell'evento.
Restituisci JSON {{"queries":["..."]}}."""
    for model in MODELS[:2]:
        try:
            response=client.models.generate_content(model=model,contents=prompt,
                config={"response_mime_type":"application/json","max_output_tokens":400})
            rows=json.loads(response.text or "").get("queries",[])
            old={q.lower().strip() for q in previous}
            result=[]
            for q in rows:
                if isinstance(q,str) and 2<=len(q.strip())<=100 and q.lower().strip() not in old:
                    result.append(q.strip())
                    old.add(q.lower().strip())
            return result[:4]
        except (errors.APIError,ValueError,TypeError,KeyError,TimeoutError,httpx.HTTPError):
            log.warning("Espansione ricerca non disponibile con %s",model)
    return []

def sample_starts(length,span,count):
    available=max(0,length-span-.1)
    return ([available/2] if count==1 else
            [available*j/(count-1) for j in range(count)])

def prepare(candidates, folder, used, seen):
    pools=[]
    for item in candidates:
        key=str(item["id"])
        try:
            path=download(item,folder/"sources")
            length,w,h=probe(path)
            span=min(12.0,length-.3)
            if span<1.6:
                continue
            count=min(8,max(1,int((length-.1)//span)))
            starts=sample_starts(length,span,count)
            intervals=used.get(key,[])+seen.get(key,[])
            options=[{"item":item,"path":path,"start":start,"span":span,
                      "width":w,"height":h} for start in starts
                     if not overlaps(start,start+span,intervals)]
            if options:
                pools.append(options)
        except (requests.RequestException,OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
            log.warning("Ripresa non utilizzabile: %s",exc)
    # Prima una ripresa per sorgente, poi intervalli alternativi.
    return [pool[i] for i in range(8) for pool in pools if i<len(pool)][:5]

def plan_options(approved, seconds, used):
    occupied={key:list(value) for key,value in used.items()}
    plan=[]
    remaining=seconds
    for opt in sorted(approved,key=lambda o:o["score"],reverse=True):
        if remaining<=.04:
            break
        key=str(opt["item"]["id"])
        start=opt["start"]
        span=min(opt["span"],remaining)
        if overlaps(start,start+span,occupied.get(key,[])):
            continue
        plan.append((opt,span))
        occupied.setdefault(key,[]).append((start,start+span))
        remaining-=span
    return plan,remaining

def render_visual(scenes,durations,audio,subtitles,output,folder):
    folder.mkdir(parents=True,exist_ok=True)
    cuts=[]
    credits={}
    used={}
    shared={}
    context=" ".join(scene["text"] for scene in scenes)
    for i,(scene,seconds) in enumerate(zip(scenes,durations)):
        from src.volcano_visuals import mode_for as volcano_mode
        from src.desert_visuals import mode_for as desert_mode
        vm=volcano_mode(scene["text"],context)
        dm=desert_mode(scene["text"],context) if not vm else None
        diagram=("volcano",vm) if vm else (("desert",dm) if dm else None)
        queries=list(scene["queries"])
        found=search_candidates(queries)
        shared.update(found)
        found={**shared,**found}
        approved=[]
        seen={}
        plan=[]
        remaining=seconds
        for attempt in range(4):
            ranked=sorted(found.values(),key=lambda c:relevance(c,scene),reverse=True)
            # Ogni verifica registra gli intervalli esaminati per evitare ripetizioni.
            log.warning("Scena %s: %.1f secondi, %s candidati",i+1,seconds,len(ranked))
            for batch_start in range(0,min(len(ranked),35),5):
                batch=ranked[batch_start:batch_start+5]
                for _ in range(6):
                    options=prepare(batch,folder,used,seen)
                    if not options:
                        break
                    approved.extend(inspect(scene,options,context))
                    for opt in options:
                        key=str(opt["item"]["id"])
                        seen.setdefault(key,[]).append((opt["start"],opt["start"]+opt["span"]))
                    plan,remaining=plan_options(approved,seconds,used)
                    if remaining<=.04:
                        break
                if remaining<=.04:
                    break
            if remaining<=.04 or attempt==3 or (diagram and attempt>=1):
                break
            if attempt==2:
                for other in scenes:
                    if other is not scene:
                        shared.update(search_candidates(other["queries"]))
                found.update(shared)
                continue
            extra=suggest_queries(scene,context,queries)
            if not extra:
                # Varianti piu brevi delle ricerche gia pertinenti.
                extra=list(dict.fromkeys(" ".join(q.split()[:2]) for q in queries if len(q.split())>2))
                extra=[q for q in extra if q.lower() not in {v.lower() for v in queries}][:3]
            if not extra:
                break
            queries.extend(extra)
            new_items=search_candidates(extra)
            shared.update(new_items)
            found.update(new_items)
        if remaining>.04 and not diagram:
            # Fotografie documentarie animate quando il repertorio video non basta.
            from src.stock_images import image_candidates, download_image
            from src.local_vision import review_image
            for item in image_candidates(scene):
                key=str(item["id"])
                if key in used:
                    continue
                try:
                    path=download_image(item,folder/"images")
                    if not review_image(item,path,scene):
                        continue
                    approved.append({"item":item,"path":path,"start":0.0,
                                     "span":min(8.0,seconds),"score":4.0,
                                     "focus":[50,50,50,50]})
                    plan,remaining=plan_options(approved,seconds,used)
                    if remaining<=.04:
                        break
                except (requests.RequestException,OSError,ValueError,RuntimeError) as exc:
                    log.warning("Fotografia non disponibile: %s",exc)
        if remaining>.04:
            if diagram:
                domain,mode=diagram
                key=f"diagram:{domain}:{mode}:{i}"
                approved.append({"item":{"id":key,"source":"diagram","title":"Illustrazione "+mode,
                    "license":"Generata da FerzVideo"},"start":0.0,"span":remaining,"score":0})
                plan,remaining=plan_options(approved,seconds,used)
        if remaining>.04:
            raise RuntimeError(f"Riprese pertinenti e pulite insufficienti per la scena {i+1}: mancano {remaining:.1f} secondi.")
        for opt,span in plan:
            target=folder/f"cut_{len(cuts):03d}.mp4"
            if opt["item"].get("source")=="diagram":
                _,domain,mode,_=opt["item"]["id"].split(":")
                if domain=="volcano":
                    from src.volcano_visuals import render
                else:
                    from src.desert_visuals import render
                render(mode,span,target)
            elif opt["item"].get("source")=="image":
                render_image(opt,span,target)
            else:
                crop_clip(opt,span,target)
            cuts.append(target)
            item=opt["item"]
            key=str(item["id"])
            used.setdefault(key,[]).append((opt["start"],opt["start"]+span))
            credits[key]={k:item.get(k,"") for k in ("title","page","license","artist")}
    if not cuts:
        raise RuntimeError("Nessuna clip montata")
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
