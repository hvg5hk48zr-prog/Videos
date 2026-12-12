"""Original capoeira-style music beds and sound effects, synthesised from scratch
(no samples, so no copyright claims). Writes 48 kHz stereo WAVs to OUTDIR.

  angola.wav  slow toque de Angola: berimbau + caxixi, sparse atabaque
  roda.wav    São Bento Grande style roda: berimbau, atabaque, agogô, pandeiro, palmas
  drone.wav   dark low drone (D) for tense moments
  boom.wav, whoosh.wav, riser.wav, hit.wav
"""
import sys, os, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(1789)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def env(n, a, d):
    t = np.arange(n) / SR
    e = np.exp(-t / d)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


# ---------------------------------------------------------------- instruments
def berimbau(kind, f0=98.0, vel=1.0, open_gourd=None):
    """kind: dong (open string), ding (dobrão pressed, ~+2 st), tch (buzz)."""
    if kind == "tch":
        n = int(0.11 * SR)
        noise = rng.standard_normal(n)
        t = np.arange(n) / SR
        buzz = np.sign(np.sin(2 * np.pi * f0 * 1.9 * t)) * 0.5
        x = (bp(noise, 1500, 6000) * 0.9 + bp(buzz, 300, 3000) * 0.6) * env(n, 0.001, 0.025)
        return x * vel * 0.7
    f = f0 * (2 ** (2 / 12) if kind == "ding" else 1.0)
    dur = 1.6
    n = int(dur * SR)
    t = np.arange(n) / SR
    bend = 1 + 0.012 * np.exp(-t / 0.03)  # stick strike sharpens pitch briefly
    x = np.zeros(n)
    for k in range(1, 16):
        fk = f * k * (1 + 0.0008 * k * k)
        if fk > 9000:
            break
        amp = 1 / k ** 0.9
        x += amp * np.sin(2 * np.pi * np.cumsum(fk * bend) / SR + rng.uniform(0, 6.28)) * np.exp(-t * (1.6 + 0.55 * k))
    strike = bp(rng.standard_normal(n), 2000, 7000) * env(n, 0.0005, 0.008) * 0.6
    x = x + strike
    # gourd: resonant band that opens (wah) when pulled from the belly
    if open_gourd is None:
        open_gourd = rng.random() < 0.35
    closed = bp(x, 180, 900)
    opened = bp(x, 300, 2400)
    if open_gourd:
        m = np.clip(t / 0.25, 0, 1)
        y = closed * (1 - m) + opened * m * 1.3
    else:
        y = closed * 1.1 + opened * 0.25
    return y * vel * env(n, 0.002, 0.55)


def caxixi(vel=1.0):
    n = int(0.09 * SR)
    x = bp(rng.standard_normal(n), 3500, 11000) * env(n, 0.004, 0.025)
    return x * vel * 0.35


def atabaque(kind="open", vel=1.0):
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    if kind == "bass":
        f = 62 + 45 * np.exp(-t / 0.04)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.28)
        x += lp(rng.standard_normal(n), 900) * env(n, 0.001, 0.02) * 0.6
    elif kind == "slap":
        f = 240 + 80 * np.exp(-t / 0.01)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.06) * 0.6
        x += bp(rng.standard_normal(n), 900, 5000) * env(n, 0.0005, 0.03) * 1.0
    else:  # open tone
        f = 150 + 30 * np.exp(-t / 0.02)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.16)
        x += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 1.59) / SR) * env(n, 0.002, 0.08)
        x += bp(rng.standard_normal(n), 400, 3000) * env(n, 0.0005, 0.012) * 0.4
    return x * vel * 0.9


def agogo(high=True, vel=1.0):
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    f = 1046 if high else 784
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
            for r, a, d in [(1, 1, 7), (2.76, 0.45, 14), (5.4, 0.22, 25), (8.9, 0.1, 40)])
    x += bp(rng.standard_normal(n), 2000, 8000) * env(n, 0.0003, 0.004) * 0.6
    return x * vel * 0.22


