"""Corrected English captions (.srt) for the Adão v2 video, from the whisper
word timings, with mis-heard names and phrases fixed.
Usage: python3 en_subs.py OUT.srt
"""
import json, re, sys, os

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")


def words():
    d = json.load(open(os.path.join(W, "final.json")))
    ws = [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]
    # 255-303 s re-transcribed (the first pass dropped words around 285-298)
    fix = json.load(open(os.path.join(W, "seg255.json")))
    fw = [(w["w"].strip(), w["s"] + 255, w["e"] + 255) for s in fix for w in s["words"]]
    fw = [w for w in fw if 255.3 <= w[1] < 303.4]
    ws = [w for w in ws if w[1] < 255.3 or w[1] >= 303.4]
    return sorted(ws + fw, key=lambda w: w[1])


# phrase fixes: (regex on the joined text, replacement). Applied to the whole
# transcript; word timings are re-mapped by character position.
FIXES = [
    (r"\bAdam's\b", "Adão's"), (r"\bAdam\b", "Adão"),
    (r"that was a punishment", "that was the punishment"),
    (r"that was something else", "there was something else"),
    (r"African ?-delivered", "African-derived"),
    (r"He's living in Brazil one and for another 99 years", "Slavery in Brazil would go on for another 99 years"),
    (r"storm the bassoon", "storm the Bastille"),
    (r"Liberty", "liberty"),
    (r"Pardo", "pardo"),
    (r"Manuel Cardoso Fonchis", "Manoel Cardoso Fontes"),
    (r"And here where it gets", "And here's where it gets"),
    (r"because the crime that he committed", "because of a crime that he committed"),
    (r"because for who he was", "because of who he was"),
    (r"because of the punishment that was cruel", "because the punishment was cruel"),
    (r"the man who owned after that fact\. The document court goes quiet",
     "the man who owned him. After that, the court document goes quiet"),
    (r"how we even know about for more than 200 years the record set in",
     "how we even know about this. For more than 200 years, the record sat in"),
    (r"colonial appeals, the relation, Tribunal da Relação", "colonial appeals court, the Tribunal da Relação"),
    (r"Nireu Cavalcanti founded in the National Archive", "Nireu Cavalcanti found it in the National Archives"),
    (r"You can search in the websites saying that this and was reported in the Journal of Brazil back in 1789\. The Journal of Brazil",
     "You can find websites saying that this was reported in the Jornal do Brasil back in 1789. But the Jornal do Brasil"),
    (r"1891 so the news", "1891. So the news"),
    (r"doesn't say or doesn't mean", "doesn't say, or mean,"),
    (r"pulling Capoeira", "playing capoeira"),
    (r"called IFAN", "called IPHAN"),
    (r"the Hoda de Capoeira circle", "the Roda de Capoeira"),
    (r"Brazilian Hoda, Capoeira Hoda,", "Brazilian roda, the Roda de Capoeira,"),
    (r"the Hoda\b", "the roda"),
    (r"Mr\. Bimba and Mr\. Pastina", "Mestre Bimba and Mestre Pastinha"),
    (r"because court decided", "because a court decided"),
    (r"Asher!", "Axé!"),
    (r"Capoeira com Caju", "CAPOEIRA_COM_CAJU"),
    (r"\bCapoeiras\b", "capoeiras"), (r"\bCapoeiristas?\b", lambda m: m.group(0).lower()),
    (r"\bCapoeira\b", "capoeira"),
    (r"CAPOEIRA_COM_CAJU", "Capoeira com Caju"),
    (r"Roda de capoeira", "Roda de Capoeira"),
    # keep names on one line / in one caption (non-breaking spaces)
    (r"(Jornal do Brasil|Rio de Janeiro|Mestre Bimba|Mestre Pastinha|Tribunal da Relação|Roda de Capoeira|"
     r"Capoeira com Caju|Manoel Cardoso Fontes|Nireu Cavalcanti|court case)",
     lambda m: m.group(0).replace(" ", "\u00a0")),
    (r"Moreover, the punishment", "And the punishment"),
    (r"the history twice", "history twice"),
]


def fixed_tokens():
    ws = words()
    text, spans = "", []
    for w, s, e in ws:
        if text:
            text += " "
        spans.append((len(text), len(text) + len(w), s, e))
        text += w
    # apply fixes while keeping a char->time map
    times = [None] * len(text)
    for a, b, s, e in spans:
        for i in range(a, b):
            times[i] = s + (e - s) * (i - a) / max(b - a, 1)
    for pat, rep in FIXES:
        out, ot, pos = "", [], 0
        for m in re.finditer(pat, text):
            out += text[pos:m.start()]; ot += times[pos:m.start()]
            r = rep(m) if callable(rep) else m.expand(rep)
            seg = times[m.start():m.end()]
            known = [t for t in seg if t is not None]
            t0 = known[0] if known else None
            t1 = known[-1] if known else None
            out += r
            for i in range(len(r)):
                ot.append(None if r[i] == " " or t0 is None else t0 + (t1 - t0) * i / max(len(r) - 1, 1))
            pos = m.end()
        out += text[pos:]; ot += times[pos:]
        text, times = out, ot
    toks, i = [], 0
    for m in re.finditer(r"[^ ]+", text):
        ts = [t for t in times[m.start():m.end()] if t is not None]
        if not ts:   # e.g. a word added by a fix: borrow the neighbour's time
            prev = toks[-1][2] if toks else 0.0
            ts = [prev, prev]
        toks.append((m.group(0), ts[0], ts[-1]))
    return toks


def cues(toks, maxc=84, maxd=6.0):
    out, cur = [], []
    for k, t in enumerate(toks):
        cur.append(t)
        txt = " ".join(x[0] for x in cur)
        nxt = toks[k + 1] if k + 1 < len(toks) else None
        gap = nxt[1] - t[2] if nxt else 9
        end_sent = t[0][-1] in ".!?"
        soft = t[0][-1] in ",;:"
        too_long = nxt and len(txt) + 1 + len(nxt[0]) > maxc
        dur = t[2] - cur[0][1]
        if not nxt or gap > 0.6 or (end_sent and len(txt) > 25) or (soft and len(txt) > 50) \
                or too_long or dur > maxd:
            out.append([cur[0][1], t[2], txt])
            cur = []
    for i, c in enumerate(out):     # hold each cue a bit, never over the next
        nxt = out[i + 1][0] if i + 1 < len(out) else c[1] + 2
        c[1] = min(max(c[1] + 0.35, c[0] + 1.0), nxt - 0.04)
    return out


def two_lines(t, n=42):
    if len(t) <= n:
        return t
    w = t.split(" ")
    best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return " ".join(w[:best]) + "\n" + " ".join(w[best:])


def ts(v):
    ms = int(round(v * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


if __name__ == "__main__":
    cs = cues(fixed_tokens())
    with open(sys.argv[1], "w") as f:
        prev_end = "."
        for i, (a, b, t) in enumerate(cs, 1):
            if prev_end in ".!?":
                t = t[0].upper() + t[1:]
            prev_end = t[-1]
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{two_lines(t).replace(chr(160), ' ')}\n\n")
    print(len(cs), "cues")
