"""Playful 9:16 cover for the kids' workshop reel, in the reel's sticker style.

    python3 ungu10/cover_kids.py FRAME.png OUT.jpg [crop-centre 0..1]

Text stays inside the centre 3:4 area, so it also reads in the Instagram grid.
"""
import sys

from PIL import Image, ImageDraw, ImageEnhance

import highlights as hl
from kids_workshop import GREEN, bold, sticker

W, H = hl.W, hl.H


def main(frame, out, cx=0.5):
    img = Image.open(frame).convert("RGB")
    iw, ih = img.size
    cw = ih * W / H
    x = min(max(float(cx) * iw - cw / 2, 0), iw - cw)
    img = img.resize((W, H), Image.LANCZOS, box=(x, 0, x + cw, ih))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.15)).enhance(1.05)

    shade = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(shade)
    for y in range(H):
        top = max(0, 1 - y / 620)
        bot = max(0, (y - 1150) / 770)
        d.line([(0, y), (W, y)], fill=int(200 * max(top, bot) ** 1.4))
    img = Image.composite(Image.new("RGB", (W, H), hl.BLACK), img, shade).convert("RGBA")

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sticker(layer, (W / 2, 300), "UNGU CAPOEIRA KIDS", 66, hl.RED, hl.WHITE, -4)
    bold(layer, (W / 2, 460), "10 YEARS!", 180, hl.YELLOW)
    sticker(layer, (W / 2, 1290), "SONGS & GAMES WITH", 58, GREEN, hl.WHITE, 3)
    bold(layer, (W / 2, 1425), "INSTRUTORA DE OURO", 110, hl.YELLOW)
    bold(layer, (W / 2, 1550), "& PROF. DIEGO", 96, hl.WHITE)
    Image.alpha_composite(img, layer).convert("RGB").save(out, quality=94)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
