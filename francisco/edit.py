"""Francisco Congo (1824) long video edit.

  python3 edit.py head     -> work/head.mp4 + work/voice.wav (retakes + long pauses cut)
  python3 edit.py overlays -> work/ov/*.mp4 (documents, Ken Burns) + work/pt.ass
  python3 edit.py audio    -> work/mix.wav
  python3 edit.py final    -> out/francisco_pt.mp4
"""
import os, sys, json, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW, W, OUT = (os.path.join(ROOT, d) for d in ("raw", "work", "out"))
RES = os.path.join(ROOT, "..", "research")
MUS = os.path.join(ROOT, "..", "adao2", "work", "music")
OW, OH, FPS, SR = 1920, 1080, 30, 48000
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ EDL (take, start, end) in source seconds
EDL = [
    ("t1748", 1.0, 13.4), ("t1748", 14.0, 28.8), ("t1748", 29.0, 50.5), ("t1748", 63.0, 70.3),
    ("t1748", 88.8, 105.6), ("t1748", 112.4, 140.4),
    ("t1750", 2.0, 6.6), ("t1750", 20.1, 67.7), ("t1750", 77.5, 124.8), ("t1750", 137.2, 162.1),
    ("t1750", 168.7, 175.6), ("t1750", 179.3, 202.8), ("t1750", 206.3, 242.2), ("t1750", 253.7, 262.3),
    ("t1750", 271.8, 292.6), ("t1750", 295.6, 299.75), ("t1750", 300.8, 347.9), ("t1750", 355.9, 365.0),
    ("t1750", 372.2, 373.45),
    ("t1757", 0.9, 8.8), ("t1757", 15.7, 89.6), ("t1757", 92.0, 126.5), ("t1757", 131.6, 144.2),
    ("t1757", 151.1, 208.9), ("t1757", 216.4, 245.3), ("t1757", 250.8, 260.4),
    ("t1802", 7.6, 28.3), ("t1802", 36.9, 82.7), ("t1802", 90.4, 97.3), ("t1802", 100.1, 111.3),
    ("t1802", 112.2, 125.9), ("t1802", 129.5, 155.96), ("t1802", 161.2, 198.4), ("t1802", 201.2, 264.6),
    ("t1802", 269.9, 273.8), ("t1802", 281.4, 283.05), ("t1802", 284.9, 334.6), ("t1802", 336.0, 355.9),
    ("t1802", 366.8, 373.2), ("t1802", 374.8, 386.7),
    ("t1808", 7.7, 60.6), ("t1808", 66.5, 69.2), ("t1808", 71.1, 73.3), ("t1808", 74.0, 141.8),
]
GAP = 1.1       # only pauses longer than this get cut
PRE, POST = 0.12, 0.28
QUIET = -45     # dB: below this the room is silent (noise floor is about -58, speech about -30)

FIX = {"Rougendas": "Rugendas", "Jorham": "Johann", "aniversário": "adversário", "bodys": "bodes",
       "folgueiro": "folguedo", "teste": "texto", "escuto": "escuta", "diginere": "degenere",
       "embriga": "em briga", "sanguentando-as.": "ensanguentando-a.", "Preziganga": "Presiganga",
       "Dick": "Dique", "Resende": "Rezende", "Resende,": "Rezende,", "resende": "Rezende",
       "resenho": "Rezende", "Melícias": "Milícias", "estibatadas": "chibatadas",
       "entendente": "intendente", "assortos": "açoites", "fogo": "fuga", "decidência": "descendência",
       "Kong,": "Congo:", "Agustinho": "Agostinho", "Rosana": "Rossana", "Eusebio": "Eusébio",
       "Queiroz": "Queirós", "pergos": "pegos", "funcionam.": "funcionou.", "Morar": "Moral",
       "código": "Códice", "dispensar": "dispersar", "Aché!": "Axé!", "sexto": "cesto",
       "Bahia": "Baía", "Sabão,": "do Sabão,", "abri": "abre", "Abrir": "Abre", "severia": "serviria",
       "verdades.": "verdade."}


def words(take):
    d = json.load(open(os.path.join(W, take + ".json")))
    ws = [(a, b, t.strip()) for s in d for a, b, t in s["w"]]
    if take in PATCH:
        lo, hi, new = PATCH[take]
        ws = sorted([w for w in ws if not lo <= w[0] < hi] + new)
    return ws


# whisper hallucinated a phrase here; words below come from re-transcribing 111.5-119 s on its own
PATCH = {"t1748": (112.4, 114.05, [(112.54, 113.2, "Agora,"), (113.44, 113.58, "nessa"), (113.58, 113.92, "história"),
                                  (113.92, 114.04, "do")])}


