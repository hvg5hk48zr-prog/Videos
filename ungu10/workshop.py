"""10 Years of Ungu Capoeira School: workshop with Prof. Jesito (90 s).

Video only, from the workshop clips. The soundtrack is Prof. Jesito's singing in the
opening circle (IMG_5521) from start to finish; shots of that clip play in sync with it,
and every other cut lands on the beat.

    python3 ungu10/workshop.py RAW_DIR OUT.mp4
"""
import os
import sys
import tempfile

import highlights as hl
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = hl.W, hl.H, hl.FPS
BED_CLIP, BED_FROM = "IMG_5521", 18.0   # Prof. Jesito's singing in the opening circle
TOTAL = 90.0
hl.TOTAL = TOTAL
S = "sync"   # a shot of the bed clip itself, played in sync with the soundtrack

# (clip, source start or S, planned duration, crop centre, section)
SHOTS = [
    ("IMG_5534", 14.0, 3.0, 0.50, "hook"),
    ("IMG_5537", 17.0, 3.0, 0.50, "hook"),
    ("IMG_5534", 2.0, 2.8, 0.50, "LEARN"),
    ("IMG_5537", 5.0, 2.8, 0.55, "LEARN"),
    ("IMG_5534", 26.0, 2.6, 0.50, "LEARN"),
    ("IMG_5525", 9.0, 2.6, 0.50, "LEARN"),
    ("IMG_5537", 30.0, 2.6, 0.45, "LEARN"),
    ("IMG_5534", 41.0, 2.6, 0.45, "LEARN"),
    ("IMG_5552", 0.0, 2.4, 0.45, "LEARN"),
    ("IMG_5537", 54.0, 2.6, 0.50, "LEARN"),
    ("IMG_5532", 3.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5524", 21.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5557", 6.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5526", 3.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5554", 6.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5524", 40.5, 2.4, 0.40, "TRAIN"),
    ("IMG_5523", 6.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5557", 21.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5540", 5.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5554", 15.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5527", 2.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5524", 73.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5521", S, 3.0, 0.50, "PLAY"),
    ("IMG_5561", 0.0, 2.8, 0.50, "PLAY"),
    ("IMG_5538", 0.0, 2.8, 0.50, "PLAY"),
    ("IMG_5549", 9.0, 2.6, 0.50, "PLAY"),
    ("IMG_5561", 21.0, 2.8, 0.50, "PLAY"),
    ("IMG_5521", S, 2.8, 0.50, "PLAY"),
    ("IMG_5562", 0.0, 2.6, 0.50, "PLAY"),
    ("IMG_5560", 3.0, 2.6, 0.50, "PLAY"),
    ("IMG_5538", 9.0, 2.8, 0.50, "PLAY"),
    ("IMG_5561", 12.0, 2.6, 0.50, "PLAY"),
    ("IMG_5521", S, 6.0, 0.50, "end"),
]
NAME = "PROF. JESITO"


def fit_size(d, text, size, maxw=960):
    while d.textlength(text, font=hl.font(size)) > maxw:
        size -= 4
    return hl.font(size)


def hook_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 520, W, 1330], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 580), "UNGU CAPOEIRA SCHOOL", hl.font(66), hl.WHITE)
    hl.shadow(d, (W / 2, 660), "10 YEARS", hl.font(170), hl.WHITE)
    d.rectangle([W / 2 - 330, 870, W / 2 + 330, 884], fill=hl.RED)
    hl.shadow(d, (W / 2, 920), "WORKSHOP WITH", hl.font(80), hl.YELLOW)
    hl.shadow(d, (W / 2, 1020), NAME, fit_size(d, NAME, 150), hl.YELLOW)
    layer.save(path)


def end_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 600, W, 1250], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 660), "OBRIGADO,", hl.font(120), hl.WHITE)
    hl.shadow(d, (W / 2, 800), NAME + "!", fit_size(d, NAME + "!", 120), hl.YELLOW)
    d.rectangle([W / 2 - 300, 960, W / 2 + 300, 974], fill=hl.RED)
    hl.shadow(d, (W / 2, 1010), "10 YEARS OF UNGU CAPOEIRA", hl.font(56), hl.WHITE)
    hl.shadow(d, (W / 2, 1100), "AXÉ", hl.font(100), hl.RED)
    layer.save(path)


def make_bed(raw, out_wav, tmp):
    hl.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(BED_FROM), "-t", str(TOTAL),
            "-i", os.path.join(raw, BED_CLIP + ".MOV"), "-vn", "-ac", "2", "-ar", "48000",
            "-af", f"afade=t=in:d=0.3,afade=t=out:st={TOTAL - 2.5}:d=2.5", out_wav])


def main(raw, out):
    run = hl.run
    tmp = tempfile.mkdtemp(prefix="ungu10ws_")
    bed = os.path.join(tmp, "bed.wav")
    make_bed(raw, bed, tmp)

    planned = [x[2] for x in SHOTS]
    cuts = hl.snap_cuts([d * TOTAL / sum(planned) for d in planned], bed)

    segs = []
    for k, shot in enumerate(SHOTS):
        dur = cuts[k + 1] - cuts[k]
        if shot[1] == S:
            shot = (shot[0], BED_FROM + cuts[k], shot[2], shot[3], shot[4])
        p = os.path.join(tmp, f"seg{k:02d}.mp4")
        hl.render_segment(raw, None, shot, dur, p)
        segs.append(p)
        print(f"{cuts[k]:6.2f}  {dur:4.2f}s  {shot[0]} @{shot[1]:.2f}  {shot[4]}")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    body = os.path.join(tmp, "body.mp4")
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])

    overlays = []
    hook = os.path.join(tmp, "hook.png")
    hook_png(hook)
    first = next(i for i, s in enumerate(SHOTS) if s[4] != "hook")
    overlays.append((hook, 0.25, cuts[first] - 0.05))
    seen = set()
    for k, s in enumerate(SHOTS):
        if s[4] in ("LEARN", "TRAIN", "PLAY") and s[4] not in seen:
            seen.add(s[4])
            png = os.path.join(tmp, s[4] + ".png")
            hl.caption_png(s[4], png)
            overlays.append((png, cuts[k] + 0.1, cuts[k] + 2.8))
    end = os.path.join(tmp, "end.png")
    end_png(end)
    overlays.append((end, cuts[len(SHOTS) - 1] + 0.3, TOTAL))

    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", body, "-i", bed]
    for p, _, _ in overlays:
        cmd += ["-loop", "1", "-t", str(TOTAL), "-i", p]
    fc, last = [], "0:v"
    for j, (p, a, b) in enumerate(overlays):
        fc.append(f"[{j + 2}:v]format=rgba,fade=t=in:st={a}:d=0.3:alpha=1,"
                  f"fade=t=out:st={b - 0.3}:d=0.3:alpha=1[o{j}]")
        fc.append(f"[{last}][o{j}]overlay=0:0:enable='between(t,{a},{b})'[v{j}]")
        last = f"v{j}"
    fc.append(f"[{last}]fade=t=out:st={TOTAL - 1.0}:d=1.0[vout]")
    fc.append("[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", out]
    run(cmd)
    print("wrote", out, "duration", TOTAL)


if __name__ == "__main__":
    main(*sys.argv[1:3])
