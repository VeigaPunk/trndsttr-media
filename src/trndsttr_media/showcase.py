"""``media showcase``: one set of recorded footage, a different edit for each platform.

A spec names the clips once and then lists cuts. A cut belongs to a platform and is a list of shots:
which part of a clip, how long it runs, where to look, what the caption says and what is spoken.
The app fills the width of the frame, so its text stays readable on a phone, and every caption sits
inside the area the platform leaves free. Each cut is measured against the platform's ``cut`` block.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import compose, media
from .platforms import load_platform

KIND = "media-showcase"
SCHEMA_VERSION = 1
FPS = 30
NUMBER = (int, float)
TOP = {"kind": str, "schema_version": int, "name": str, "accent": str, "background": str, "clips": dict,
       "music": str, "music_gain_db": NUMBER, "end": list, "cuts": dict}
CUT = {"platform": str, "frame": str, "shots": list, "length": list}
SHOT = {"clip": str, "from": NUMBER, "to": NUMBER, "seconds": NUMBER, "focus": NUMBER, "zoom": NUMBER,
        "text": str, "say": str, "voice": str, "end": bool}
VOICE_LEAD, VOICE_TAIL = 0.1, 0.25
MAX_WORDS = 7
PAGE = """<!doctype html><meta charset=utf-8><style>
*{{margin:0;box-sizing:border-box}}body{{width:{w}px;height:{h}px;overflow:hidden;background:{bg};
font-family:Inter,"Helvetica Neue",Arial,sans-serif;color:#fff;position:relative}}
.name{{position:absolute;left:{x}px;top:{name_y}px;font-size:34px;font-weight:600;color:{accent}}}
.text{{position:absolute;left:{x}px;width:{tw}px;top:{ty}px;height:{th}px;display:flex;align-items:{align};
font-size:{size}px;font-weight:800;line-height:1.08;letter-spacing:-.025em;text-wrap:balance}}
.end{{position:absolute;left:{x}px;width:{ew}px;top:0;height:100%;display:flex;flex-direction:column;
justify-content:center;gap:28px;font-size:42px;line-height:1.3;overflow-wrap:anywhere}}
.end b{{font-size:{size}px;line-height:1.05;letter-spacing:-.025em}}.end i{{font-style:normal;color:{accent}}}
.panel{{position:absolute;left:{px}px;top:{py}px;width:{pw}px;height:{ph}px;border-radius:{radius};background:#000}}
</style><body>{body}"""


def _keys(block: Any, allowed: dict[str, Any], label: str) -> dict[str, Any]:
    if not isinstance(block, dict):
        raise media.MediaError(f"{label} must be an object")
    unknown = sorted(set(block) - set(allowed))
    if unknown:
        raise media.MediaError(f"{label} has unknown keys: {', '.join(unknown)}")
    for key, value in block.items():
        if not isinstance(value, allowed[key]) or (isinstance(value, bool) and allowed[key] is not bool):
            raise media.MediaError(f"{label}.{key} has the wrong type")
    return block


def _file(base: Path, name: str, label: str) -> Path:
    path = base / name
    if not path.is_file():
        raise media.MediaError(f"{label} not found: {name}")
    return path


def load_spec(path: Path) -> dict[str, Any]:
    """Read and validate a spec completely before any work starts; paths resolve beside it."""
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise media.MediaError(f"showcase spec unreadable: {path} ({type(exc).__name__})") from None
    _keys(spec, TOP, "spec")
    if spec.get("kind") != KIND or spec.get("schema_version") != SCHEMA_VERSION:
        raise media.MediaError(f"spec needs kind {KIND!r} and schema_version {SCHEMA_VERSION}")
    if not spec.get("name") or not spec.get("clips") or not spec.get("cuts"):
        raise media.MediaError("spec needs a name, clips and cuts")
    for key in ("accent", "background"):
        if key in spec and not re.fullmatch(r"#[0-9a-fA-F]{6}", spec[key]):
            raise media.MediaError(f"{key} must be a color such as #1a2b3c")
    base = path.resolve().parent
    spec["clips"] = {name: _file(base, file, f"clip {name}") for name, file in spec["clips"].items()}
    if "music" in spec:
        spec["music"] = _file(base, spec["music"], "music")
    for name, cut in spec["cuts"].items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            raise media.MediaError(f"cut name {name!r} must be lowercase letters, digits and hyphens")
        _keys(cut, CUT, f"cuts.{name}")
        if "platform" not in cut or not cut.get("shots"):
            raise media.MediaError(f"cuts.{name} needs a platform and shots")
        for index, shot in enumerate(cut["shots"]):
            label = f"cuts.{name}.shots[{index}]"
            _keys(shot, SHOT, label)
            if "voice" in shot:
                shot["voice"] = _file(base, shot["voice"], f"{label} voice")
            elif "seconds" not in shot:
                raise media.MediaError(f"{label} needs seconds or a voice file")
            if shot.get("end"):
                if index == 0 or not spec.get("end"):
                    raise media.MediaError(f"{label}: an end card needs the spec's end lines and cannot open a cut")
                continue
            if shot.get("clip") not in spec["clips"]:
                raise media.MediaError(f"{label} names an unknown clip {shot.get('clip')!r}")
            if not 0 <= shot.get("from", 0) < shot.get("to", float("inf")):
                raise media.MediaError(f"{label}: from must come before to")
            if not 0 <= shot.get("focus", 0) <= 1 or shot.get("zoom", 1) < 1:
                raise media.MediaError(f"{label}: focus is between 0 (top) and 1 (bottom), zoom is at least 1")
    return spec


def phrases(text: str, seconds: float) -> list[tuple[str, float]]:
    """Split spoken text into short captions, each shown for its share of the time."""
    clauses: list[list[str]] = [[]]
    for word in text.split():
        clauses[-1].append(word)
        if word[-1] in ".!?:" or (word[-1] == "," and len(clauses[-1]) > 2):
            clauses.append([])
    lines = []
    for clause in filter(None, clauses):
        parts = -(-len(clause) // MAX_WORDS)  # equal parts, so no caption ends on a stray word
        cuts = [len(clause) * part // parts for part in range(parts + 1)]
        lines += [" ".join(clause[start:end]) for start, end in zip(cuts, cuts[1:], strict=False)]
    total = sum(map(len, lines))
    return [(line, seconds * len(line) / total) for line in lines]


def layout(platform: dict[str, Any], frame: str) -> dict[str, Any]:
    """Where the caption and the app go: inside the platform's free area, with the app as wide as it can be."""
    size = platform["profiles"][frame]
    width, height = size["width"], size["height"]
    safe = (platform.get("cut") or {}).get("safe") or {}
    if frame == "landscape":
        return {"w": width, "h": height, "x": 110, "name_y": 90, "tw": 800, "ew": width - 220, "ty": 0, "th": height, "align": "center",
                "size": 84, "px": 1000, "py": 0, "pw": 810, "ph": height, "radius": "0"}
    top, right = safe.get("top", 120), safe.get("right", 60)
    left = max(safe.get("left", 0), 60)
    text_top = top + 54
    text_width = width - left - max(right, 60)
    return {"w": width, "h": height, "x": left, "name_y": top, "tw": text_width, "ew": text_width, "ty": text_top,
            "th": 250, "align": "center", "size": 78, "px": 30, "py": text_top + 270, "pw": width - 60,
            "ph": height - text_top - 270, "radius": "44px 44px 0 0"}


def crop(source: tuple[int, int], place: dict[str, Any], focus: float, zoom: float) -> tuple[int, int, int, int]:
    """The part of a recording that fills the panel: as wide as the recording, or narrower with zoom."""
    ratio = place["pw"] / place["ph"]
    width = min(source[0], source[1] * ratio) / zoom
    height = width / ratio
    even = [int(value) // 2 * 2 for value in (width, height, (source[0] - width) / 2, (source[1] - height) * focus)]
    return even[0], even[1], even[2], even[3]


def _pictures(pages: list[tuple[str, bool]], place: dict[str, Any], work: Path, chromium: str) -> list[Path]:
    """Render the still layers with Chromium; a page is a body and whether it stays transparent."""
    made = []
    for index, (body, clear) in enumerate(pages):
        page, picture = work / f"page-{index}.html", work / f"page-{index}.png"
        page.write_text(body, encoding="utf-8")
        result = media.run_argv(
            [chromium, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
             f"--window-size={place['w']},{place['h']}", f"--user-data-dir={work / 'profile'}", "--no-first-run",
             "--disable-extensions", "--disable-background-networking", "--proxy-server=127.0.0.1:9",
             *(["--default-background-color=00000000"] if clear else []),
             f"--screenshot={picture}", page.as_uri()], capture_output=True, text=True, timeout=120)
        if result.returncode != 0 or not picture.is_file():
            raise media.MediaError("chromium could not render a caption", exit_code=1)
        made.append(picture)
    return made


def check_cut(platform: dict[str, Any], seconds: float, length: list | None = None) -> list[str]:
    """What the platform's own ``cut`` block says about a finished length."""
    low, high = length or (platform.get("cut") or {}).get("seconds") or (0, float("inf"))
    if low <= seconds <= high:
        return []
    return [f"{seconds:.1f}s is outside the {low:g} to {high:g}s this cut aims for"]


def build_cut(spec: dict[str, Any], name: str, out: Path, *, chromium: str, ffmpeg: str = "ffmpeg",
              ffprobe: str = "ffprobe", runner: Callable = media.run_argv) -> dict[str, Any]:
    """Render one cut and report its length, shots and warnings."""
    cut = spec["cuts"][name]
    platform = load_platform(cut["platform"])
    frame = cut.get("frame", "portrait")
    if frame not in platform["profiles"]:
        raise media.MediaError(f"cuts.{name}: {cut['platform']} has no {frame} profile")
    place = layout(platform, frame)
    style = {**place, "accent": spec.get("accent", "#7aa2f7")}
    background = spec.get("background", "#0b0d12")
    label = f"<div class=name>{html.escape(spec['name'])}</div>"
    pages = [(PAGE.format(**style, bg=background, body=label), False),
             (PAGE.format(**style, bg="transparent", body="<div class=panel></div>"), True)]

    shots, clock = [], 0.0
    for shot in cut["shots"]:
        spoken = media.media_duration(media.probe(shot["voice"], ffprobe)) if "voice" in shot else 0.0
        frames = round(max(shot.get("seconds", 0), spoken + VOICE_LEAD + VOICE_TAIL if spoken else 0) * FPS)
        seconds = frames / FPS
        captions = []
        if shot.get("end"):
            first, *rest = spec["end"]
            body = f"<div class=end><b>{html.escape(first)}</b>" + "".join(
                f"<{'i' if line.startswith('*') else 'span'}>{html.escape(line.lstrip('*'))}</"
                f"{'i' if line.startswith('*') else 'span'}>" for line in rest) + "</div>"
            captions.append((len(pages), 0.0, seconds))
            pages.append((PAGE.format(**style, bg=background, body=body), False))
        else:
            told = phrases(shot["say"], spoken or seconds) if shot.get("say") else [(shot.get("text", ""), seconds)]
            start = 0.0
            for index, (text, share) in enumerate(told):
                until = seconds if index == len(told) - 1 else start + share + (VOICE_LEAD if index == 0 else 0)
                if text:
                    captions.append((len(pages), start, until))
                    pages.append((PAGE.format(**style, bg="transparent",
                                              body=f"<div class=text><span>{html.escape(text)}</span></div>"), True))
                start = until
        shots.append({**shot, "at": clock, "seconds": seconds, "frames": frames, "captions": captions})
        clock += seconds

    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}."))
    try:
        pictures = _pictures(pages, place, work, chromium)
        encode = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]

        def ffmpeg_run(inputs: list[str], chains: list[str], *args: str) -> None:
            result = runner([ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex",
                             ";".join(chains), *args], capture_output=True, text=True)
            if result.returncode != 0:
                raise media.MediaError(f"ffmpeg failed on cut {name}: {(result.stderr or '').strip()[-400:]}",
                                       exit_code=1)

        # Each shot is encoded on its own, so memory does not grow with the length of the cut.
        hold = f"loop=loop=-1:size=1,setpts=N/({FPS}*TB),fps={FPS}"
        for index, shot in enumerate(shots):
            segment = work / f"shot-{index}.mp4"
            finish_shot = f"trim=end_frame={shot['frames']},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[video]"
            if shot.get("end"):
                ffmpeg_run(["-i", str(pictures[shot["captions"][0][0]])], [f"[0:v]{hold},{finish_shot}"],
                           "-map", "[video]", *encode, str(segment))
                continue
            clip = spec["clips"][shot["clip"]]
            info = media.probe(clip, ffprobe)
            begin = shot.get("from", 0)
            finish = shot.get("to", media.media_duration(info))
            stream = media.video_stream(info)
            if stream is None or not finish or finish <= begin:
                raise media.MediaError(f"cuts.{name}: clip {shot['clip']} has no footage at {begin:g}s")
            w, h, x, y = crop(media.display_dims(stream), place, shot.get("focus", 0), shot.get("zoom", 1))
            inputs = ["-i", str(pictures[0]), "-i", str(pictures[1]),
                      "-ss", f"{begin:g}", "-t", f"{finish - begin:g}", "-i", str(clip)]
            chains = [f"[0:v]{hold}[base]",
                      f"[1:v]alphaextract,crop={place['pw']}:{place['ph']}:{place['px']}:{place['py']},{hold}[mask]",
                      f"[2:v]setpts=(PTS-STARTPTS)*{shot['seconds'] / (finish - begin):.6f},fps={FPS},"
                      f"crop={w}:{h}:{x}:{y},scale={place['pw']}:{place['ph']}:flags=lanczos,setsar=1,"
                      "tpad=stop_mode=clone:stop_duration=2[film]",
                      "[film][mask]alphamerge[app]", f"[base][app]overlay={place['px']}:{place['py']}[v0]"]
            for step, (page, start, until) in enumerate(shot["captions"]):
                inputs += ["-i", str(pictures[page])]
                chains.append(f"[v{step}][{step + 3}:v]overlay=0:0:"
                              f"enable='gte(t,{start:.3f})*lt(t,{until:.3f})'[v{step + 1}]")
            chains.append(f"[v{len(shot['captions'])}]{finish_shot}")
            ffmpeg_run(inputs, chains, "-map", "[video]", *encode, str(segment))

        listing = work / "shots.txt"
        listing.write_text("".join(f"file 'shot-{index}.mp4'\n" for index in range(len(shots))), encoding="utf-8")
        inputs, chains, voices = ["-f", "concat", "-safe", "0", "-i", str(listing)], [], []
        inputs += ["-stream_loop", "-1", "-i", str(spec["music"])] if "music" in spec else [
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        for index, shot in enumerate(shots):
            if "voice" in shot:
                inputs += ["-i", str(shot["voice"])]
                chains.append(f"[{len(voices) + 2}:a]aresample=48000,aformat=channel_layouts=stereo,"
                              f"adelay={round((shot['at'] + VOICE_LEAD) * 1000)}:all=1[n{index}]")
                voices.append(f"[n{index}]")
        chains.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=end={clock:.4f},"
                      f"volume={spec.get('music_gain_db', 0):g}dB[bed]")
        if voices:
            chains.append(f"{''.join(voices)}amix=inputs={len(voices)}:normalize=0,apad,atrim=end={clock:.4f},"
                          "asplit[said][key]")
            chains.append("[bed][key]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=350[low]")
            chains.append("[said][low]amix=inputs=2:normalize=0[mix]")
        else:
            chains.append("[bed]anull[mix]")
        loud = "loudnorm=I=-14:TP=-1.5:LRA=11," if voices or "music" in spec else ""
        chains.append(f"[mix]{loud}aresample=48000,afade=t=out:st={max(clock - 0.4, 0):.3f}:d=0.4[audio]")
        stage = work / "cut.mp4"
        ffmpeg_run(inputs, chains, "-map", "0:v", "-map", "[audio]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                   "-t", f"{clock:.4f}", "-movflags", "+faststart", str(stage))
        info = media.probe(stage, ffprobe)
        warnings = check_cut(platform, clock, cut.get("length"))
        still_start = media.opening_warning(media.opening_motion(stage, ffmpeg=ffmpeg))
        warnings += [still_start] if still_start else []
        stage.replace(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return {"cut": name, "platform": cut["platform"], "frame": frame, "file": out.name,
            "seconds": round(media.media_duration(info) or clock, 2), "warnings": warnings,
            "shots": [{"at": round(shot["at"], 2), "text": shot.get("say") or shot.get("text", "")} for shot in shots]}


def build(path: Path, out: Path, *, only: list[str] | None = None, chromium: str | None = None,
          ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe") -> dict[str, Any]:
    """Build every cut of a spec, or the ones in ``only``, as ``<out>/<cut>.mp4``."""
    spec = load_spec(path)
    unknown = sorted(set(only or []) - set(spec["cuts"]))
    if unknown:
        raise media.MediaError(f"unknown cut: {', '.join(unknown)}; the spec has {', '.join(spec['cuts'])}")
    binary = compose.find_chromium(chromium)
    return {"kind": KIND, "schema_version": SCHEMA_VERSION, "name": spec["name"],
            "cuts": [build_cut(spec, name, out / f"{name}.mp4", chromium=binary, ffmpeg=ffmpeg, ffprobe=ffprobe)
                     for name in only or spec["cuts"]]}
