"""Splits a narration take into one file for each line, with the time of every word.

  python3 voice.py LANG TAKE.mp3 WORDS.json OUT LINE...     (LINES=DIR/lines.json for another film)

WORDS.json is the transcript with word timings. The words written to OUT/LANG/<line>.json are the ones of lines.json,
so a caption says "V4.1" where the voice says "four point one". A line starts and ends in the silence around it.
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

lang, take, heard, out, *names = sys.argv[1:]
lines = json.loads(Path(os.environ.get("LINES", Path(__file__).parent / "lines.json")).read_text())[lang]
heard = json.loads(Path(heard).read_text())
heard = [w for w in (heard["words"] if isinstance(heard, dict) else heard) if w.get("type", "word") == "word" and re.search(r"\w", w["text"])]
listed, heard = heard, []
inside = False
for word in listed:  # directions such as [long pause] are listed too
    inside = inside or word["text"].startswith("[")
    if not inside:
        heard.append(word)
    inside = inside and not word["text"].endswith("]")
plain = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
wanted = [(name, word) for name in names for word in lines[name].split()]
a, b = [plain(w) for _, w in wanted], [plain(w["text"]) for w in heard]
time = [None] * len(wanted)
for i, j, n in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
    for k in range(n):
        time[i + k] = [heard[j + k]["start"], heard[j + k]["end"], j + k]
i = 0
while i < len(wanted):  # a run of words that were written another way shares the time between its neighbours
    if time[i]:
        i += 1
        continue
    stop = i
    while stop < len(wanted) and not time[stop]:
        stop += 1
    first = time[i - 1][2] + 1 if i else 0
    last = time[stop][2] if stop < len(wanted) else len(heard)
    span = heard[first:last]
    begin = span[0]["start"] if span else time[i - 1][1]
    end = span[-1]["end"] if span else time[stop][0]
    sizes = [len(a[k]) + 1 for k in range(i, stop)]
    print("spread", [w for _, w in wanted[i:stop]], "over", [w["text"] for w in span])
    for k in range(i, stop):
        share = (end - begin) * sizes[k - i] / sum(sizes)
        time[k] = [begin, begin + share, last - 1]
        begin += share
    i = stop
folder = Path(out) / lang
folder.mkdir(parents=True, exist_ok=True)
for name in names:
    of = [k for k, (n, _) in enumerate(wanted) if n == name]
    start = max(time[of[0]][0] - 0.06, time[of[0] - 1][1] if of[0] else 0)
    end = time[of[-1]][1] + 0.14
    if of[-1] + 1 < len(wanted):
        end = min(end, time[of[-1] + 1][0])
    words = [{"text": wanted[k][1], "start": round(time[k][0] - start, 3), "end": round(time[k][1] - start, 3)} for k in of]
    sentences, first = [], words[0]
    for n, word in enumerate(words):
        if word["text"][-1] in ".?!":
            sentences.append([max(first["start"], 0), word["end"]])
            first = words[n + 1] if n + 1 < len(words) else None
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", take, "-af",
                    f"afade=t=in:d=0.02,afade=t=out:st={end - start - 0.05:.3f}:d=0.05", "-c:a", "libmp3lame", "-b:a", "256k", "-ar", "48000", str(folder / f"{name}.mp3")], check=True)
    (folder / f"{name}.json").write_text(json.dumps({"words": words, "sentences": sentences}, ensure_ascii=False))
    print(f"{name:9} {end - start:5.1f} s")
