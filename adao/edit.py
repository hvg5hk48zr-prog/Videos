"""Edit the Adão (1789) YouTube video from the two raw takes.

Usage:  python3 edit.py plan     # build EDL, subtitles and cards (fast)
        python3 edit.py clips    # render the trimmed clips (slow)
        python3 edit.py final    # concat + cards (+ burned PT subs version)

Inputs:  raw/take_A.mp4, raw/take_B.mp4 (iPhone, HLG/Dolby Vision, stored rotated)
         work/take_A.json, work/take_B.json (faster-whisper word timings)
Outputs: out/adao_1789_pt_subs.mp4   (PT subtitles burned in)
         out/adao_1789_clean.mp4     (cards only, upload the .srt as a caption track)
         out/adao_1789_pt.srt
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, WORK, OUT = (os.path.join(HERE, d) for d in ("raw", "work", "out"))
FPS = 24
GAP_MAX = 0.55      # pauses longer than this get tightened
PAD_IN, PAD_OUT = 0.14, 0.26
ZOOM = {"A": 1.08, "B": 1.14}  # punch-in on alternate cuts (take A is already framed closer)
FACE = {"A": (0.52, 0.47), "B": (0.46, 0.42)}  # face centre in the rotated 16:9 frame

# (take, source start, source end, Portuguese subtitle). Order = edit order.
CUES = [
    ("A", 1.4, 12.32, "500 chibatadas. Dois anos de trabalhos forçados. Segundo um historiador brasileiro, essa foi a punição"),
    ("A", 12.32, 19.18, "dada a um homem escravizado no Rio de Janeiro, em 1789. Ele tinha sido inocentado"),
    ("A", 19.18, 25.6, "pela morte de outro homem, mas as autoridades tinham outra coisa contra ele."),
    ("A", 28.0, 36.6, "Então, a primeira vez que a história escreveu o nome de um de nós, não foi para celebrá-lo. Foi para puni-lo."),
    ("A", 46.0, 59.3, "Eu sou o Caju, aqui é o Capoeira com Caju, e hoje quero contar a história do Adão: o que o documento realmente diz, o que ele não diz, e por que todo capoeirista deveria conhecer o nome dele."),
    ("B", 77.84, 84.28, "Mas existe algo profundamente desconfortável na história dessa expressão cultural."),
    ("B", 87.54, 95.62, "Porque o mesmo país que hoje celebra a capoeira já prendeu pessoas por praticá-la."),
    ("B", 97.28, 103.84, "E isso levanta uma pergunta que vai muito além de uma simples arte marcial."),
    ("B", 120.08, 131.5, "Vamos ao cenário. Brasil, no ano de 1789. O Brasil é uma colônia portuguesa, e o Rio de Janeiro é a capital."),
    ("B", 132.06, 141.08, "Uma cidade portuária cheia de africanos escravizados e seus descendentes, trabalhando no cais,"),
    ("B", 141.92, 146.96, "carregando peso pelas ruas, vendendo nos mercados."),
    ("B", 147.7, 153.52, "A escravidão no Brasil ainda vai durar mais 99 anos. Imagina isso."),
    ("B", 154.18, 166.96, "Nesse mesmo ano, do outro lado do oceano, a multidão em Paris vai tomar a Bastilha em nome da liberdade."),
    ("B", 166.96, 172.88, "No Rio, liberdade não é uma opção para gente como o nosso Adão."),
    ("B", 174.84, 177.3, "Então, o que sabemos sobre ele?"),
    ("B", 180.76, 186.46, "O documento descreve o Adão como pardo: um homem escravizado, de origem mista."),
    ("B", 187.68, 191.64, "O dono dele era um homem chamado Manoel Cardoso Fontes."),
    ("B", 191.64, 203.78, "O Adão foi preso junto com outros homens depois de uma briga entre capoeiras em que alguém morreu."),
    ("B", 209.2, 217.92, "E aqui fica interessante: quando o caso foi revisto, o tribunal concluiu que o Adão não tinha nada a ver com aquela morte."),
    ("B", 217.92, 229.32, "Ele era inocente da acusação de assassinato, mas também confirmaram outra coisa: que o Adão era capoeirista."),
    ("B", 230.42, 242.56, "E só por isso, ele foi condenado a 500 chibatadas e dois anos de trabalhos forçados em obras públicas."),
    ("B", 245.26, 253.62, "Pensa nisso. Ele não foi condenado por um crime que cometeu. Foi condenado por quem ele era."),
    ("B", 256.36, 258.56, "Aí a história dá outra volta."),
    ("B", 260.54, 265.76, "O dono do Adão escreveu ao rei pedindo perdão."),
    ("B", 267.5, 272.22, "E não porque o castigo era cruel ou injusto."),
    ("B", 273.54, 282.72, "O argumento do dono era que ele era um homem pobre, que dependia do dinheiro que o Adão trazia."),
    ("B", 284.9, 293.8, "Em 25 de abril de 1789, o tribunal aceitou o pedido do dono."),
    ("B", 296.5, 303.22, "Então nem o perdão era de fato para o Adão. Era para o homem que era dono dele."),
    ("B", 305.82, 309.9, "Depois disso, o documento silencia."),
    ("B", 310.4, 312.78, "Não sabemos o que aconteceu com o Adão depois."),
    ("B", 313.68, 321.2, "Quanto tempo ele viveu, se um dia ficou livre, ou se continuou jogando capoeira."),
    ("B", 322.2, 327.36, "Essa é a verdade, e eu não vou inventar um final para ele."),
    ("B", 331.7, 337.82, "Talvez você esteja se perguntando como a gente sabe disso."),
    ("B", 339.86, 347.0, "Por mais de 200 anos, o registro ficou nos papéis do tribunal de apelação colonial,"),
    ("B", 348.44, 353.84, "o Tribunal da Relação."),
    ("B", 355.04, 365.02, "O historiador Nireu Cavalcanti encontrou o documento no Arquivo Nacional, no Rio, e publicou a descoberta em 1999."),
    ("B", 367.4, 376.0, "Você vai encontrar sites dizendo que isso saiu no Jornal do Brasil em 1789."),
    ("B", 378.86, 387.0, "Mas o Jornal do Brasil só passou a existir em 1891. A notícia saiu em 1999."),
    ("B", 390.14, 392.26, "E mais uma coisa, porque é importante."),
    ("B", 395.9, 401.0, "Esse registro não quer dizer que o Adão foi o primeiro capoeirista da história."),
    ("B", 401.74, 403.18, "Na verdade, quer dizer o contrário."),
    ("B", 404.18, 411.04, "O tribunal usou a palavra \"capoeira\" como se todo mundo já soubesse o que significava."),
    ("B", 413.26, 418.32, "Isso mostra que a capoeira já estava nas ruas do Rio."),
    ("B", 421.1, 428.98, "Já era conhecida, já era temida, já era punida, antes de alguém escrever sobre ela."),
    ("B", 434.22, 438.3, "O Adão é só o primeiro cujo nome sobreviveu."),
    ("B", 442.08, 445.66, "E a punição não parou em 1789."),
    ("B", 447.88, 455.9, "Em 1890, a nova República colocou a capoeira diretamente no Código Penal."),
    ("B", 456.84, 461.58, "Durante décadas, jogar capoeira na rua podia dar cadeia."),
    ("B", 463.18, 465.74, "Agora, olha onde a gente está."),
    ("B", 466.06, 475.86, "Em 2008, o IPHAN, instituto nacional do patrimônio, registrou oficialmente a roda de capoeira"),
    ("B", 477.36, 483.58, "e o ofício dos mestres de capoeira como patrimônio cultural do Brasil."),
    ("B", 484.58, 494.9, "Em 2014, a UNESCO reconheceu a roda de capoeira como Patrimônio Cultural Imaterial da Humanidade."),
    ("B", 496.32, 497.62, "Uma grande conquista."),
    ("B", 501.58, 505.18, "Então a capoeira foi registrada na história duas vezes."),
    ("B", 505.18, 513.58, "A primeira, em 1789, como crime, com o nome do Adão no processo."),
    ("B", 514.0, 521.18, "A segunda, 219 anos depois, como tesouro, finalmente reconhecido."),
    ("B", 524.0, 526.76, "E é por isso que eu quis contar a história do Adão."),
    ("B", 527.22, 533.64, "Quando pensamos nos que vieram antes de nós, normalmente pensamos nos grandes mestres,"),
    ("B", 534.5, 536.58, "Mestre Bimba e Mestre Pastinha."),
    ("B", 538.12, 548.26, "Mas antes de todos eles, houve pessoas como o Adão, cujos nomes só sobreviveram porque um tribunal decidiu puni-las."),
    ("B", 550.44, 553.84, "Se essa história era nova pra você, compartilha com os seus amigos."),
    ("B", 554.42, 557.42, "Compartilha com alguém do seu grupo e me conta nos comentários:"),
    ("B", 558.26, 561.5, "você já tinha ouvido falar do Adão na capoeira?"),
    ("B", 562.7, 566.48, "Se inscreve se quiser mais da história por trás da roda."),
    ("B", 567.62, 571.62, "E da próxima vez que jogar, pensa nele por um segundo."),
    ("B", 572.72, 573.4, "Axé!"),
]
TAIL = 1.4  # seconds kept after the last word

# On-screen cards: (take, source time, text, optional source end)
CARDS = [
    ("A", 1.5, "500 CHIBATADAS"),
    ("A", 13.0, "RIO DE JANEIRO · 1789"),
    ("B", 120.5, "BRASIL COLÔNIA · 1789"),
    ("B", 154.5, "PARIS · 14 DE JULHO DE 1789"),
    ("B", 187.7, "DONO: MANOEL CARDOSO FONTES"),
    ("B", 233.0, "500 CHIBATADAS + 2 ANOS DE TRABALHOS FORÇADOS"),
    ("B", 285.0, "25 DE ABRIL DE 1789"),
    ("B", 348.4, "ARQUIVO NACIONAL · TRIBUNAL DA RELAÇÃO"),
    ("B", 355.1, "NIREU CAVALCANTI · 1999"),
    ("B", 367.5, "MITO: \"JORNAL DO BRASIL, 1789\""),
    ("B", 378.9, "FATO: FUNDADO EM 1891 · NOTÍCIA EM 1999"),
    ("B", 447.9, "CÓDIGO PENAL DE 1890 · ART. 402"),
    ("B", 466.1, "IPHAN · 2008 · PATRIMÔNIO DO BRASIL"),
    ("B", 484.6, "UNESCO · 2014 · PATRIMÔNIO DA HUMANIDADE"),
    ("B", 505.2, "1789 · CRIME"),
    ("B", 514.0, "2008 · PATRIMÔNIO"),
    ("B", 534.5, "MESTRE BIMBA · MESTRE PASTINHA"),
]
CARD_DUR = 4.5


def snap(t):
    return round(t * FPS) / FPS


def load_words(take):
    segs = json.load(open(os.path.join(WORK, f"take_{take}.json")))
    return [w for s in segs for w in s["words"]]


def build_plan():
    words = {t: load_words(t) for t in "AB"}
    dur = {}
    for t in "AB":
        p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            os.path.join(RAW, f"take_{t}.mp4")], capture_output=True, text=True)
        dur[t] = float(p.stdout)

    # 1. words per cue, in edit order
    cue_words = []
    for take, a, b, pt in CUES:
        ws = [dict(w, take=take) for w in words[take] if a - 0.05 <= w["s"] < b - 0.02]
        assert ws, (take, a, b)
        cue_words.append(ws)

    # 2. clips: split the word stream at long pauses and wherever the source jumps
    flat = [w for ws in cue_words for w in ws]
    groups, cur = [], [flat[0]]
    for prev, w in zip(flat, flat[1:]):
        jump = w["take"] != prev["take"] or w["s"] < prev["e"] - 0.01
        if jump or w["s"] - prev["e"] > GAP_MAX:
            groups.append(cur); cur = [w]
        else:
            cur.append(w)
    groups.append(cur)

    clips = []
    for i, g in enumerate(groups):
        take = g[0]["take"]
        s = max(0.0, g[0]["s"] - PAD_IN)
        e = g[-1]["e"] + (TAIL if i == len(groups) - 1 else PAD_OUT)
        if i + 1 < len(groups) and groups[i + 1][0]["take"] == take and groups[i + 1][0]["s"] > g[-1]["e"]:
            e = min(e, groups[i + 1][0]["s"] - PAD_IN)  # never overlap the next clip's lead-in
        e = min(e, dur[take])
        s, e = snap(s), snap(e)
        clips.append({"take": take, "s": s, "e": e})

    # alternate the punch-in at each cut
    for i, c in enumerate(clips):
        c["zoom"] = ZOOM[c["take"]] if i % 2 else 1.0

    # 3. map source time -> output time
    offs, t = [], 0.0
    for c in clips:
        offs.append(t); t += c["e"] - c["s"]
    total = t

    def to_out(take, ts):
        for c, o in zip(clips, offs):
            if c["take"] == take and c["s"] - 1e-6 <= ts <= c["e"] + 1e-6:
                return o + ts - c["s"]
        # inside a removed pause: snap to the next clip start of that take
        best = None
        for c, o in zip(clips, offs):
            if c["take"] == take and c["s"] >= ts and (best is None or c["s"] < best[0]):
                best = (c["s"], o)
        return best[1] if best else None

    # 4. subtitles: split long cues in two, timed by the spoken words
    subs = []
    for (take, a, b, pt), ws in zip(CUES, cue_words):
        parts = split_text(pt)
        n = len(ws)
        bounds, acc = [0], 0
        total_chars = sum(len(p) for p in parts)
        for p in parts[:-1]:
            acc += len(p)
            bounds.append(max(1, min(n - 1, round(n * acc / total_chars))))
        bounds.append(n)
        for k, p in enumerate(parts):
            w0, w1 = ws[bounds[k]], ws[bounds[k + 1] - 1]
            subs.append([to_out(take, w0["s"]), to_out(take, w1["e"]) + 0.35, p])
    subs.sort(key=lambda x: x[0])
    for i in range(len(subs) - 1):
        subs[i][1] = min(subs[i][1], subs[i + 1][0] - 0.04)
    subs[-1][1] = min(subs[-1][1], total)

    cards = []
    for take, ts, text in CARDS:
        o = to_out(take, ts)
        cards.append([o, o + CARD_DUR, text])
    cards.sort()
    for i in range(len(cards) - 1):
        cards[i][1] = min(cards[i][1], cards[i + 1][0] - 0.1)

    plan = {"clips": clips, "total": total, "subs": subs, "cards": cards}
    json.dump(plan, open(os.path.join(WORK, "plan.json"), "w"), indent=1, ensure_ascii=False)
    os.makedirs(OUT, exist_ok=True)
    write_srt(subs, os.path.join(OUT, "adao_1789_pt.srt"))
    write_ass(subs, cards, os.path.join(WORK, "subs_cards.ass"))
    write_ass([], cards, os.path.join(WORK, "cards.ass"))
    print(f"{len(clips)} clips, {total:.1f}s ({total/60:.1f} min), {len(subs)} subtitle cues, {len(cards)} cards")
    return plan


NO_BREAK = ("Rio de", "de Janeiro", "Jornal do", "do Brasil", "Mestre", "Cardoso", "Nireu", "Código", "Patrimônio Cultural")


def break_score(t, i, mid):
    score = abs(i - mid)
    if t[i - 1] in ".:;?!":
        score -= 18
    elif t[i - 1] == ",":
        score -= 10
    if any(t[:i].endswith(p.split(" ")[0]) and t[i + 1:].startswith(p.split(" ")[1]) for p in NO_BREAK if " " in p):
        score += 40
    if t[:i].split(" ")[-1].lower() in ("o", "a", "os", "as", "de", "do", "da", "no", "na", "em", "e", "um", "uma", "que", "com", "para", "por"):
        score += 8
    return score


def split_text(t, limit=74):
    if len(t) <= limit:
        return [t]
    mid = len(t) / 2
    best = None
    for i, ch in enumerate(t):
        if ch == " " and i > 0:
            score = break_score(t, i, mid)
            if best is None or score < best[0]:
                best = (score, i)
    i = best[1]
    return split_text(t[:i].strip(), limit) + split_text(t[i + 1:].strip(), limit)


def ts_srt(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def ts_ass(t):
    cs = int(round(t * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def wrap2(t, width=42):
    if len(t) <= width:
        return [t]
    mid = len(t) / 2
    cands = [i for i, c in enumerate(t) if c == " " and max(i, len(t) - i - 1) <= 44]
    if not cands:
        cands = [i for i, c in enumerate(t) if c == " "]
    i = min(cands, key=lambda i: break_score(t, i, mid))
    return [t[:i], t[i + 1:]]


def write_srt(subs, path):
    with open(path, "w", encoding="utf-8") as f:
        for n, (a, b, t) in enumerate(subs, 1):
            f.write(f"{n}\n{ts_srt(a)} --> {ts_srt(b)}\n" + "\n".join(wrap2(t)) + "\n\n")


def write_ass(subs, cards, path):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter SemiBold,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,3.2,1.5,2,160,160,60,1
Style: Card,Inter ExtraBold,50,&H0000D7FF,&H00FFFFFF,&H00000000,&HB4101010,0,0,0,0,100,100,1.5,0,3,14,0,7,70,70,64,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for a, b, t in cards:
            f.write(f"Dialogue: 1,{ts_ass(a)},{ts_ass(b)},Card,,0,0,0,,{{\\fad(200,250)}}{t}\n")
        for a, b, t in subs:
            text = r"\N".join(wrap2(t))
            f.write(f"Dialogue: 0,{ts_ass(a)},{ts_ass(b)},Sub,,0,0,0,,{text}\n")


TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=mobius:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def vf_for(zoom, take):
    chain = ["transpose=1", TONEMAP]
    if zoom > 1.0:
        W, H = 2560, 1440  # frame size after transpose
        cw, ch = round(W / zoom / 2) * 2, round(H / zoom / 2) * 2
        cx = max(0, min(W - cw, round(W * FACE[take][0] - cw / 2)))
        cy = max(0, min(H - ch, round(H * FACE[take][1] - ch / 2)))
        chain.append(f"crop={cw}:{ch}:{cx}:{cy}")
    chain.append("scale=1920:1080:flags=lanczos,setsar=1,fps=24")
    return ",".join(chain)


def render_clips(plan):
    cdir = os.path.join(WORK, "clips"); os.makedirs(cdir, exist_ok=True)
    lst = []
    for i, c in enumerate(plan["clips"]):
        out = os.path.join(cdir, f"c{i:03}.mkv"); lst.append(out)
        if os.path.exists(out):
            continue
        d = c["e"] - c["s"]
        fade = min(0.012, d / 4)
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{c['s']:.4f}", "-i", os.path.join(RAW, f"take_{c['take']}.mp4"),
               "-t", f"{d:.4f}", "-vf", vf_for(c["zoom"], c["take"]),
               "-af", f"aresample=48000,afade=t=in:d={fade},afade=t=out:st={d - fade:.4f}:d={fade}",
               "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p",
               "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out + ".tmp.mkv"]
        subprocess.run(cmd, check=True)
        os.rename(out + ".tmp.mkv", out)
        print(f"clip {i + 1}/{len(plan['clips'])}", flush=True)
    with open(os.path.join(WORK, "concat.txt"), "w") as f:
        for p in lst:
            f.write(f"file '{p}'\n")


def final(plan):
    joined = os.path.join(WORK, "joined.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(WORK, "concat.txt"),
                    "-c", "copy", joined], check=True)
    afilt = "highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=9"
    total = plan["total"]
    for name, ass in (("adao_1789_pt_subs.mp4", "subs_cards.ass"), ("adao_1789_clean.mp4", "cards.ass")):
        vf = f"subtitles={os.path.join(WORK, ass)}:fontsdir=/usr/share/fonts/opentype/inter,fade=t=out:st={total - 0.8:.3f}:d=0.8"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-vf", vf,
                        "-af", afilt + f",afade=t=out:st={total - 0.8:.3f}:d=0.8",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.join(OUT, name)], check=True)
        print("wrote", name, flush=True)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "plan"
    plan = build_plan()
    if step in ("clips", "all"):
        render_clips(plan)
    if step in ("final", "all"):
        final(plan)
