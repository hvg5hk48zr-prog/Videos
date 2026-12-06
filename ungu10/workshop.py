"""10 Years of Ungu Capoeira School: workshop with Prof. Jesito (about 88 s).

Video only from the six workshop clips. The soundtrack is the singing from the
workshop roda, start to finish: IMG_5587, then IMG_5538 and IMG_5562. The last two
clips are also shown, in sync with their own sound, for the PLAY section.
Cuts before that land on the beat.

    python3 ungu10/workshop.py RAW_DIR OUT.mp4
"""
import os
import sys
import tempfile

import highlights as hl
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = hl.W, hl.H, hl.FPS
XF = 0.3                     # crossfade between the bed's parts
BED = [("IMG_5587", 0.0, 54.10), ("IMG_5538", 0.0, 22.23), ("IMG_5562", 0.0, 12.50)]

# where each bed part starts in the reel
STARTS = []
_t = 0.0
for _c, _a, _b in BED:
    STARTS.append(_t)
    _t += (_b - _a) - XF
TOTAL = round(_t + XF - 0.1, 2)
hl.TOTAL = TOTAL
SYNC_FROM = STARTS[1]        # PLAY section: in-sync roda footage from here

# (clip, source start, planned duration, crop centre, section) before SYNC_FROM
SHOTS = [
    ("IMG_5524", 21.0, 3.0, 0.50, "hook"),
    ("IMG_5525", 3.0, 3.0, 0.50, "hook"),
    ("IMG_5552", 0.0, 2.8, 0.45, "LEARN"),
    ("IMG_5525", 9.0, 2.8, 0.50, "LEARN"),
    ("IMG_5525", 18.0, 2.6, 0.50, "LEARN"),
    ("IMG_5525", 30.0, 2.6, 0.45, "LEARN"),
    ("IMG_5552", 4.0, 2.4, 0.50, "LEARN"),
    ("IMG_5524", 9.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5524", 40.5, 2.6, 0.40, "TRAIN"),
    ("IMG_5552", 9.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5558", 2.0, 2.8, 0.50, "TRAIN"),
    ("IMG_5524", 57.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5525", 42.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5524", 73.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5552", 13.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5524", 63.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5524", 45.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5558", 6.5, 2.4, 0.50, "TRAIN"),
    ("IMG_5524", 78.0, 2.6, 0.50, "TRAIN"),
]
# in-sync tail: (clip, reel start, reel end); source time = reel time - reel start
SYNC = [("IMG_5538", STARTS[1], STARTS[2]), ("IMG_5562", STARTS[2], TOTAL)]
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
    run = hl.run
    parts = []
    for k, (clip, a, b) in enumerate(BED):
        p = os.path.join(tmp, f"bed{k}.wav")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
             "-i", os.path.join(raw, clip + ".MOV"), "-vn", "-ac", "2", "-ar", "48000", p])
        parts.append(p)
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", parts[0], "-i", parts[1], "-i", parts[2],
         "-filter_complex",
         f"[0][1]acrossfade=d={XF}:c1=tri:c2=tri[a];[a][2]acrossfade=d={XF}:c1=tri:c2=tri,"
         f"atrim=0:{TOTAL},afade=t=in:d=0.3,afade=t=out:st={TOTAL - 2.5}:d=2.5", out_wav])


def main(raw, out):
    run = hl.run
    tmp = tempfile.mkdtemp(prefix="ungu10ws_")
    bed = os.path.join(tmp, "bed.wav")
    make_bed(raw, bed, tmp)

    # beat-snapped cuts for the shots before the in-sync tail
    hl.TOTAL = SYNC_FROM
    planned = [s[2] for s in SHOTS]
    cuts = hl.snap_cuts([d * SYNC_FROM / sum(planned) for d in planned], bed)
    hl.TOTAL = TOTAL

    segs = []
    for k, shot in enumerate(SHOTS):
        dur = cuts[k + 1] - cuts[k]
        p = os.path.join(tmp, f"seg{k:02d}.mp4")
        hl.render_segment(raw, None, shot, dur, p)
        segs.append(p)
        print(f"{cuts[k]:6.2f}  {dur:4.2f}s  {shot[0]} @{shot[1]}  {shot[4]}")
    for j, (clip, a, b) in enumerate(SYNC):
        p = os.path.join(tmp, f"sync{j}.mp4")
        hl.render_segment(raw, None, (clip, 0.0, 0, 0.5, "PLAY"), b - a, p)
        segs.append(p)
        print(f"{a:6.2f}  {b - a:4.2f}s  {clip} @0 (in sync)  PLAY")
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
        if s[4] in ("LEARN", "TRAIN") and s[4] not in seen:
            seen.add(s[4])
            png = os.path.join(tmp, s[4] + ".png")
            hl.caption_png(s[4], png)
            overlays.append((png, cuts[k] + 0.1, cuts[k] + 2.8))
    play = os.path.join(tmp, "PLAY.png")
    hl.caption_png("PLAY", play)
    overlays.append((play, SYNC_FROM + 0.1, SYNC_FROM + 3.0))
    end = os.path.join(tmp, "end.png")
    end_png(end)
    overlays.append((end, TOTAL - 6.0, TOTAL))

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
