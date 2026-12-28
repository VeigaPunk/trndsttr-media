"""Join parts of a take into the clips that `media showcase` cuts from.

    python trim.py TAKE_DIR OUT_DIR

clips.json lists each clip as [recording, from, to, seconds, top]: which part of which recording, how
long it runs, and the first row of the phone's screen to show. A PNG is held still for its seconds.
"""

import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FPS, WIDTH, HEIGHT = 30, 1080, 1560


def join(take, out, name, parts):
    inputs, chains = [], []
    for index, (source, start, end, seconds, top) in enumerate(parts):
        still = source.endswith(".png")
        inputs += ["-loop", "1", "-t", str(seconds)] if still else ["-ss", str(start), "-t", str(end - start)]
        inputs += ["-i", str(take / source)]
        speed = 1 if still else seconds / (end - start)
        frames = round(seconds * FPS)
        chains.append(f"[{index}:v]setpts=(PTS-STARTPTS)*{speed:.6f},fps={FPS},crop={WIDTH}:{HEIGHT}:0:{top},"
                      f"tpad=stop_mode=clone:stop_duration=9,trim=end_frame={frames},setpts=PTS-STARTPTS,"
                      f"format=yuv420p,setsar=1[p{index}]")
    chains.append("".join(f"[p{index}]" for index in range(len(parts))) + f"concat=n={len(parts)}[video]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "[video]",
                    "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", str(out / f"{name}.mp4")], check=True)


def main():
    take, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    clips = json.loads(pathlib.Path(__file__).with_name("clips.json").read_text())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda item: join(take, out, *item), clips.items()))


if __name__ == "__main__":
    main()
