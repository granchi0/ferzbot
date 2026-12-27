"""Ricerca e montaggio di filmati CC0 o di pubblico dominio da Wikimedia Commons."""
import html
import json
import logging
import re
import subprocess
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse
import requests
from src.story_generator import request_json
from src.archive_sources import search_archive, categories
from src.extra_sources import pexels_search, discover_categories
from src.video_editor import _escape_ffmpeg_filter_path

log = logging.getLogger(__name__)
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "FerzVideo/3.0 (https://github.com/granchi0/ferzbot)"}
MAX_BYTES = 160 * 1024 * 1024

def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", str(value))).split())

def license_ok(meta):
    def val(key):
        return plain(meta.get(key, {}).get("value", "")).lower()
    lic, short, url = val("License"), val("LicenseShortName"), val("LicenseUrl")
    if "by" in lic or "share" in short or "cc by" in short or "gfdl" in lic:
        return False
    return (lic in ("cc-zero", "cc0", "pd", "pd-self", "pd-release")
            or lic.startswith("pd-usgov")
            or lic.startswith("pd-old-100")
            or short in ("cc0", "cc0 1.0", "public domain")
            or "creativecommons.org/publicdomain/zero/" in url)

def api(params):
    r = requests.get(API, params={"format": "json", "formatversion": 2, **params},
                     headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError("Errore archivio video: " + plain(data["error"].get("code", "")))
    return data

def search_commons(query):
    data = api({"action": "query", "generator": "search",
                "gsrsearch": query + " filetype:video", "gsrnamespace": 6, "gsrlimit": 15,
                "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                "iiextmetadatalanguage": "en"})
    pages = data.get("query", {}).get("pages", [])
    results=[]
    for page in sorted(pages, key=lambda p: p.get("index", 999)):
        info = (page.get("imageinfo") or [{}])[0]
        mime = info.get("mime", "")
        if not (mime.startswith("video/") or mime in ("application/ogg", "application/x-ogv")):
            continue
        meta = info.get("extmetadata", {})
        if not license_ok(meta):
            continue
        desc = plain(meta.get("ImageDescription", {}).get("value", ""))[:500]
        results.append({"id": page["pageid"], "title": page["title"],
            "description": desc, "url": info.get("url", ""),
            "page": info.get("descriptionurl", ""),
            "license": plain(meta.get("LicenseShortName", {}).get("value", "")),
            "artist": plain(meta.get("Artist", {}).get("value", ""))[:160]})
    return results

_commons_busy=False
_category_cache={}

def category_files(category):
    if category in _category_cache:
        return _category_cache[category]
    data=api({"action":"query","list":"categorymembers","cmtitle":"Category:"+category,
              "cmtype":"file","cmlimit":30})
    ids=[p["pageid"] for p in data.get("query",{}).get("categorymembers",[])
         if p["title"].lower().endswith((".webm",".ogv",".mp4",".mpeg"))]
    result=[]
    if ids:
        data=api({"action":"query","pageids":"|".join(map(str,ids)),"prop":"imageinfo",
                  "iiprop":"url|size|mime|extmetadata","iiextmetadatalanguage":"en"})
        for page in data.get("query",{}).get("pages",[]):
            info=(page.get("imageinfo") or [{}])[0]
            meta=info.get("extmetadata",{})
            if not info.get("mime","").startswith("video/") or not license_ok(meta):
                continue
            result.append({"id":page["pageid"],"title":page["title"],
                "description":plain(meta.get("ImageDescription",{}).get("value",""))[:500],
                "url":info.get("url",""),"page":info.get("descriptionurl",""),
                "license":plain(meta.get("LicenseShortName",{}).get("value","")),
                "artist":plain(meta.get("Artist",{}).get("value",""))[:160]})
    _category_cache[category]=result
    return result

@lru_cache(maxsize=256)
def search(query):
    global _commons_busy
    results=pexels_search(query)
    if len(results)>=3:
        return results
    if not _commons_busy:
        try:
            results.extend(search_commons(query))
        except RuntimeError as exc:
            if "too-busy" in str(exc):
                _commons_busy=True
            log.warning("Ricerca Commons non disponibile: %s",exc)
        except (requests.RequestException,ValueError):
            _commons_busy=True
    if len(results)<8:
        found={str(item["id"]):item for item in results}
        for cat in categories(query):
            try:
                for item in category_files(cat):
                    found[str(item["id"])]=item
            except (requests.RequestException,ValueError,RuntimeError):
                continue
        results=list(found.values())
    if len(results)<5:
        found={str(item["id"]):item for item in results}
        for cat in discover_categories(query):
            try:
                for item in category_files(cat):
                    found[item["id"]]=item
            except (requests.RequestException,ValueError,RuntimeError):
                continue
        results=list(found.values())
    if len(results)<4:
        try:
            results=list({str(item["id"]):item for item in results+search_archive(query)}.values())
        except (requests.RequestException,ValueError):
            log.warning("Ricerca Internet Archive non disponibile")
    return results

def collect(scenes):
    all_candidates=[]
    for scene in scenes:
        candidates={}
        errors=[]
        for query in scene["queries"]:
            try:
                for item in search(query):
                    if not re.search(r"\b(labels|watermark|logo)\b",item["title"],re.I):
                        candidates.setdefault(item["id"], item)
            except (requests.RequestException, ValueError, RuntimeError) as exc:
                errors.append(str(exc))
            time.sleep(.15)
        if not candidates:
            log.warning("Nessun candidato diretto per la scena: %s",scene["text"][:80])
        all_candidates.append(sorted(candidates.values(), key=lambda c: relevance(c,scene), reverse=True)[:18])
    if not any(all_candidates):
        raise RuntimeError("Nessun filmato di pubblico dominio o CC0 trovato per il tema.")
    return all_candidates

def relevance(item, scene):
    stop={"video","footage","scene","view","shot","close","wide","with","from","the","and","over"}
    def terms(text):
        return {w[:5] for w in re.findall(r"[a-zA-Z]{4,}",text.lower()) if w not in stop}
    wanted=terms(" ".join(scene["queries"]))
    title=terms(item["title"])
    desc=terms(item.get("description",""))
    score=3*len(wanted & title)+len(wanted & desc)
    if re.search(r"\b(labels|watermark|logo)\b",item["title"],re.I):
        score-=10
    return score

def choose(scenes, candidates):
    pool={}
    # Conserva candidati provenienti da scene vicine come possibili inquadrature.
    for rank in range(8):
        for options in candidates:
            if rank < len(options):
                item=options[rank]
                pool.setdefault(str(item["id"]),item)
    items=list(pool.values())[:60]
    brief=[{"text":s["text"],"queries":s["queries"]} for s in scenes]
    catalog=[{"index":i,"title":c["title"],"description":c.get("description","")[:250]}
             for i,c in enumerate(items)]
    prompt="""Seleziona inquadrature di repertorio coerenti con ogni frase.
Puoi usare qualsiasi indice del catalogo per qualsiasi scena. Preferisci soggetti
visibili pertinenti anche come immagini illustrative del processo descritto.
Evita loghi, etichette sovrapposte e immagini contraddittorie. Per ogni scena
restituisci da 1 a 3 indici in ordine di pertinenza. Se non trovi una ripresa
pertinente restituisci una lista vuota. JSON {"selections":[[0,2],[1]]}.
Scene: """+json.dumps(brief,ensure_ascii=False)+"\nCatalogo: "+json.dumps(catalog,ensure_ascii=False)
    def validate(data):
        rows=data.get("selections")
        if not isinstance(rows,list) or len(rows)!=len(scenes):
            raise ValueError("Selezione non valida")
        return [[i for i in row[:3] if type(i) is int and 0<=i<len(items)]
                if isinstance(row,list) else [] for row in rows]
    try:
        selected=request_json(prompt,validate)
    except RuntimeError:
        selected=[[] for _ in scenes]
    result=[]
    for scene,indices in zip(scenes,selected):
        picked=[items[i] for i in dict.fromkeys(indices)]
        if not picked:
            ranked=sorted(items,key=lambda c:relevance(c,scene),reverse=True)
            picked=[c for c in ranked[:3] if relevance(c,scene)>0]
        if not picked:
            raise RuntimeError("Nessuna ripresa pertinente per: "+scene["text"][:100])
        result.append(picked)
    return result

def video_url(item):
    if item.get("source") in ("archive","pexels"):
        return item["url"]
    # Le versioni transcodificate riducono i download dei master molto grandi.
    try:
        data=api({"action":"query","pageids":str(item["id"]),"prop":"videoinfo",
                  "viprop":"derivatives"})
    except (requests.RequestException, RuntimeError, ValueError):
        return item["url"]
    pages=data.get("query", {}).get("pages", [])
    info=(pages[0].get("videoinfo") or [{}])[0] if pages else {}
    derivatives=info.get("derivatives", [])
    options=[]
    for d in derivatives:
        if not d.get("type", "").startswith("video/") or not d.get("src"):
            continue
        try:
            height=int(d.get("height",0))
            width=int(d.get("width",0))
        except (ValueError,TypeError):
            continue
        if height >= 360 and width >= 360:
            options.append((abs(height-720), d["src"]))
    return min(options)[1] if options else item["url"]

def download(item, folder):
    folder.mkdir(parents=True,exist_ok=True)
    import hashlib
    filename=hashlib.sha256(str(item["id"]).encode()).hexdigest()
    path=folder / (filename+".media")
    if path.exists():
        return path
    url=video_url(item)
    if item.get("source") != "pexels" and urlparse(url).hostname not in ("upload.wikimedia.org", "archive.org"):
        raise RuntimeError("Host del filmato non riconosciuto")
    size=0
    temp=path.with_suffix(".part")
    try:
        with requests.get(url, headers=HEADERS, stream=True, timeout=(20,90)) as r:
            r.raise_for_status()
            with temp.open("wb") as out:
                for chunk in r.iter_content(1024*1024):
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise RuntimeError("Filmato troppo grande")
                    out.write(chunk)
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()
    return path

def probe(path):
    r=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format",
                      "-of","json",str(path)],capture_output=True,text=True,check=True)
    data=json.loads(r.stdout)
    stream=next((s for s in data["streams"] if s.get("codec_type")=="video"),None)
    if not stream:
        raise RuntimeError("Il file non contiene un video")
    duration=float(data["format"].get("duration") or stream.get("duration") or 0)
    if duration < 2:
        raise RuntimeError("Filmato troppo breve")
    return duration, int(stream["width"]), int(stream["height"])

def cut_clip(source, start, duration, target, width, height):
    if width/height > 1.25:
        # Mantiene visibile l'inquadratura orizzontale su uno sfondo sfocato.
        vf=("[0:v]split=2[bg][fg];"
            "[bg]scale=180:320:force_original_aspect_ratio=increase,"
            "crop=180:320,gblur=sigma=12,scale=720:1280[blur];"
            "[fg]scale=720:1100:force_original_aspect_ratio=decrease,"
            "setsar=1[front];[blur][front]overlay=(W-w)/2:(H-h)/2,fps=24,format=yuv420p[out]")
        filters=["-filter_complex",vf,"-map","[out]"]
    else:
        vf=("scale=720:1280:force_original_aspect_ratio=increase,"
            "crop=720:1280,setsar=1,fps=24,format=yuv420p")
        filters=["-vf",vf,"-map","0:v:0"]
    subprocess.run(["ffmpeg","-v","error","-y","-filter_complex_threads","1","-ss",f"{start:.3f}","-i",str(source),
                    "-t",f"{duration:.3f}",*filters,"-an","-c:v","libx264",
                    "-preset","veryfast","-crf","23","-threads","2",str(target)],check=True)

def render_stock(scenes, durations, audio, subtitles, output, folder):
    candidates=collect(scenes)
    selected=choose(scenes,candidates)
    folder.mkdir(parents=True,exist_ok=True)
    cuts=[]
    credits={}
    used={}
    for scene_index,(options,seconds) in enumerate(zip(selected,durations)):
        sources=[]
        for item in options:
            try:
                path=download(item,folder/"sources")
                length,w,h=probe(path)
                sources.append((item,path,length,w,h))
                if sum(max(0,s[2]-used.get(s[0]["id"],0)-.2) for s in sources) >= seconds and len(sources) >= min(2,len(options)):
                    break
            except (requests.RequestException,RuntimeError,ValueError,subprocess.CalledProcessError) as exc:
                log.warning("Filmato %s non disponibile: %s",item["id"],exc)
        remaining=seconds
        position=0
        while remaining > .04:
            desired=min(4.5,remaining)
            chosen=None
            for j in range(len(sources)):
                src=sources[(position+j)%len(sources)]
                item,path,length,w,h=src
                cursor=used.get(item["id"],0.0)
                available=length-cursor-.12
                if available >= desired:
                    chosen=(src,cursor,desired)
                    position=(position+j+1)%len(sources)
                    break
            if chosen is None:
                # Usa anche la parte residua di un filmato breve.
                possible=[(s,used.get(s[0]["id"],0.0),s[2]-used.get(s[0]["id"],0.0)-.12) for s in sources]
                possible=[p for p in possible if p[2]>=min(1.0,remaining)]
                if not possible:
                    raise RuntimeError("Filmati pertinenti insufficienti per la scena " + str(scene_index+1))
                src,cursor,available=max(possible,key=lambda p:p[2])
                chosen=(src,cursor,min(desired,available))
            (item,path,length,w,h),start,span=chosen
            target=folder / f"cut_{len(cuts):03d}.mp4"
            cut_clip(path,start,span,target,w,h)
            cuts.append(target)
            used[item["id"]]=start+span
            credits[item["id"]]={k:item[k] for k in ("title","page","license","artist")}
            remaining-=span
    if not cuts:
        raise RuntimeError("Nessuna clip montata")
    listing=folder/"concat.txt"
    listing.write_text("".join("file '" + p.name + "'\n" for p in cuts),encoding="utf-8")
    output.parent.mkdir(parents=True,exist_ok=True)
    ass=_escape_ffmpeg_filter_path(subtitles)
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),
                    "-i",str(audio),"-vf",f"tpad=stop_mode=clone:stop_duration=1,ass='{ass}'","-map","0:v:0","-map","1:a:0",
                    "-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
                    "-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(output)],check=True)
    return list(credits.values())
