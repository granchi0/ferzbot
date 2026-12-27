"""Verifica di riserva delle riprese sul runner cloud."""
import io
import logging
import re
import subprocess
from functools import lru_cache
from PIL import Image
from src.stock_footage import relevance

log=logging.getLogger(__name__)
MODEL="openai/clip-vit-base-patch32"

@lru_cache(maxsize=1)
def model_and_processor():
    import torch
    from transformers import CLIPModel, CLIPProcessor
    torch.set_num_threads(2)
    return CLIPModel.from_pretrained(MODEL, use_safetensors=False).eval(), CLIPProcessor.from_pretrained(MODEL)

def image_at(path, t):
    data=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",str(path),
                         "-frames:v","1","-vf","scale=960:-2:force_original_aspect_ratio=decrease",
                         "-f","image2pipe","-vcodec","png","pipe:1"],
                        capture_output=True,check=True,timeout=45).stdout
    return Image.open(io.BytesIO(data)).convert("RGB")

def contains_text(image):
    buf=io.BytesIO()
    image.save(buf,format="PNG")
    result=subprocess.run(["tesseract","stdin","stdout","--psm","11"],
                          input=buf.getvalue(),capture_output=True,check=True,timeout=30)
    text=result.stdout.decode("utf-8",errors="replace")
    return bool(re.search(r"[\w]{3,}",text,flags=re.UNICODE))

def center_vertical(image):
    w,h=image.size
    if w/h>9/16:
        cw=max(1,round(h*9/16))
        return image.crop(((w-cw)//2,0,(w+cw)//2,h))
    ch=max(1,round(w*16/9))
    return image.crop((0,(h-ch)//2,w,(h+ch)//2))

def review(scene,options):
    import torch
    model,processor=model_and_processor()
    positives=["a documentary photograph of "+q for q in scene["queries"][:4]]
    negatives=["a blank screen","a page of printed text","a television logo","a graphic illustration"]
    approved=[]
    for opt in options:
        if relevance(opt["item"],scene)<=0:
            continue
        try:
            frames=[image_at(opt["path"],opt["start"]+.2),
                    image_at(opt["path"],opt["start"]+opt["span"]-.2)]
            if any(contains_text(frame) for frame in frames):
                continue
            images=frames+[center_vertical(frame) for frame in frames]
            inputs=processor(text=positives+negatives,images=images,return_tensors="pt",
                             padding=True,truncation=True)
            with torch.inference_mode():
                logits=model(**inputs).logits_per_image
            positive=logits[:,:len(positives)].max(dim=1).values
            negative=logits[:,len(positives):].max(dim=1).values
            if float(positive.min())<18 or float((positive-negative).min())<.5:
                continue
            log.warning("Ripresa verificata con CLIP e OCR")
            approved.append({**opt,"focus":[50,50,50,50],"score":4.0})
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            log.warning("Verifica locale della ripresa fallita: %s",exc)
    return approved

def review_image(item,path,scene):
    import torch
    if relevance(item,scene)<=0:
        return False
    try:
        with Image.open(path) as original:
            image=original.convert("RGB")
        image.thumbnail((1600,1600))
        if contains_text(image):
            return False
        model,processor=model_and_processor()
        positives=["a documentary photograph of "+q for q in scene["queries"][:4]]
        negatives=["a blank screen","a page of printed text","a television logo","a graphic illustration"]
        inputs=processor(text=positives+negatives,images=[image,center_vertical(image)],
                         return_tensors="pt",padding=True,truncation=True)
        with torch.inference_mode():
            logits=model(**inputs).logits_per_image
        positive=logits[:,:len(positives)].max(dim=1).values
        negative=logits[:,len(positives):].max(dim=1).values
        return float(positive.min())>=18 and float((positive-negative).min())>=.5
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        log.warning("Fotografia non verificabile: %s",exc)
        return False
