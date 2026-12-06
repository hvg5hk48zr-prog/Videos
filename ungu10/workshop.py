"""10 Years of Ungu Capoeira School: 90 s reel of the workshop with Prof. Gesito.

Same look as highlights.py: vertical 1080x1920, cuts snapped to the beat of the
roda's own music (IMG_5587, then IMG_5697); picture only from the workshop clips.

    python3 ungu10/workshop.py RAW_DIR PHOTO_DIR OUT.mp4

PHOTO_DIR holds the workshop photos as <number>.jpg (numbers from the event album index).
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter

import highlights as hl

hl.TOTAL = 90.0
hl.BED = [("IMG_5587", 0.0, 53.5), ("IMG_5697", 30.0, 68.7)]
W, H, FPS = hl.W, hl.H, hl.FPS

P = "photo:"
SHOTS = [
    # hook
    ("IMG_5524", 21.0, 3.0, 0.50, "hook"),
    ("IMG_5525", 3.0, 3.0, 0.50, "hook"),
    # learn: Prof. Gesito teaching
    ("IMG_5552", 0.0, 2.8, 0.45, "LEARN"),
    (P + "45", 0, 2.2, 0.35, "LEARN"),
    ("IMG_5525", 9.0, 2.8, 0.50, "LEARN"),
    (P + "123", 0, 2.2, 0.60, "LEARN"),
    ("IMG_5525", 18.0, 2.6, 0.50, "LEARN"),
    (P + "156", 0, 2.2, 0.45, "LEARN"),
    ("IMG_5525", 30.0, 2.6, 0.45, "LEARN"),
    (P + "114", 0, 2.0, 0.50, "LEARN"),
    # train
    ("IMG_5524", 9.0, 2.6, 0.50, "TRAIN"),
    (P + "12", 0, 2.0, 0.55, "TRAIN"),
    ("IMG_5524", 40.5, 2.6, 0.40, "TRAIN"),
    ("IMG_5552", 9.0, 2.4, 0.50, "TRAIN"),
    (P + "96", 0, 2.0, 0.40, "TRAIN"),
    ("IMG_5558", 2.0, 2.8, 0.50, "TRAIN"),
    ("IMG_5524", 57.0, 2.4, 0.50, "TRAIN"),
    (P + "107", 0, 2.0, 0.55, "TRAIN"),
    ("IMG_5525", 42.0, 2.6, 0.50, "TRAIN"),
    ("IMG_5524", 73.0, 2.6, 0.50, "TRAIN"),
    (P + "64", 0, 2.0, 0.50, "TRAIN"),
    ("IMG_5552", 13.0, 2.4, 0.50, "TRAIN"),
    ("IMG_5524", 63.0, 2.4, 0.50, "TRAIN"),
    (P + "46", 0, 2.0, 0.65, "TRAIN"),
    ("IMG_5524", 78.0, 2.6, 0.50, "TRAIN"),
    (P + "112", 0, 2.0, 0.50, "TRAIN"),
    # play: the workshop roda
    ("IMG_5538", 0.0, 3.0, 0.50, "PLAY"),
    (P + "7", 0, 2.0, 0.45, "PLAY"),
    ("IMG_5562", 0.0, 2.6, 0.50, "PLAY"),
    ("IMG_5538", 6.0, 2.8, 0.50, "PLAY"),
    (P + "16", 0, 2.0, 0.45, "PLAY"),
    ("IMG_5562", 8.0, 2.6, 0.50, "PLAY"),
    (P + "21", 0, 2.0, 0.45, "PLAY"),
    ("IMG_5538", 11.0, 3.0, 0.50, "PLAY"),
    (P + "98", 0, 2.0, 0.50, "PLAY"),
    ("IMG_5538", 16.0, 3.0, 0.50, "PLAY"),
    (P + "100", 0, 2.0, 0.45, "PLAY"),
    (P + "121", 0, 2.0, 0.40, "PLAY"),
    # thank you
    (P + "141", 0, 5.5, 0.50, "end"),
]


def render_photo(path, cx, dur, out):
    img = Image.open(path).convert("RGB")
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16",
                          "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    iw, ih = img.size
    for i in range(n):
        z = 1.0 + 0.10 * i / max(n - 1, 1)
        ch = ih / z
        cw = ch * W / H
        x = min(max(cx * iw, cw / 2), iw - cw / 2)
        box = (x - cw / 2, (ih - ch) / 2, x + cw / 2, (ih + ch) / 2)
        p.stdin.write(img.resize((W, H), Image.BILINEAR, box=box).tobytes())
    p.stdin.close()
    p.wait()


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
    size = 150
    while d.textlength("PROF. GESITO", font=hl.font(size)) > 960:
        size -= 4
    hl.shadow(d, (W / 2, 1020), "PROF. GESITO", hl.font(size), hl.YELLOW)
    layer.save(path)


def end_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 600, W, 1250], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    hl.shadow(d, (W / 2, 660), "OBRIGADO,", hl.font(120), hl.WHITE)
    size = 120
    while d.textlength("PROF. GESITO!", font=hl.font(size)) > 960:
        size -= 4
    hl.shadow(d, (W / 2, 800), "PROF. GESITO!", hl.font(size), hl.YELLOW)
    d.rectangle([W / 2 - 300, 960, W / 2 + 300, 974], fill=hl.RED)
    hl.shadow(d, (W / 2, 1010), "10 YEARS OF UNGU CAPOEIRA", hl.font(56), hl.WHITE)
    hl.shadow(d, (W / 2, 1100), "AXÉ", hl.font(100), hl.RED)
    layer.save(path)


def main(raw, photos, out):
    run = hl.run
    tmp = tempfile.mkdtemp(prefix="ungu10ws_")
    bed = os.path.join(tmp, "bed.wav")
    hl.make_bed(raw, bed, tmp)
    planned = [s[2] for s in SHOTS]
    scale = hl.TOTAL / sum(planned)
    cuts = hl.snap_cuts([d * scale for d in planned], bed)

    segs = []
    for k, shot in enumerate(SHOTS):
        dur = cuts[k + 1] - cuts[k]
        p = os.path.join(tmp, f"seg{k:02d}.mp4")
        if shot[0].startswith(P):
            render_photo(os.path.join(photos, shot[0][len(P):] + ".jpg"), shot[3], dur, p)
        else:
            hl.render_segment(raw, photos, shot, dur, p)
        segs.append(p)
        print(f"{cuts[k]:6.2f}  {dur:4.2f}s  {shot[0]} @{shot[1]}  {shot[4]}")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    body = os.path.join(tmp, "body.mp4")
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])

    overlays = []
    hook = os.path.join(tmp, "hook.png")
    hook_png(hook)
    first_learn = next(i for i, s in enumerate(SHOTS) if s[4] != "hook")
    overlays.append((hook, 0.25, cuts[first_learn] - 0.05))
    seen = set()
    for k, s in enumerate(SHOTS):
        if s[4] in ("LEARN", "TRAIN", "PLAY") and s[4] not in seen:
            seen.add(s[4])
            png = os.path.join(tmp, s[4] + ".png")
            hl.caption_png(s[4], png)
            overlays.append((png, cuts[k] + 0.1, cuts[k] + 2.8))
    end = os.path.join(tmp, "end.png")
    end_png(end)
    k_end = len(SHOTS) - 1
    overlays.append((end, cuts[k_end] + 0.3, hl.TOTAL))

    T = hl.TOTAL
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", body, "-i", bed]
    for p, _, _ in overlays:
        cmd += ["-loop", "1", "-t", str(T), "-i", p]
    fc, last = [], "0:v"
    for j, (p, a, b) in enumerate(overlays):
        fc.append(f"[{j + 2}:v]format=rgba,fade=t=in:st={a}:d=0.3:alpha=1,"
                  f"fade=t=out:st={b - 0.3}:d=0.3:alpha=1[o{j}]")
        fc.append(f"[{last}][o{j}]overlay=0:0:enable='between(t,{a},{b})'[v{j}]")
        last = f"v{j}"
    fc.append(f"[{last}]fade=t=out:st={T - 1.0}:d=1.0[vout]")
    fc.append("[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", str(T), "-movflags", "+faststart", out]
    run(cmd)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
