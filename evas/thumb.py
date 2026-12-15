"""YouTube thumbnail for As Evas da Capoeira: python3 thumb.py -> evas/out/evas_thumb.jpg

Edu's photo is a frame from his own reel, composited unedited; only the
background, the document graphic and the text are drawn here.
"""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "adao2", "out", "adao_reel2.mp4")
OUT = os.path.join(HERE, "out", "evas_thumb.jpg")
import sys as _s
if len(_s.argv) > 2: OUT = _s.argv[2]
import sys
T = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
W, H = 1280, 720
BLACK = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
MONOB = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"

def frame():
    b = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", SRC, "-ss", str(T),
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True).stdout
    return Image.frombuffer("RGB", (720, 1280), b, "raw", "RGB", 0, 1)

rng = np.random.default_rng(7)

# dark sepia paper background
noise = rng.normal(0, 1, (H // 4, W // 4))
noise = np.array(Image.fromarray(((noise - noise.min()) / np.ptp(noise) * 255).astype(np.uint8))
                 .resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
base = np.stack([60 + 30 * noise, 42 + 22 * noise, 26 + 14 * noise], -1)
bg = Image.fromarray(base.clip(0, 255).astype(np.uint8))

# police-record card on the right
card = Image.new("RGB", (560, 640), (214, 196, 160))
cn = rng.normal(0, 9, (640, 560, 1))
card = Image.fromarray((np.asarray(card).astype(np.float32) + cn).clip(0, 255).astype(np.uint8))
d = ImageDraw.Draw(card)
ink = (52, 40, 30)
f1, f2 = ImageFont.truetype(MONOB, 26), ImageFont.truetype(MONO, 24)
lines = [("SECRETARIA DE SEGURANÇA PÚBLICA", f1), ("BAHIA", f1), ("", f2),
         ("PORTARIA DE RECOLHIMENTO", f1), ("", f2),
         ("Nome: Francisca Albina", f2), ("      dos Santos", f2), ("Vulgo: Chicão", f2),
         ("Motivo: desordens", f2), ("Ano: 1926", f2), ("", f2), ("Nome: Salomé", f2),
         ("Nome: Rosa Palmeirão", f2), ("Nome: Maria Doze Homens", f2)]
y = 40
for s, f in lines:
    d.text((36, y), s, font=f, fill=ink)
    y += 38
for yy in range(48 + 38 * 2, 600, 38):
    d.line([(36, yy + 30), (524, yy + 30)], fill=(170, 150, 118), width=1)
# red stamp
st = Image.new("RGBA", (330, 120), (0, 0, 0, 0))
sd = ImageDraw.Draw(st)
sd.rounded_rectangle([6, 6, 324, 114], 14, outline=(190, 20, 20, 235), width=8)
fs = ImageFont.truetype(BLACK, 72)
sd.text((165, 60), "PRESA", font=fs, fill=(190, 20, 20, 235), anchor="mm")
st = st.rotate(14, expand=True, resample=Image.BICUBIC)
card.paste(st, (240, 470), st)
mask = Image.new("L", card.size, 255).rotate(-4, expand=True, resample=Image.BICUBIC)
card = card.rotate(-4, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0))
shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 0.7))
cx, cy = 650, 50
bg.paste((0, 0, 0), (cx + 14, cy + 16), shadow.split()[3])
bg.paste(card, (cx, cy), mask)

# darken the card a little so the title pops
dim = Image.new("RGB", (W, H), (0, 0, 0))
bg = Image.blend(bg, dim, 0.18)

# Edu: original frame, cropped, faded into the background on its right edge
fr = frame().crop((0, 60, 720, 60 + 900))
fr = fr.resize((int(fr.width * H / fr.height), H), Image.LANCZOS)
fade = np.ones((H, fr.width), np.float32)
ramp = 140
fade[:, -ramp:] = np.linspace(1, 0, ramp)[None, :]
bg.paste(fr, (0, 0), Image.fromarray((fade * 255).astype(np.uint8)))

# title
d = ImageDraw.Draw(bg)
ft = ImageFont.truetype(BLACK, 190)
d.text((900, 300), "AS EVAS", font=ft, fill=(255, 204, 0), anchor="mm",
       stroke_width=12, stroke_fill=(0, 0, 0))
fb = ImageFont.truetype(BLACK, 64)
label = "1900–1935"
w = d.textlength(label, font=fb)
bx, by = 900 - w / 2 - 30, 430
d.rounded_rectangle([bx, by, bx + w + 60, by + 92], 16, fill=(200, 20, 20))
d.text((900, by + 46), label, font=fb, fill=(255, 255, 255), anchor="mm")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bg.save(OUT, quality=92)
print(OUT, os.path.getsize(OUT))
