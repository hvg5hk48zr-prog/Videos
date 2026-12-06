"""10 Years of Ungu Capoeira School: kids' workshop with Instrutora De Ouro & Prof. Diego (75 s).

Playful version: video only, tilted sticker titles. The soundtrack is one continuous
song from the kids' singing game (IMG_5648); shots of that clip play in sync with it,
mixed with De Ouro teaching the songs, the kids training and the game itself.

    python3 ungu10/kids_workshop.py RAW_DIR OUT.mp4
"""
import sys

from PIL import Image, ImageDraw, ImageFilter

import highlights as hl
import workshop as ws

W, H = hl.W, hl.H
S = ws.S
GREEN = (0, 156, 59)
TOTAL = 75.0
BED = [("IMG_5648", 5.0, 5.0 + TOTAL + 0.5)]
BED_START = [0.0]

SHOTS = [
    ("IMG_5617", 5.0, 2.8, 0.50, "hook"),
    ("IMG_5648", S, 2.6, 0.50, "hook"),
    ("IMG_5621", 14.0, 2.4, 0.40, "LEARN"),
    ("IMG_5617", 11.0, 2.4, 0.50, "LEARN"),
    ("IMG_5646", 12.0, 2.4, 0.50, "LEARN"),
    ("IMG_5645", 44.0, 2.4, 0.50, "LEARN"),
    ("IMG_5622", 9.0, 2.4, 0.50, "LEARN"),
    ("IMG_5648", S, 2.6, 0.50, "LEARN"),
    ("IMG_5621", 24.0, 2.4, 0.50, "LEARN"),
    ("IMG_5633", 3.0, 2.4, 0.50, "LEARN"),
    ("IMG_5641", 20.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5630", 30.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5640", 0.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5636", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5635", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5637", 6.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5642", 6.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5631", 12.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5638", 6.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5639", 27.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5641", 51.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5641", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5648", S, 2.6, 0.50, "PLAY"),
    ("IMG_5651", 3.0, 2.4, 0.50, "PLAY"),
    ("IMG_5649", 12.0, 2.4, 0.50, "PLAY"),
    ("IMG_5650", 9.0, 2.4, 0.50, "PLAY"),
    ("IMG_5648", S, 2.6, 0.50, "PLAY"),
    ("IMG_5651", 54.0, 2.4, 0.50, "PLAY"),
    ("IMG_5652", 9.0, 2.4, 0.50, "PLAY"),
    ("IMG_5649", 3.0, 2.4, 0.50, "PLAY"),
    ("IMG_5648", S, 5.0, 0.50, "end"),
]
CAPTIONS = {"LEARN": ("SING IT!", hl.YELLOW, hl.BLACK, -5),
            "TRAIN": ("MOVE IT!", GREEN, hl.WHITE, 4),
            "PLAY": ("PLAY IT!", hl.RED, hl.WHITE, -4)}


def fit(text, size, maxw):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while d.textlength(text, font=hl.font(size)) > maxw:
        size -= 4
    return hl.font(size)


def sticker(layer, center, text, size, bg, fg, angle, maxw=900):
    """A tilted rounded label with a soft shadow, pasted onto layer."""
    f = fit(text, size, maxw)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = d.textlength(text, font=f)
    pad = int(f.size * 0.35)
    im = Image.new("RGBA", (int(tw + 2 * pad + 40), int(f.size * 1.5 + 40)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    box = [20, 20, im.width - 20, im.height - 20]
    dd.rounded_rectangle(box, radius=int(f.size * 0.3), fill=bg + (255,), outline=hl.WHITE, width=6)
    dd.text((im.width / 2, im.height / 2), text, font=f, fill=fg, anchor="mm")
    im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda a: a * 0.55))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    x, y = int(center[0] - im.width / 2), int(center[1] - im.height / 2)
    layer.alpha_composite(sh, (x + 8, y + 14))
    layer.alpha_composite(im, (x, y))


def bold(layer, center, text, size, fill, maxw=980):
    """Big text with a thick black outline."""
    d = ImageDraw.Draw(layer)
    f = fit(text, size, maxw)
    d.text(center, text, font=f, fill=fill, anchor="mm", stroke_width=max(6, f.size // 12),
           stroke_fill=hl.BLACK)


def caption_png(section, path):
    text, bg, fg, angle = CAPTIONS[section]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sticker(layer, (W / 2, 360), text, 110, bg, fg, angle)
    layer.save(path)


def hook_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sticker(layer, (W / 2, 560), "UNGU CAPOEIRA KIDS", 70, hl.RED, hl.WHITE, -4)
    bold(layer, (W / 2, 740), "10 YEARS!", 190, hl.YELLOW)
    sticker(layer, (W / 2, 920), "SONGS & GAMES WITH", 58, GREEN, hl.WHITE, 3)
    bold(layer, (W / 2, 1060), "INSTRUTORA DE OURO", 110, hl.YELLOW)
    bold(layer, (W / 2, 1180), "& PROF. DIEGO", 96, hl.WHITE)
    layer.save(path)


def end_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bold(layer, (W / 2, 640), "MUITO OBRIGADO,", 110, hl.WHITE)
    bold(layer, (W / 2, 780), "INSTRUTORA DE OURO", 110, hl.YELLOW)
    bold(layer, (W / 2, 900), "& PROF. DIEGO!", 100, hl.YELLOW)
    sticker(layer, (W / 2, 1060), "10 YEARS OF LITTLE CAPOEIRISTAS", 54, hl.RED, hl.WHITE, -3)
    sticker(layer, (W / 2, 1220), "AXÉ!", 110, GREEN, hl.YELLOW, 5)
    layer.save(path)


# clean-up for a phone recording in a big hall: cut rumble and boom, take down the
# steady hiss/hum, lift the voices, and even out loud and quiet moments
CLEAN = ("highpass=f=120,lowpass=f=12000,"
         "afftdn=nr=10:nf=-30,"
         "equalizer=f=250:t=q:w=1.2:g=-4,"
         "equalizer=f=700:t=q:w=1.0:g=-3,"
         "equalizer=f=3000:t=q:w=1.0:g=4,"
         "acompressor=threshold=-18dB:ratio=2:attack=20:release=250:makeup=2")


def make_bed(raw, out_wav, tmp):
    clip, a, b = BED[0]
    hl.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
            "-i", f"{raw}/{clip}.MOV", "-vn", "-ac", "2", "-ar", "48000", "-af",
            f"atrim=0:{TOTAL},{CLEAN},afade=t=in:d=0.3,afade=t=out:st={TOTAL - 2.5}:d=2.5", out_wav])


ws.TOTAL = hl.TOTAL = TOTAL
ws.BED, ws.BED_START, ws.SHOTS = BED, BED_START, SHOTS
ws.hook_png, ws.end_png, ws.make_bed = hook_png, end_png, make_bed
hl.caption_png = caption_png

if __name__ == "__main__":
    ws.main(*sys.argv[1:3])
