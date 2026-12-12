"""Recover the burned-in Portuguese subtitles of the user's edit as an SRT.

Compares the subtitled export with the clean export frame by frame (10 fps),
finds where the subtitle box is, groups frames that show the same text mask,
and OCRs one frame per cue with Tesseract (por).
Usage: python3 ocr_subs.py SUBBED.mp4 CLEAN.mp4 OUT.srt
"""
import subprocess, sys, numpy as np
from PIL import Image
import pytesseract

FPS = 10
W, H = 1280, 720
Y0 = 430          # only look at the bottom of the frame
RH = H - Y0


def frames(path):
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path,
           "-vf", f"fps={FPS},crop={W}:{RH}:0:{Y0}", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * RH * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(RH, W, 3)


def text_mask(sub, clean):
    diff = np.abs(sub.astype(int) - clean.astype(int)).sum(2)
    box = diff > 40
    if box.sum() < 1500:
        return None, None
    white = (sub.min(2) > 200) & box
    if white.sum() < 150:
        return None, None
    dark = (clean.astype(int) - sub.astype(int)).sum(2) > 45
    rows = np.nonzero(dark.mean(1) > 0.12)[0]
    cols = None
    if len(rows) >= 15:
        y0, y1 = rows.min(), rows.max()
        cols = np.nonzero(dark[y0:y1 + 1].mean(0) > 0.45)[0]
    if cols is None or len(cols) < 40:
        # box over an already dark background: locate the bright text itself
        txt = (sub.min(2) > 200) & (diff > 120)
        r = np.nonzero(txt.sum(1) > 3)[0]
        if len(r) < 10:
            return None, None
        y0, y1 = max(0, r.min() - 10), min(RH - 1, r.max() + 10)
        c = np.nonzero(txt[y0:y1 + 1].sum(0) > 0)[0]
        if len(c) < 20:
            return None, None
        cols = np.arange(max(0, c.min() - 12), min(W, c.max() + 13))
    bb = (cols.min(), y0, cols.max(), y1)
    white = np.zeros_like(white); white[y0:y1 + 1, bb[0]:bb[2] + 1] = (sub.min(2) > 200)[y0:y1 + 1, bb[0]:bb[2] + 1]
    return white, bb


def ocr(sub, bb):
    x0, y0, x1, y1 = bb
    crop = sub[y0 + 2:y1 - 1, x0 + 3:x1 - 2]
    g = crop.min(2)
    img = Image.fromarray(np.where(g > 170, 0, 255).astype(np.uint8))
    img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
    t = pytesseract.image_to_string(img, lang="por", config="--psm 6")
    return " ".join(t.split())


def main(subbed, clean, out):
    cues = []  # [start_idx, end_idx, mask, frame, bb]
    for i, (s, c) in enumerate(zip(frames(subbed), frames(clean))):
        m, bb = text_mask(s, c)
        if m is None:
            continue
        if cues and cues[-1][1] == i - 1:
            pm = cues[-1][2]
            inter = (m & pm).sum(); uni = (m | pm).sum()
            if uni and inter / uni > 0.6:
                cues[-1][1] = i
                continue
        cues.append([i, i, m, s.copy(), bb])
    lines = []
    k = 0
    for st, en, m, f, bb in cues:
        if en - st < 2:          # flicker, < 0.3 s
            continue
        txt = ocr(f, bb)
        if not txt:
            continue
        k += 1
        lines.append((k, st / FPS, (en + 1) / FPS, txt))
    def ts(t):
        ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m_, ms = divmod(ms, 60000); s_, ms = divmod(ms, 1000)
        return f"{h:02}:{m_:02}:{s_:02},{ms:03}"
    with open(out, "w") as fh:
        for k, a, b, t in lines:
            fh.write(f"{k}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
    print(len(lines), "cues")


if __name__ == "__main__":
    main(*sys.argv[1:4])
