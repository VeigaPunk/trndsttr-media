"""Cut one reading of a whole script into a file for each line, with the time of every word.

python voice.py READING.mp3 WORDS.json OUT_DIR NAME...

The script is read in one go, which keeps the tone even, with [pause] between the lines; WORDS.json is the list of words
with their times that ElevenLabs gives with the reading, tags included. A line starts after the pause before it and ends
in the pause after it, and the cut goes where the reading is silent.
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def silences(path, floor=-38, least=0.1):
    said = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"silencedetect=n={floor}dB:d={least}", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    return list(zip([float(x) for x in re.findall(r"silence_start: ([-\d.]+)", said)], [float(x) for x in re.findall(r"silence_end: ([\d.]+)", said)]))


def lines(words, names):
    """The words of each line. A pause inside a line, after an ellipsis, does not end it."""
    out, row = [], []
    for word in words:
        if word["text"].startswith("["):
            if word["text"] == "[pause]" and row and not row[-1]["text"].endswith("…"):
                out.append(row)
                row = []
        else:
            row.append(word)
    out += [row] if row else []
    if len(out) != len(names):
        raise SystemExit(f"{len(out)} lines for {len(names)} names: " + " | ".join(" ".join(w["text"] for w in r) for r in out))
    return out


def main(reading, words, folder, *names):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    quiet, rows = silences(reading), lines(json.loads(Path(words).read_text())["words"], names)
    end = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", reading], capture_output=True, text=True).stdout)

    def gap(after, before):
        """The silence between two lines: the longest one near the times given."""
        near = [(min(b, before + 0.3) - max(a, after - 0.3), a, b) for a, b in quiet if b > after - 0.3 and a < before + 0.3]
        return max(near)[1:] if near else (after, before)
    gaps = [(0, max(rows[0][0]["start"] - 0.05, 0))] + [gap(a[-1]["end"], b[0]["start"]) for a, b in zip(rows, rows[1:])] + [(min(rows[-1][-1]["end"] + 0.1, end), end)]
    for name, row, before, after in zip(names, rows, gaps, gaps[1:]):
        start, stop = max(before[1] - 0.06, before[0]), min(after[0] + 0.12, after[1])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", reading, "-af", f"atrim={start:.3f}:{stop:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={stop - start - 0.05:.3f}:d=0.05",
                        "-b:a", "192k", str(folder / f"{name}.mp3")], check=True)
        said = [{"text": w["text"], "type": "word", "start": round(max(w["start"] - start, 0), 3), "end": round(min(w["end"], stop) - start, 3)} for w in row]
        (folder / f"{name}.json").write_text(json.dumps({"words": said}, ensure_ascii=False))
        print(f"{name}: {stop - start:.2f} s  {' '.join(w['text'] for w in row)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
