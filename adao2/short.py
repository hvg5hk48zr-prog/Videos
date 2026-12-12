"""Vertical 9:16 YouTube Short (~58 s) cut from the Adão video.

Arc: cold open (500 lashes ... cleared of the death) -> "it was to punish him"
-> "Think about that ... sentenced for who he was" -> "registered twice:
1789 as a crime, 219 years later as a treasure" -> end card pointing to the
full video.

  python3 short.py 1  -> out/adao_short_pt.mp4    (Adão: condemned for being a capoeira)
  python3 short.py 2  -> out/adao_short2_pt.mp4   (already feared -> 1890 penal code -> heritage)
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageFilter
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

WHICH = sys.argv[1] if len(sys.argv) > 1 else "1"
sys.argv = sys.argv[:1]
import edit  # noqa: E402  (shots, faces, grade, label inpainting, stems)

SR, FPS = edit.SR, edit.FPS
SW, SH = edit.SW, edit.SH
VW, VH = 1080, 1920
W, OUT = edit.W, edit.OUT

# (source start, source end)
CFG = {
    "1": dict(
        segs=[(0.00, 20.30), (20.40, 28.75), (197.95, 205.95), (380.00, 398.85)],
        hook=(r"{\fad(250,250)\c&H00D7FF&\fs50}ADÃO • 1789{\r}\N"
              r"Condenado por\Nser capoeira"),
        out="adao_short_pt",
        # music: (stem, start, end|None=to end, offset, dB, fade in, fade out); times may name a segment: ("seg", i)
        music=[("drone", 0, ("seg", 3, 0.6), 0, -15, 0.2, 1.2),
               ("angola", 20.4, ("seg", 3, 0.6), 0, -12, 2.0, 1.0),
               ("roda", ("seg", 3, 0), None, 20.0, -9, 0.05, 2.5)],
        sfx=[("boom", 0.0, -6), ("whoosh", ("seg", 1, -0.5), -14), ("hit", ("seg", 2, 0), -10),
             ("riser", ("seg", 3, -2.4), -15), ("boom", ("seg", 3, 0), -11)],
    ),
    "2": dict(
        segs=[(325.55, 332.85), (333.55, 347.95), (348.65, 366.50), (367.50, 379.70)],
        hook=(r"{\fad(250,250)\c&H00D7FF&\fs50}CÓDIGO PENAL • 1890{\r}\N"
              r"A capoeira\Njá foi crime"),
        out="adao_short2_pt",
        music=[("drone", 0, ("seg", 2, 0.6), 40.0, -14, 0.2, 1.2),
               ("angola", 7.0, ("seg", 2, 0.6), 45.0, -13, 2.0, 1.0),
               ("roda", ("seg", 2, 0), None, 0.0, -9, 0.05, 2.5)],
        sfx=[("boom", 0.0, -8), ("hit", ("seg", 0, 0.5), -14), ("hit", ("seg", 0, 1.9), -12), ("hit", ("seg", 0, 3.3), -10),
             ("whoosh", ("seg", 1, -0.5), -14), ("boom", ("seg", 1, 4.3), -9),
             ("riser", ("seg", 2, -2.4), -15), ("boom", ("seg", 2, 0), -11), ("hit", ("seg", 3, 0.35), -11)],
    ),
}[WHICH]
SEGS = CFG["segs"]
END = 3.0  # end card
STARTS = np.cumsum([0] + [b - a for a, b in SEGS]).tolist()
BODY = STARTS[-1]
TOTAL = BODY + END


def src_time(t):
    for (a, b), s in zip(SEGS, STARTS):
        if t < s + (b - a):
            return a + (t - s), STARTS.index(s)
    a, b = SEGS[-1]
    return b - 1e-3, len(SEGS) - 1


def shot_of(ts):
    return next(s for s in edit.SHOTS if s[0] <= ts < s[1])


def vertical(img, ts):
    a, e, k = shot_of(ts)
    p = (ts - a) / max(e - a, 1e-3)
    if k == "C":
        img = edit.unlabel(img)
        bg = img.resize((VH * 16 // 9, VH), Image.BICUBIC)
        x0 = (bg.width - VW) // 2
        bg = bg.crop((x0, 0, x0 + VW, VH)).filter(ImageFilter.GaussianBlur(40))
        bg = Image.eval(bg, lambda v: int(v * 0.45))
        z = 1.0 + 0.05 * p
        fw = int(VW * 1.55 * z)
        fh = fw * 9 // 16
        fg = img.resize((fw, fh), Image.BICUBIC)
        fg = fg.crop(((fw - VW) // 2, 0, (fw - VW) // 2 + VW, fh))
        bg.paste(fg, (0, (VH - fh) // 2 - 60))
        return bg
    if k == "I":
        img = edit.unlabel(img)
        n = sum(1 for s in edit.SHOTS if s[2] == "I" and s[0] < a)
        z = 1.0 + 0.08 * p
        h = SH / z
        w = h * 9 / 16
        q = edit.ease(p) * 0.7 + p * 0.3
        fx = (0.25 + 0.5 * q) if n % 2 == 0 else (0.75 - 0.5 * q)
        x0 = (SW - w) * fx
        y0 = (SH - h) / 2
        return img.transform((VW, VH), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BICUBIC)
    z, _, _, _ = edit.view(ts)
    fx, fy = edit.FACES.get(round(a, 2), edit.FACE)
    h = SH / z
    w = h * 9 / 16
    x0 = min(max(fx * SW - w / 2, 0), SW - w)
    y0 = min(max((fy - 0.03) * SH - h / 2, 0), SH - h)
    return img.transform((VW, VH), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BICUBIC)


# ------------------------------------------------------------------ text
def ass_time(v):
    return f"{int(v // 3600)}:{int(v % 3600 // 60):02}:{v % 60:05.2f}"


def wrap(txt, n=24):
    """Split into as few balanced lines as fit n characters each."""
    w = txt.split()
    k = max(1, math.ceil(len(txt) / n))
    while True:
        target = len(txt) / k
        lines, cur = [], ""
        for x in w:
            if cur and len(cur) + 1 + len(x) > target + 4 and len(lines) < k - 1:
                lines.append(cur); cur = x
            else:
                cur = f"{cur} {x}".strip()
        lines.append(cur)
        if max(map(len, lines)) <= n + 4 or k > 4:
            return "\\N".join(lines)
        k += 1


def write_ass(path):
    cues = []
    for b in open(os.path.join(W, "pt.srt")).read().strip().split("\n\n"):
        l = b.split("\n")
        f = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + int(x[6:8]) + int(x[9:]) / 1000
        a, c = [f(x) for x in l[1].split(" --> ")]
        cues.append((a, c, " ".join(l[2:])))
    rows = []
    for (sa, sb), st in zip(SEGS, STARTS):
        for a, c, t in cues:
            a2, c2 = max(a, sa), min(c, sb)
            if c2 - a2 > 0.25:
                rows.append(f"Dialogue: 1,{ass_time(st + a2 - sa)},{ass_time(st + c2 - sa)},Cap,,0,0,0,,{wrap(t)}")
    # illustration tag on illustration shots
    for (sa, sb), st in zip(SEGS, STARTS):
        for a, e, k in edit.SHOTS:
            a2, e2 = max(a, sa), min(e, sb)
            if k == "I" and e2 - a2 > 0.2:
                rows.append(f"Dialogue: 0,{ass_time(st + a2 - sa)},{ass_time(st + e2 - sa)},Tag,,0,0,0,,ILUSTRAÇÃO")
    hook = CFG["hook"]
    rows.append(f"Dialogue: 2,{ass_time(0)},{ass_time(BODY)},Hook,,0,0,0,,{hook}")
    end = (r"{\fad(300,0)}A história completa\Nestá no canal{\fs110}\N▶{\r}\N"
           r"{\c&H00D7FF&\fs52}Capoeira com Caju")
    rows.append(f"Dialogue: 2,{ass_time(BODY)},{ass_time(TOTAL)},End,,0,0,0,,{end}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {VW}
PlayResY: {VH}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Lato Black,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,3,2,70,70,560,1
Style: Hook,Lato Black,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0.5,0,1,6,3,8,60,60,230,1
Style: Tag,Lato,34,&H00FFFFFF,&H00FFFFFF,&H28141414,&H00000000,-1,0,0,0,100,100,3,0,3,10,0,9,60,60,560,1
Style: End,Lato Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(path, "w").write(head + "\n".join(rows) + "\n")


# ------------------------------------------------------------------ audio
def audio(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", edit.SRC, "-vn", "-ac", "2",
                          "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    src = np.frombuffer(raw, np.float32).reshape(-1, 2)
    n = int(TOTAL * SR)
    v = np.zeros((n, 2), np.float32)
    fl = int(0.015 * SR)
    for (a, b), st in zip(SEGS, STARTS):
        x = src[int(a * SR):int(b * SR)].copy()
        r = np.ones(len(x), np.float32)
        r[:fl] = np.linspace(0, 1, fl)
        r[-fl:] = np.linspace(1, 0, fl)
        i = int(st * SR)
        v[i:i + len(x)] += x * r[:, None]
    # ducking envelope
    mono = np.abs(sosfilt(butter(2, [150, 4000], "bandpass", fs=SR, output="sos"), v.mean(1)))
    hop = SR // 100
    fr = mono[: len(mono) // hop * hop].reshape(-1, hop)
    act = (20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-6) > -42).astype(float)
    env = np.zeros_like(act)
    up, dn = 1 - math.exp(-1 / 2.5), 1 - math.exp(-1 / 45)
    for i in range(1, len(act)):
        env[i] = env[i - 1] + (up if act[i] > env[i - 1] else dn) * (act[i] - env[i - 1])
    duck = np.interp(np.arange(n) / hop, np.arange(len(env)), edit.db(-9) ** env)
    t = np.arange(n) / SR
    bed = np.zeros((n, 2), np.float32)

    def lay(name, a, e, off, g, fi, fo):
        x = edit.load(name)
        L = int((e - a) * SR)
        o = int(off * SR)
        seg = np.concatenate([x[o:], x, x])[:L].copy()
        tt = np.arange(L) / SR
        f = np.minimum(np.clip(tt / fi, 0, 1), np.clip((e - a - tt) / fo, 0, 1)) ** 1.5
        i0 = int(a * SR)
        bed[i0:i0 + L] += seg[: n - i0] * f[:, None] * edit.db(g)

    T = lambda x: TOTAL if x is None else (STARTS[x[1]] + x[2] if isinstance(x, tuple) else x)
    for name, a, e, off, g, fi, fo in CFG["music"]:
        lay(name, T(a), T(e), off, g, fi, fo)
    bed *= duck[:, None]
    # roda opens up on the end card
    bed *= np.where(t > BODY, edit.db(5 * np.clip((t - BODY) / 0.4, 0, 1)), 1.0)[:, None]
    fx = np.zeros((n, 2), np.float32)

    def sfx(name, at, g):
        x = edit.load(name) * edit.db(g)
        i0 = int(max(at, 0) * SR)
        L = min(len(x), n - i0)
        fx[i0:i0 + L] += x[:L]

    for name, at, g in CFG["sfx"]:
        sfx(name, T(at), g)
    sfx("hit", BODY, -10)
    out = (v + bed + fx) * np.clip((TOTAL - t) / 1.2, 0, 1)[:, None]
    tmp = path + ".raw.wav"
    wavfile.write(tmp, SR, out.astype(np.float32))
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", tmp, "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-c:a", "pcm_s16le", path], check=True)
    os.remove(tmp)


# ------------------------------------------------------------------ video
def frames():
    """Yield graded source frames for each segment in order."""
    for a, b in SEGS:
        g = edit.decode_graph().replace("between(t,", f"between(t+{a:.3f},")
        p = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                              "-i", edit.SRC, "-filter_complex", g, "-map", "[v]", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        while True:
            buf = p.stdout.read(SW * SH * 3)
            if len(buf) < SW * SH * 3:
                break
            yield Image.frombuffer("RGB", (SW, SH), buf, "raw", "RGB", 0, 1)
        p.wait()


def render(out, mixp):
    ass = os.path.join(W, "short.ass")
    write_ass(ass)
    vf = (f"unsharp=5:5:0.5,vignette=angle=PI/5.5,subtitles={ass},fade=in:st=0:d=0.25,"
          f"fade=out:st={TOTAL - 0.6:.2f}:d=0.6,format=yuv420p")
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-", "-i", mixp,
                            "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    gen = frames()
    nfr = int(round(TOTAL * FPS))
    last = endcard = None
    for i in range(nfr):
        t = i / FPS
        if t < BODY:
            img = next(gen, None)
            ts, _ = src_time(t)
            if img is not None:
                last = (img, ts)
            fr = vertical(last[0], min(last[1] if img is None else ts, edit.DUR - 1e-3))
        else:
            if endcard is None:
                endcard = Image.eval(fr.filter(ImageFilter.GaussianBlur(28)), lambda v: int(v * 0.45))
            fr = endcard
        enc.stdin.write(fr.tobytes())
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    mixp = os.path.join(W, CFG["out"] + "_mix.wav")
    audio(mixp)
    render(os.path.join(OUT, CFG["out"] + ".mp4"), mixp)
    print("done", TOTAL)
