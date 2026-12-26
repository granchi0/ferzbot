"""Ricerca opzionale su Pexels e scoperta di categorie tematiche."""
import os
import re
from urllib.parse import unquote
import requests

HEADERS={"User-Agent":"FerzVideo/4.0 (https://github.com/granchi0/ferzbot)"}

def pexels_search(query):
    key=os.environ.get("PEXELS_API_KEY","").strip()
    if not key:
        return []
    out=[]
    for orientation in ("portrait",None):
        params={"query":query,"per_page":10}
        if orientation:
            params["orientation"]=orientation
        try:
            r=requests.get("https://api.pexels.com/v1/videos/search",params=params,
                           headers={"Authorization":key},timeout=15)
            r.raise_for_status()
            for v in r.json().get("videos",[]):
                files=[x for x in v.get("video_files",[]) if x.get("file_type")=="video/mp4"
                       and min(x.get("width",0),x.get("height",0))>=480]
                if not files:
                    continue
                file=min(files,key=lambda x:abs(min(x["width"],x["height"])-1080))
                title=unquote(v["url"].rstrip("/").split("/")[-1]).replace("-"," ")
                out.append({"id":"pexels:"+str(v["id"]),"title":title,"description":query,
                    "url":file["link"],"page":v["url"],"license":"Pexels License",
                    "artist":v.get("user",{}).get("name",""),"source":"pexels"})
            if len(out)>=5:
                break
        except (requests.RequestException,ValueError,KeyError):
            continue
    return list({v["id"]:v for v in out}.values())

def discover_categories(query):
    """Trova categorie Commons tramite gli elementi tematici di Wikidata."""
    terms=re.findall(r"[A-Za-z]+",query)
    if not terms:
        return []
    found=[]
    endpoint="https://www.wikidata.org/w/api.php"
    for term in dict.fromkeys([" ".join(terms[:3])," ".join(terms[:2])]):
        try:
            r=requests.get(endpoint,params={"action":"wbsearchentities","search":term,
                "language":"en","limit":3,"format":"json"},headers=HEADERS,timeout=10)
            r.raise_for_status()
            ids=[x["id"] for x in r.json().get("search",[]) if re.fullmatch(r"Q\d+",x.get("id",""))]
            if not ids:
                continue
            r=requests.get(endpoint,params={"action":"wbgetentities","ids":"|".join(ids),
                "props":"claims|sitelinks","sitefilter":"commonswiki","format":"json"},
                headers=HEADERS,timeout=10)
            r.raise_for_status()
            for entity in r.json().get("entities",{}).values():
                claims=entity.get("claims",{}).get("P373",[])
                for claim in claims:
                    value=claim.get("mainsnak",{}).get("datavalue",{}).get("value")
                    if isinstance(value,str):
                        found.append("Videos of "+value)
                title=entity.get("sitelinks",{}).get("commonswiki",{}).get("title","")
                if title.startswith("Category:"):
                    found.append("Videos of "+title.removeprefix("Category:"))
        except (requests.RequestException,ValueError,KeyError):
            continue
    return list(dict.fromkeys(found))[:4]