_ENV = {}


def env(take):
    if take not in _ENV:
        sr, a = wavfile.read(os.path.join(W, take + ".wav"))
        a = a.astype(np.float32) / 32768
        hop = sr // 100
        f = a[: len(a) // hop * hop].reshape(-1, hop)
        _ENV[take] = 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-6)
    return _ENV[take]


def snap_start(take, t, lo):
    """Latest silent 10 ms frame before t (not before lo), so the cut never clips a word's attack."""
    e = env(take)
    i = int(t * 100)
    j = i
    while j > int(lo * 100) and j > 0:
        if e[j] < QUIET and e[max(j - 3, 0):j + 1].max() < QUIET:
            return j / 100 - 0.04
        j -= 1
    return lo


def snap_end(take, t, hi):
    """First run of 80 ms silence after t (not past hi), so the word's tail rings out."""
    e = env(take)
    j = int(t * 100)
    while j < int(hi * 100) and j < len(e) - 8:
        if e[j:j + 8].max() < QUIET:
            return j / 100 + 0.08
        j += 1
    return hi


def clips():
    out = []
    for take, a, e in EDL:
        allw = words(take)
        ws = [w for w in allw if w[0] >= a - 0.05 and w[1] <= e + 0.05]
        if not ws:
            continue
        grp = [[ws[0]]]
        for w in ws[1:]:
            (grp.append([w]) if w[0] - grp[-1][-1][1] > GAP else grp[-1].append(w))
        for g in grp:
            prev_end = max([w[1] for w in allw if w[1] <= g[0][0] - 0.01] + [0.0])
            next_start = min([w[0] for w in allw if w[0] >= g[-1][1] + 0.01] + [g[-1][1] + 1.0])
            s = snap_start(take, g[0][0], max(prev_end + 0.05, g[0][0] - 0.6))
            f = snap_end(take, g[-1][1], min(next_start - 0.05, g[-1][1] + 0.8))
            s = round(max(s, 0.0) * FPS) / FPS          # frame-exact: picture and sound always the same length
            f = s + max(1, round((f - s) * FPS)) / FPS
            out.append((take, s, f, g))
    return out


CLIPS = clips()


def timeline():
    """[(out_start, take, src_a, src_b, words)] and total duration."""
    t, tl = 0.0, []
    for take, a, b, g in CLIPS:
        tl.append((t, take, a, b, g))
        t += b - a
    return tl, t


TL, DUR = timeline()


def out_time(take, src):
    for t0, tk, a, b, g in TL:
        if tk == take and a <= src <= b:
            return t0 + src - a
    raise ValueError((take, src))


def find(phrase, after=0.0):
    """Output time of first word of phrase (first occurrence after `after`)."""
    ph = [p.strip(".,?!:") for p in phrase.lower().split()]
    flat = [(t0 + w[0] - a, FIX.get(w[2], w[2]).lower().strip(".,?!:\"“”")) for t0, tk, a, b, g in TL for w in g]
    for i in range(len(flat) - len(ph) + 1):
        if flat[i][0] >= after and all(flat[i + j][1].startswith(ph[j]) for j in range(len(ph))):
            return flat[i][0], flat[i + len(ph) - 1][0]
    raise ValueError(phrase)


# ------------------------------------------------------------------ 1. talking head
ZOOM = (0.5, 0.47)   # punch-in centre (fraction of frame)
# mic was close: cut rumble and the 150-250 Hz proximity boom, tame pops, add presence
VOICE = ("highpass=f=85,equalizer=f=200:t=q:w=1:g=-4.5,equalizer=f=120:t=q:w=1:g=-2,"
         "equalizer=f=3800:t=q:w=1.5:g=3,deesser=i=0.4,"
         "acompressor=threshold=-24dB:ratio=2.5:attack=8:release=150:makeup=2")


