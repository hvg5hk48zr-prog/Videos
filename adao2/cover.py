"""Covers: python3 cover.py 1|2|reel2 -> out/adao_short{N}_cover.jpg"""
import sys, subprocess
N = sys.argv[1] if len(sys.argv) > 1 else "1"
sys.argv = ['x', "1" if N.startswith("reel") else N]
import short, edit
from PIL import Image, ImageDraw, ImageFont
import numpy as np

WHITE, YEL, RED = (255, 255, 255), (255, 204, 0), (200, 20, 20)
CFG = {
    "1": dict(t=9.0, lines=[("CONDENADO", 150, WHITE), ("POR SER", 110, WHITE), ("CAPOEIRA", 160, YEL)],
              badge="1789", sub="500 chibatadas", out="out/adao_short1_cover.jpg"),
    "reel2": dict(t=22.0, top=300, badge_y=1330, sub_y=1500,
              lines=[("NÃO ERA", 120, WHITE), ("UM JOGO.", 150, WHITE), ("ERA UMA", 120, YEL), ("PESSOA.", 170, YEL)],
              badge="1789", sub="Adão • Parte 2", out="out/adao_reel2_cover.jpg"),
    "2": dict(t=342.0, lines=[("A CAPOEIRA", 140, WHITE), ("JÁ FOI", 120, WHITE), ("CRIME", 220, YEL)],
              badge="1890", sub="Código Penal", out="out/adao_short2_cover.jpg"),
}[N]

T = CFG["t"]
g = edit.decode_graph().replace("between(t,", f"between(t+{T:.3f},")
b = subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-ss",f"{T:.3f}","-i",edit.SRC,
    "-filter_complex",g,"-map","[v]","-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],
    capture_output=True).stdout
img = short.vertical(Image.frombuffer("RGB",(1280,720),b,"raw","RGB",0,1), T).convert("RGB")
W, H = img.size

# darken top and bottom for text
a = np.asarray(img).astype(np.float32)
y = np.linspace(0, 1, H)[:, None, None]
shade = 1 - 0.75*np.clip((0.42 - y)/0.42, 0, 1)**1.3 - 0.8*np.clip((y - 0.62)/0.38, 0, 1)**1.2
img = Image.fromarray(np.clip(a*shade, 0, 255).astype(np.uint8))

d = ImageDraw.Draw(img)
BLACK = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"
def text(y, s, size, fill, stroke=8):
    f = ImageFont.truetype(BLACK, size)
    while d.textlength(s, font=f) > W - 80:
        size -= 4; f = ImageFont.truetype(BLACK, size)
    w = d.textlength(s, font=f)
    d.text(((W-w)/2, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0,0,0))
    return y + size*1.12

y = CFG.get("top", 150)
for s, size, col in CFG["lines"]:
    y = text(y, s, size, col)

f = ImageFont.truetype(BLACK, 110)
s = CFG["badge"]; w = d.textlength(s, font=f)
bx, by = (W-w)/2 - 40, CFG.get("badge_y", 1470)
d.rounded_rectangle([bx, by, bx+w+80, by+150], 24, fill=RED)
d.text((bx+40, by+10), s, font=f, fill=WHITE)
text(CFG.get("sub_y", 1660), CFG["sub"], 90, WHITE, 6)

img.save(CFG["out"], quality=92)
