"""Apply manual corrections to the OCR'd SRT (checked against frames)."""
import re, sys
FIX = {
    "Eusou o Caju.": "Eu sou o Caju.",
    "ebra a capoeira": "celebra a capoeira",
    "a 500 chibatac": "a 500 chibatadas",
    "anos de trabalho forçado": "e dois anos de trabalho forçado",
    "em obras públic": "em obras públicas.",
    ") tribunal aceitou o pedido do senhor de Adão.": "o tribunal aceitou o pedido do senhor de Adão.",
    "ento ficou guardado nos arquivos": "o documento ficou guardado nos arquivos",
    "da justiça coloni": "da justiça colonial,",
    "só surgiu em 189": "só surgiu em 1891.",
    "À primeira, em 1789,": "A primeira, em 1789,",
}
ADD = [(388.2, 389.7, "com o nome de Adão")]

def parse(t):
    out = []
    for b in t.strip().split("\n\n"):
        l = b.split("\n")
        a, c = l[1].split(" --> ")
        f = lambda x: int(x[:2])*3600 + int(x[3:5])*60 + int(x[6:8]) + int(x[9:])/1000
        out.append([f(a), f(c), " ".join(l[2:])])
    return out

def ts(t):
    ms = int(round(t*1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

cues = parse(open(sys.argv[1]).read())
for c in cues:
    c[2] = FIX.get(c[2], c[2])
cues += [list(x) for x in ADD]
cues.sort()
with open(sys.argv[2], "w") as fh:
    for i, (a, b, t) in enumerate(cues, 1):
        fh.write(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
print(len(cues))
