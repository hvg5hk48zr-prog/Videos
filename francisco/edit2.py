"""Francisco Congo: Edu's own cut (raw2/edit.mov) + documents with Ken Burns zoom + berimbau under capoeira passages.

  python3 edit2.py overlays -> work2/ov/*.mp4
  python3 edit2.py audio    -> work2/mix.wav
  python3 edit2.py final    -> out/francisco_pt_v3.mp4   (no subtitles)
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, resample_poly

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "raw2", "edit.mov")
BERI = os.path.join(ROOT, "raw2", "berimbau.mp3")
W = os.path.join(ROOT, "work2")
OUT = os.path.join(ROOT, "out")
RES = os.path.join(ROOT, "..", "research")
MUS = os.path.join(ROOT, "..", "adao2", "work", "music")
OW, OH, FPS, SR = 1920, 1080, 30, 48000
SRC_DUR = 900.70
TAIL = 3.5
TOTAL = SRC_DUR + TAIL
os.makedirs(W, exist_ok=True)

IMG = {
    "pedido": "francisco_congo_1824/1_pedido_de_soltura_Domingos_Jose_Fontes.jpg",
    "parecer": "francisco_congo_1824/2_parecer_intendente_indeferimento.jpg",
    "mapa": "francisco_congo_1824/3_mapa_rua_do_Sabao_rua_da_Vala_1865.jpg",
    "eusebio": "francisco_congo_1824/4_oficio_Eusebio_de_Queiros_26jun1833.jpg",
    "rugendas": "francisco_congo_1824/5_Rugendas_Jogar_capoeira_1835.jpg",
    "vidigal": "vidigal/oficio_Rezende_a_Vidigal_9dez1823.jpg",
}
CAP = {"pedido": "Requerimento de Domingos José Fontes, 1824 · Arquivo Nacional, BR_RJANRIO_AM_IJ6_0163",
       "parecer": "Parecer do Intendente Geral de Polícia, 1824 · Arquivo Nacional, BR_RJANRIO_AM_IJ6_0163",
       "mapa": "Mapa da Corte, 1865 · Arquivo Nacional, BR_RJANRIO_F2_0_MAP_0177",
       "eusebio": "Ofício de Eusébio de Queirós, 26/6/1833 · Arquivo Nacional, BR_RJANRIO_AM_IJ6_0166",
       "rugendas": "Rugendas, Jogar capoeira, 1835 · Acervo Arquivo Nacional",
       "vidigal": "Ofício de Rezende a Vidigal, 9/12/1823 · Arquivo Nacional, BR_RJANRIO_0E_COD_0327"}

# (kind, image/text, start s, end s, Ken Burns rects) -- times from Whisper word timestamps of edit.mov
EV = [
    ("doc", "mapa", 7.45, 14.9, [(0, 0, 1382, 1030), (300, 200, 1100, 800)]),                       # "na esquina da Rua do Sabão"
    ("doc", "parecer", 15.2, 25.7, [(0, 900, 1350, 1700), (250, 1150, 1250, 1450)]),                 # "o motivo ficou escrito"
    ("doc", "pedido", 25.85, 32.45, [(0, 420, 1318, 1250), (140, 655, 1080, 860)]),                  # "Francisco de Nação Congo"
    ("doc", "rugendas", 155.2, 183.1, [(0, 0, 1683, 1194), (150, 300, 1100, 1000),
                                       (1050, 330, 1600, 1000), (560, 380, 1000, 900)]),             # "ele fez uma imagem"
    ("doc", "rugendas", 182.85, 230.5, [(380, 320, 1200, 950), (0, 0, 1683, 1194)]),                 # texto de 1835
    ("doc", "vidigal", 305.25, 328.6, [(0, 0, 1441, 1329), (0, 180, 1441, 700), (0, 750, 1441, 1329)]),  # "nessa carta"
    ("doc", "pedido", 347.6, 372.0, [(0, 0, 1318, 2067), (250, 560, 1250, 1450)]),                   # "é esse o documento"
    ("doc", "parecer", 447.75, 472.8, [(0, 0, 1350, 2033), (300, 950, 1300, 1500)]),                 # "confere aqui"
    ("doc", "parecer", 540.55, 556.9, [(0, 1350, 1350, 2033), (280, 1750, 1300, 1990)]),             # "abre aspas, para exemplo"
    ("card", "\u201cPARA EXEMPLO\u201d", 589.3, 592.5, None),                                         # "isso não é justiça"
    ("card", "438 prisões por capoeira\nRio de Janeiro, 1810–1821", 641.0, 646.0, None),
    ("doc", "eusebio", 723.95, 773.6, [(0, 0, 1432, 1783), (380, 520, 1360, 1300)]),                 # "agora, olha esta carta"
]

# berimbau where the roda / the game is on screen or being described: (start, end, gain dB, fade in, fade out)
BERIMBAU = [
    (153.5, 263.0, -17, 2.5, 4.0),     # Rugendas: the roda, the 1835 text, "cabeçada, salto de lado, esquiva"
    (850.5, TOTAL, -15, 3.0, 3.5),     # "hoje, quando a gente forma a roda, toca o berimbau..." to the end
]

F_BOLD = "/usr/share/fonts/truetype/lato/Lato-Black.ttf"
F_MED = "/usr/share/fonts/truetype/lato/Lato-Medium.ttf"


def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(x, 0), 1))


def kenburns(img, rects, dur, cap, path):
    src = Image.open(img).convert("RGB")
    bg = src.resize((OW, OH)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (OW, OH), (20, 16, 12)), 0.55)
    fcap = ImageFont.truetype(F_MED, 26)
    n = int(round(dur * FPS))
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path],
                         stdin=subprocess.PIPE)
    seg = len(rects) - 1
    for i in range(n):
        u = i / max(n - 1, 1) * seg
        k = min(int(u), seg - 1)
        f = ease(u - k)
        r = [rects[k][j] + (rects[k + 1][j] - rects[k][j]) * f for j in range(4)]
        rw, rh = r[2] - r[0], r[3] - r[1]
        s = min(OW * 0.94 / rw, OH * 0.94 / rh)
        crop = src.crop(tuple(int(v) for v in r)).resize((int(rw * s), int(rh * s)), Image.LANCZOS)
        fr = bg.copy()
        fr.paste(crop, ((OW - crop.width) // 2, (OH - crop.height) // 2))
        d = ImageDraw.Draw(fr)
        tw = d.textlength(cap, font=fcap)
        d.rectangle((OW - tw - 44, OH - 58, OW - 12, OH - 14), fill=(0, 0, 0))
        d.text((OW - tw - 28, OH - 52), cap, font=fcap, fill=(235, 225, 205))
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()


def card(text, dur, path):
    fr = Image.new("RGB", (OW, OH), (24, 18, 12))
    noise = (np.random.default_rng(1).normal(0, 9, (OH, OW, 1)).repeat(3, 2) + np.array([[[168, 142, 104]]])).clip(0, 255)
    fr = Image.blend(fr, Image.fromarray(noise.astype(np.uint8)), 0.25)
    d = ImageDraw.Draw(fr)
    lines = text.split("\n")
    f1, f2 = ImageFont.truetype(F_BOLD, 120), ImageFont.truetype(F_MED, 54)
    y = OH / 2 - (70 if len(lines) > 1 else 0)
    d.text((OW / 2, y), lines[0], font=f1, fill=(255, 204, 0), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    if len(lines) > 1:
        d.text((OW / 2, y + 120), lines[1], font=f2, fill=(240, 230, 210), anchor="mm")
    p = os.path.join(W, "card.png"); fr.save(p)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", p, "-t", f"{dur:.2f}", "-vf",
                    f"zoompan=z='1+0.0006*on':d=1:s={OW}x{OH}:fps={FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", path], check=True)


def overlays():
    d = os.path.join(W, "ov"); os.makedirs(d, exist_ok=True)
    for i, (kind, what, t0, t1, rects) in enumerate(EV):
        p = os.path.join(d, f"o{i:02d}.mp4")
        if kind == "doc":
            kenburns(os.path.join(RES, IMG[what]), rects, t1 - t0, CAP[what], p)
        else:
            card(what, t1 - t0, p)
        print(i, kind, what.split("\n")[0], f"{t0:.1f}-{t1:.1f}", flush=True)


def db(g):
    return 10 ** (g / 20)


def load_any(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def rms_db(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def audio():
    v = load_any(SRC)
    n = int(TOTAL * SR)
    v = np.concatenate([v, np.zeros((max(n - len(v), 0), 2), np.float32)])[:n]
    # speech level (active frames only) so the berimbau sits at a fixed distance under the voice
    mono = np.abs(sosfilt(butter(2, [150, 4000], "bandpass", fs=SR, output="sos"), v.mean(1)))
    hop = SR // 100
    fr = mono[: len(mono) // hop * hop].reshape(-1, hop)
    lev = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    thr = np.percentile(lev, 70) - 12
    act = (lev > thr).astype(float)
    speech_db = 20 * np.log10(np.sqrt((v.mean(1)[: len(act) * hop].reshape(-1, hop) ** 2).mean(1)[act > 0].mean()) + 1e-9)
    env = np.zeros_like(act)
    up, dn = 1 - math.exp(-1 / 3), 1 - math.exp(-1 / 50)
    for i in range(1, len(act)):
        env[i] = env[i - 1] + (up if act[i] > env[i - 1] else dn) * (act[i] - env[i - 1])
    duck = np.interp(np.arange(n) / hop, np.arange(len(env)), db(-7) ** env)

    b = load_any(BERI)
    b *= db(speech_db - rms_db(b))          # berimbau at speech level before the gain below
    bed = np.zeros((n, 2), np.float32)
    xf = int(1.5 * SR)
    for a, e, g, fi, fo in BERIMBAU:
        L = int((e - a) * SR)
        # loop with 1.5 s crossfades so the joins are not heard
        seg = b.copy()
        ramp = np.linspace(0, 1, xf)[:, None]
        while len(seg) < L:
            nxt = b.copy()
            seg = np.concatenate([seg[:-xf], seg[-xf:] * (1 - ramp) + nxt[:xf] * ramp, nxt[xf:]])
        seg = seg[:L]
        t = np.arange(L) / SR
        f = np.minimum(np.clip(t / fi, 0, 1), np.clip((e - a - t) / fo, 0, 1))
        seg *= (f ** 1.5)[:, None] * db(g)
        i0 = int(a * SR)
        bed[i0:i0 + L] += seg[: n - i0]
    bed *= duck[:, None]

    fx = np.zeros((n, 2), np.float32)
    whoosh = load_any(os.path.join(MUS, "whoosh.wav")); boom = load_any(os.path.join(MUS, "boom.wav"))
    for kind, what, t0, t1, r in EV:
        x = (whoosh if kind == "doc" else boom) * db(speech_db - rms_db(whoosh if kind == "doc" else boom) + (-20 if kind == "doc" else -12))
        i0 = int(max(t0 - (0.45 if kind == "doc" else 0), 0) * SR)
        L = min(len(x), n - i0)
        fx[i0:i0 + L] += x[:L]
    t = np.arange(n) / SR
    out = (v + bed + fx) * np.clip((TOTAL - t) / 3.0, 0, 1)[:, None]
    tmp = os.path.join(W, "mix_raw.wav")
    wavfile.write(tmp, SR, out.astype(np.float32))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-c:a", "pcm_s16le", os.path.join(W, "mix.wav")], check=True)
    print("audio", TOTAL, "speech dB", round(speech_db, 1))


def final(t0=None, t1=None, out=None):
    inputs = ["-i", SRC]
    for i in range(len(EV)):
        inputs += ["-i", os.path.join(W, "ov", f"o{i:02d}.mp4")]
    inputs += ["-i", os.path.join(W, "mix.wav")]
    g = (f"[0:v]scale={OW}:{OH}:flags=lanczos,fps={FPS},setsar=1,format=yuv420p,"
         f"tpad=stop_mode=clone:stop_duration={TAIL}[b0];")
    last = "b0"
    for i, (kind, what, a, e, r) in enumerate(EV):
        g += (f"[{i + 1}:v]setpts=PTS-STARTPTS+{a:.3f}/TB,fade=in:st={a:.3f}:d=0.35:alpha=1,"
              f"fade=out:st={e - 0.35:.3f}:d=0.35:alpha=1,format=yuva420p[o{i}];"
              f"[{last}][o{i}]overlay=enable='between(t,{a:.3f},{e:.3f})':eof_action=pass[b{i + 1}];")
        last = f"b{i + 1}"
    g += f"[{last}]fade=in:st=0:d=0.4,fade=out:st={TOTAL - 2.5:.2f}:d=2.5[v]"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-stats", "-y"] + inputs + [
        "-filter_complex", g, "-map", "[v]", "-map", f"{len(EV) + 1}:a"]
    if t0 is not None:
        cmd += ["-ss", str(t0), "-to", str(t1)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.2f}",
            out or os.path.join(OUT, "francisco_pt_v3.mp4")]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    {"overlays": overlays, "audio": audio, "final": final}[sys.argv[1]]()
