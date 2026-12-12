"""Professional pass over Caju's own Adão edit (the no-subtitle export).

  python3 edit.py audio     -> work/mix.wav   (voice + capoeira music beds + SFX, ducked)
  python3 edit.py video     -> out/adao_v2_pt.mp4 (+ out/adao_v2_clean.mp4 without subs)
  python3 edit.py preview A B  -> render seconds A..B only, for checking

Video: 1080p upscale, softer/warmer grade on the talking head (the old one was
too bright), Ken Burns moves on the illustrations, slow push on title cards,
gentle push + punch-ins on emphasis lines, vignette, Portuguese subtitles
re-burned crisp from the OCR'd SRT.
"""
import os, sys, subprocess, json, math
import numpy as np
from PIL import Image
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(ROOT, "work")
SRC = os.path.join(ROOT, "raw", "nosubs.mp4")
OUT = os.path.join(ROOT, "out")
MUS = os.path.join(W, "music")
SR = 48000
FPS = 30
SW, SH = 1280, 720
OW, OH = 1920, 1080
DUR = 443.03
TAIL = 4.0                      # hold on the last frame while the roda plays out
TOTAL = DUR + TAIL

# ------------------------------------------------------------------ shots
CLASSES = [l.split() for l in open(os.path.join(W, "classes.txt")) if l.strip()]
CUTS = [float(x) for x in open(os.path.join(W, "cuts.txt")) if x.strip()]


def build_shots():
    b = {0.0, DUR}
    for k, a, e in CLASSES:
        for x in (float(a), float(e)):
            near = [c for c in CUTS if abs(c - x) < 0.45]
            b.add(min(near, key=lambda c: abs(c - x)) if near else x)
    b.update(CUTS)
    b = sorted(b)
    m = [b[0]]
    for x in b[1:]:
        if x - m[-1] > 0.3:
            m.append(x)
    m[-1] = DUR
    shots = []
    for a, e in zip(m, m[1:]):
        mid = (a + e) / 2
        k = next((c[0] for c in CLASSES if float(c[1]) <= mid < float(c[2])), "T")
        shots.append((a, e, k))
    return shots


SHOTS = build_shots()

# emphasis on the talking head: (start, end, zoom)
PUNCH = [
    (26.6, 28.75, 1.14),     # "it was to punish him"
    (84.0, 90.9, 1.10),      # "something deeply uncomfortable"
    (198.0, 199.9, 1.16),    # "Think about that."
    (203.55, 207.1, 1.20),   # "because of who he was"
    (234.4, 238.5, 1.10),    # "even the mercy wasn't really for Adão"
    (238.5, 242.2, 1.20),    # "it was for the man who owned him"
    (256.4, 260.3, 1.14),    # "I'm not going to invent an ending for him"
    (281.5, 285.2, 1.10),    # "... in 1999"
    (303.55, 308.9, 1.12),   # "And one more thing, just because it matters"
    (326.05, 327.45, 1.08),  # "already known,
    (327.45, 328.85, 1.16),  #  already feared,
    (328.85, 331.7, 1.22),   #  already being punished"
    (348.7, 351.0, 1.12),    # "Now look where we are."
    (378.3, 380.6, 1.15),    # "Such a great achievement"
    (409.4, 413.7, 1.12),    # "But before all of them, there were people like Adão"
    (441.8, TOTAL, 1.22),    # "Axé!"
]
FACE = (0.52, 0.50)
_fp = os.path.join(W, "faces.json")
FACES = {float(k): (v[0], v[1] - 0.06) for k, v in json.load(open(_fp)).items()} if os.path.exists(_fp) else {}
LABEL = (1040, 44, 1236, 90)   # the "ILUSTRAÇÃO" tag on the illustrations (720p)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def view(t):
    """Return (zoom, cx, cy, kind) for output time t (source time = min(t, DUR))."""
    ts = min(t, DUR - 1e-3)
    i = next(i for i, s in enumerate(SHOTS) if s[0] <= ts < s[1])
    a, e, k = SHOTS[i]
    p = (ts - a) / max(e - a, 1e-3)
    if k == "I":
        n = sum(1 for s in SHOTS[:i] if s[2] == "I")
        z0, z1 = (1.0, 1.12) if n % 2 == 0 else (1.12, 1.0)
        dx = [(-0.03, 0.03), (0.03, -0.02), (0.0, 0.0), (-0.02, 0.02)][n % 4]
        dy = [(0.02, -0.02), (-0.01, 0.02), (0.03, -0.02), (0.0, 0.0)][n % 4]
        q = ease(p) * 0.6 + p * 0.4
        return z0 + (z1 - z0) * q, 0.5 + dx[0] + (dx[1] - dx[0]) * q, 0.5 + dy[0] + (dy[1] - dy[0]) * q, k
    if k == "C":
        return 1.0 + 0.06 * p, 0.5, 0.5, k
    z = 1.0 + 0.035 * p          # slow push on the talking head
    for s, en, zz in PUNCH:
        if s <= t < en:
            z *= zz
            break
        if en <= t < en + 0.35 and en < DUR:    # ease back out of a punch
            z *= 1 + (zz - 1) * (1 - ease((t - en) / 0.35))
            break
    fx, fy = FACES.get(round(a, 2), FACE)
    # ease the zoom centre from frame centre toward the face as the zoom grows
    w = min(1.0, (z - 1) / 0.08)
    return z, 0.5 + (fx - 0.5) * w, 0.5 + (fy - 0.5) * w, k


