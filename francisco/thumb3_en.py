"""3 thumbnails for the v3 cut. Edu's face: original frames from raw2/edit.mov, only cropped and scaled."""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw2", "edit.mov")
R = os.path.join(HERE, "..", "research", "francisco_congo_1824")
OUT = os.path.join(HERE, "out", "thumbs")
W, H = 1280, 720
BLACK = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"
YEL, RED = (255, 204, 0), (205, 25, 25)


def frame(t):
    b = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", str(t), "-i", SRC, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.frombuffer("RGB", (1280, 720), b, "raw", "RGB", 0, 1)


def paper_bg(seed=7):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (H // 4, W // 4))
    n = np.array(Image.fromarray(((n - n.min()) / np.ptp(n) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    return Image.fromarray(np.stack([58 + 30 * n, 40 + 22 * n, 24 + 14 * n], -1).clip(0, 255).astype(np.uint8))


def face(bg, t, box, x, h=720, fade=170):
    fr = frame(t).crop(box)
    fr = fr.resize((int(fr.width * h / fr.height), h), Image.LANCZOS)
    m = np.ones((h, fr.width), np.float32)
    m[:, -fade:] = np.linspace(1, 0, fade)[None, :]
    bg.paste(fr, (x, H - h), Image.fromarray((m * 255).astype(np.uint8)))


def doc_piece(bg, img, crop, scale, at, angle, ring=None):
    doc = Image.open(os.path.join(R, img)).convert("RGB").crop(crop)
    doc = doc.resize((int(doc.width * scale), int(doc.height * scale)), Image.LANCZOS)
    if ring:
        ImageDraw.Draw(doc).ellipse([v * scale for v in ring], outline=RED, width=7)
    mask = Image.new("L", doc.size, 255).rotate(angle, expand=True, resample=Image.BICUBIC)
    doc = doc.rotate(angle, expand=True, resample=Image.BICUBIC)
    bg.paste((0, 0, 0), (at[0] + 12, at[1] + 14), mask.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 0.7))
    bg.paste(doc, at, mask)


def text(dr, xy, s, size, fill=YEL, stroke=10):
    dr.text(xy, s, font=ImageFont.truetype(BLACK, size), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0))


def badge(dr, cx, cy, s, size=64, fill=RED):
    f = ImageFont.truetype(BLACK, size)
    w = dr.textlength(s, font=f) + 50
    dr.rounded_rectangle((cx - w / 2, cy - size * 0.65, cx + w / 2, cy + size * 0.65), 12, fill=fill)
    dr.text((cx, cy), s, font=f, fill=(255, 255, 255), anchor="mm")


os.makedirs(OUT, exist_ok=True)

# A: PRESO POR JOGAR + police line "jogando Capoeira" circled
bg = paper_bg()
doc_piece(bg, "2_parecer_intendente_indeferimento.jpg", (300, 1160, 1260, 1330), 0.78, (560, 470), -3,
          ring=(230, 56, 790, 172))
face(bg, 410, (380, 60, 900, 720), -10)
dr = ImageDraw.Draw(bg)
text(dr, (905, 120), "ARRESTED", 118); text(dr, (905, 248), "FOR PLAYING", 96)
badge(dr, 905, 372, "1824")
bg.save(os.path.join(OUT, "EN_A_arrested_for_playing.jpg"), quality=92)

# B: the owner's letter with his name circled + PARA EXEMPLO
bg = paper_bg(11)
doc_piece(bg, "1_pedido_de_soltura_Domingos_Jose_Fontes.jpg", (140, 655, 1080, 860), 0.66, (585, 430), 2,
          ring=(5, 55, 640, 165))
face(bg, 775, (380, 60, 900, 720), -10)
dr = ImageDraw.Draw(bg)
text(dr, (915, 105), "ARRESTED", 118); text(dr, (915, 232), "\u201cAS AN EXAMPLE\u201d", 70, fill=(255, 255, 255), stroke=8)
badge(dr, 915, 340, "FRANCISCO CONGO · 1824", size=40)
bg.save(os.path.join(OUT, "EN_B_as_an_example.jpg"), quality=92)

# C: Rugendas roda on the right, PRESO stamp
rug = Image.open(os.path.join(R, "5_Rugendas_Jogar_capoeira_1835.jpg")).convert("RGB").crop((300, 150, 1683, 1194))
rug = rug.resize((int(rug.width * H / rug.height), H), Image.LANCZOS)
bg = paper_bg(3)
bg.paste(rug, (W - rug.width, 0))
shade = np.zeros((H, W), np.float32); shade[:, :] = np.clip((640 - np.arange(W)) / 380, 0, 1)[None, :] * 0.85
bg = Image.composite(Image.new("RGB", (W, H), (25, 18, 10)), bg, Image.fromarray((shade * 255).astype(np.uint8)))
face(bg, 897, (380, 60, 900, 720), -10)
dr = ImageDraw.Draw(bg)
st = Image.new("RGBA", (560, 200), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
sd.rounded_rectangle((8, 8, 552, 192), 18, outline=RED + (255,), width=14)
sd.text((280, 100), "ARRESTED", font=ImageFont.truetype(BLACK, 82), fill=RED + (255,), anchor="mm")
st = st.rotate(12, expand=True, resample=Image.BICUBIC)
bg.paste(st, (650, 250), st)
text(dr, (930, 95), "CRIME: CAPOEIRA", 70)
badge(dr, 930, 620, "RIO DE JANEIRO, 1824", size=44)
bg.save(os.path.join(OUT, "EN_C_crime_capoeira.jpg"), quality=92)
print("ok")
