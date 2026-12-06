"""9:16 cover for a workshop reel, from one video frame.

    python3 ungu10/cover_workshop.py FRAME.png OUT.jpg "PROF. JESITO" [crop-centre 0..1] [bottom|top]

A "|" in the name splits it into two lines. Layout "top" puts all the text in the top
half, for frames where the action fills the lower half.

Text stays inside the centre 3:4 area, so it also reads in the Instagram grid.
"""
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import highlights as hl

W, H = hl.W, hl.H


def fit(d, text, size, maxw):
    while d.textlength(text, font=hl.font(size)) > maxw:
        size -= 4
    return hl.font(size)


def main(frame, out, name, cx=0.5, layout="bottom"):
    img = Image.open(frame).convert("RGB")
    iw, ih = img.size
    cw = ih * W / H
    x = min(max(float(cx) * iw - cw / 2, 0), iw - cw)
    img = img.resize((W, H), Image.LANCZOS, box=(x, 0, x + cw, ih))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.12)).enhance(1.06)

    # darken top and bottom for the text
    shade = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(shade)
    for y in range(H):
        if layout == "top":
            top, bot = max(0, 1 - y / 1150), 0
        else:
            top = max(0, 1 - y / 760)
            bot = max(0, (y - 1150) / 770)
        d.line([(0, y), (W, y)], fill=int(235 * max(top, bot) ** 1.3))
    img = Image.composite(Image.new("RGB", (W, H), hl.BLACK), img, shade)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 300), "UNGU CAPOEIRA SCHOOL", hl.font(58), hl.WHITE)
    hl.shadow(d, (W / 2, 375), "10 YEARS", hl.font(190), hl.WHITE)
    d.rectangle([W / 2 - 320, 600, W / 2 + 320, 614], fill=hl.RED)
    lines = name.split("|")
    y = 640 if layout == "top" else (1330 if len(lines) == 1 else 1300)
    hl.shadow(d, (W / 2, y), "WORKSHOP WITH", hl.font(78), hl.YELLOW)
    y += 95
    for k, line in enumerate(lines):
        f = fit(d, line, (160 if len(lines) == 1 else 140) if k == 0 else 95, 980)
        hl.shadow(d, (W / 2, y), line, f, hl.YELLOW)
        y += f.size + 25
    img = Image.alpha_composite(img.convert("RGBA"), layer)
    img.convert("RGB").save(out, quality=94)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
