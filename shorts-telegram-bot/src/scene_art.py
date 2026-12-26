"""Disegno e animazione di composizioni vettoriali descritte dallo storyboard."""
import math
from PIL import Image, ImageDraw

SHAPES = ("ellipse", "rect", "poly", "line", "arc")
ROLES = ("ink", "mid", "accent", "warm", "light", "dark")
MOTIONS = ("still", "drift", "pulse", "rise", "orbit", "turn")

def validate_objects(objects, minimum=5, maximum=24):
    if not isinstance(objects, list) or not minimum <= len(objects) <= maximum:
        raise ValueError("Numero di elementi grafici non valido")
    result = []
    for obj in objects:
        shape, role = obj.get("shape"), obj.get("role")
        motion = obj.get("motion", "still")
        pts = obj.get("points", [])
        if shape not in SHAPES or role not in ROLES or motion not in MOTIONS:
            raise ValueError("Elemento grafico non valido")
        required = 3 if shape == "poly" else 2
        if not isinstance(pts, list) or not required <= len(pts) <= 16:
            raise ValueError("Coordinate non valide")
        if shape in ("ellipse", "rect", "arc") and len(pts) != 2:
            raise ValueError("Rettangolo di ingombro non valido")
        clean = []
        for point in pts:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                raise ValueError("Punto non valido")
            x, y = map(float, point)
            if not math.isfinite(x) or not math.isfinite(y) or not (0 <= x <= 100 and 0 <= y <= 100):
                raise ValueError("Punto fuori tela")
            clean.append([x, y])
        width = max(1, min(8, int(obj.get("width", 2))))
        result.append({"shape": shape, "role": role, "motion": motion,
                       "points": clean, "width": width})
    return result

def colors(accent, warm):
    return {"ink": (33, 42, 66, 255), "mid": tuple(int(x*.55+15) for x in accent)+(255,),
            "accent": accent+(255,), "warm": warm+(255,),
            "light": (235, 244, 251, 255), "dark": (15, 23, 41, 255)}

def draw_objects(objects, size, palette, time):
    w, h = size
    im = Image.new("RGBA", size)
    draw = ImageDraw.Draw(im)
    for i, obj in enumerate(objects):
        pts = [(x*w/100, y*h/100) for x,y in obj["points"]]
        cx = sum(p[0] for p in pts)/len(pts)
        cy = sum(p[1] for p in pts)/len(pts)
        phase = time*1.7 + i*.79
        motion = obj["motion"]
        dx = dy = angle = 0.0
        scale = 1.0
        if motion == "drift":
            dx = w*.018*math.sin(phase)
            dy = h*.008*math.cos(phase)
        elif motion == "rise":
            dy = h*.025*math.sin(phase*.8)
        elif motion == "orbit":
            dx = w*.025*math.cos(phase)
            dy = h*.025*math.sin(phase)
        elif motion == "pulse":
            scale = 1 + .06*math.sin(phase)
        elif motion == "turn":
            angle = .09*math.sin(phase*.7)
        co, si = math.cos(angle), math.sin(angle)
        pts = [(cx+dx+scale*((x-cx)*co-(y-cy)*si),
                cy+dy+scale*((x-cx)*si+(y-cy)*co)) for x,y in pts]
        col = palette[obj["role"]]
        shape = obj["shape"]
        width = max(1, round(obj["width"]*min(w,h)/240))
        if shape in ("ellipse", "rect", "arc"):
            (x1,y1),(x2,y2) = pts
            box = (min(x1,x2),min(y1,y2),max(x1,x2)+.1,max(y1,y2)+.1)
            if shape == "ellipse":
                draw.ellipse(box, fill=col)
            elif shape == "rect":
                draw.rectangle(box, fill=col)
            else:
                draw.arc(box, 20, 310, fill=col, width=width)
        elif shape == "poly":
            draw.polygon(pts, fill=col)
        else:
            draw.line(pts, fill=col, width=width, joint="curve")
    return im

class DirectedPainter:
    def __init__(self, scene, index, total):
        from src.illustration import W, H, PALETTES, rgb, mix, font
        self.scene, self.index, self.total = scene, index, total
        self.size = (W,H)
        bg1,bg2,accent,warm = map(rgb, PALETTES[scene["palette"]])
        self.palette = colors(accent,warm)
        self.accent, self.warm = accent,warm
        self.bg = Image.new("RGBA",self.size)
        d=ImageDraw.Draw(self.bg)
        for y in range(H):
            d.line((0,y,W,y),fill=mix(bg1,bg2,.1+.8*y/H)+(255,))
        self.title_font = font(32,True)
        self.small_font = font(14,True)
        self.shot = scene["shot"]
        self.shade=Image.new("RGBA",self.size)
        sd=ImageDraw.Draw(self.shade)
        for y in range(190):
            sd.line((0,y,W,y),fill=(12,18,34,round(110*(1-y/190))))
        for y in range(680,H):
            sd.line((0,y,W,y),fill=(12,18,34,round(155*min(1,(y-680)/120))))

    def frame(self, t, progress):
        from src.illustration import W,H,font
        im=self.bg.copy()
        back=draw_objects(self.scene["backdrop"],self.size,self.palette,t*.6)
        back.putalpha(back.getchannel("A").point(lambda x: round(x*.32)))
        im=Image.alpha_composite(im,back)
        art=draw_objects(self.scene["art"],(480,480),self.palette,t)
        if self.shot == "wide":
            size, cx, cy = 435, W/2, 435
        elif self.shot == "close":
            size, cx, cy = 510, W/2, 420
        elif self.shot == "detail":
            size, cx, cy = 570, W/2, 425
        elif self.shot == "left":
            size, cx, cy = 470, W*.44, 435
        else:
            size, cx, cy = 470, W*.56, 435
        zoom=1+.035*math.sin(math.pi*progress)
        size=round(size*zoom)
        art=art.resize((size,size),Image.Resampling.BICUBIC)
        pan=(progress-.5)*12
        if self.shot == "right":
            pan=-pan
        layer=Image.new("RGBA",self.size)
        layer.paste(art,(round(cx-size/2+pan),round(cy-size/2)),art)
        im=Image.alpha_composite(im,layer)
        im=Image.alpha_composite(im,self.shade)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((24,34,152,66),radius=15,fill=self.accent+(255,))
        d.text((88,50),"FERZ VIDEO",font=self.small_font,anchor="mm",fill=(15,24,42))
        d.text((W-28,50),f"{self.index+1:02d} / {self.total:02d}",font=self.small_font,
               anchor="rm",fill=(235,242,250))
        label=self.scene.get("label","")
        if label:
            f=self.title_font
            while d.textlength(label,font=f)>W-56 and f.size>18:
                f=font(f.size-1,True)
            d.text((W/2,130),label,font=f,anchor="mm",fill=(242,246,255))
        d.rounded_rectangle((28,704,512,708),radius=2,fill=(75,85,110))
        d.rounded_rectangle((28,704,28+max(2,484*progress),708),radius=2,fill=self.accent)
        return im.convert("RGB")
