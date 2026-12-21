"""Instagram Reel cover 1080x1920 from thumbnail A. Key content inside the 1080x1350 grid crop (y 285-1635)."""
import os, sys, importlib.util
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
spec = importlib.util.spec_from_file_location("t", os.path.join(os.path.dirname(os.path.abspath(__file__)), "thumb3.py"))
# reuse helpers without re-running thumb3's main body
src = open(spec.origin).read().split("os.makedirs(OUT")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
W, H = 1080, 1920
RED, YEL = ns["RED"], ns["YEL"]
rng = np.random.default_rng(7)
n = rng.normal(0, 1, (H // 4, W // 4))
n = np.array(Image.fromarray(((n - n.min()) / np.ptp(n) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
bg = Image.fromarray(np.stack([58 + 30 * n, 40 + 22 * n, 24 + 14 * n], -1).clip(0, 255).astype(np.uint8))

# Edu: original frame, cropped and scaled only; top edge fades into the paper
fr = ns["frame"](410).crop((340, 248, 840, 720))
fr = fr.resize((W, int(fr.height * W / fr.width)), Image.LANCZOS)
y0 = H - fr.height
m = np.ones((fr.height, W), np.float32); m[:110, :] = np.linspace(0, 1, 110)[:, None]
fr = fr.crop((0, 0, W, H - y0)); m = m[: H - y0]
bg.paste(fr, (0, y0), Image.fromarray((m * 255).astype(np.uint8)))

dr = ImageDraw.Draw(bg)
f = ImageFont.truetype(ns["BLACK"], 168)
for i, s in enumerate(["PRESO POR", "JOGAR"]):
    dr.text((W / 2, 398 + i * 172), s, font=f, fill=YEL, anchor="mm", stroke_width=12, stroke_fill=(0, 0, 0))
fb = ImageFont.truetype(ns["BLACK"], 80)
bw = dr.textlength("1824", font=fb) + 60
dr.rounded_rectangle((W / 2 - bw / 2, 662, W / 2 + bw / 2, 768), 14, fill=RED)
dr.text((W / 2, 715), "1824", font=fb, fill=(255, 255, 255), anchor="mm")

# police line "jogando Capoeira", circled, across the lower part of the grid crop
doc = Image.open(os.path.join(ns["R"], "2_parecer_intendente_indeferimento.jpg")).convert("RGB").crop((300, 1160, 1260, 1330))
sc = 1.02
doc = doc.resize((int(doc.width * sc), int(doc.height * sc)), Image.LANCZOS)
ImageDraw.Draw(doc).ellipse([v * sc for v in (230, 56, 790, 172)], outline=RED, width=9)
mask = Image.new("L", doc.size, 255).rotate(-4, expand=True, resample=Image.BICUBIC)
doc = doc.rotate(-4, expand=True, resample=Image.BICUBIC)
at = ((W - doc.width) // 2 + 10, 785)
bg.paste((0, 0, 0), (at[0] + 14, at[1] + 16), mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 0.7))
bg.paste(doc, at, mask)
out = os.path.join(ns["OUT"], "reel_cover_preso_por_jogar.jpg")
bg.save(out, quality=93); print(out)
