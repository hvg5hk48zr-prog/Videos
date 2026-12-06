"""10 Years of Ungu Capoeira School: 2-minute video highlights reel.

Vertical 1080x1920, 30 fps. The soundtrack is the roda's own bateria and singing
(IMG_5660, then IMG_5697); every cut is snapped to a beat of that recording.

    python3 ungu10/highlights.py RAW_DIR PHOTO_DIR OUT.mp4

RAW_DIR holds the event clips (IMG_xxxx.MOV); PHOTO_DIR the selected photos (23.jpg).
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
TOTAL = 120.0
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
WHITE, RED, BLACK, YELLOW = (255, 255, 255), (214, 32, 39), (12, 12, 12), (255, 214, 0)

# Soundtrack: (clip, from, to) joined with a short crossfade.
BED = [("IMG_5660", 0.0, 96.5), ("IMG_5697", 2.0, 30.0)]
XFADE = 1.5

# (clip, source start, duration, crop centre 0..1, section)
SHOTS = [
    # intro: the hall ready for the day
    ("IMG_5564", 0.3, 3.0, 0.35, "intro"),
    ("IMG_5564", 12.0, 2.4, 0.50, "intro"),
    ("IMG_5564", 18.5, 2.4, 0.50, "intro"),
    ("IMG_5564", 26.5, 2.4, 0.50, "intro"),
    # workshop
    ("IMG_5570", 0.5, 2.8, 0.50, "THE WORKSHOP"),
    ("IMG_5524", 21.0, 3.0, 0.50, "THE WORKSHOP"),
    ("IMG_5552", 9.0, 2.6, 0.50, "THE WORKSHOP"),
    ("IMG_5524", 40.5, 2.8, 0.40, "THE WORKSHOP"),
    ("IMG_5538", 0.0, 3.0, 0.50, "THE WORKSHOP"),
    ("IMG_5579", 6.0, 2.8, 0.50, "THE WORKSHOP"),
    ("IMG_5558", 2.0, 3.0, 0.50, "THE WORKSHOP"),
    ("IMG_5524", 73.0, 2.8, 0.50, "THE WORKSHOP"),
    ("IMG_5582", 15.0, 2.6, 0.50, "THE WORKSHOP"),
    ("IMG_5538", 9.0, 2.8, 0.50, "THE WORKSHOP"),
    ("IMG_5581", 3.0, 2.6, 0.50, "THE WORKSHOP"),
    ("IMG_5525", 29.5, 2.6, 0.45, "THE WORKSHOP"),
    # kids
    ("IMG_5616", 15.0, 3.6, 0.50, "THE NEXT GENERATION"),
    ("IMG_5632", 0.0, 4.0, 0.45, "THE NEXT GENERATION"),
    ("IMG_5616", 27.0, 3.4, 0.50, "THE NEXT GENERATION"),
    # the roda
    ("IMG_5587", 3.0, 3.6, 0.55, "THE RODA"),
    ("IMG_5587", 15.0, 3.2, 0.50, "THE RODA"),
    ("IMG_5587", 27.0, 3.0, 0.50, "THE RODA"),
    ("IMG_5660", 3.0, 3.2, 0.50, "THE RODA"),
    ("IMG_5663", 0.0, 3.2, 0.45, "THE RODA"),
    ("IMG_5662", 6.0, 3.2, 0.40, "THE RODA"),
    ("IMG_5675", 0.0, 3.0, 0.50, "THE RODA"),
    ("IMG_5697", 0.0, 3.2, 0.45, "THE RODA"),
    ("IMG_5676", 21.5, 3.4, 0.55, "THE RODA"),
    ("IMG_5686", 15.0, 3.2, 0.50, "THE RODA"),
    ("IMG_5699", 6.0, 3.4, 0.45, "THE RODA"),
    ("IMG_5663", 12.0, 3.0, 0.50, "THE RODA"),
    ("IMG_5697", 15.0, 3.2, 0.45, "THE RODA"),
    ("IMG_5702", 0.0, 3.0, 0.45, "THE RODA"),
    ("IMG_5699", 18.0, 3.6, 0.45, "THE RODA"),
    ("IMG_5676", 0.0, 3.0, 0.50, "THE RODA"),
    ("IMG_5697", 39.0, 3.2, 0.50, "THE RODA"),
    ("IMG_5702", 6.0, 3.2, 0.45, "THE RODA"),
    ("IMG_5660", 84.0, 3.4, 0.50, "THE RODA"),
    ("IMG_5702", 12.0, 3.4, 0.45, "THE RODA"),
    ("IMG_5699", 24.0, 3.0, 0.45, "THE RODA"),
    # outro
    ("IMG_5686", 30.0, 4.0, 0.50, "outro"),
    ("photo:23", 0.0, 6.0, 0.50, "family"),
]

TITLE_UNTIL = 5.2   # opening title shows over the first shots


def font(size):
    return ImageFont.truetype(FONT, size)


def run(cmd):
    subprocess.run(cmd, check=True)


def read_wav(path):
    w = wave.open(path)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    if w.getnchannels() == 2:
        x = x.reshape(-1, 2).mean(1)
    return x, w.getframerate()


def onsets(path):
    x, sr = read_wav(path)
    hop = 256
    n = len(x) // hop
    e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    on = np.maximum(0, np.diff(np.log(e + 1e-4)))
    on = np.convolve(on, [0.25, 0.5, 0.25], "same")
    return on, hop / sr


def snap_cuts(durations, bed_wav):
    """Move each planned cut to the strongest onset within +-0.3 s."""
    on, dt = onsets(bed_wav)
    cuts, t = [0.0], 0.0
    for d in durations[:-1]:
        t += d
        i0, i1 = int((t - 0.3) / dt), int((t + 0.3) / dt)
        i = i0 + int(np.argmax(on[i0:i1]))
        t = i * dt
        cuts.append(round(t * FPS) / FPS)
    cuts.append(TOTAL)
    return cuts


def make_bed(raw, out_wav, tmp):
    parts = []
    for k, (clip, a, b) in enumerate(BED):
        p = os.path.join(tmp, f"bed{k}.wav")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(a), "-to", str(b),
             "-i", os.path.join(raw, clip + ".MOV"), "-vn", "-ac", "2", "-ar", "48000", p])
        parts.append(p)
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", parts[0], "-i", parts[1], "-filter_complex",
         f"[0][1]acrossfade=d={XFADE}:c1=tri:c2=tri,atrim=0:{TOTAL},"
         f"afade=t=in:d=0.4,afade=t=out:st={TOTAL - 3}:d=3", out_wav])


def cover_crop(cx):
    # 1440x1920 (3:4) portrait -> 1080x1920
    x = int(round(min(max(cx * 1440 - 540, 0), 360)))
    return f"scale=1440:1920:flags=lanczos,crop=1080:1920:{x}:0"


def render_segment(raw, photos, shot, dur, out):
    clip, start, _, cx, _ = shot
    if clip.startswith("photo:"):
        img = Image.open(os.path.join(photos, clip[6:] + ".jpg")).convert("RGB")
        bg = img.resize((int(1920 * img.width / img.height), 1920), Image.LANCZOS)
        bg = bg.crop(((bg.width - W) // 2, 0, (bg.width - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(40))
        bg = Image.blend(bg, Image.new("RGB", (W, H), BLACK), 0.45)
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16",
                              "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        n = int(round(dur * FPS))
        for i in range(n):
            s = 1.12 * (1 + 0.06 * i / n)
            fw = int(W * s)
            fh = int(fw * img.height / img.width)
            f = bg.copy()
            f.paste(img.resize((fw, fh), Image.BILINEAR), ((W - fw) // 2, (H - fh) // 2 + 120))
            p.stdin.write(f.tobytes())
        p.stdin.close()
        p.wait()
        return
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", os.path.join(raw, clip + ".MOV"),
         "-t", f"{dur:.4f}", "-an", "-vf", f"{cover_crop(cx)},fps={FPS},setsar=1,eq=saturation=1.08:contrast=1.04",
         "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", out])


def caption_png(text, path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    size = 92
    f = font(size)
    while d.textlength(text, font=f) > 940:
        size -= 4
        f = font(size)
    tw = d.textlength(text, font=f)
    y, pad = 290, 32
    d.rectangle([W / 2 - tw / 2 - pad, y - 22, W / 2 + tw / 2 + pad, y + size + 18], fill=BLACK + (215,))
    d.rectangle([W / 2 - tw / 2 - pad, y + size + 18, W / 2 + tw / 2 + pad, y + size + 30], fill=RED + (255,))
    d.text((W / 2, y), text, font=f, fill=WHITE, anchor="ma")
    layer.save(path)


def shadow(d, xy, text, f, fill):
    d.text((xy[0] + 4, xy[1] + 8), text, font=f, fill=(0, 0, 0, 200), anchor="ma")
    d.text(xy, text, font=f, fill=fill, anchor="ma")


def title_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 560, W, 1280], fill=(0, 0, 0, 170))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    shadow(d, (W / 2, 620), "UNGU CAPOEIRA SCHOOL", font(70), WHITE)
    shadow(d, (W / 2, 700), "10", font(400), WHITE)
    d.rectangle([W / 2 - 330, 1110, W / 2 + 330, 1126], fill=RED)
    shadow(d, (W / 2, 1150), "YEARS IN AUSTRALIA", font(76), YELLOW)
    layer.save(path)


def family_png(path):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    shadow(d, (W / 2, 330), "10 YEARS.", font(130), WHITE)
    shadow(d, (W / 2, 480), "ONE FAMILY.", font(130), YELLOW)
    d.rectangle([W / 2 - 300, 640, W / 2 + 300, 654], fill=RED)
    shadow(d, (W / 2, 1560), "OBRIGADO A TODOS!", font(70), WHITE)
    shadow(d, (W / 2, 1660), "AXÉ", font(90), RED)
    layer.save(path)


def main(raw, photos, out):
    tmp = tempfile.mkdtemp(prefix="ungu10_")
    bed = os.path.join(tmp, "bed.wav")
    make_bed(raw, bed, tmp)

    planned = [s[2] for s in SHOTS]
    scale = TOTAL / sum(planned)
    cuts = snap_cuts([d * scale for d in planned], bed)

    segs = []
    for k, shot in enumerate(SHOTS):
        dur = cuts[k + 1] - cuts[k]
        p = os.path.join(tmp, f"seg{k:02d}.mp4")
        render_segment(raw, photos, shot, dur, p)
        segs.append(p)
        print(f"{cuts[k]:6.2f}  {dur:4.2f}s  {shot[0]} @{shot[1]}  {shot[4]}")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in segs))
    body = os.path.join(tmp, "body.mp4")
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])

    # text overlays: (png, start, end)
    overlays = []
    title = os.path.join(tmp, "title.png")
    title_png(title)
    overlays.append((title, 0.25, TITLE_UNTIL))
    sec_start = {}
    for k, shot in enumerate(SHOTS):
        sec = shot[4]
        if sec.startswith("THE") and sec not in sec_start:
            sec_start[sec] = cuts[k]
    for sec, t0 in sec_start.items():
        p = os.path.join(tmp, sec.replace(" ", "_") + ".png")
        caption_png(sec, p)
        overlays.append((p, t0 + 0.1, t0 + 3.0))
    fam = os.path.join(tmp, "family.png")
    family_png(fam)
    k_fam = [i for i, s in enumerate(SHOTS) if s[4] == "family"][0]
    overlays.append((fam, cuts[k_fam] + 0.3, TOTAL))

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
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", out]
    run(cmd)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