def pandeiro(kind="jingle", vel=1.0):
    n = int(0.25 * SR)
    if kind == "thump":
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * np.cumsum(110 + 60 * np.exp(-t / 0.02)) / SR) * env(n, 0.001, 0.08) * 0.7
        x += hp(rng.standard_normal(n), 6000) * env(n, 0.002, 0.06) * 0.35
    else:
        x = hp(rng.standard_normal(n), 5500) * env(n, 0.003, 0.05) * 0.4
    return x * vel


def clap(vel=1.0):
    n = int(0.18 * SR)
    x = np.zeros(n)
    for k, o in enumerate([0, 0.008, 0.017]):
        i = int(o * SR)
        m = n - i
        x[i:] += bp(rng.standard_normal(m), 900, 3200) * env(m, 0.0005, 0.012 if k < 2 else 0.05)
    return x * vel * 0.5


# ---------------------------------------------------------------- sequencing
def put(buf, sig, t, pan=0.0, gain=1.0):
    t += rng.normal(0, 0.006)  # human timing
    i = int(max(0, t) * SR)
    j = min(len(buf), i + len(sig))
    if j <= i:
        return
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += sig[:j - i] * gain * l
    buf[i:j, 1] += sig[:j - i] * gain * r


def reverb(buf, secs=1.6, wet=0.22, seed=0):
    n = int(secs * SR)
    g = np.random.default_rng(seed)
    t = np.arange(n) / SR
    out = buf.copy() * (1 - wet)
    for ch in range(2):
        ir = g.standard_normal(n) * np.exp(-t * 6.9 / secs)
        ir = lp(ir, 5000)
        ir /= np.sqrt((ir ** 2).sum())
        out[:, ch] += fftconvolve(buf[:, ch], ir)[:len(buf)] * wet * 3
    return out


def angola(length=150.0, bpm=66):
    """Toque de Angola: tch-tch DONG ding (rest)."""
    buf = np.zeros((int(length * SR), 2))
    q = 60 / bpm
    bar = 4 * q / 2  # two beats per cycle, felt slowly
    t = 0.0
    cyc = 0
    while t < length - 2:
        v = rng.uniform(0.85, 1.0)
        put(buf, berimbau("tch", vel=v * 0.8), t, -0.1)
        put(buf, berimbau("tch", vel=v * 0.7), t + q / 2, -0.1)
        put(buf, berimbau("dong", vel=v), t + q, -0.1, )
        put(buf, berimbau("ding", vel=v * 0.9), t + 1.5 * q, -0.1)
        if cyc % 8 == 7:  # small variation (repique)
            put(buf, berimbau("ding", vel=0.7), t + 1.75 * q, -0.1)
        for k in range(4):
            put(buf, caxixi(rng.uniform(0.6, 1.0)), t + k * q / 2, -0.2)
        if cyc % 2 == 0 and cyc > 3:
            put(buf, atabaque("bass", 0.45), t + q, 0.3)
        t += bar
        cyc += 1
    return reverb(buf, 2.2, 0.3)


