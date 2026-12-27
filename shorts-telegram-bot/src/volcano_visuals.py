"""Illustrazioni animate di processi vulcanici per scene senza repertorio."""
import hashlib
import math
import random
import subprocess
from PIL import Image, ImageDraw, ImageFilter

W,H=540,960

def mode_for(text,context=""):
    t=text.lower()
    if not any(w in (t+" "+context.lower()) for w in ("vulcan","lava","magma","magmatic")):
        return None
    if any(w in t for w in ("lava","raffredd","solidific")):
        return "lava"
    if any(w in t for w in ("camera","pression","gas","risal","frattur","condott")):
        return "chamber"
    if any(w in t for w in ("cenere","pennacch","esplosion","esplos","eruzion","erutt")):
        return "plume"
    if any(w in t for w in ("placch","subduzion","tetton","crosta")):
        return "plates"
    return "structure"

def base(mode):
    rng=random.Random(27)
    im=Image.new("RGB",(W,H))
    d=ImageDraw.Draw(im)
    for y in range(H):
        f=y/H
        d.line((0,y,W,y),fill=(int(13+33*f),int(29+34*f),int(49+29*f)))
    for _ in range(460):
        x,y=rng.randrange(W),rng.randrange(470)
        c=rng.randrange(55,100)
        d.point((x,y),fill=(c,c+12,c+20))
    for k in range(4):
        pts=[(x,365+k*30+int(21*math.sin(x/47+k)+12*math.sin(x/23+k)))
             for x in range(-20,W+25,10)]
        d.polygon(pts+[(W,H),(0,H)],fill=(29+k*5,45+k*4,61+k*3))
    return im

def mountain(im,mode):
    d=ImageDraw.Draw(im)
    left=[(-10,520),(60,475),(116,408),(170,369),(224,298),(251,288)]
    right=[(289,288),(320,306),(362,360),(407,409),(470,463),(550,496)]
    ridge=left+right
    d.polygon(ridge+[(550,850),(-10,850)],fill=(64,61,64))
    d.line(ridge,fill=(180,146,112),width=3)
    rng=random.Random(52)
    mask=Image.new("L",(W,H))
    md=ImageDraw.Draw(mask)
    md.polygon(ridge+[(550,850),(-10,850)],fill=255)
    texture=Image.new("RGBA",(W,H))
    td=ImageDraw.Draw(texture)
    for _ in range(4200):
        x,y=rng.randrange(W),rng.randrange(290,850)
        shade=rng.randrange(55,105)
        td.line((x,y,x+rng.randrange(1,6),y+1),fill=(shade+20,shade+7,shade,75))
    texture.putalpha(Image.composite(texture.getchannel("A"),Image.new("L",(W,H)),mask))
    im.paste(texture,(0,0),texture)
    d=ImageDraw.Draw(im)
    if mode in ("chamber","plates","structure"):
        for i,col in enumerate(((91,71,64),(113,83,67),(132,96,72),(151,109,77))):
            y=520+i*65
            pts=[(x,y+int(12*math.sin(x/54+i*.5))) for x in range(0,W+10,10)]
            d.line(pts,fill=col,width=13)
            d.line(pts,fill=(177,130,91),width=2)
    d.rectangle((0,850,W,H),fill=(29,30,39))

def glow(im,points,color,width):
    layer=Image.new("RGBA",(W,H))
    d=ImageDraw.Draw(layer)
    d.line(points,fill=(*color,190),width=width+12,joint="curve")
    blur=layer.filter(ImageFilter.GaussianBlur(12))
    im.paste(blur,(0,0),blur)
    ImageDraw.Draw(im).line(points,fill=color,width=width,joint="curve")

def frame(base_im,mode,t):
    im=base_im.copy()
    d=ImageDraw.Draw(im)
    if mode in ("chamber","structure","plates"):
        if mode=="plates":
            d.polygon([(0,520),(190,554),(333,731),(540,811),(540,846),(311,761),(168,582),(0,548)],
                      fill=(91,105,117),outline=(160,170,174))
            for j in range(4):
                x=int((t*32+j*125)%540)
                y=536+int(x*.5)
                d.line((x,y,x+18,y+10),fill=(224,186,121),width=4)
        pulse=4*math.sin(t*2)
        layer=Image.new("RGBA",(W,H))
        ld=ImageDraw.Draw(layer)
        ld.ellipse((154,662,390,780),fill=(255,75,15,160))
        im.paste(layer.filter(ImageFilter.GaussianBlur(24)),(0,0),layer.filter(ImageFilter.GaussianBlur(24)))
        d=ImageDraw.Draw(im)
        d.ellipse((168-pulse,682-pulse,374+pulse,758+pulse),fill=(210,59,19),outline=(255,169,51),width=4)
        d.ellipse((191,696,351,745),fill=(255,139,34))
        path=[(270,703),(262,630),(279,552),(263,467),(274,372),(270,294)]
        glow(im,path,(255,115,31),13)
        d=ImageDraw.Draw(im)
        for j in range(12):
            p=(t*.19+j/12)%1
            y=700-p*405
            x=270+7*math.sin(p*15)
            d.ellipse((x-2,y-2,x+2,y+2),fill=(255,219,124))
    if mode in ("plume","structure"):
        layer=Image.new("RGBA",(W,H))
        d=ImageDraw.Draw(layer)
        rng=random.Random(11)
        for j in range(95):
            p=(t*.10+rng.random())%1
            y=291-p*240
            x=270+math.sin(p*5)*22+rng.uniform(-1,1)*(9+p*53)
            r=5+p*18+rng.random()*8
            col=int(90+p*65+rng.random()*28)
            d.ellipse((x-r,y-r,x+r,y+r),fill=(col,col+3,col+8,205))
        layer=layer.filter(ImageFilter.GaussianBlur(2))
        im.paste(layer,(0,0),layer)
        if mode=="plume":
            d=ImageDraw.Draw(im)
            for j in range(48):
                p=(t*.23+j*.037)%1
                angle=j*2.399
                x=270+math.cos(angle)*p*100
                y=290-190*p+140*p*p
                r=max(1,3*(1-p))
                d.ellipse((x-r,y-r,x+r,y+r),fill=(255,159,61))
    if mode=="lava":
        paths=[[(272,294),(295,328),(321,359),(350,398),(391,437),(451,483),(505,524)],
               [(320,359),(338,405),(349,454),(382,503),(424,548)]]
        for path in paths:
            glow(im,path,(245,70,20),15)
            ImageDraw.Draw(im).line(path,fill=(255,173,54),width=5,joint="curve")
            d=ImageDraw.Draw(im)
            for j in range(18):
                p=(t*.14+j/18)%1
                n=min(len(path)-2,int(p*(len(path)-1)))
                z=p*(len(path)-1)-n
                x=path[n][0]*(1-z)+path[n+1][0]*z
                y=path[n][1]*(1-z)+path[n+1][1]*z
                d.ellipse((x-2,y-2,x+2,y+2),fill=(255,220,117))
    return im

def render(mode,seconds,target):
    if not mode:
        raise ValueError("Processo non riconosciuto")
    im=base(mode)
    mountain(im,mode)
    frames=max(1,round(seconds*24))
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r","24","-i","pipe:0","-vf","scale=720:1280:flags=bicubic,setsar=1,format=yuv420p",
         "-an","-c:v","libx264","-preset","veryfast","-crf","23","-threads","2",str(target)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(frame(im,mode,i/24).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("Montaggio illustrazione non riuscito")
    finally:
        if proc.poll() is None:
            proc.kill()