def head():
    d = os.path.join(W, "clips"); os.makedirs(d, exist_ok=True)
    lst, jobs = [], []
    for i, (take, a, b, g) in enumerate(CLIPS):
        z = 1.0 if i % 2 == 0 else 1.12
        cw, ch = int(OW / z) // 2 * 2, int(OH / z) // 2 * 2
        cx, cy = int(OW * ZOOM[0] - cw / 2), int(OH * ZOOM[1] - ch / 2)
        cx, cy = max(0, min(OW - cw, cx)), max(0, min(OH - ch, cy))
        p = os.path.join(d, f"c{i:03d}.mp4")
        lst.append(f"file '{p}'")
        if not os.path.exists(p):
            jobs.append((p, take, a, b, cw, ch, cx, cy))
    def run(j):
        p, take, a, b, cw, ch, cx, cy = j
        if True:
            nf = round((b - a) * FPS)
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a:.4f}", "-i", os.path.join(RAW, take + ".mp4"),
                            "-frames:v", str(nf), "-vf",
                            f"crop={cw}:{ch}:{cx}:{cy},scale={OW}:{OH}:flags=lanczos,eq=contrast=1.04:saturation=1.06,"
                            "colorbalance=rs=0.02:bs=-0.02,fps=30",
                            "-af", f"aresample={SR},asetpts=N/SR/TB,{VOICE},apad,atrim=end_sample={nf * SR // FPS},"
                                   f"afade=t=in:d=0.02,afade=t=out:st={max(0, nf / FPS - 0.03):.4f}:d=0.03",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-threads", "2", "-pix_fmt", "yuv420p",
                            "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", p + ".tmp.mp4"], check=True)
            os.rename(p + ".tmp.mp4", p)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        list(ex.map(run, jobs))
    open(os.path.join(W, "clips.txt"), "w").write("\n".join(lst))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(W, "clips.txt"),
                    "-c:v", "copy", "-an", os.path.join(W, "head.mp4")], check=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(W, "clips.txt"),
                    "-vn", "-c:a", "pcm_s16le", os.path.join(W, "voice.wav")], check=True)
    print("head", DUR)


# ------------------------------------------------------------------ 2. overlays (documents)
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

# (image, start phrase, end phrase or seconds, [(x0,y0,x1,y1) source rects to travel through], caption)
SHOTS = [
    ("mapa", "na esquina da rua", 5.0, [(0, 0, 1382, 1030), (300, 200, 1100, 800)]),
    ("parecer", "o motivo ficou escrito", "encontrados jogando capoeira", [(0, 900, 1350, 1700), (250, 1150, 1250, 1450)]),
    ("rugendas", "ele fez uma imagem", "polícia nunca mostram", [(0, 0, 1683, 1194), (150, 300, 1100, 1000),
                                                                 (1050, 330, 1600, 1000), (560, 380, 1000, 900)]),
    ("rugendas", "agora escuta o texto", "entrem em jogo", [(380, 320, 1200, 950), (0, 0, 1683, 1194)]),
    ("vidigal", "nessa carta", "na frente de todo mundo", [(0, 0, 1441, 1329), (0, 180, 1441, 700), (0, 750, 1441, 1329)]),
    ("pedido", "é esse o documento", "sinal de algum", [(0, 0, 1318, 2067), (250, 560, 1250, 1450)]),
    ("parecer", "confere aqui", "fecha aspas", [(0, 0, 1350, 2033), (300, 950, 1300, 1500)]),
    ("parecer", "abre aspas para exemplo", "referidos capoeiras", [(0, 1350, 1350, 2033), (280, 1750, 1300, 1990)]),
    ("eusebio", "agora olha essa carta", "daí resultam", [(0, 0, 1432, 1783), (380, 520, 1360, 1300)]),
]

