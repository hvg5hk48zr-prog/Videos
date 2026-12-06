"""10 Years of Ungu Capoeira School: workshop with Prof. Diego & Instrutora De Ouro (90 s).

Video only. Same recipe as workshop.py: the soundtrack is the workshop's own sound
(IMG_5579 then IMG_5578), shots of those two clips play in sync with it, and every
other cut lands on an onset.

    python3 ungu10/workshop_diego.py RAW_DIR OUT.mp4
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

import highlights as hl
import workshop as ws

W, H = hl.W, hl.H
S = ws.S
BED = [("IMG_5579", 0.0, 72.5), ("IMG_5578", 48.0, 66.0)]
BED_START, _t = [], 0.0
for _c, _a, _b in BED:
    BED_START.append(_t)
    _t += (_b - _a) - ws.XF

SHOTS = [
    ("IMG_5585", 27.0, 3.0, 0.50, "hook"),
    ("IMG_5583", 9.0, 3.0, 0.50, "hook"),
    ("IMG_5567", 12.0, 2.8, 0.50, "LEARN"),
    ("IMG_5569", 3.0, 2.6, 0.50, "LEARN"),
    ("IMG_5570", 6.0, 2.6, 0.50, "LEARN"),
    ("IMG_5575", 12.0, 2.6, 0.50, "LEARN"),
    ("IMG_5569", 27.0, 2.6, 0.50, "LEARN"),
    ("IMG_5566", 12.0, 2.4, 0.50, "LEARN"),
    ("IMG_5570", 21.0, 2.6, 0.50, "LEARN"),
    ("IMG_5569", 57.0, 2.6, 0.50, "LEARN"),
    ("IMG_5579", S, 3.0, 0.50, "TRAIN"),
    ("IMG_5580", 24.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5586", 9.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5578", 18.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5583", 3.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5580", 42.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5585", 15.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5579", S, 2.8, 0.50, "TRAIN"),
    ("IMG_5580", 57.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5586", 18.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5578", 39.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5576", 6.0, 2.8, 0.50, "PLAY"),
    ("IMG_5581", 6.0, 2.6, 0.50, "PLAY"),
    ("IMG_5585", 30.0, 2.8, 0.50, "PLAY"),
    ("IMG_5582", 18.0, 2.6, 0.50, "PLAY"),
    ("IMG_5583", 15.0, 2.6, 0.50, "PLAY"),
    ("IMG_5576", 0.0, 2.6, 0.50, "PLAY"),
    ("IMG_5585", 39.0, 2.8, 0.50, "PLAY"),
    ("IMG_5578", S, 2.8, 0.50, "PLAY"),
    ("IMG_5582", 21.0, 2.6, 0.50, "PLAY"),
    ("IMG_5578", S, 6.0, 0.50, "end"),
]
NAME1, NAME2 = "PROF. DIEGO", "& INSTRUTORA DE OURO"


def hook_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 520, W, 1300], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 580), "UNGU CAPOEIRA SCHOOL", hl.font(66), hl.WHITE)
    hl.shadow(d, (W / 2, 660), "10 YEARS", hl.font(170), hl.WHITE)
    d.rectangle([W / 2 - 330, 870, W / 2 + 330, 884], fill=hl.RED)
    hl.shadow(d, (W / 2, 915), "WORKSHOP WITH", hl.font(72), hl.YELLOW)
    hl.shadow(d, (W / 2, 1000), NAME1, ws.fit_size(d, NAME1, 130), hl.YELLOW)
    hl.shadow(d, (W / 2, 1145), NAME2, ws.fit_size(d, NAME2, 90), hl.YELLOW)
    layer.save(path)


def end_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 600, W, 1300], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 650), "OBRIGADO,", hl.font(120), hl.WHITE)
    hl.shadow(d, (W / 2, 790), NAME1, ws.fit_size(d, NAME1, 110), hl.YELLOW)
    hl.shadow(d, (W / 2, 910), NAME2 + "!", ws.fit_size(d, NAME2 + "!", 80), hl.YELLOW)
    d.rectangle([W / 2 - 300, 1030, W / 2 + 300, 1044], fill=hl.RED)
    hl.shadow(d, (W / 2, 1075), "10 YEARS OF UNGU CAPOEIRA", hl.font(56), hl.WHITE)
    hl.shadow(d, (W / 2, 1160), "AXÉ", hl.font(100), hl.RED)
    layer.save(path)


def make_bed(raw, out_wav, tmp):
    """Join the bed parts, each brought to the same loudness first."""
    parts = []
    for k, (clip, a, b) in enumerate(BED):
        p = os.path.join(tmp, f"bed{k}.wav")
        hl.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
                "-i", os.path.join(raw, clip + ".MOV"), "-vn", "-ac", "2", "-ar", "48000",
                "-af", "loudnorm=I=-18:TP=-2", p])
        parts.append(p)
    hl.run(["ffmpeg", "-loglevel", "error", "-y", "-i", parts[0], "-i", parts[1], "-filter_complex",
            f"[0][1]acrossfade=d={ws.XF}:c1=tri:c2=tri,aresample=48000,"
            f"atrim=0:{ws.TOTAL},afade=t=in:d=0.3,afade=t=out:st={ws.TOTAL - 2.5}:d=2.5", out_wav])


# reuse workshop.main with this reel's shots, soundtrack and titles
ws.BED, ws.BED_START, ws.SHOTS = BED, BED_START, SHOTS
ws.hook_png, ws.end_png, ws.make_bed = hook_png, end_png, make_bed

if __name__ == "__main__":
    ws.main(*sys.argv[1:3])
