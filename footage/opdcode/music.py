"""Write the showcase's soundtrack, a loop made here from sine waves and noise.   python music.py OUT.wav"""

import sys
import wave

import numpy as np

RATE, BEAT = 48000, 60 / 104
CHORDS = [(50, 62, 65, 69), (46, 58, 62, 65), (53, 60, 65, 69), (48, 60, 64, 67)]  # Dm Bb F C, two bars each


def tone(note, seconds, decay, soft=0.01):
    t = np.arange(int(seconds * RATE)) / RATE
    f = 440 * 2 ** ((note - 69) / 12)
    return sum(np.sin(2 * np.pi * f * k * t) / k ** 2.4 for k in (1, 2, 3, 4)) * np.minimum(t / soft, 1) * np.exp(-t * decay)


def main():
    song = np.zeros((int(64 * BEAT * RATE), 2))
    noise = np.diff(np.random.default_rng(7).normal(size=RATE // 8))

    def add(sound, beat, gain, pan=0.0):
        at = (int(beat * BEAT * RATE) + np.arange(len(sound))) % len(song)  # tails wrap, so the loop has no seam
        song[at] += sound[:, None] * gain * np.array([1 - max(pan, 0), 1 + min(pan, 0)])

    t = np.arange(RATE // 4) / RATE
    kick = np.sin(2 * np.pi * (46 * t + 8 * (1 - np.exp(-t * 32)))) * np.exp(-t * 13)
    for bar in range(16):
        bass, *chord = CHORDS[bar // 2 % 4]
        for note in chord:
            add(tone(note, 4.4 * BEAT, 0.4, 0.3), bar * 4, 0.05, 0.3 if note % 2 else -0.3)
        for step in range(16):
            beat = bar * 4 + step / 4
            if step in (0, 6, 8) or (step == 14 and bar % 2):
                add(kick, beat, 0.75 if step != 14 else 0.4)
            if step in (0, 3, 6, 10, 12):
                add(tone(bass - 12, 0.4, 5), beat, 0.38)
            if step in (4, 12):
                add(noise * np.exp(-np.arange(len(noise)) / 1500), beat, 0.10)
            if step % 2 == 0:
                add(noise * np.exp(-np.arange(len(noise)) / 260), beat, 0.035, 0.2)
            if bar >= 4 and step % 3 == 0:
                add(tone(chord[(step // 3 + bar) % 3] + 12, 0.7, 7), beat, 0.10, 0.5 if step % 2 else -0.5)
    song *= 0.6 / np.abs(song).max()
    with wave.open(sys.argv[1], "wb") as out:
        out.setnchannels(2), out.setsampwidth(2), out.setframerate(RATE)
        out.writeframes((song * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
