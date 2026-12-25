#!/usr/bin/env python3
"""Original ambient score, synthesised from scratch (no samples, no licensing). Writes output/score_film.wav and score_reel.wav."""
import pathlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
OUT = pathlib.Path(__file__).parent / "output"

def hz(m):
    return 440 * 2 ** ((m - 69) / 12)

def add(buf, sig, at, pan=0.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    sig = sig[: len(buf) - i]
    buf[i:i + len(sig), 0] += sig * np.sqrt((1 - pan) / 2)
    buf[i:i + len(sig), 1] += sig * np.sqrt((1 + pan) / 2)

def pad(midi, dur, rng):
    t = np.arange(int(dur * SR)) / SR
    s = sum(np.sin(2 * np.pi * hz(midi) * (1 + d) * t + rng.uniform(0, 6)) for d in (-0.003, 0, 0.0032))
    s += 0.25 * np.sin(2 * np.pi * hz(midi + 12) * t)
    return s * np.minimum(t / 1.8, 1) * np.minimum((dur - t) / 1.8, 1).clip(0) / 3

def bell(midi, amp):
    t = np.arange(int(3.0 * SR)) / SR; f = hz(midi)
    s = np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t * 5) * np.sin(2 * np.pi * f * 3.5 * t))
    return amp * s * np.exp(-t * 2.2) * np.minimum(t / 0.004, 1)

def score(length, film_time_at):
    """film_time_at: list of (audio_start, film_time) used to line events up with picture."""
    rng = np.random.default_rng(3)
    a0, f0 = film_time_at
    at = lambda ft: a0 + ft - f0
    buf = np.zeros((int(length * SR), 2))
    chords = [(0, [50, 57, 62, 66]), (5.5, [47, 54, 62, 66]), (10, [43, 55, 59, 66]), (13, [50, 57, 66, 69, 76]),
              (17.5, [45, 57, 61, 64]), (20.8, [50, 57, 62, 66, 73])]
    for i, (ft, notes) in enumerate(chords):
        end = chords[i + 1][0] + 1.6 if i + 1 < len(chords) else 27
        for n in notes:
            s = max(at(ft), 0)
            add(buf, pad(n, max(at(end) - s, 2.0), rng) * 0.085, s, rng.uniform(-0.5, 0.5))
    scale = [74, 76, 78, 81, 83, 86, 88]
    ft = 0.4
    while ft < 12.5:                       # notes arrive faster as the words gather
        if at(ft) >= 0:
            add(buf, bell(int(rng.choice(scale)), 0.07), at(ft), rng.uniform(-0.8, 0.8))
        ft += float(np.interp(ft, [0, 4, 8, 12.5], [1.1, 0.42, 0.24, 0.6]))
    for ft, n in [(13.0, 62), (13.1, 74), (14.7, 81), (16.3, 85), (17.8, 78), (21.0, 74), (21.25, 78), (21.5, 81), (22.4, 86)]:
        add(buf, bell(n, 0.16), max(at(ft), 0), 0)
    air = sosfilt(butter(2, [500, 3500], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(buf)))
    env = np.interp(np.arange(len(buf)) / SR, [at(x) for x in (0, 3, 8, 10, 24)], [0, 0.004, 0.022, 0.003, 0.001])
    buf += (air * env)[:, None]
    n = int(2.6 * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 2.6)[:, None]
    wet = np.stack([fftconvolve(buf[:, c], ir[:, c])[: len(buf)] for c in (0, 1)], 1)
    buf = buf + wet * (0.45 / np.sqrt((ir ** 2).sum(0)).mean())
    t = np.arange(len(buf)) / SR
    buf *= (np.minimum(t / 0.25, 1) * np.clip((length - t) / 1.2, 0, 1))[:, None]
    return (buf / np.abs(buf).max() * 0.75 * 32767).astype(np.int16)

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    wavfile.write(OUT / "score_film.wav", SR, score(24.0, (0.0, 0.0)))
    wavfile.write(OUT / "score_reel.wav", SR, score(24.8, (1.8, 1.0)))
    print("scores written")
