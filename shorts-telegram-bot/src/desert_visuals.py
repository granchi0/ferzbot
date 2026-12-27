"""Illustrazioni animate di paesaggi e processi nei deserti caldi."""
import math
import random
import subprocess
from PIL import Image, ImageDraw, ImageFilter

W,H=540,960

def mode_for(text,context=""):
    full=(text+" "+context).lower()
    if not any(w in full for w in ("desert","sahara")):
        return None
    if any(w in full for w in ("antart","polare","polari","ghiacc","artic","freddo","freddi")):
        return None
    t=text.lower()
    if any(w in t for w in ("oasi","falda","sorgent","acqua sotterranea")):
        return "oasis"
    if any(w in t for w in ("rocc","altopiano","erosion","pietr","arenaria")):
        return "rock"
    if any(w in t for w in ("vento","venti","trasporta","granell","tempest")):
        return "wind"
    if any(w in t for w in ("calore","temperatur","sole","cald","notte","giorno")):
        return "heat"
    return "dunes"

def landscape(mode):
    rng=random.Random(301)
    im=Image.new("RGB",(W,H))
    d=ImageDraw.Draw(im)
    for y in range(H):
        f=min(1,y/540)
        d.line((0,y,W,y),fill=(int(32+181*f),int(69+104*f),int(103+30*f)))
    glow=Image.new("RGBA",(W,H))
    gd=ImageDraw.Draw(glow)
    gd.ellipse((300,35,530,265),fill=(255,194,99,110))
    glow=glow.filter(ImageFilter.GaussianBlur(38))
    im.paste(glow,(0,0),glow)
    d=ImageDraw.Draw(im)
    d.ellipse((386,94,435,143),fill=(255,226,164))
    for k in range(5):
        y=365+k*40
        pts=[(x,y+int((20+k*6)*math.sin(x/(73-k*5)+k)
                       +12*math.sin(x/41+k))) for x in range(-10,W+20,10)]
        color=[(158,116,100),(180,128,95),(205,143,93),(220,158,99),(228,167,105)][k]
        d.polygon(pts+[(W,H),(0,H)],fill=color)
        d.line(pts,fill=tuple(min(255,c+19) for c in color),width=2)
    if mode=="rock":
        for x,y,scale in ((26,495,1.05),(325,455,.8)):
            pts=[(x-30,y+100),(x+8,y+18),(x+30,y),(x+95*scale,y+3),
                 (x+110*scale,y+50),(x+155*scale,y+100)]
            d.polygon(pts,fill=(147,82,57),outline=(241,167,107))
            for j in range(5):
                yy=y+25+j*13
                d.line((x+15-j*5,yy,x+102*scale+j*7,yy+5),fill=(190+j*5,111+j*3,74),width=3)
    for k in range(3):
        y=565+k*125
        pts=[(x,y+int((42+k*13)*math.sin(x/(100-k*13)+k*1.7)
                     +18*math.sin(x/49+k))) for x in range(-10,W+20,8)]
        color=[(231,167,99),(211,140,75),(235,166,91)][k]
        d.polygon(pts+[(W,H),(0,H)],fill=color)
        d.line(pts,fill=(255,199,119),width=3)
        for j in range(9):
            line=[(x,yy+5+j*8+int(4*math.sin(x/38+j))) for x,yy in pts]
            d.line(line,fill=(max(0,color[0]-13),max(0,color[1]-11),max(0,color[2]-7)),width=1)
    for _ in range(12500):
        x,y=rng.randrange(W),rng.randrange(530,H)
        c=rng.choice(((255,194,111),(175,111,62),(244,177,96)))
        d.point((x,y),fill=c)
    if mode=="oasis":
        d.ellipse((100,562,438,695),fill=(98,119,76),outline=(171,151,82),width=5)
        d.ellipse((126,581,411,675),fill=(49,130,142),outline=(118,182,174),width=3)
        for x,y in ((130,596),(170,580),(375,580),(412,600)):
            d.line((x,y,x+8,y-48),fill=(104,68,42),width=6)
            for dx,dy in ((-23,5),(-15,-9),(0,-14),(18,-8),(25,6)):
                d.line((x+8,y-48,x+8+dx,y-48+dy),fill=(50,100,65),width=4)
    return im

def frame(base,mode,t):
    im=base.copy()
    d=ImageDraw.Draw(im,"RGBA")
    if mode in ("wind","dunes","rock"):
        for j in range(44):
            p=(t*.13+j*.071)%1
            x=-85+p*710
            y=485+(j*29)%300+12*math.sin(p*8+j)
            length=9+(j%5)*5
            d.line((x,y,x+length,y-2),fill=(255,220,157,60 if mode!="wind" else 115),width=2)
    elif mode=="heat":
        for j in range(9):
            x=35+j*57
            pts=[(x+5*math.sin(y/13+t*2+j),y) for y in range(355,510,4)]
            d.line(pts,fill=(255,215,164,50),width=2)
    elif mode=="oasis":
        for j in range(5):
            p=(t*.12+j/5)%1
            x,y=268,627
            a,b=15+p*115,3+p*29
            d.ellipse((x-a,y-b,x+a,y+b),outline=(174,225,209,int(100*(1-p))),width=2)
    return im

def render(mode,seconds,target):
    if mode not in ("dunes","wind","rock","oasis","heat"):
        raise ValueError("Paesaggio non riconosciuto")
    base=landscape(mode)
    frames=max(1,round(seconds*24))
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r","24","-i","pipe:0","-vf","scale=720:1280:flags=bicubic,setsar=1,format=yuv420p",
         "-an","-c:v","libx264","-preset","veryfast","-crf","23","-threads","2",str(target)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(frame(base,mode,i/24).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("Montaggio paesaggio non riuscito")
    finally:
        if proc.poll() is None:
            proc.kill()
