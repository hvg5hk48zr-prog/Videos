"""10 Years of Ungu Capoeira School: the kids having fun (60 s), from the kids' workshop.

Video only, kids first. The soundtrack is Instrutora De Ouro teaching the moves and the
kids answering (IMG_5637 then IMG_5638, cleaned up); shots of those clips play in sync,
mixed with the kids training and playing.

    python3 ungu10/kids_fun.py RAW_DIR OUT.mp4
"""
import os
import sys

from PIL import Image

import highlights as hl
import kids_workshop as kw
import workshop as ws
from kids_workshop import GREEN, bold, sticker

W, H = hl.W, hl.H
S = ws.S
TOTAL = 60.0
BED = [("IMG_5637", 0.0, 35.0), ("IMG_5638", 0.0, 25.9)]
BED_START, _t = [], 0.0
for _c, _a, _b in BED:
    BED_START.append(_t)
    _t += (_b - _a) - ws.XF

SHOTS = [
    ("IMG_5636", 33.0, 2.2, 0.50, "hook"),
    ("IMG_5648", 46.0, 2.2, 0.45, "hook"),
    ("IMG_5637", S, 2.6, 0.50, "LEARN"),
    ("IMG_5640", 3.0, 2.2, 0.50, "LEARN"),
    ("IMG_5637", S, 2.6, 0.50, "LEARN"),
    ("IMG_5634", 9.0, 2.2, 0.50, "LEARN"),
    ("IMG_5637", S, 2.6, 0.50, "LEARN"),
    ("IMG_5639", 24.0, 2.2, 0.50, "LEARN"),
    ("IMG_5635", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5630", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5637", S, 2.6, 0.50, "TRAIN"),
    ("IMG_5641", 33.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5631", 24.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5642", 3.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5636", 60.0, 2.2, 0.50, "TRAIN"),
    ("IMG_5649", 12.0, 2.2, 0.50, "PLAY"),
    ("IMG_5638", S, 2.6, 0.50, "PLAY"),
    ("IMG_5650", 9.0, 2.2, 0.50, "PLAY"),
    ("IMG_5638", S, 2.6, 0.50, "PLAY"),
    ("IMG_5651", 15.0, 2.2, 0.50, "PLAY"),
    ("IMG_5652", 6.0, 2.2, 0.50, "PLAY"),
    ("IMG_5648", 48.0, 2.2, 0.50, "PLAY"),
    ("IMG_5638", S, 2.4, 0.50, "PLAY"),
    ("IMG_5651", 36.0, 2.2, 0.50, "PLAY"),
    ("IMG_5648", 60.0, 4.5, 0.55, "end"),
]
CAPTIONS = {"LEARN": ("LISTEN UP!", hl.YELLOW, hl.BLACK, -5),
            "TRAIN": ("GINGA TIME!", GREEN, hl.WHITE, 4),
            "PLAY": ("PURE FUN!", hl.RED, hl.WHITE, -4)}


def caption_png(section, path):
    text, bg, fg, angle = CAPTIONS[section]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sticker(layer, (W / 2, 360), text, 110, bg, fg, angle)
    layer.save(path)


def hook_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sticker(layer, (W / 2, 600), "UNGU CAPOEIRA KIDS", 70, hl.RED, hl.WHITE, -4)
    bold(layer, (W / 2, 790), "10 YEARS!", 190, hl.YELLOW)
    sticker(layer, (W / 2, 980), "LITTLE CAPOEIRISTAS", 72, GREEN, hl.WHITE, 3)
    bold(layer, (W / 2, 1120), "IN ACTION!", 130, hl.WHITE)
    layer.save(path)


def end_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bold(layer, (W / 2, 640), "OBRIGADO,", 120, hl.WHITE)
    bold(layer, (W / 2, 780), "INSTRUTORA DE OURO", 110, hl.YELLOW)
    bold(layer, (W / 2, 900), "& PROF. DIEGO!", 100, hl.YELLOW)
    sticker(layer, (W / 2, 1060), "UNGU KIDS ROCK!", 76, hl.RED, hl.WHITE, -3)
    sticker(layer, (W / 2, 1220), "AXÉ!", 110, GREEN, hl.YELLOW, 5)
    layer.save(path)


def make_bed(raw, out_wav, tmp):
    """Join the two teaching clips, levelled, then clean up the hall sound."""
    parts = []
    for k, (clip, a, b) in enumerate(BED):
        p = os.path.join(tmp, f"bed{k}.wav")
        hl.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
                "-i", os.path.join(raw, clip + ".MOV"), "-vn", "-ac", "2", "-ar", "48000",
                "-af", "loudnorm=I=-18:TP=-2", p])
        parts.append(p)
    hl.run(["ffmpeg", "-loglevel", "error", "-y", "-i", parts[0], "-i", parts[1], "-filter_complex",
            f"[0][1]acrossfade=d={ws.XF}:c1=tri:c2=tri,aresample=48000,{kw.CLEAN},"
            f"atrim=0:{TOTAL},afade=t=in:d=0.3,afade=t=out:st={TOTAL - 2.5}:d=2.5", out_wav])


ws.TOTAL = hl.TOTAL = TOTAL
ws.BED, ws.BED_START, ws.SHOTS = BED, BED_START, SHOTS
ws.hook_png, ws.end_png, ws.make_bed = hook_png, end_png, make_bed
hl.caption_png = caption_png

if __name__ == "__main__":
    ws.main(*sys.argv[1:3])