TAGSRC = None
_MASK = None


def unlabel(img):
    """Inpaint the burned-in ILUSTRAÇÃO tag so it does not grow with the zoom;
    a clean copy is pasted back at a fixed position afterwards."""
    global TAGSRC, _MASK
    import cv2
    TAGSRC = img
    if _MASK is None:
        _MASK = np.zeros((SH, SW), np.uint8)
        x0, y0, x1, y1 = LABEL
        _MASK[y0 - 3:y1 + 3, x0 - 3:x1 + 3] = 255
    a = cv2.inpaint(np.asarray(img), _MASK, 6, cv2.INPAINT_TELEA)
    return Image.fromarray(a)


def transform(img, t):
    z, cx, cy, k = view(t)
    cw, ch = SW / z, SH / z
    x0 = min(max(cx * SW - cw / 2, 0), SW - cw)
    y0 = min(max(cy * SH - ch / 2, 0), SH - ch)
    if k == "I" and abs(z - 1) > 1e-3:
        img = unlabel(img)
    out = img.transform((OW, OH), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BICUBIC)
    if k == "I" and abs(z - 1) > 1e-3:
        lx0, ly0, lx1, ly1 = LABEL
        tag = TAGSRC.crop(LABEL).resize(((lx1 - lx0) * 3 // 2, (ly1 - ly0) * 3 // 2), Image.BICUBIC)
        out.paste(tag, (lx0 * 3 // 2, ly0 * 3 // 2))
    return out


# ------------------------------------------------------------------ grade
GRADE = ("curves=all='0/0 0.06/0.04 0.5/0.47 0.85/0.80 1/0.94',"
         "eq=contrast=1.04:saturation=1.08,"
         "colorbalance=rm=0.025:gm=-0.012:bm=-0.02:rh=0.01:bh=-0.015")


def decode_graph():
    tt = [s for s in SHOTS if s[2] == "T"]
    en = "+".join(f"between(t,{a:.3f},{e - 0.001:.3f})" for a, e, _ in tt)
    return f"[0:v]split[a][b];[b]{GRADE}[g];[a][g]overlay=enable='{en}',format=rgb24[v]"


# ------------------------------------------------------------------ subtitles
def write_ass(path):
    srt = open(os.path.join(W, "pt.srt")).read().strip().split("\n\n")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {OW}
PlayResY: {OH}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Lato,60,&H00FFFFFF,&H00FFFFFF,&H38141414,&H00000000,-1,0,0,0,100,100,0.3,0,3,16,0,2,150,150,72,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ass_t(x):
        h, m, s = x.replace(",", ".").split(":")
        v = int(h) * 3600 + int(m) * 60 + float(s)
        return f"{int(v // 3600)}:{int(v % 3600 // 60):02}:{v % 60:05.2f}"
    rows = []
    for b in srt:
        l = b.split("\n")
        a, e = l[1].split(" --> ")
        txt = " ".join(l[2:])
        if len(txt) > 46:   # balance long lines into two
            w = txt.split()
            best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
            txt = " ".join(w[:best]) + "\\N" + " ".join(w[best:])
        rows.append(f"Dialogue: 0,{ass_t(a)},{ass_t(e)},Sub,,0,0,0,,{txt}")
    open(path, "w").write(head + "\n".join(rows) + "\n")


# ------------------------------------------------------------------ audio
def load(name):
    sr, x = wavfile.read(os.path.join(MUS, name + ".wav"))
    x = x.astype(np.float32) / 32768
    return x if x.ndim == 2 else np.stack([x, x], 1)


def db(g):
    return 10 ** (g / 20)


# (stem, start, end, offset in stem, gain dB, fade in, fade out)
MUSIC = [
    ("drone", 0.0, 28.5, 0.0, -17, 0.2, 3.0),       # cold open: tension
    ("angola", 26.0, 53.6, 0.0, -10, 2.5, 1.2),     # intro, lone berimbau
    ("roda", 55.15, 88.0, 0.0, -9, 0.05, 4.0),      # "This is Capoeira" -> the roda comes in
    ("drone", 84.5, 107.0, 20.0, -19, 3.0, 2.5),    # "something deeply uncomfortable"
    ("angola", 104.5, 190.0, 30.0, -12, 2.5, 2.0),  # setting the scene / Adão's story
    ("drone", 186.0, 262.0, 0.0, -17, 3.0, 4.0),    # the sentence, the pardon
    ("angola", 209.0, 256.0, 60.0, -15, 3.0, 3.0),
    ("drone", 262.0, 349.5, 30.0, -18, 2.0, 1.0),   # the archive, "already feared", 1890
    ("roda", 349.0, 402.5, 20.0, -10, 0.05, 3.0),   # "Now look where we are" -> 2008 / UNESCO
    ("angola", 401.0, 424.0, 90.0, -12, 2.0, 2.0),  # the ones who came before us
    ("roda", 421.5, TOTAL, 50.0, -10, 2.5, 3.5),    # CTA + Axé
]
SWELL = (442.2, 6, 0.4)    # after "Axé!" the roda opens up by +6 dB

# one-shots: (name, time, gain dB) - time is when the sound should land
WHOOSH_AT = [s[0] for s in SHOTS if s[2] == "I" and s[0] > 1 and
             not any(abs(s[0] - c[0]) < 0.2 for c in SHOTS if c[2] == "C")]
CARD_AT = [s[0] for s in SHOTS if s[2] == "C"]
SFX = ([("boom", 0.0, -6)] +
       [("whoosh", t - 0.55, -15) for t in WHOOSH_AT] +
       [("boom", t, -9) for t in CARD_AT] +
       [("hit", t, -13) for t in (198.0, 203.55, 326.05, 327.45, 328.85)] +
       [("riser", 351.0 - 2.5, -15), ("riser", 55.15 - 2.5, -17), ("hit", 441.8, -9)])


def mix(path):
    sub = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", SRC, "-vn", "-ac", "2",
                          "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    voice = np.frombuffer(sub, np.float32).reshape(-1, 2).copy()
    n = int(TOTAL * SR)
    v = np.zeros((n, 2), np.float32)
    v[:len(voice)] = voice[:n]
    # voice activity envelope for ducking (attack 25 ms, release 450 ms)
    mono = np.abs(sosfilt(butter(2, [150, 4000], "bandpass", fs=SR, output="sos"), v.mean(1)))
    hop = SR // 100
    frames = mono[: len(mono) // hop * hop].reshape(-1, hop)
    lvl = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    act = (lvl > -42).astype(float)
    envl = np.zeros_like(act)
    a_up, a_dn = 1 - math.exp(-1 / 2.5), 1 - math.exp(-1 / 45)
    for i in range(1, len(act)):
        c = a_up if act[i] > envl[i - 1] else a_dn
        envl[i] = envl[i - 1] + c * (act[i] - envl[i - 1])
    duck = db(-9) ** envl                      # up to -9 dB under speech
    duck = np.interp(np.arange(n) / hop, np.arange(len(duck)), duck)
    bed = np.zeros((n, 2), np.float32)
    for name, a, e, off, g, fi, fo in MUSIC:
        x = load(name)
        L = int((e - a) * SR)
        o = int(off * SR)
        seg = np.concatenate([x[o:], x] * 3)[:L] if o + L > len(x) else x[o:o + L]
        seg = seg.copy()
        t = np.arange(L) / SR
        f = np.minimum(np.clip(t / max(fi, 1e-3), 0, 1), np.clip((e - a - t) / max(fo, 1e-3), 0, 1))
        seg *= (f ** 1.5)[:, None] * db(g)
        i0 = int(a * SR)
        bed[i0:i0 + L] += seg[: n - i0]
    s0, sdb, sr_ = SWELL
    t = np.arange(n) / SR
    bed *= np.where(t > s0, db(sdb * np.clip((t - s0) / sr_, 0, 1)), 1.0)[:, None]
    bed *= duck[:, None]
    fx = np.zeros((n, 2), np.float32)
    for name, at, g in SFX:
        x = load(name) * db(g)
        i0 = int(max(at, 0) * SR)
        L = min(len(x), n - i0)
        fx[i0:i0 + L] += x[:L]
    # final 3 s fade to silence
    fade = np.clip((TOTAL - t) / 3.0, 0, 1)[:, None]
    out = (v + bed + fx) * fade
    tmp = path + ".raw.wav"
    wavfile.write(tmp, SR, out.astype(np.float32))
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", tmp, "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-c:a", "pcm_s16le", path], check=True)
    os.remove(tmp)


# ------------------------------------------------------------------ video
def render(out, t0=0.0, t1=TOTAL, subs=True, audio=None):
    ass = os.path.join(W, "pt.ass")
    write_ass(ass)
    src_end = min(t1, DUR)
    dec = subprocess.Popen(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t0:.3f}", "-to", f"{src_end:.3f}",
                            "-i", SRC, "-filter_complex", decode_graph().replace("between(t,", f"between(t+{t0:.3f},"),
                            "-map", "[v]", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    vf = "vignette=angle=PI/5.5"
    if subs:
        vf += f",setpts=PTS+{t0:.3f}/TB,subtitles={ass},setpts=PTS-STARTPTS"
    if t0 < 0.5:
        vf += ",fade=in:st=0:d=0.4"
    if t1 >= TOTAL - 0.01:
        vf += f",fade=out:st={t1 - t0 - 1.6:.3f}:d=1.6"
    vf += ",format=yuv420p"
    enc_cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-"]
    if audio:
        enc_cmd += ["-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", audio]
    enc_cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-movflags", "+faststart"]
    if audio:
        enc_cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest"]
    enc_cmd += [out]
    enc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
    fsz = SW * SH * 3
    nfr = int(round((t1 - t0) * FPS))
    last = None
    for i in range(nfr):
        t = t0 + i / FPS
        if t < DUR - 0.5 / FPS or last is None:
            b = dec.stdout.read(fsz)
            if len(b) == fsz:
                last = Image.frombuffer("RGB", (SW, SH), b, "raw", "RGB", 0, 1)
        enc.stdin.write(transform(last, t).tobytes())
        if i % 900 == 0:
            print(f"  {t:7.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.stdout.close()
    dec.wait()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cmd = sys.argv[1]
    mixp = os.path.join(W, "mix.wav")
    if cmd == "shots":
        for s in SHOTS:
            print(f"{s[2]} {s[0]:7.2f} {s[1]:7.2f}")
    elif cmd == "audio":
        mix(mixp)
    elif cmd == "preview":
        a, b = float(sys.argv[2]), float(sys.argv[3])
        render(os.path.join(OUT, f"preview_{int(a)}_{int(b)}.mp4"), a, b, True, mixp if os.path.exists(mixp) else None)
    elif cmd == "video":
        render(os.path.join(OUT, "adao_v2_pt.mp4"), subs=True, audio=mixp)
