"""Illustrazioni vettoriali animate, disegnate interamente con Pillow."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import random

W, H = 540, 960
PALETTES = {
    "space": ("10142d", "312557", "62e5ef", "f9a66c"),
    "ocean": ("082338", "07556a", "58e4d4", "ffd078"),
    "nature": ("102c30", "275345", "a6ed88", "ffbd70"),
    "city": ("191c36", "443451", "79d6ff", "ffad69"),
    "science": ("171b3c", "3e3262", "b6a3ff", "70e9db"),
    "history": ("322336", "684039", "ffc879", "78d5ce"),
    "network": ("101e36", "143f55", "5ce8ff", "ff91b6"),
    "abstract": ("212044", "49325c", "9bdfff", "ffab91"),
}

PALETTES.update({
    "clock": PALETTES["history"], "eye": PALETTES["science"],
    "wave": PALETTES["ocean"], "book": PALETTES["history"],
    "gear": PALETTES["city"], "volcano": ("321b31","673733","ffac69","ffdf83"),
    "map": PALETTES["nature"], "cell": PALETTES["science"],
})

def rgb(h):
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def mix(a, b, t):
    return tuple(round(x + (y-x)*t) for x, y in zip(a, b))

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(name, size)

def artwork(kind, accent, warm, variant):
    """Crea un'illustrazione trasparente a strati con forme geometriche."""
    im = Image.new("RGBA", (480, 480))
    d = ImageDraw.Draw(im)
    dark = (19, 28, 54, 255)
    mid = mix(accent, (25, 30, 60), .58) + (255,)
    light = accent + (255,)
    gold = warm + (255,)
    white = (235, 248, 255, 255)
    def ellipse(box, fill=None, outline=None, width=2):
        d.ellipse(box, fill=fill, outline=outline, width=width)
    def line(points, fill=light, width=3):
        d.line(points, fill=fill, width=width, joint="curve")
    def poly(points, fill, outline=None):
        d.polygon(points, fill=fill, outline=outline)
    if kind == "clock":
        ellipse((80,80,400,400),mid,light,6)
        for i in range(60):
            a=i*math.tau/60
            r=130 if i%5 else 115
            line([(240+r*math.cos(a),240+r*math.sin(a)),
                  (240+145*math.cos(a),240+145*math.sin(a))],gold if i%5==0 else light,3)
        line([(240,240),(240,132)],white,8)
        line([(240,240),(320,274)],gold,9)
        ellipse((230,230,250,250),gold)
        return im
    if kind == "eye":
        pts=[(x,240-95*math.sin((x-40)*math.pi/400)) for x in range(40,441,3)]
        pts += [(x,240+95*math.sin((x-40)*math.pi/400)) for x in range(440,39,-3)]
        poly(pts,mid,light)
        ellipse((165,165,315,315),gold,light,4)
        ellipse((202,202,278,278),dark,light,3)
        ellipse((216,211,237,232),white)
        return im
    if kind == "wave":
        for j in range(7):
            line([(x,130+j*33+32*math.sin(x/35+j*.55)) for x in range(35,446,3)],
                 gold if j==3 else light,5 if j==3 else 3)
        return im
    if kind == "book":
        for j in range(4):
            y=300-j*10
            poly([(45,y-105),(225,y-70),(240,y+15),(65,y-22)],mid,light)
            poly([(240,y+15),(255,y-70),(435,y-105),(415,y-22)],mid,light)
        for j in range(5):
            y=180+j*18
            line([(83,y),(207,y+27)],gold,3)
            line([(273,y+27),(397,y)],gold,3)
        return im
    if kind == "gear":
        pts=[]
        for i in range(96):
            a=i*math.tau/96
            r=165 if i%4 in (1,2) else 139
            pts.append((240+r*math.cos(a),240+r*math.sin(a)))
        poly(pts,mid,light)
        ellipse((153,153,327,327),dark,gold,5)
        ellipse((208,208,272,272),gold,light,3)
        return im
    if kind == "volcano":
        poly([(36,375),(173,160),(212,178),(259,158),(438,375)],mid,light)
        poly([(173,160),(212,178),(259,158),(310,240),(260,212),(232,274),(205,210)],gold)
        for x,y,r in [(210,120,23),(256,83,29),(181,75,15),(289,42,12)]:
            ellipse((x-r,y-r,x+r,y+r),mid,light,3)
        return im
    if kind == "map":
        for i in range(3):
            x=42+i*132
            poly([(x,122),(x+132,95 if i%2==0 else 149),(x+132,355 if i%2==0 else 391),(x,367)],mid,light)
        line([(78,290),(143,214),(223,250),(301,170),(395,195)],gold,6)
        for x,y in [(78,290),(223,250),(395,195)]:
            ellipse((x-9,y-9,x+9,y+9),gold,white,2)
        return im
    if kind == "cell":
        ellipse((72,103,408,377),mid,light,5)
        ellipse((166,158,295,288),gold,white,3)
        for x,y in [(113,211),(138,310),(319,188),(343,280),(274,330)]:
            ellipse((x-18,y-9,x+18,y+9),dark,light,3)
        return im
    if variant % 2:
        if kind == "space":
            poly([(240,63),(295,156),(286,323),(194,323),(185,156)], mid, light)
            poly([(194,232),(143,300),(141,351),(196,319)], gold, light)
            poly([(286,232),(337,300),(339,351),(284,319)], gold, light)
            ellipse((214,139,266,191), gold, white, 4)
            poly([(209,326),(240,412),(271,326)], gold)
        elif kind == "ocean":
            d.pieslice((112,85,368,320),180,360,fill=mid,outline=light,width=4)
            for x in range(136,355,32):
                line([(x+10*math.sin(y/23+x),y) for y in range(205,395,4)],light,4)
        elif kind == "nature":
            ellipse((173,76,281,184), gold)
            poly([(28,358),(170,140),(274,305),(352,176),(452,358)], mid, light)
            poly([(122,215),(170,140),(222,220),(175,201)], white)
            poly([(308,246),(352,176),(388,246)], white)
            for y in range(367,414,13):
                line([(40,y),(440,y-8)], light, 3)
        elif kind == "city":
            poly([(30,309),(240,240),(450,309),(450,341),(240,277),(30,341)], mid, light)
            for x in (100,360):
                d.rectangle((x,130,x+23,338),fill=mid,outline=light,width=3)
            for x in range(40,440,14):
                y=148+105*abs(math.sin((x-100)*math.pi/260))
                line([(x,y),(x,279+abs(x-240)*.22)],light,2)
            line([(x,148+105*abs(math.sin((x-100)*math.pi/260))) for x in range(40,440,3)],gold,5)
        elif kind == "science":
            for y in range(70,402,12):
                x=240+85*math.sin((y-70)/48)
                line([(x,y),(480-x,y)],gold,3)
            for phase,col in ((0,light),(math.pi,gold)):
                line([(240+85*math.sin((y-70)/48+phase),y) for y in range(65,412,3)],col,7)
        elif kind == "history":
            d.rounded_rectangle((102,85,374,385),radius=18,fill=mid,outline=light,width=4)
            ellipse((77,68,400,111),gold,light,3)
            ellipse((77,365,400,411),gold,light,3)
            for y in range(143,347,26):
                line([(137,y),(340-(y%4)*15,y)],light,4)
        elif kind == "network":
            d.rounded_rectangle((125,125,355,355),radius=20,fill=mid,outline=light,width=5)
            d.rectangle((173,173,307,307),fill=dark,outline=gold,width=4)
            for n in range(150,345,28):
                for a,b in [((n,125),(n,78)),((n,355),(n,402)),((125,n),(78,n)),((355,n),(402,n))]:
                    line([a,b],light,5)
            ellipse((210,210,270,270),gold,white,3)
        else:
            for i in range(5):
                x=72+i*78
                d.rounded_rectangle((x-24,150-i*12,x+24,330+i*12),radius=22,fill=mid,outline=light,width=3)
                ellipse((x-12,220,x+12,244),gold)
        return im
    if kind == "space":
        ellipse((95, 88, 385, 378), mid, light, 3)
        for i in range(7):
            y = 130+i*31
            radius = math.sqrt(max(0, 145**2-(y-233)**2))
            d.arc((240-radius, y-15, 240+radius, y+15), 0, 180, fill=light, width=3)
        d.arc((95, 88, 385, 378), 85, 250, fill=white, width=5)
        d.arc((34, 171, 445, 310), 0, 180, fill=gold, width=9)
        ellipse((371, 65, 400, 94), gold)
    elif kind == "ocean":
        for j in range(5):
            y = 290+j*27
            pts = [(x, y+12*math.sin(x/35+j)) for x in range(24, 458, 5)]
            line(pts, light if j%2 else mid, 5)
        poly([(95,220),(53,181),(58,259)], gold)
        ellipse((91,157,369,280), mid, light, 4)
        poly([(184,168),(220,119),(251,166)], gold)
        ellipse((317,191,330,204), white)
        for x,y,r in [(385,152,12),(410,114,8),(394,83,5)]:
            ellipse((x-r,y-r,x+r,y+r), None, light, 3)
    elif kind == "nature":
        line([(240,390),(240,134)], gold, 9)
        for i in range(4):
            y = 320-i*55
            for sign in (-1,1):
                x = 240+sign*(100-i*9)
                poly([(240,y),(x,y-68),(x-sign*16,y-10)], mid, light)
                line([(240,y),(x,y-68)], light, 3)
        ellipse((216,85,264,135), gold)
        d.arc((112,344,368,418), 0, 180, fill=light, width=4)
    elif kind == "city":
        poly([(32,365),(242,310),(448,365),(240,425)], mid, light)
        for x,y,w in [(64,211,66),(137,140,68),(213,89,78),(300,176,64),(371,230,48)]:
            poly([(x,y),(x+w,y-16),(x+w,345),(x,365)], mid, light)
            poly([(x+w,y-16),(x+w+18,y),(x+w+18,333),(x+w,345)], dark, light)
            for yy in range(y+16,330,24):
                for xx in range(x+10,x+w-5,18):
                    d.rectangle((xx,yy,xx+7,yy+9), fill=gold if (xx+yy)%3 else light)
    elif kind == "science":
        for angle in (0,60,120):
            a = math.radians(angle)
            pts = []
            for i in range(181):
                t = i*math.tau/180
                x,y = 177*math.cos(t), 57*math.sin(t)
                pts.append((240+x*math.cos(a)-y*math.sin(a), 240+x*math.sin(a)+y*math.cos(a)))
            line(pts, light, 4)
        ellipse((206,206,274,274), gold, white, 3)
        ellipse((394,220,413,239), white)
    elif kind == "history":
        poly([(65,155),(240,71),(415,155)], gold, white)
        d.rectangle((74,158,406,177), fill=mid, outline=light, width=3)
        for x in (94,166,238,310,370):
            d.rectangle((x,180,x+22,342), fill=mid, outline=light, width=3)
            line([(x+7,188),(x+7,332)], gold, 2)
        for y,w in [(344,330),(359,356),(375,385)]:
            d.rectangle(((480-w)//2,y,(480+w)//2,y+13), fill=mid, outline=light, width=2)
    elif kind == "network":
        rng = random.Random(12+variant)
        pts = [(240,235)] + [(240+int(166*math.cos(i*math.tau/8)),235+int(156*math.sin(i*math.tau/8))) for i in range(8)]
        for i in range(1,len(pts)):
            line([pts[0],pts[i]], mid, 6)
            line([pts[i],pts[1+i%8]], light, 2)
        for i,(x,y) in enumerate(pts):
            r=27 if i==0 else rng.randint(12,19)
            ellipse((x-r,y-r,x+r,y+r), gold if i==0 else mid, light, 3)
    else:
        for i in range(7,0,-1):
            r=i*24
            pts=[(240+r*math.cos(j*math.tau/6+i*.13),240+r*math.sin(j*math.tau/6+i*.13)) for j in range(6)]
            poly(pts, mid if i%2 else dark, light if i%2 else gold)
    return im

class ScenePainter:
    def __init__(self, scene, index, total):
        self.scene, self.index, self.total = scene, index, total
        self.kind = scene["motif"]
        kind = scene["motif"]
        bg1,bg2,a,b = map(rgb, PALETTES[kind])
        self.accent, self.warm = a,b
        self.bg = Image.new("RGB",(W,H))
        d = ImageDraw.Draw(self.bg)
        for y in range(H):
            d.line((0,y,W,y), fill=mix(bg1,bg2, .15+.72*y/H))
        rng=random.Random(431+index)
        for _ in range(1150):
            x,y=rng.randrange(W),rng.randrange(H)
            d.point((x,y),fill=mix(bg1,a,rng.uniform(.09,.35)))
        self.stars=[(rng.randrange(W),rng.randrange(H),rng.uniform(1,3)) for _ in range(34)]
        keywords={"space":"razzo|navicella|lancio|astronaut|sonda",
                  "ocean":"medus", "nature":"montagn|monti|vulcan|paesagg",
                  "city":"pont", "science":"dna|genetic|elica",
                  "history":"pergamen|manoscritt|document|scritt",
                  "network":"chip|processore|circuit", "abstract":"sequenz|dat[io]"}
        import re
        detail=scene.get("label","") + " " + scene["text"]
        alt=bool(re.search(keywords.get(kind, r"(?!)"),detail,re.I))
        self.art=artwork(kind,a,b,int(alt))
        glow=Image.new("RGBA",(W,H))
        ImageDraw.Draw(glow).ellipse((90,260,450,620),fill=a+(48,))
        self.glow=glow.filter(ImageFilter.GaussianBlur(38))
        self.title_font=font(32,True)
        self.small_font=font(14,True)
        self.label=scene.get("label","")
    def frame(self, t, progress):
        im=self.bg.copy().convert("RGBA")
        d=ImageDraw.Draw(im)
        for i,(x,y,r) in enumerate(self.stars):
            yy=(y-t*(4+i%4))%H
            c=mix(self.accent,self.warm,(math.sin(t*1.6+i)+1)/2)+(140,)
            d.ellipse((x-r,yy-r,x+r,yy+r),fill=c)
        cx,cy=270,440
        pulse=math.sin(t*1.8)
        im=Image.alpha_composite(im,self.glow)
        d=ImageDraw.Draw(im)
        for r in (192,211):
            d.arc((cx-r,cy-r,cx+r,cy+r), t*14%360, t*14%360+245,
                  fill=self.accent+(125,),width=2)
        # Indicatori animati intorno al soggetto e movimento della camera.
        for j in range(24):
            a=j*math.tau/24 + t*.12
            r1=218 if j%3 else 214
            r2=222 if j%3 else 225
            d.line((cx+r1*math.cos(a),cy+r1*math.sin(a),
                    cx+r2*math.cos(a),cy+r2*math.sin(a)),
                   fill=self.accent+(150,),width=2)
        for j in range(3):
            a=t*(.35+j*.06)+j*math.tau/3
            x,y=cx+203*math.cos(a),cy+203*math.sin(a)
            d.ellipse((x-5,y-5,x+5,y+5),fill=self.warm+(230,))
        if self.kind in ("ocean","wave"):
            for j in range(3):
                pts=[(x,640+j*12+5*math.sin(x/22+t*2+j)) for x in range(38,504,4)]
                d.line(pts,fill=self.accent+(135,),width=2)
        elif self.kind in ("network","science","cell"):
            for j in range(4):
                x=55+j*140
                y=640+9*math.sin(t*2+j)
                d.ellipse((x-3,y-3,x+3,y+3),fill=self.warm+(210,))
        scale=.90+.13*math.sin(progress*math.pi)+.025*pulse
        size=int(450*scale)
        art=self.art.resize((size,size),Image.Resampling.BICUBIC)
        angle=1.5*math.sin(t*1.4)
        art=art.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
        im.alpha_composite(art,(int(cx-art.width/2+9*math.sin(t*.8+self.index)),int(cy-art.height/2)))
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((24,34,152,66),radius=15,fill=self.accent+(235,))
        d.text((88,50),"FERZ VIDEO",font=self.small_font,anchor="mm",fill=(15,24,42))
        d.text((W-28,50),f"{self.index+1:02d} / {self.total:02d}",font=self.small_font,anchor="rm",fill=(235,242,250))
        if self.label:
            f=self.title_font
            while d.textlength(self.label,font=f)>W-56 and f.size>18:
                f=font(f.size-1,True)
            d.text((W/2,135),self.label,font=f,anchor="mm",fill=(242,246,255))
        d.rounded_rectangle((28,704,512,708),radius=2,fill=(75,85,110))
        d.rounded_rectangle((28,704,28+max(2,484*progress),708),radius=2,fill=self.accent)
        return im.convert("RGB")
