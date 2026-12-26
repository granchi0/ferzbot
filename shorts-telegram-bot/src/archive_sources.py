"""Fonti alternative per filmati di pubblico dominio."""
import re
from urllib.parse import quote
import requests

MAX_BYTES=160*1024*1024
HEADERS={"User-Agent":"FerzVideo/3.0 (https://github.com/granchi0/ferzbot)"}

def clean(value):
    import html
    return " ".join(html.unescape(re.sub(r"<[^>]*>"," ",str(value))).split())

def archive_license(meta):
    urls=str(meta.get("licenseurl","")).lower()
    rights=clean(meta.get("rights","")).lower().strip()
    if "creativecommons.org/publicdomain/zero/" in urls:
        return "CC0"
    if "creativecommons.org/publicdomain/mark/" in urls:
        return "Public domain"
    if rights in ("public domain","public domain (us)","public domain in the united states"):
        return "Public domain"
    return ""

def search_archive(query):
    words=re.findall(r"[a-zA-Z0-9]+",query.lower())[:5]
    if not words:
        return []
    q="mediatype:movies AND ("+" AND ".join(words)+")"
    r=requests.get("https://archive.org/advancedsearch.php",
        params={"q":q,"fl[]":["identifier","title"],"rows":12,"output":"json"},
        headers=HEADERS,timeout=25)
    r.raise_for_status()
    results=[]
    for doc in r.json().get("response",{}).get("docs",[]):
        ident=doc.get("identifier","")
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+",ident):
            continue
        try:
            res=requests.get("https://archive.org/metadata/"+ident,headers=HEADERS,timeout=20)
            res.raise_for_status()
            data=res.json()
            meta=data.get("metadata",{})
            lic=archive_license(meta)
            if not lic:
                continue
            files=[]
            for file in data.get("files",[]):
                name=file.get("name","")
                if not name.lower().endswith(".mp4"):
                    continue
                try:
                    size=int(file.get("size",0))
                except (ValueError,TypeError):
                    continue
                if 0 < size <= MAX_BYTES:
                    files.append((abs(size-45*1024*1024),name))
            if not files:
                continue
            name=min(files)[1]
            results.append({"id":"ia:"+ident,"title":clean(meta.get("title",doc.get("title",ident))),
                "description":clean(meta.get("description",""))[:500],
                "url":"https://archive.org/download/"+ident+"/"+quote(name,safe="/"),
                "page":"https://archive.org/details/"+ident,"license":lic,
                "artist":clean(meta.get("creator",""))[:160],"source":"archive"})
        except (requests.RequestException,ValueError,TypeError):
            continue
        if len(results)>=8:
            break
    return results

CATEGORIES=[
    (r"volcan|lava|eruption|magma",["Videos of volcanic eruptions","Videos of volcanoes"]),
    (r"ocean|sea|underwater|wave",["Videos of oceans","Videos of underwater subjects"]),
    (r"space|planet|moon|nasa|astronaut",["Videos of space exploration","Videos of the Moon"]),
    (r"forest|tree|nature|wildlife",["Videos of forests","Videos of animals"]),
    (r"city|urban|street|traffic",["Videos of cities","Videos of streets"]),
    (r"fire|flame|burn",["Videos of fire"]),
    (r"water|river|rain",["Videos of rivers","Videos of rain"]),
]

def categories(query):
    names=[]
    for pattern,values in CATEGORIES:
        if re.search(pattern,query,re.I):
            names.extend(values)
    names.extend(["Videos of "+query.strip()])
    return list(dict.fromkeys(names))[:4]