def roda(length=100.0, bpm=104):
    """São Bento Grande-style roda: full bateria."""
    buf = np.zeros((int(length * SR), 2))
    q = 60 / bpm
    t = 0.0
    cyc = 0
    while t < length - 2:
        v = rng.uniform(0.85, 1.0)
        # gunga + viola (higher berimbau, panned)
        for f0, pan, g in [(98.0, -0.15, 1.0), (130.8, 0.45, 0.6)]:
            put(buf, berimbau("tch", f0, v * 0.8), t, pan, g)
            put(buf, berimbau("tch", f0, v * 0.7), t + q / 2, pan, g)
            put(buf, berimbau("dong", f0, v), t + q, pan, g)
            put(buf, berimbau("ding", f0, v * 0.9), t + 1.5 * q, pan, g)
            if (cyc % 4 == 3) and g < 1:
                put(buf, berimbau("ding", f0, 0.8), t + 1.75 * q, pan, g)
        for k in range(4):
            put(buf, caxixi(rng.uniform(0.6, 1.0)), t + k * q / 2, -0.3)
        # atabaque: bass on 1, open tones on the "and"s, slap on 2
        put(buf, atabaque("bass", 0.9), t, 0.35)
        put(buf, atabaque("open", 0.7), t + 0.75 * q, 0.35)
        put(buf, atabaque("slap", 0.6), t + q, 0.35)
        put(buf, atabaque("open", 0.7), t + 1.5 * q, 0.35)
        # agogô: low . high high
        put(buf, agogo(False, 0.9), t, -0.5)
        put(buf, agogo(True, 0.8), t + q, -0.5)
        put(buf, agogo(True, 0.7), t + 1.5 * q, -0.5)
        # pandeiro on 16ths
        for k in range(8):
            put(buf, pandeiro("thump" if k in (0, 4) else "jingle", rng.uniform(0.6, 1.0)), t + k * q / 4, 0.6)
        # palmas on beats 2 and 2-and (the roda clap)
        put(buf, clap(rng.uniform(0.7, 1.0)), t + q, 0.05)
        put(buf, clap(rng.uniform(0.6, 0.9)), t + 1.5 * q, -0.05)
        t += 2 * q
        cyc += 1
    return reverb(buf, 1.4, 0.2, 2)


def drone(length=90.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    x = np.zeros((n, 2))
    for f, a in [(36.71, 0.5), (73.42, 0.35), (110.0, 0.12), (146.8, 0.06), (174.6, 0.04)]:
        for ch, det in enumerate([-0.12, 0.12]):
            lfo = 0.75 + 0.25 * np.sin(2 * np.pi * t / rng.uniform(7, 13) + rng.uniform(0, 6))
            x[:, ch] += a * lfo * np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6))
    air = bp(rng.standard_normal(n), 200, 1200) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 17)) * 0.04
    x[:, 0] += air
    x[:, 1] += np.roll(air, 2400)
    return reverb(x, 3.0, 0.35, 3)


def boom():
    n = int(3.5 * SR)
    t = np.arange(n) / SR
    f = 38 + 50 * np.exp(-t / 0.08)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.9)
    x += lp(rng.standard_normal(n), 400) * env(n, 0.002, 0.15) * 0.5
    x = np.tanh(x * 1.6) / 1.2
    return reverb(np.stack([x, x], 1), 2.5, 0.3, 4)


def hit():
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    f = 55 + 40 * np.exp(-t / 0.05)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.35)
    x += bp(rng.standard_normal(n), 200, 2500) * env(n, 0.001, 0.04) * 0.4
    return reverb(np.stack([x, x], 1), 1.5, 0.25, 5)


def whoosh(dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    shape = np.sin(np.pi * (t / dur) ** 0.7) ** 2
    out = np.zeros((n, 2))
    # sweep a band from low to high by blending four bands
    bands = [(200, 600), (500, 1500), (1200, 3500), (3000, 8000)]
    pos = t / dur * (len(bands) - 1)
    for i, (lo, hi) in enumerate(bands):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        b = bp(noise, lo, hi) * w
        out[:, 0] += b * (1 - t / dur * 0.6)
        out[:, 1] += b * (0.4 + t / dur * 0.6)
    return out * shape[:, None] * 0.6


def riser(dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 80 * (2 ** (3 * t / dur))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    nz = hp(rng.standard_normal(n), 1500) * 0.25
    x = (tone + nz) * (t / dur) ** 2
    return reverb(np.stack([x, x], 1), 1.5, 0.3, 6)


def save(path, x, peak=0.89):
    x = x / (np.abs(x).max() + 1e-9) * peak
    wavfile.write(path, SR, (x * 32767).astype(np.int16))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in [("angola", angola), ("roda", roda), ("drone", drone), ("boom", boom),
                     ("hit", hit), ("whoosh", whoosh), ("riser", riser)]:
        save(os.path.join(out, name + ".wav"), fn())
        print("wrote", name)
