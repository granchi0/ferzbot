"""Fotografie con licenza libera come riserva per il montaggio animato."""
import logging
import re
from urllib.parse import urlparse
import requests
from src.stock_footage import api, license_ok, plain, HEADERS, relevance

log=logging.getLogger(__name__)

def image_candidates(scene):
    titles={}
    for query in scene["queries"][:4]:
        terms=re.findall(r"[A-Za-z0-9]+",query)
        for term in dict.fromkeys([" ".join(terms[:3])," ".join(terms[:2])]):
            if not term:
                continue
            try:
                r=requests.get("https://www.wikidata.org/w/api.php",params={
                    "action":"wbsearchentities","search":term,"language":"en","limit":3,
                    "format":"json"},headers=HEADERS,timeout=12)
                r.raise_for_status()
                ids=[e["id"] for e in r.json().get("search",[]) if re.fullmatch(r"Q\d+",e.get("id",""))]
                if not ids:
                    continue
                r=requests.get("https://www.wikidata.org/w/api.php",params={
                    "action":"wbgetentities","ids":"|".join(ids),"props":"claims","format":"json"},
                    headers=HEADERS,timeout=12)
                r.raise_for_status()
                for entity in r.json().get("entities",{}).values():
                    for claim in entity.get("claims",{}).get("P18",[])[:1]:
                        name=claim.get("mainsnak",{}).get("datavalue",{}).get("value")
                        if isinstance(name,str):
                            titles["File:"+name]=term
            except (requests.RequestException,ValueError,KeyError,RuntimeError):
                continue
    results=[]
    for title,term in list(titles.items())[:16]:
        try:
            data=api({"action":"query","titles":title,"prop":"imageinfo",
                      "iiprop":"url|mime|extmetadata","iiurlwidth":1600,
                      "iiextmetadatalanguage":"en"})
            pages=data.get("query",{}).get("pages",[])
            info=(pages[0].get("imageinfo") or [{}])[0] if pages else {}
            meta=info.get("extmetadata",{})
            if info.get("mime") not in ("image/jpeg","image/png") or not license_ok(meta):
                continue
            url=info.get("thumburl") or info.get("url","")
            if urlparse(url).hostname!="upload.wikimedia.org":
                continue
            results.append({"id":"image:"+title,"title":title,"description":plain(meta.get("ImageDescription",{}).get("value",""))[:500],
                "url":url,"page":info.get("descriptionurl",""),"license":plain(meta.get("LicenseShortName",{}).get("value","")),
                "artist":plain(meta.get("Artist",{}).get("value",""))[:160],"source":"image"})
        except (requests.RequestException,ValueError,KeyError,RuntimeError):
            continue
    return sorted(results,key=lambda x:relevance(x,scene),reverse=True)

def download_image(item,folder):
    import hashlib
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(hashlib.sha256(item["id"].encode()).hexdigest()+".img")
    if path.exists():
        return path
    if urlparse(item["url"]).hostname!="upload.wikimedia.org":
        raise RuntimeError("Host immagine non riconosciuto")
    with requests.get(item["url"],headers=HEADERS,stream=True,timeout=(15,45)) as response:
        response.raise_for_status()
        data=bytearray()
        for chunk in response.iter_content(65536):
            data.extend(chunk)
            if len(data)>20*1024*1024:
                raise RuntimeError("Immagine troppo grande")
    from PIL import Image
    import io
    with Image.open(io.BytesIO(data)) as im:
        im.verify()
    path.write_bytes(data)
    return path
