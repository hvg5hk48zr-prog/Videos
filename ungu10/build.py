"""10 Years of Ungu Capoeira School: photo highlights reel.

1080x1920, 30 fps. Cuts land on the berimbau beat of the soundtrack.

    python3 ungu10/build.py            # renders ungu10/out/ungu_10_years_reel.mp4 + cover
    python3 ungu10/build.py --silent   # also renders a version without music

Photos live in ungu10/photos/ (selected from the event album).
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTOS = os.path.join(HERE, "photos")
OUT = os.path.join(HERE, "out")
AUDIO = os.path.join(HERE, "audio", "berimbau.wav")

W, H, FPS = 1080, 1920, 30
BEAT, PHASE = 0.484, 0.1          # measured from the berimbau track
DURATION = 24.5

FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
WHITE = (255, 255, 255)
RED = (214, 32, 39)
BLACK = (12, 12, 12)
YELLOW = (255, 214, 0)
GREEN = (0, 156, 59)
HANDLE = "@ungucapoeira.brunswick"


def font(size, path=FONT):
    return ImageFont.truetype(path, size)


# (photo, beats, focus-x, caption)  focus-x: 0..1, where to centre the 9:16 crop.
# "fit" = show the whole (landscape) photo over a blurred copy of itself.
HOOK = ("131", 4, 0.42)
MONTAGE = [
    ("3", 2, 0.50, "THE RODA"),
    ("127", 2, 0.45, "THE RODA"),
    ("76", 2, 0.50, "THE RODA"),
    ("50", 2, 0.42, "THE RODA"),
    ("72", 2, 0.50, "THE RODA"),
    ("107", 2, 0.55, "THE NEXT GENERATION"),
    ("21", 2, 0.45, "THE NEXT GENERATION"),
    ("98", 2, 0.55, "THE NEXT GENERATION"),
    ("6", 2, 0.40, "THE NEXT GENERATION"),
    ("22", 2, 0.45, "THE NEXT GENERATION"),
    ("129", 2, 0.42, "THE MUSIC"),
    ("11", 2, 0.50, "THE MUSIC"),
    ("26", 2, 0.50, "THE TRAINING"),
    ("96", 2, 0.50, "THE TRAINING"),
    ("73", 2, "fit", "THE CELEBRATION"),
    ("48", 2, 0.50, "THE CELEBRATION"),
    ("128", 2, 0.24, "THE CELEBRATION"),
    ("105", 2, 0.40, "THE CELEBRATION"),
]
GROUP = ("23", 4, "fit")


def load(name):
    return Image.open(os.path.join(PHOTOS, name + ".jpg")).convert("RGB")


def kenburns(img, fx, t, zoom0=1.0, zoom1=1.10):
    """Crop a 9:16 window (centred on fx) and push in over t in 0..1."""
    z = zoom0 + (zoom1 - zoom0) * t
    iw, ih = img.size
    ch = ih / z
    cw = ch * W / H
    if cw > iw:
        cw = iw / z
        ch = cw * H / W
    cx = min(max(fx * iw, cw / 2), iw - cw / 2)
    cy = ih / 2
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return img.resize((W, H), Image.LANCZOS, box=box)


_fit_cache = {}


def fit(img, key, t):
    if key not in _fit_cache:
        bg = kenburns(img, 0.5, 0).filter(ImageFilter.GaussianBlur(40))
        bg = Image.blend(bg, Image.new("RGB", (W, H), BLACK), 0.45)
        _fit_cache[key] = bg
    frame = _fit_cache[key].copy()
    s = 1.0 + 0.06 * t
    fw = int(W * 1.12 * s)
    fh = int(fw * img.height / img.width)
    fg = img.resize((fw, fh), Image.LANCZOS)
    frame.paste(fg, ((W - fw) // 2, (H - fh) // 2 + 40))
    return frame


def shadow_text(d, xy, text, f, fill, anchor="ma", shadow=8):
    x, y = xy
    d.text((x + shadow // 2, y + shadow), text, font=f, fill=(0, 0, 0, 200), anchor=anchor)
    d.text((x, y), text, font=f, fill=fill, anchor=anchor)


def caption_layer(text):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    size = 96
    f = font(size)
    while d.textlength(text, font=f) > 960:
        size -= 4
        f = font(size)
    tw = d.textlength(text, font=f)
    y = 300
    pad = 34
    d.rectangle([W / 2 - tw / 2 - pad, y - 22, W / 2 + tw / 2 + pad, y + size + 18], fill=BLACK + (215,))
    d.rectangle([W / 2 - tw / 2 - pad, y + size + 18, W / 2 + tw / 2 + pad, y + size + 30], fill=RED + (255,))
    d.text((W / 2, y), text, font=f, fill=WHITE, anchor="ma")
    return layer


def hook_layer():
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # dark band behind the title
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 520, W, 1300], fill=(0, 0, 0, 165))
    layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(layer)
    shadow_text(d, (W / 2, 600), "UNGU CAPOEIRA SCHOOL", font(70), WHITE)
    shadow_text(d, (W / 2, 690), "10", font(420), WHITE)
    d.rectangle([W / 2 - 330, 1112, W / 2 + 330, 1128], fill=RED)
    shadow_text(d, (W / 2, 1150), "YEARS IN AUSTRALIA", font(76), YELLOW)
    return layer


def group_layer():
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    shadow_text(d, (W / 2, 330), "10 YEARS.", font(130), WHITE)
    shadow_text(d, (W / 2, 480), "ONE FAMILY.", font(130), YELLOW)
    d.rectangle([W / 2 - 300, 640, W / 2 + 300, 654], fill=RED)
    return layer


def end_card():
    img = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 26], fill=RED)
    d.rectangle([0, H - 26, W / 2, H], fill=GREEN)
    d.rectangle([W / 2, H - 26, W, H], fill=YELLOW)
    y = 470
    d.text((W / 2, y), "OBRIGADO!", font=font(150), fill=WHITE, anchor="ma")
    d.text((W / 2, y + 200), "THANK YOU TO EVERYONE WHO", font=font(50, FONT_B), fill=WHITE, anchor="ma")
    d.text((W / 2, y + 265), "PLAYED, SANG AND CELEBRATED", font=font(50, FONT_B), fill=WHITE, anchor="ma")
    d.text((W / 2, y + 330), "10 YEARS WITH US", font=font(50, FONT_B), fill=WHITE, anchor="ma")
    d.rectangle([W / 2 - 260, y + 440, W / 2 + 260, y + 452], fill=RED)
    d.text((W / 2, y + 520), "COME PLAY WITH US", font=font(64), fill=WHITE, anchor="ma")
    d.text((W / 2, y + 610), "FIRST CLASS FREE", font=font(104), fill=YELLOW, anchor="ma")
    f = font(52, FONT_B)
    tw = d.textlength(HANDLE, font=f)
    d.rounded_rectangle([W / 2 - tw / 2 - 40, y + 790, W / 2 + tw / 2 + 40, y + 880], 45, fill=WHITE)
    d.text((W / 2, y + 808), HANDLE, font=f, fill=BLACK, anchor="ma")
    d.text((W / 2, y + 960), "AXÉ!", font=font(90), fill=RED, anchor="ma")
    return img


def ease(x):
    return 0.5 - 0.5 * np.cos(np.pi * min(max(x, 0), 1))


def build_timeline():
    """List of (start, end, kind, data)."""
    shots = []
    t = 0.0
    hook_end = PHASE + HOOK[1] * BEAT
    shots.append((t, hook_end, "hook", HOOK))
    t = hook_end
    for s in MONTAGE:
        e = t + s[1] * BEAT
        shots.append((t, e, "shot", s))
        t = e
    e = t + GROUP[1] * BEAT
    shots.append((t, e, "group", GROUP))
    shots.append((e, DURATION, "end", None))
    return shots


def render(out_path, with_audio=True):
    shots = build_timeline()
    imgs = {}
    for _, _, kind, s in shots:
        if s is not None:
            imgs[s[0]] = load(s[0])
    caps = {c: caption_layer(c) for c in {s[3] for s in MONTAGE}}
    hook = hook_layer()
    group = group_layer()
    end = end_card()

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if with_audio:
        cmd += ["-i", AUDIO, "-filter_complex",
                f"[1:a]atrim=0:{DURATION},afade=t=in:d=0.05,afade=t=out:st={DURATION - 1.2}:d=1.2,"
                "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
                "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-t", str(DURATION), out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n = int(round(DURATION * FPS))
    for i in range(n):
        t = i / FPS
        for start, endt, kind, s in shots:
            if start <= t < endt or (kind == "end" and t >= start):
                break
        u = (t - start) / (endt - start)
        if kind == "hook":
            frame = kenburns(imgs[s[0]], s[2], u, 1.0, 1.18).convert("RGBA")
            a = ease(t / 0.35)
            ov = hook.copy()
            ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
            frame = Image.alpha_composite(frame, ov)
        elif kind == "shot":
            img = imgs[s[0]]
            frame = (fit(img, s[0], u) if s[2] == "fit" else kenburns(img, s[2], u)).convert("RGBA")
            frame = Image.alpha_composite(frame, caps[s[3]])
            # a quick flash on every cut, in time with the beat
            k = t - start
            if k < 0.1:
                frame = Image.blend(frame, Image.new("RGBA", (W, H), WHITE + (255,)), 0.35 * (1 - k / 0.1))
        elif kind == "group":
            frame = fit(imgs[s[0]], "group", u).convert("RGBA")
            a = ease((t - start) / 0.3)
            ov = group.copy()
            ov.putalpha(ov.getchannel("A").point(lambda v: int(v * a)))
            frame = Image.alpha_composite(frame, ov)
        else:
            a = ease((t - start) / 0.3)
            frame = Image.blend(fit(imgs[GROUP[0]], "group", 1).convert("RGB"), end, a).convert("RGBA")
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    print("wrote", out_path)


def cover():
    img = kenburns(load(HOOK[0]), HOOK[2], 0.6, 1.0, 1.18).convert("RGBA")
    img = Image.alpha_composite(img, hook_layer())
    img.convert("RGB").save(os.path.join(OUT, "cover.jpg"), quality=93)
    print("wrote cover.jpg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    render(os.path.join(OUT, "ungu_10_years_reel.mp4"))
    if "--silent" in sys.argv:
        render(os.path.join(OUT, "ungu_10_years_reel_no_music.mp4"), with_audio=False)
    cover()
