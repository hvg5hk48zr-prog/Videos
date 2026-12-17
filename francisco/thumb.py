"""YouTube thumbnail, Francisco Congo: python3 thumb.py -> out/francisco_thumb.jpg

Edu's face is a frame from his own recording, composited unedited; only the
background, the document crop and the text are drawn here.
"""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, T = os.path.join(HERE, "raw", "t1748.mp4"), 5.5
DOC = os.path.join(HERE, "..", "research", "francisco_congo_1824", "2_parecer_intendente_indeferimento.jpg")
OUT = os.path.join(HERE, "out", "francisco_thumb.jpg")
W, H = 1280, 720
BLACK = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"

b = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", str(T), "-i", SRC, "-frames:v", "1",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
frame = Image.frombuffer("RGB", (1920, 1080), b, "raw", "RGB", 0, 1)

rng = np.random.default_rng(7)
noise = rng.normal(0, 1, (H // 4, W // 4))
noise = np.array(Image.fromarray(((noise - noise.min()) / np.ptp(noise) * 255).astype(np.uint8))
                 .resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
bg = Image.fromarray(np.stack([58 + 30 * noise, 40 + 22 * noise, 24 + 14 * noise], -1).clip(0, 255).astype(np.uint8))

# the manuscript line "por serem encontrados jogando Capoeira", tilted, with a red circle
doc = Image.open(DOC).convert("RGB").crop((300, 1160, 1260, 1330))
doc = doc.resize((int(doc.width * 0.78), int(doc.height * 0.78)), Image.LANCZOS)
d = ImageDraw.Draw(doc)
sx = 0.78
d.ellipse(((560 - 300 - 30) * sx, (1238 - 1160 - 22) * sx, (1065 - 300 + 25) * sx, (1318 - 1160 + 14) * sx),
          outline=(215, 25, 25), width=7)
mask = Image.new("L", doc.size, 255).rotate(-3, expand=True, resample=Image.BICUBIC)
doc = doc.rotate(-3, expand=True, resample=Image.BICUBIC)
sh = Image.new("L", doc.size, 0)
sh.paste(mask.filter(ImageFilter.GaussianBlur(12)), (0, 0))
dx, dy = 560, 455
bg.paste((0, 0, 0), (dx + 12, dy + 14), sh.point(lambda v: v * 0.7))
bg.paste(doc, (dx, dy), mask)

# Edu, original frame, faded on the right edge
fr = frame.crop((300, 120, 1260, 1080)).resize((720, 720), Image.LANCZOS)
fade = np.ones((H, fr.width), np.float32)
fade[:, -170:] = np.linspace(1, 0, 170)[None, :]
bg.paste(fr, (-150, 0), Image.fromarray((fade * 255).astype(np.uint8)))

dr = ImageDraw.Draw(bg)
f = ImageFont.truetype(BLACK, 128)
for i, line in enumerate(["PRESO POR", "JOGAR"]):
    dr.text((900, 120 + i * 135), line, font=f, fill=(255, 204, 0), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
fb = ImageFont.truetype(BLACK, 64)
bw = dr.textlength("1824", font=fb) + 50
dr.rounded_rectangle((900 - bw / 2, 330, 900 + bw / 2, 412), 12, fill=(200, 25, 25))
dr.text((900, 371), "1824", font=fb, fill=(255, 255, 255), anchor="mm")
bg = bg.convert("RGB")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bg.save(OUT, quality=92)
print(OUT)
