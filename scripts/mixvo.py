"""Mix voice-over lines over the music bed, one line per shot.

Usage: python3 mixvo.py <music.wav> <lang> <video> <out.wav> [gain_db] [voice_dir]
Voice lines are <voice_dir>/<lang>_<video>_<1..5>.wav (mono, 48 kHz); voice_dir defaults to the current folder.
Line k starts 0.3 s after cut k (0, 4.2, 8.2, 12.2, 16.2 s). For a voice-only version pass a silent 20 s stereo wav as music.
The music bed sits 4 dB down and ducks 10 dB more under the voice; a look-ahead limiter keeps peaks under -2 dBFS.
"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.ndimage import minimum_filter1d, uniform_filter1d, maximum_filter1d

MUSIC, LANG, VID, OUT = sys.argv[1:5]
GAIN_DB = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
VDIR = sys.argv[6] if len(sys.argv) > 6 else '.'
SR = 48000
CUTS = [0.0, 4.2, 8.2, 12.2, 16.2]
LEAD = 0.3                     # the line starts this long after the cut


def load(p):
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    return x.reshape(-1, w.getnchannels()), w.getframerate()


music, sr = load(MUSIC); assert sr == SR
N = len(music)
voice = np.zeros(N)
for k, c in enumerate(CUTS, 1):
    v, sr = load(f'{VDIR}/{LANG}_{VID}_{k}.wav'); assert sr == SR
    v = v[:, 0]
    v = sosfilt(butter(2, 90 / (SR / 2), 'high', output='sos'), v)           # no rumble
    pres = sosfilt(butter(2, 2500 / (SR / 2), 'high', output='sos'), v)
    v = v + 0.25 * pres                                                      # a little presence
    # gentle compression: even out loud and soft syllables
    env = np.sqrt(np.maximum(uniform_filter1d(v ** 2, int(0.03 * SR)), 0)) + 1e-6
    v = v * np.minimum(1, (env / 0.08) ** -0.35)
    v /= np.sqrt(np.mean(v[np.abs(v) > 0.01] ** 2)) + 1e-9                  # same level for every line
    v *= 0.11
    v = np.tanh(v / 0.45) * 0.45                     # round off the rare syllable peaks
    start = c + LEAD
    if len(v) / SR > (CUTS[k] if k < len(CUTS) else 20.0) - start - 0.1:
        print(f'warning: line {k} ({len(v) / SR:.1f} s) runs past its shot, shorten the text')
    i = int(start * SR)
    voice[i: i + len(v)] += v[: N - i]

# duck the music under the voice: bed 4 dB down, then 10 dB more under the voice; starts 120 ms before the voice, releases over 350 ms
act = (uniform_filter1d(np.abs(voice), int(0.05 * SR)) > 0.004).astype(float)
act = maximum_filter1d(act, int(0.3 * SR))                                  # bridge short gaps
act = np.roll(act, -int(0.12 * SR))
duck = 10 ** (-4 / 20) * (1 - (1 - 10 ** (-10 / 20)) * uniform_filter1d(act, int(0.35 * SR)))
mix = music * duck[:, None] + voice[:, None] * np.array([1.0, 1.0])
assert np.isfinite(mix).all()
on = act > 0.5
vr = np.sqrt(np.mean(voice[on] ** 2)); mr = np.sqrt(np.mean((music[on] * duck[on, None]) ** 2))
print('voice over music: %+.1f dB' % (20 * np.log10(vr / mr)), end=', ')
mix *= 10 ** (GAIN_DB / 20)

CEIL = 10 ** (-2.0 / 20)
need = np.minimum(1, CEIL / (np.max(np.abs(mix), 1) + 1e-9))
w = int(0.003 * SR)
g = np.minimum(uniform_filter1d(minimum_filter1d(need, 2 * w + 1), w + 1), need)
mix *= g[:, None]
pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes(pcm.tobytes())
print(OUT, 'ok, limiter max reduction %.1f dB' % (-20 * np.log10(g.min())))
