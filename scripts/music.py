"""Synthesize a 20 s teaser soundtrack, 120 BPM, bars aligned on the video cuts.

Bars are 2 s long and start at 0.2 s, so downbeats fall on the cuts at 4.2, 8.2, 12.2 and 16.2 s.
Usage: python3 music.py <style> <out.wav> [drive]   style = doux | pop | tech | chip, drive 0.65 gives about -14 LUFS (doux: 0.55, about -15 LUFS)
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.ndimage import minimum_filter1d, uniform_filter1d

STYLE, OUT = sys.argv[1], sys.argv[2]
DRIVE = float(sys.argv[3]) if len(sys.argv) > 3 else (0.55 if STYLE == 'doux' else 0.65)   # level into the limiter (tunes loudness)
SR, DUR, BPM, T0 = 48000, 20.0, 120, 0.2
BAR, STEP = 240 / BPM, 15 / BPM          # 2 s bar, 0.125 s sixteenth
N = int(SR * DUR)
L, R = np.zeros(N), np.zeros(N)          # dry stereo bus
DL, DR = np.zeros(N), np.zeros(N)        # bus ducked by the kick (applied at the master)
RV = np.zeros(N)                         # reverb send (mono)
DUCK = np.ones(N)                        # sidechain from the kick
rng = np.random.default_rng(3)
mf = lambda m: 440.0 * 2 ** ((m - 69) / 12)


def filt(x, kind, f, order=2):
    f = np.atleast_1d(f) / (SR / 2)
    return sosfilt(butter(order, f if len(f) > 1 else f[0], btype=kind, output='sos'), x)


def put(sig, t, gain=1.0, pan=0.0, rev=0.0, duck=False):
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    s = sig * gain
    # every note gets a 1 ms fade-in and an 8 ms fade-out: no jump in the waveform, so no click
    fi, fo = min(len(s), int(0.001 * SR)), min(len(s), int(0.008 * SR))
    s[:fi] *= np.linspace(0, 1, fi, endpoint=False)
    s[len(s) - fo:] *= np.linspace(1, 0, fo)
    s = s[: N - i]
    bl, br = (DL, DR) if duck else (L, R)
    bl[i: i + len(s)] += s * np.sqrt((1 - pan) / 2)
    br[i: i + len(s)] += s * np.sqrt((1 + pan) / 2)
    RV[i: i + len(s)] += s * rev


def tt(d):
    return np.arange(int(d * SR)) / SR


def adsr(d, a=0.005, dec=0.1, s=0.6, r=0.08):
    x = tt(d + r)
    e = np.where(x < a, x / a, s + (1 - s) * np.exp(-(x - a) / dec))
    return e * np.clip((d + r - x) / r, 0, 1)


# ---------- instruments ----------
def kick(t, g=1.0):
    x = tt(0.45)
    f = 48 + 110 * np.exp(-x / 0.035)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.16)
    s += 0.25 * filt(rng.standard_normal(len(x)), 'high', 2000) * np.exp(-x / 0.004)
    put(s, t, 0.9 * g)
    i = int(round(t * SR)); x = tt(0.4); k = 1 - 0.55 * (1 - np.exp(-x / 0.004)) * np.exp(-x / 0.09)  # 4 ms attack: smooth duck
    DUCK[i: i + len(k)] = np.minimum(DUCK[i: i + len(k)], k[: max(0, N - i)])


def snare(t, g=1.0):
    x = tt(0.3)
    s = 0.6 * filt(rng.standard_normal(len(x)), 'band', [1200, 7000]) * np.exp(-x / 0.07)
    s += 0.5 * np.sin(2 * np.pi * 190 * x) * np.exp(-x / 0.05)
    put(s, t, 0.55 * g, 0.05, rev=0.25)


def clap(t, g=1.0):
    x = tt(0.35); n = filt(rng.standard_normal(len(x)), 'band', [900, 3000])
    e = sum(np.exp(-np.clip(x - d, 0, None) / (0.008 if d < .02 else 0.09)) * (x >= d) for d in (0, .011, .022))
    put(n * e, t, 0.35 * g, -0.1, rev=0.35)


def hat(t, g=1.0, open_=False, pan=0.25):
    x = tt(0.25 if open_ else 0.06)
    s = filt(rng.standard_normal(len(x)), 'high', 7500) * np.exp(-x / (0.08 if open_ else 0.016))
    put(s, t, 0.22 * g, pan)


def crash(t, g=1.0):
    x = tt(1.8)
    s = filt(rng.standard_normal(len(x)), 'high', 4000) * np.exp(-x / 0.55)
    put(s, t, 0.16 * g, -0.2, rev=0.3)


def riser(t_end, d=1.2, g=1.0):
    x = tt(d); f = 600 + 5000 * (x / d) ** 2
    n = rng.standard_normal(len(x))
    s = filt(n, 'band', [800, 9000]) * (x / d) ** 2 * np.clip((d - x) / 0.04, 0, 1)
    s *= 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(f / 40) / SR)
    put(s, t_end - d, 0.18 * g, 0, rev=0.4)


def saw(f, x, det=(0,), ):
    return sum(2 * ((f * (1 + c) * x) % 1) - 1 for c in det) / len(det)


def pad(t, notes, d, g=1.0, cutoff=1800):
    x = tt(d + 0.6)
    s = sum(saw(mf(m), x, (-0.006, 0, 0.007)) for m in notes) / len(notes)
    s = filt(s, 'low', cutoff) * adsr(d, a=0.25, dec=0.6, s=0.8, r=0.6)[: len(x)]
    put(s, t, 0.22 * g, -0.3, rev=0.5, duck=True)
    put(s, t + 0.012, 0.22 * g, 0.3, rev=0.0, duck=True)


def bass(t, m, d, g=1.0, kind='saw'):
    x = tt(d + 0.05)
    if kind == 'tri':
        ph = (mf(m) * x) % 1; s = 4 * np.abs(ph - 0.5) - 1
    else:
        s = 0.7 * saw(mf(m), x) + 0.5 * np.sin(2 * np.pi * mf(m) * x)
        s = filt(s, 'low', 520)
    put(s * adsr(d, 0.004, 0.18, 0.7, 0.05)[: len(x)], t, 0.42 * g, 0, duck=(kind != 'tri'))


def pluck(t, m, d=0.5, g=1.0, pan=0.2, rev=0.3, bright=0.5):
    """Karplus-Strong string."""
    f = mf(m); p = int(SR / f); n = int((d + 0.3) * SR)
    buf = filt(rng.standard_normal(p), 'low', 2000 + 8000 * bright)
    y = np.zeros(n); y[:p] = buf
    for i in range(p, n):
        y[i] = 0.996 * 0.5 * (y[i - p] + y[i - p - 1 if i - p - 1 >= 0 else 0])
    y *= np.clip((d + 0.3 - np.arange(n) / SR) / 0.3, 0, 1)
    put(y / (np.max(np.abs(y)) + 1e-9), t, 0.3 * g, pan, rev)


def marimba(t, m, g=1.0, pan=0.15, rev=0.3):
    x = tt(0.9); f = mf(m)
    s = np.sin(2 * np.pi * f * x) * np.exp(-x / 0.35) + 0.35 * np.sin(2 * np.pi * 3.93 * f * x) * np.exp(-x / 0.05)
    s *= np.clip(x / 0.002, 0, 1)
    put(s, t, 0.34 * g, pan, rev)


def bell(t, m, g=1.0, pan=-0.2, rev=0.5):
    x = tt(2.0); f = mf(m)
    s = sum(a * np.sin(2 * np.pi * f * r * x) * np.exp(-x / dd) for a, r, dd in ((1, 1, .9), (.5, 2.76, .35), (.25, 5.4, .15), (.2, 2, .6)))
    put(s * np.clip(x / 0.002, 0, 1), t, 0.16 * g, pan, rev)


def square(t, m, d, g=1.0, duty=0.5, pan=0.0, vib=True, rev=0.15):
    x = tt(d + 0.03); f = mf(m) * (1 + (0.006 * np.sin(2 * np.pi * 6 * x) * np.clip((x - 0.15) / 0.1, 0, 1) if vib else 0))
    ph = np.cumsum(f) / SR % 1
    s = np.where(ph < duty, 1.0, -1.0)
    put(filt(s, 'low', 6000) * adsr(d, 0.003, 0.12, 0.65, 0.03)[: len(x)], t, 0.13 * g, pan, rev)


def arp(t, m, d, g=1.0, pan=0.0, cutoff=2600):
    x = tt(d + 0.05)
    s = saw(mf(m), x, (-0.004, 0.004))
    env = np.exp(-x / 0.09)
    s = filt(s, 'low', cutoff) * env
    put(s, t, 0.2 * g, pan, rev=0.25, duck=True)


def noise_hit(t, g=1.0, d=0.06):          # chiptune drum
    x = tt(d); s = np.sign(rng.standard_normal(len(x))) * np.exp(-x / (d / 3))
    put(s, t, 0.12 * g, 0.1)


def servo(t, d, g):                      # small SG90 buzz, kept from the first soundtrack
    x = tt(d); f = 230 + 60 * x / d
    ph = np.cumsum(f) / SR % 1
    s = (2 * ph - 1) * (1 + 0.35 * np.sign(np.sin(2 * np.pi * 37 * x)))
    s = filt(s, 'low', 3000) * np.clip(x / .01, 0, 1) * np.clip((d - x) / .03, 0, 1)
    put(s, t, g, 0.4)


# ---------- song ----------
bt = lambda bar, step=0: T0 + bar * BAR + step * STEP      # time of a 16th step in a bar
HOOK = [  # (step, midi, length in steps), one list per bar of the progression
    [(0, 78, 2), (2, 81, 2), (4, 86, 3), (8, 81, 2), (10, 78, 2), (12, 81, 4)],
    [(0, 76, 2), (2, 81, 2), (4, 85, 3), (8, 83, 2), (10, 81, 2), (12, 76, 4)],
    [(0, 74, 2), (2, 78, 2), (4, 83, 3), (8, 81, 2), (10, 78, 2), (12, 74, 4)],
    [(0, 74, 2), (2, 79, 2), (4, 83, 3), (8, 81, 2), (10, 79, 2), (12, 78, 2), (14, 76, 2)],
]

if STYLE in ('pop', 'chip'):
    # D major: D - A - Bm - G
    CH = [(62, 66, 69), (61, 64, 69), (62, 66, 71), (62, 67, 71)]
    ROOT = [38, 33, 35, 31]
else:
    # D minor, curious then hopeful: Dm - Bb - F - C, ends on F major
    CH = [(62, 65, 69), (62, 65, 70), (60, 65, 69), (60, 64, 67)]
    ROOT = [38, 34, 41, 36]
    HOOK = [
        [(0, 74, 3), (3, 77, 3), (6, 81, 2), (8, 79, 2), (10, 77, 2), (12, 76, 4)],
        [(0, 74, 3), (3, 77, 3), (6, 82, 2), (8, 81, 4), (12, 77, 4)],
        [(0, 72, 3), (3, 77, 3), (6, 81, 2), (8, 84, 4), (12, 81, 4)],
        [(0, 79, 3), (3, 76, 3), (6, 72, 2), (8, 74, 2), (10, 76, 2), (12, 79, 4)],
    ]

# bars 0-1 intro (shot 1), 2-5 groove, 6-7 peak (walking + phone), 8 end card, 9 tail

# ---------- soft style: warm pads, electric piano, kalimba, sine bass, brushes ----------
def epiano(t, m, d=1.4, g=1.0, pan=0.0, rev=0.4):
    """Soft Rhodes-like FM piano with a gentle tremolo."""
    x = tt(d); f = mf(m)
    idx = 1.2 * np.exp(-x / 0.25)
    s = np.sin(2 * np.pi * f * x + idx * np.sin(2 * np.pi * f * x))
    s *= np.exp(-x / 0.9) * np.clip(x / 0.006, 0, 1) * (1 + 0.12 * np.sin(2 * np.pi * 4.5 * x))
    put(s, t, 0.11 * g, pan, rev)


def kalimba(t, m, g=1.0, pan=0.15, rev=0.45):
    x = tt(1.6); f = mf(m)
    s = np.sin(2 * np.pi * f * x) * np.exp(-x / 0.55) + 0.18 * np.sin(2 * np.pi * 5.4 * f * x) * np.exp(-x / 0.03)
    put(s * np.clip(x / 0.004, 0, 1), t, 0.2 * g, pan, rev)


def soft_pad(t, notes, d, g=1.0):
    x = tt(d + 1.0)
    s = sum(np.sin(2 * np.pi * mf(m) * (1 + c) * x) + 0.3 * np.sin(4 * np.pi * mf(m) * (1 + c) * x)
            for m in notes for c in (-0.003, 0.003)) / (2 * len(notes))
    s *= adsr(d, a=0.6, dec=1.0, s=0.85, r=1.0)[: len(x)]
    put(s, t, 0.3 * g, -0.35, rev=0.6, duck=True)
    put(s, t + 0.015, 0.3 * g, 0.35, rev=0.0, duck=True)


def sub(t, m, d, g=1.0):
    x = tt(d + 0.15)
    s = np.sin(2 * np.pi * mf(m) * x) + 0.15 * np.sin(4 * np.pi * mf(m) * x)
    put(s * adsr(d, 0.02, 0.4, 0.7, 0.15)[: len(x)], t, 0.36 * g, 0, duck=True)


def fbass(t, m, d, g=1.0):
    """Warm finger bass: plucked-string harmonics (upper ones fade faster), a soft thump, light saturation.
    The harmonics make the low notes audible on phone speakers, which cannot play the fundamental."""
    x = tt(d + 0.06); f = mf(m)
    s = np.zeros(len(x))
    for n in range(1, 13):
        if n * f > 2500:
            break
        s += (1 / n ** 1.15) * np.sin(2 * np.pi * n * f * x + 0.3 * n) * np.exp(-x / (0.9 / (1 + 0.45 * n)))
    s += 0.25 * np.sin(2 * np.pi * f * x) * np.exp(-x / 1.2)          # sustained body
    s += 0.12 * filt(rng.standard_normal(len(x)), 'band', [300, 1200]) * np.exp(-x / 0.008)   # finger
    s = np.tanh(1.6 * s) / np.tanh(1.6)
    s = filt(s, 'low', 1800)
    env = np.clip(x / 0.004, 0, 1) * np.clip((d + 0.06 - x) / 0.06, 0, 1)
    put(s * env, t, 0.3 * g, 0, duck=True)


def soft_kick(t, g=1.0):
    x = tt(0.35)
    f = 50 + 45 * np.exp(-x / 0.03)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.12) * np.clip(x / 0.003, 0, 1)
    put(s, t, 0.55 * g)
    i = int(round(t * SR)); y = tt(0.5); k = 1 - 0.25 * (1 - np.exp(-y / 0.01)) * np.exp(-y / 0.15)
    DUCK[i: i + len(k)] = np.minimum(DUCK[i: i + len(k)], k[: max(0, N - i)])


def shaker(t, g=1.0, pan=0.3):
    x = tt(0.09)
    s = filt(rng.standard_normal(len(x)), 'band', [4000, 9000]) * np.clip(x / 0.012, 0, 1) * np.exp(-x / 0.025)
    put(s, t, 0.07 * g, pan, rev=0.15)


def brush(t, g=1.0):
    x = tt(0.35)
    s = filt(rng.standard_normal(len(x)), 'band', [1500, 6000]) * np.clip(x / 0.01, 0, 1) * np.exp(-x / 0.1)
    put(s, t, 0.12 * g, -0.1, rev=0.4)


def swell(t_end, d=1.5, g=1.0):
    x = tt(d)
    s = filt(rng.standard_normal(len(x)), 'band', [1500, 5000]) * (x / d) ** 3 * np.clip((d - x) / 0.15, 0, 1)
    put(s, t_end - d, 0.05 * g, 0, rev=0.6)


if STYLE == 'doux':
    # D major, warm 7ths: Dmaj7 - Bm7 - Gmaj7 - A6sus, lands on Dmaj9
    CH = [(62, 66, 69, 73), (62, 66, 69, 71), (62, 67, 71, 74), (61, 64, 66, 69)]
    ROOT = [38, 35, 43, 45]          # D2 B1 G2 A2: a falling then rising line
    MEL = [  # gentle quarter/half-note melody (step, midi)
        [(0, 69), (4, 73), (8, 74), (12, 73)],
        [(0, 71), (6, 69), (8, 66), (12, 69)],
        [(0, 67), (4, 71), (8, 74), (12, 76)],
        [(0, 73), (6, 71), (8, 69), (12, 64)],
    ]
    for bar in range(9):
        c = bar % 4 if bar < 8 else 0
        notes, root = CH[c], ROOT[c]
        intro, peak, end = bar < 2, bar in (6, 7), bar == 8
        if end:
            notes = (62, 66, 69, 73, 76)
        soft_pad(bt(bar), notes, BAR if not end else 3.4, 0.8 if intro else 1.0)
        # electric piano chords: beat 1 and the "and" of 2, softly rolled
        hits = (0,) if end else (0, 6) if intro else (0, 6, 10)
        for s in hits:
            for j, m in enumerate(notes[:4]):
                epiano(bt(bar, s) + 0.012 * j, m, 2.4 if end else 1.3, 0.75 if s else 0.95, pan=-0.15 + 0.1 * j)
        if end:
            fbass(bt(bar), 38, 3.2, 1.0)
        elif bar == 1:                 # bass enters with a pickup into the groove
            fbass(bt(bar, 12), 45, STEP * 1.8, 0.7); fbass(bt(bar, 14), 37, STEP * 1.8, 0.8)
        elif not intro:
            nxt = ROOT[(c + 1) % 4] if bar < 7 else 38
            line = [(0, root, 5, 1.0), (6, root + 7, 2, 0.75), (8, root + 12 if root < 40 else root, 3, 0.85),
                    (12, root + 7, 2, 0.75), (14, nxt + (2 if nxt < root else -1), 2, 0.8)]
            if peak:
                line.insert(1, (3, root, 2, 0.6))
            for st, m, ln, v in line:
                fbass(bt(bar, st), m, ln * STEP * 0.95, v)
        # melody (kalimba), doubled an octave up at the peak
        if not end and bar >= 2:
            for s, m in MEL[c]:
                kalimba(bt(bar, s), m + 12 * (bar >= 4), 0.9)
                if peak:
                    kalimba(bt(bar, s) + 0.01, m + 24 * (bar >= 4) - 12 * (bar < 4), 0.35, pan=-0.3)
        if intro:                      # little motif under the first title
            for s, m in ((8, 81), (10, 85), (12, 86)):
                kalimba(bt(bar, s), m, 0.55)
        # light percussion
        if end:
            for s, m in ((4, 81), (6, 85), (8, 86), (12, 90)):
                kalimba(bt(bar, s), m, 0.7)
            continue
        if bar >= 2:
            for s in range(0, 16, 2):
                shaker(bt(bar, s), 0.6 if s % 4 else 1.0, pan=0.3 if s % 4 else -0.2)
        if bar >= 4:
            soft_kick(bt(bar), 0.9); soft_kick(bt(bar, 10), 0.6)
            brush(bt(bar, 4), 0.8); brush(bt(bar, 12), 0.9)
        if bar in (1, 5, 7):
            swell(bt(bar + 1), 1.5, 0.8 + 0.3 * (bar == 7))

for bar in (range(9) if STYLE != 'doux' else ()):
    c = bar % 4 if bar < 8 else 0
    notes, root = CH[c], ROOT[c]
    if bar == 8 and STYLE == 'tech':
        notes, root = (65, 69, 72, 76), 41        # F major 7: hopeful landing
    intro, peak, end = bar < 2, bar in (6, 7), bar == 8

    # --- harmony ---
    if STYLE == 'chip':
        for s in range(0, 16, 1 if not intro else 2):            # fast arpeggio
            m = (notes + tuple(n + 12 for n in notes))[s % 6] + 12
            square(bt(bar, s), m, STEP * 0.9, 0.55 if not intro else 0.8, duty=0.25, pan=-0.35, vib=False)
    elif STYLE == 'tech':
        pad(bt(bar), notes, BAR if not end else 3.6, 0.8 if intro else 1.0, cutoff=900 if intro else 1800)
        pat = (0, 1, 2, 1, 2, 3, 2, 1)
        if not end:
            for s in range(16):
                m = (notes + (notes[0] + 12,))[pat[s % 8] % (len(notes) + 1)] + 12
                arp(bt(bar, s), m, STEP, 0.55 if intro else 0.8, pan=0.35 if s % 2 else -0.35,
                    cutoff=900 + 300 * (bar if bar < 6 else 8) + (s % 4 == 0) * 600)
    else:  # pop
        pad(bt(bar), notes, BAR if not end else 3.6, 0.7, cutoff=2200)
        if not end:
            for s in (0, 3, 6, 8, 11, 14) if not intro else (0, 6, 8, 14):
                pluck(bt(bar, s), notes[(s // 3) % 3] + 12, 0.35, 0.7, pan=-0.3, bright=0.4)

    # --- bass ---
    if end:
        bass(bt(bar), root, 3.2, 1.0, 'tri' if STYLE == 'chip' else 'saw')
    elif not intro or STYLE == 'tech':
        steps = (0, 3, 6, 8, 10, 12, 14) if STYLE != 'tech' else tuple(range(0, 16, 2))
        if intro:
            steps = (0, 8)
        for s in steps:
            m = root + (12 if (STYLE == 'tech' and s % 4 == 2) or (STYLE != 'tech' and s in (6, 14)) else 0)
            bass(bt(bar, s), m, STEP * (1.7 if STYLE != 'tech' else 1.5), 0.9 if not intro else 0.6,
                 'tri' if STYLE == 'chip' else 'saw')

    # --- melody ---
    if not intro and not end:
        for s, m, ln in HOOK[c]:
            up = 12 if (peak and STYLE == 'pop') else 0
            if STYLE == 'pop':
                marimba(bt(bar, s), m + up, 0.95)
                if peak:
                    pluck(bt(bar, s), m, ln * STEP, 0.55, pan=0.3, bright=0.8)
            elif STYLE == 'chip':
                square(bt(bar, s), m + (12 if peak else 0), ln * STEP * 0.92, 1.0, duty=0.5, pan=0.1)
                if peak:
                    square(bt(bar, s) + STEP * 1.5, m, ln * STEP * 0.6, 0.35, duty=0.125, pan=0.4)  # echo
            else:
                if bar >= 4:
                    bell(bt(bar, s), m + (12 if peak else 0), 0.9 if peak else 0.7)
    if intro and STYLE != 'chip':                        # little teaser motif under « Tu as 12 ans ? »
        for s, m in ((8, HOOK[c][0][1]), (10, HOOK[c][1][1]), (12, HOOK[c][2][1])):
            (marimba if STYLE == 'pop' else bell)(bt(bar, s), m, 0.6)
    if intro and STYLE == 'chip' and bar == 1:
        for s, m in ((8, 78), (10, 81), (12, 86)):
            square(bt(bar, s), m, STEP * 1.6, 0.8)

    # --- drums ---
    if end:
        kick(bt(bar)); crash(bt(bar), 1.2)
        if STYLE == 'pop':
            for s, m in ((4, 86), (6, 90), (8, 93)):
                marimba(bt(bar, s), m, 0.7)
        elif STYLE == 'chip':
            for s, m in ((4, 86), (6, 90), (8, 93)):
                square(bt(bar, s), m, STEP * (1.6 if s < 8 else 8), 0.9)
        else:
            for s, m in ((4, 77), (6, 81), (8, 84), (12, 88)):
                bell(bt(bar, s), m, 0.8)
        continue
    if intro:
        for s in range(2, 16, 4):
            (noise_hit if STYLE == 'chip' else hat)(bt(bar, s), 0.6)
        if bar == 1:
            riser(bt(2), 1.4)
            for s in (12, 13, 14, 15):
                (noise_hit if STYLE == 'chip' else snare)(bt(bar, s), 0.25 + 0.15 * (s - 12))
        continue
    if bar in (2, 6):
        crash(bt(bar))
    for s in range(16):
        if STYLE == 'chip':
            if s in (0, 8) or (peak and s in (6, 10)):
                kick(bt(bar, s), 0.8)
            if s in (4, 12):
                noise_hit(bt(bar, s), 1.6, 0.12)
            if s % 2 == 0:
                noise_hit(bt(bar, s), 0.45, 0.03)
        elif STYLE == 'tech':
            if s % 4 == 0:
                kick(bt(bar, s))
            if s % 4 == 2:
                hat(bt(bar, s), 0.9, open_=True)
            elif s % 2:
                hat(bt(bar, s), 0.4, pan=-0.25)
            if s in (4, 12) and bar >= 4:
                clap(bt(bar, s), 0.8)
        else:  # pop
            if s in (0, 6, 8) or (peak and s in (10, 14)):
                kick(bt(bar, s), 0.9)
            if s in (4, 12):
                snare(bt(bar, s)); (clap(bt(bar, s), 0.9) if peak else None)
            if s % 2 == 0:
                hat(bt(bar, s), 0.7 if s % 4 else 0.45)
    if bar == 5:
        riser(bt(6), 1.0, 0.8)
    if bar == 7:
        riser(bt(8), 1.6, 1.1)
        for s in (14, 15):
            (noise_hit if STYLE == 'chip' else snare)(bt(bar, s), 0.8)

# servo buzz while the robot walks on screen (trot half-cycle 0.45 s), quiet under the music
# (the old servo buzz under the walking shot was removed: it sounded like crackles)

# ---------- master ----------
ir_t = tt(1.6)
for ch, seed in ((L, 1), (R, 2)):
    n = np.random.default_rng(seed).standard_normal(len(ir_t)) * np.exp(-ir_t / 0.45)
    n = filt(n, 'low', 6000); n /= np.sqrt(np.sum(n ** 2))
    ch += 0.5 * fftconvolve(RV, n)[:N]
L += DL * DUCK; R += DR * DUCK
mix = np.stack([L, R], 1)
mix = filt(mix.T, 'high', 30).T
fade = np.clip((DUR - tt(DUR)) / 1.2, 0, 1)[:, None] * np.clip(tt(DUR) / 0.02, 0, 1)[:, None]
mix *= fade
# clean look-ahead limiter instead of tanh clipping: smooth gain, no distortion
mix *= DRIVE / (np.percentile(np.abs(mix), 99.9) + 1e-9)
CEIL = 10 ** (-2.0 / 20)   # sample-peak ceiling; leaves room for inter-sample and AAC peaks
need = np.minimum(1, CEIL / (np.max(np.abs(mix), 1) + 1e-9))
w = int(0.003 * SR)
gain = uniform_filter1d(minimum_filter1d(need, 2 * w + 1), w + 1)
gain = np.minimum(gain, need)
mix *= gain[:, None]
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print(STYLE, 'ok')