CARDS = [  # (text, start phrase, seconds)
    ("438 prisões por capoeira\nRio de Janeiro, 1810–1821", "438", 5.0),
    ("\u201cPARA EXEMPLO\u201d", "isso não é justiça", 3.2),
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
    n = int(dur * FPS)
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
    noise = (np.random.default_rng(1).normal(0, 9, (OH, OW, 1)) + np.array([[[168, 142, 104]]])).clip(0, 255)
    fr = Image.blend(fr, Image.fromarray(noise.astype(np.uint8).repeat(3, 2) if noise.shape[2] == 1 else noise.astype(np.uint8)), 0.25)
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


def plan():
    ev = []
    for img, a, e, rects in SHOTS:
        t0 = find(a)[0] - 0.15
        t1 = t0 + e if isinstance(e, float) else find(e, t0)[1] + 0.9
        ev.append(("doc", img, t0, t1, rects))
    for text, a, dur in CARDS:
        t0 = find(a)[0]
        ev.append(("card", text, t0, t0 + dur, None))
    return sorted(ev, key=lambda x: x[2])


def overlays():
    d = os.path.join(W, "ov"); os.makedirs(d, exist_ok=True)
    for i, (kind, what, t0, t1, rects) in enumerate(plan()):
        p = os.path.join(d, f"o{i:02d}.mp4")
        if kind == "doc":
            kenburns(os.path.join(RES, IMG[what]), rects, t1 - t0, CAP[what], p)
        else:
            card(what, t1 - t0, p)
        print(i, kind, what if kind == "doc" else what.split("\n")[0], f"{t0:.1f}-{t1:.1f}")
    write_ass(os.path.join(W, "pt.ass"))


# ------------------------------------------------------------------ subtitles
LINEFIX = [("foi que ganhou um Rezende de escreve", "foi quem ganhou. Rezende escreve"),
           ("Francisco da Nação", "Francisco de Nação"), ("navio encontrado", "navio ancorado"), ("e dos dedos", "e dos mais escravos"),
           ("que mais três", "e mais três"), ("Você achar junto", "Por se achar junto"),
           ("sinal de algum", "sinal algum"), ("navio em prisão", "navio-prisão"),
           ("navio prisão", "navio-prisão"), ("que a maior vigilância", "aqui a maior vigilância"),
           ("438, prisões", "438 prisões"), ("e sanguentando-as.", "ensanguentando-a."), ("e sanguentando-as", "ensanguentando-a"), ("Pensamos nisso", "Pensa nisso"), ("aconteceu uma frase", "aparece uma frase"), ("degenere e em briga", "degenere em briga"), ("dar com a cabeça no peito do adversário. que deseja", "dar com a cabeça no peito do adversário que deseja")]


def fixline(s):
    for a, b in LINEFIX:
        s = s.replace(a, b)
    return s


def write_ass(path):
    ws = []
    for t0, tk, a, b, g in TL:
        for w in g:
            core = w[2].rstrip(".,?!:")
            txt = FIX.get(w[2], FIX.get(core, core) + w[2][len(core):])
            if txt.startswith("-") and ws:
                ws[-1] = (ws[-1][0], t0 + w[1] - a, ws[-1][2] + txt)
                continue
            ws.append((t0 + w[0] - a, t0 + w[1] - a, txt))
    lines, cur = [], []
    for w in ws:
        cur.append(w)
        txt = " ".join(x[2] for x in cur)
        if len(txt) > 38 or w[2][-1:] in ".?!" or (w[2][-1:] == "," and len(txt) > 22):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)

    def ts(x):
        return f"{int(x // 3600)}:{int(x % 3600 // 60):02}:{x % 60:05.2f}"
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {OW}
PlayResY: {OH}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Lato,58,&H00FFFFFF,&H00FFFFFF,&H38141414,&H00000000,-1,0,0,0,100,100,0.3,0,3,14,0,2,150,150,90,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    for i, l in enumerate(lines):
        a = l[0][0]
        e = min(l[-1][1] + 0.4, lines[i + 1][0][0] if i + 1 < len(lines) else l[-1][1] + 0.4)
        rows.append(f"Dialogue: 0,{ts(a)},{ts(e)},Sub,,0,0,0,,{fixline(' '.join(x[2] for x in l))}")
    open(path, "w").write(head + "\n".join(rows) + "\n")
    # plain SRT too, for YouTube upload
    def st(x):
        return f"{int(x // 3600):02}:{int(x % 3600 // 60):02}:{int(x % 60):02},{int(x * 1000 % 1000):03}"
    srt = [f"{i + 1}\n{st(l[0][0])} --> {st(l[-1][1] + 0.3)}\n{fixline(' '.join(x[2] for x in l))}\n" for i, l in enumerate(lines)]
    open(os.path.join(OUT, "francisco_pt.srt"), "w").write("\n".join(srt))


# ------------------------------------------------------------------ 3. audio
def load(name):
    sr, x = wavfile.read(os.path.join(MUS, name + ".wav"))
    x = x.astype(np.float32) / 32768
    return x if x.ndim == 2 else np.stack([x, x], 1)


def db(g):
    return 10 ** (g / 20)


