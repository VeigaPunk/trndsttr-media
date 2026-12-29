"""Write the showcase spec for a take: python3 build.py TAKE_DIR OUT_SPEC.

Shot times come from the take's own marks, so a new take needs no hand timing.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

take, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
here = out.parent
events = json.loads((take / "events.json").read_text())
lines = json.loads((Path(__file__).parent / "lines.json").read_text())


captions = {"library": "Everything is saved to your library, marked as AI generated."}


def length(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True).stdout.strip())


clips = {p.stem: p for p in sorted(take.glob("*.mp4"))}
ends = {name: length(path) for name, path in clips.items()}


def at(scene, pattern, last=False):
    hits = [(part, t) for part, t, what in events[scene] if re.search(pattern, what)]
    if not hits:
        raise SystemExit(f"{scene}: no mark matches {pattern!r}")
    return hits[-1] if last else hits[0]


def shot(scene, start, stop, line, before=0.0, after=0.0, focus=0.0, seconds=None, zoom=None):
    """A shot from mark `start` to mark `stop` of a scene, kept inside one recording."""
    (part, begin), (part2, finish) = at(scene, *start), at(scene, *stop)
    clip = f"{scene}-{part}"
    begin = max(begin + before, 0)
    finish = ends[clip] if part2 != part else finish + after
    finish = min(finish, ends[clip] - 0.05)
    if finish - begin < 1:
        raise SystemExit(f"{scene} {start} to {stop}: only {finish - begin:.1f}s of footage in {clip}")
    made = {"clip": clip, "from": round(begin, 2), "to": round(finish, 2), "focus": focus}
    if line:
        made |= {"voice": f"voice/{line}.mp3", "say": captions.get(line, lines[line])}
    if seconds:
        made["seconds"] = seconds
    if zoom:
        made["zoom"] = zoom
    return made


def raw(clip, line, focus=0.6, seconds=None, begin=0.0, finish=None):
    made = {"clip": clip, "from": begin, "to": finish or round(ends[clip] - 0.05, 2), "focus": focus,
            "voice": f"voice/{line}.mp3", "say": lines[line]}
    if seconds:
        made["seconds"] = seconds
    return made


story = [
    raw("gen-seedance", "hook2", seconds=4.6, finish=4.6),
    shot("key", ("tap Connect",), ("studio",), "key", before=-4.0, after=3.0),
    raw("picture-1", "picture", focus=0.0, begin=84.0),
    shot("picture", ("tap Generate \\(",), ("confirmed",), "price", before=-0.5, after=2.0, focus=1.0),
    shot("picture", ("done",), ("done",), "picdone", before=-2.0, after=6.0, seconds=3.6),
    shot("seedance", ("tap Choose",), ("tap Done",), "seedance", before=-1.5, after=4.0, focus=0.6),
    raw("seedance-3", "sdwait", focus=0.0, begin=10.0, finish=22.0, seconds=3.4),
    raw("gen-seedance", "seedone2", seconds=5.0),
    shot("kling", ("tap Change the model",), ("tap Remove",), "kling", before=-1.5, after=16.0),
    shot("kling", ("tap Generate \\(",), ("confirmed",), "klingprice", before=-0.5, after=2.0, focus=1.0),
    raw("gen-kling", "klingdone", focus=0.5, seconds=5.0),
    shot("music", ("tap Play",), ("played",), "music", before=0.3),
    shot("library", ("tap Library",), ("tap All",), "library", before=0.5, after=3.0, seconds=6.0),
    {"end": True, "voice": "voice/cta.mp3"},
]
spec = {
    "kind": "media-showcase", "schema_version": 1, "name": "OPD Studio", "accent": "#86dfc9",
    "background": "#0d1114",
    "clips": {name: str(path.relative_to(here)) if path.is_relative_to(here) else str(path)
              for name, path in clips.items()},
    "music": "music.mp3", "music_gain_db": -13,
    "end": ["OPD Studio", "Free for Android and iPhone", "*veigapunk.dev", "Open Design link in the description"],
    "cuts": {
        "tiktok": {"platform": "tiktok", "shots": story},
        "youtube-wide": {"platform": "youtube", "frame": "landscape", "length": [60, 120], "shots": story},
    },
}
out.write_text(json.dumps(spec, indent=1))
print("\n".join(f"{s.get('clip', 'end'):12} {s.get('from', 0):7} {s.get('to', 0):7}" for s in story))
