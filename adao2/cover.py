"""Cover/thumbnail for Short 1: python3 cover.py -> out/adao_short1_cover.jpg"""
import sys, subprocess
sys.argv = ['x', '1']
import short, edit
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

T = 9.0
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

YEL = (255, 204, 0)
y = 150
y = text(y, "CONDENADO", 150, (255,255,255))
y = text(y, "POR SER", 110, (255,255,255))
y = text(y, "CAPOEIRA", 160, YEL)

# 1789 badge
f = ImageFont.truetype(BLACK, 110)
s = "1789"; w = d.textlength(s, font=f)
bx, by = (W-w)/2 - 40, 1470
d.rounded_rectangle([bx, by, bx+w+80, by+150], 24, fill=(200, 20, 20))
d.text((bx+40, by+10), s, font=f, fill=(255,255,255))
text(1660, "500 chibatadas", 90, (255,255,255), 6)

img.save("out/adao_short1_cover.jpg", quality=92)