def audio():
    sr, v = wavfile.read(os.path.join(W, "voice.wav"))
    v = v.astype(np.float32) / 32768
    TAIL = 4.0
    n = len(v) + int(TAIL * SR)
    v = np.concatenate([v, np.zeros((n - len(v), 2), np.float32)])
    total = n / SR
    T = lambda p, after=0.0: find(p, after)[0]
    MUSIC = [  # (stem, start, end, offset, dB, fade in, fade out)
        ("drone", 0.0, T("no último vídeo") + 1, 0.0, -18, 0.5, 2.5),
        ("angola", T("antes da história") - 1, T("porém, a polícia") + 1, 0.0, -14, 2.0, 2.0),
        ("drone", T("porém, a polícia") - 0.5, T("o pedido foi negado") + 2, 10.0, -19, 2.0, 2.0),
        ("drone", T("o pedido foi negado") + 2, T("infelizmente francisco", 600) + 1, 40.0, -20, 3.0, 2.0),
        ("angola", T("infelizmente francisco", 600) - 0.5, T("agora, olha essa carta") + 1, 40.0, -15, 2.0, 2.0),
        ("drone", T("agora, olha essa carta") - 0.5, T("então, o que a gente") + 1, 0.0, -18, 2.0, 2.0),
        ("roda", T("hoje, quando a gente") - 0.3, total, 10.0, -12, 1.5, 3.5),
    ]
    mono = np.abs(sosfilt(butter(2, [150, 4000], "bandpass", fs=SR, output="sos"), v.mean(1)))
    hop = SR // 100
    fr = mono[: len(mono) // hop * hop].reshape(-1, hop)
    act = (20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-6) > -42).astype(float)
    env = np.zeros_like(act)
    up, dn = 1 - math.exp(-1 / 2.5), 1 - math.exp(-1 / 45)
    for i in range(1, len(act)):
        env[i] = env[i - 1] + (up if act[i] > env[i - 1] else dn) * (act[i] - env[i - 1])
    duck = np.interp(np.arange(n) / hop, np.arange(len(env)), db(-8) ** env)
    bed = np.zeros((n, 2), np.float32)
    for name, a, e, off, g, fi, fo in MUSIC:
        x = load(name)
        L, o = int((e - a) * SR), int(off * SR)
        seg = np.concatenate([x[o:]] + [x] * 6)[:L].copy()
        t = np.arange(L) / SR
        f = np.minimum(np.clip(t / fi, 0, 1), np.clip((e - a - t) / fo, 0, 1))
        seg *= (f ** 1.5)[:, None] * db(g - 2)
        i0 = int(a * SR)
        bed[i0:i0 + L] += seg[: n - i0]
    bed *= duck[:, None]
    fx = np.zeros((n, 2), np.float32)
    for kind, what, t0, t1, r in plan():
        x = load("whoosh" if kind == "doc" else "boom") * db(-16 if kind == "doc" else -11)
        i0 = int(max(t0 - (0.45 if kind == "doc" else 0), 0) * SR)
        L = min(len(x), n - i0)
        fx[i0:i0 + L] += x[:L]
    t = np.arange(n) / SR
    out = (v + bed + fx) * np.clip((total - t) / 3.0, 0, 1)[:, None]
    tmp = os.path.join(W, "mix_raw.wav")
    wavfile.write(tmp, SR, out.astype(np.float32))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-c:a", "pcm_s16le", os.path.join(W, "mix.wav")], check=True)
    print("audio", total)


# ------------------------------------------------------------------ 4. final
def final(t0=None, t1=None, out=None):
    ev = plan()
    inputs = ["-i", os.path.join(W, "head.mp4")]
    for i in range(len(ev)):
        inputs += ["-i", os.path.join(W, "ov", f"o{i:02d}.mp4")]
    inputs += ["-i", os.path.join(W, "mix.wav")]
    g = "[0:v]tpad=stop_mode=clone:stop_duration=4[b0];"
    last = "b0"
    for i, (kind, what, a, e, r) in enumerate(ev):
        g += (f"[{i + 1}:v]setpts=PTS-STARTPTS+{a:.3f}/TB,fade=in:st={a:.3f}:d=0.35:alpha=1,"
              f"fade=out:st={e - 0.35:.3f}:d=0.35:alpha=1,format=yuva420p[o{i}];"
              f"[{last}][o{i}]overlay=enable='between(t,{a:.3f},{e:.3f})':eof_action=pass[b{i + 1}];")
        last = f"b{i + 1}"
    total = DUR + 4.0
    subs = "" if os.environ.get("NOSUBS") else f"subtitles={os.path.join(W, 'pt.ass')},"
    g += (f"[{last}]{subs}vignette=angle=PI/6,"
          f"fade=in:st=0:d=0.5,fade=out:st={total - 2.5:.2f}:d=2.5[v]")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-stats", "-y"] + inputs + [
        "-filter_complex", g, "-map", "[v]", "-map", f"{len(ev) + 1}:a"]
    if t0 is not None:
        cmd += ["-ss", str(t0), "-to", str(t1)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", "-t", f"{total:.2f}", out or os.path.join(OUT, "francisco_pt.mp4")]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "plan":
        print(f"{len(CLIPS)} clips, {DUR:.1f}s")
        for kind, what, t0, t1, r in plan():
            print(kind, what.split(chr(10))[0], f"{t0:.1f}-{t1:.1f}")
    else:
        {"head": head, "overlays": overlays, "audio": audio, "final": final}[a]()
