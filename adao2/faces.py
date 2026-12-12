"""Find the face centre in each talking-head shot (for punch-ins)."""
import json, subprocess, sys, cv2, numpy as np
sys.argv = [sys.argv[0]]
import edit
cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
res = {}
for a, e, k in edit.SHOTS:
    if k != "T":
        continue
    pts = []
    for f in (0.3, 0.5, 0.7):
        t = a + (e - a) * f
        b = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", edit.SRC,
                            "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        g = np.frombuffer(b, np.uint8).reshape(720, 1280)
        fs = cas.detectMultiScale(g, 1.1, 6, minSize=(120, 120))
        if len(fs):
            x, y, w, h = max(fs, key=lambda r: r[2] * r[3])
            pts.append(((x + w / 2) / 1280, (y + h * 0.62) / 720))  # aim a bit below the eyes: mouth in frame
    if pts:
        res[f"{a:.2f}"] = [float(np.median([p[0] for p in pts])), float(np.median([p[1] for p in pts]))]
    print(f"{a:7.2f} {res.get(f'{a:.2f}')}")
json.dump(res, open("work/faces.json", "w"), indent=1)
