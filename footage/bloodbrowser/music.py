"""Write the showcase's soundtrack, a 16-second loop made here from sine waves and noise.

    python music.py OUT.wav
"""

import sys
import wave

import numpy as np

RATE, BEAT = 48000, 0.5
CHORDS = [(45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)]  # Am F C G, two bars each


def tone(note, seconds, decay):
    t = np.arange(int(seconds * RATE)) / RATE
    wave_ = sum(np.sin(2 * np.pi * 440 * 2 ** ((note - 69) / 12) * k * t) / k ** 2 for k in (1, 2, 3))
    return wave_ * np.minimum(t / 0.005, 1) * np.exp(-t * decay)


def main():
    song = np.zeros(int(32 * BEAT * RATE))
    noise = np.random.default_rng(1).normal(size=RATE // 10)

    def add(sound, beat, gain):
        at = int(beat * BEAT * RATE)
        song[(at + np.arange(len(sound))) % len(song)] += sound * gain  # tails wrap, so the loop has no seam

    for part, (bass, *chord) in enumerate(CHORDS):
        for beat in range(8):
            at = part * 8 + beat
            t = np.arange(RATE // 4) / RATE
            add(np.sin(2 * np.pi * (45 * t + 9 * (1 - np.exp(-t * 30)))) * np.exp(-t * 14), at, 0.8)
            add(tone(bass, 0.45, 5), at + 0.5, 0.35)
            add(np.diff(noise) * np.exp(-np.arange(len(noise) - 1) / 900), at + 0.5, 0.05)
            for step in range(2):
                add(tone(chord[(beat * 2 + step) % 3] + 12, 0.8, 6), at + step / 2, 0.12)
        for note in chord:
            add(tone(note, 8 * BEAT, 0.5), part * 8, 0.07)
    song *= 0.6 / np.abs(song).max()
    with wave.open(sys.argv[1], "wb") as out:
        out.setnchannels(1), out.setsampwidth(2), out.setframerate(RATE)
        out.writeframes((song * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
