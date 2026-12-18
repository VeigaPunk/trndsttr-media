#!/usr/bin/env python3
"""Verification harness for the DAWN OF THE PLANET OF THE AGENTS v4.0 package.

usage: verify_dawn_v4.py [ROOT] [--expect FILE] [--emit-dir DIR] [--finalize] [--media PATH] [--skip-av]

Read-only by default: every check prints PASS / FAIL / SKIP with evidence.
  --emit-dir DIR  write verification.json into DIR (outside the package is fine).
  --finalize      write reports/verification.json, manifest.json (schema_version 3) and,
                  last, SHA256SUMS inside the package, then self-check SHA256SUMS.
Exit status is 1 when any check FAILs. Dependencies: stdlib, numpy, opencv; external
ffprobe/ffmpeg, the repo `media` CLI and (optional) tesseract.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

TITLE = "DAWN OF THE PLANET OF THE AGENTS"
VERSION = "4.0"
_B = r"(?<![A-Za-z0-9])"
_E = r"(?![A-Za-z0-9])"
BANNED_RE = re.compile(_B + r"(sony|playstation|dualsense|ps5|xbox|nintendo|golden ?gate|kubrick|hal ?9000|daisy)" + _E, re.I)
FRANCHISE_RE = re.compile(_B + r"(planet of the apes|space odyssey)" + _E, re.I)
CLAIM_RE = re.compile(_B + r"(native[ -]?4k|8k|imax|70 ?mm|longest (?:film|movie|livestream|live ?stream))" + _E, re.I)
CJK_RE = re.compile("[\u1100-\u11ff\u2e80-\u2fdf\u3000-\u30ff\u3100-\u31ff\u3400-\u4dbf\u4e00-\u9fff"
                    "\ua960-\ua97f\uac00-\ud7af\uf900-\ufaff\ufe30-\ufe4f\uff00-\uffef\U00020000-\U0003134f]")
PUA_RE = re.compile("[\ue000-\uf8ff\U000f0000-\U0010ffff]")
ABS_RE = re.compile(r"(?<![A-Za-z0-9_.~-])/(?:home|fast|root|tmp|Users)/[A-Za-z0-9_.-]+")
DATA_URI_RE = re.compile(r"data:[A-Za-z0-9.+/-]+;base64,[A-Za-z0-9+/=\s]+")
LAP_K = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float32)
SKIP_DIRS = {"__pycache__", ".git"}


# ---------------------------------------------------------------- helpers
def utcnow() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


_SHA: dict[str, str] = {}


def sha256(p: Path) -> str:
    k = str(p.resolve())
    if k not in _SHA:
        with open(p, "rb") as f:
            _SHA[k] = hashlib.file_digest(f, "sha256").hexdigest()
    return _SHA[k]


def walk(root: Path) -> list[str]:
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in files:
            p = Path(d, f)
            if p.is_file():
                out.append(p.relative_to(root).as_posix())
    return sorted(out)


def gmatch(rel: str, pat: str) -> bool:
    if pat.endswith("/**"):
        return rel.startswith(pat[:-2])
    return fnmatch.fnmatchcase(rel, pat)


def run(argv: list[str], timeout: int = 1800) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(argv, 127, "", f"{type(e).__name__}: {e}")


def cap(xs: list, n: int = 40) -> list:
    return xs if len(xs) <= n else xs[:n] + [f"... {len(xs) - n} more"]


class Report:
    def __init__(self) -> None:
        self.checks: list[dict[str, Any]] = []

    def add(self, cid: str, status: str, summary: str, **evidence: Any) -> None:
        self.checks.append({"id": cid, "status": status, "summary": summary, "evidence": evidence})
        print(f"[{status:4}] {cid:28} {summary}", flush=True)

    def ok(self, cid: str, cond: bool, summary: str, **ev: Any) -> None:
        self.add(cid, "PASS" if cond else "FAIL", summary, **ev)

    def counts(self) -> dict[str, int]:
        c = {"PASS": 0, "FAIL": 0, "SKIP": 0}
        for x in self.checks:
            c[x["status"]] += 1
        return c


# ---------------------------------------------------------------- G1 text
def json_strings(obj: Any, drop_prompts: bool, path: str = "$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}(key)", str(k)
            if drop_prompts and "prompt" in str(k).lower():
                continue
            yield from json_strings(v, drop_prompts, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from json_strings(v, drop_prompts, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def check_text(rep: Report, root: Path, files: list[str], cfg: dict) -> None:
    exts = set(cfg["extensions"])
    scanned, hits = [], {"banned": [], "franchise": [], "claims": [], "cjk": [], "pua": [], "abs_path": []}
    pats = {"banned": BANNED_RE, "franchise": FRANCHISE_RE, "claims": CLAIM_RE, "cjk": CJK_RE, "pua": PUA_RE,
            "abs_path": ABS_RE}
    for rel in files:
        if Path(rel).suffix.lower() not in exts or any(gmatch(rel, g) for g in cfg["exclude_globs"]):
            continue
        scanned.append(rel)
        raw = (root / rel).read_text("utf-8", errors="replace")
        units: list[tuple[str, str]]
        if rel.endswith(".json"):
            try:
                units = list(json_strings(json.loads(raw), rel.endswith(".generation.json")))
            except ValueError:
                units = [("raw(unparseable json)", raw)]
        else:
            units = [("", DATA_URI_RE.sub("data:;base64,", raw))]
        for where, text in units:
            for name, rx in pats.items():
                for m in rx.finditer(text):
                    line = text.count("\n", 0, m.start()) + 1
                    loc = where or f"line {line}"
                    shown = m.group(0) if name != "abs_path" else f"<absolute path under {m.group(0).split('/')[1]}>"
                    hits[name].append(f"{rel}:{loc}: {shown!r}" if name not in ("cjk", "pua")
                                      else f"{rel}:{loc}: U+{ord(m.group(0)[0]):04X}")
    ev = {"files_scanned": len(scanned), "excluded_globs": cfg["exclude_globs"]}
    rep.ok("g1_banned_words", not hits["banned"], f"{len(hits['banned'])} banned-word hits in {len(scanned)} files",
           pattern=BANNED_RE.pattern, hits=cap(hits["banned"]), **ev)
    rep.ok("g1_franchise_words", not hits["franchise"], f"{len(hits['franchise'])} franchise hits (title exempt)",
           pattern=FRANCHISE_RE.pattern, hits=cap(hits["franchise"]))
    rep.ok("g1_format_claims", not hits["claims"], f"{len(hits['claims'])} format/record claim hits",
           pattern=CLAIM_RE.pattern, hits=cap(hits["claims"]))
    rep.ok("g1_no_cjk", not hits["cjk"], f"{len(hits['cjk'])} CJK code points", hits=cap(hits["cjk"]))
    rep.ok("g1_no_pua", not hits["pua"], f"{len(hits['pua'])} private-use code points", hits=cap(hits["pua"]))
    rep.ok("g1_no_abs_paths", not hits["abs_path"], f"{len(hits['abs_path'])} absolute path hits",
           hits=cap(hits["abs_path"]))


# ---------------------------------------------------------------- sidecars
def check_sidecars(rep: Report, root: Path, files: list[str], cfg: dict) -> None:
    exts = set(cfg["extensions"])
    lpath = root / cfg["lineage"]
    lineage: dict = {}
    if lpath.is_file():
        try:
            lineage = json.loads(lpath.read_text()).get("derived", {})
        except ValueError:
            pass
    fset = set(files)
    media = [r for r in files if r.split("/", 1)[0] in cfg["roots"] and Path(r).suffix.lower() in exts]
    covered, bad, missing = {"sidecar": 0, "lineage": 0}, [], []
    synth = {"true": 0, "false": 0}
    for rel in media:
        sc = rel + ".generation.json"
        sha = sha256(root / rel)
        if sc in fset:
            try:
                d = json.loads((root / sc).read_text())
            except ValueError:
                bad.append(f"{sc}: unparseable")
                continue
            errs = []
            if not isinstance(d.get("synthetic"), bool):
                errs.append("synthetic flag missing/non-bool")
            if (d.get("output") or {}).get("sha256") != sha:
                errs.append("output.sha256 mismatch")
            if errs:
                bad.append(f"{sc}: {', '.join(errs)}")
                continue
            covered["sidecar"] += 1
            synth[str(d["synthetic"]).lower()] += 1
        elif rel in lineage:
            ent = lineage[rel]
            errs = []
            if ent.get("sha256") not in (None, sha):
                errs.append("lineage sha256 stale")
            if not isinstance(ent.get("synthetic"), bool):
                errs.append("lineage synthetic flag missing")
            elif ent["synthetic"] is False and not ent.get("reason"):
                errs.append("non-synthetic lineage entry without reason")
            if errs:
                bad.append(f"{rel} (lineage): {', '.join(errs)}")
                continue
            covered["lineage"] += 1
            synth[str(ent["synthetic"]).lower()] += 1
        else:
            missing.append(rel)
    n = len(media)
    cov = (covered["sidecar"] + covered["lineage"]) / n if n else 0.0
    rep.ok("sidecar_coverage", n > 0 and cov >= cfg["min_coverage"] and not bad,
           f"{cov * 100:.1f}% of {n} media files covered ({covered['sidecar']} sidecar, {covered['lineage']} lineage)",
           coverage_pct=round(cov * 100, 2), media_files=n, covered=covered, synthetic_counts=synth,
           lineage_file=cfg["lineage"] if lpath.is_file() else None, invalid=cap(bad), missing=cap(missing))


# ---------------------------------------------------------------- video
def ffprobe(p: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], 120)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {}


def fps_of(s: str | None) -> float | None:
    try:
        a, b = (s or "").split("/")
        return float(a) / float(b) if float(b) else None
    except ValueError:
        return None


def ebur128(p: Path) -> dict:
    r = run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(p), "-map", "0:a:0", "-vn",
             "-af", "ebur128=peak=true", "-f", "null", "-"])
    summ = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else ""
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summ)
    tp = re.search(r"True peak:\s+Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    return {"integrated_lufs": float(i.group(1)) if i else None, "true_peak_dbtp": float(tp.group(1)) if tp else None,
            "rc": r.returncode}


def silences(p: Path, noise_db: float, min_s: float) -> list[list[float]]:
    r = run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(p), "-map", "0:a:0", "-vn",
             "-af", f"silencedetect=noise={noise_db}dB:d={min_s}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", r.stderr)]
    return [[round(s, 3), round(ends[i], 3) if i < len(ends) else None] for i, s in enumerate(starts)]


def freezes(p: Path, noise_db: float, d: float, duration: float) -> list[list[float]]:
    r = run(["ffmpeg", "-nostats", "-hide_banner", "-threads", "0", "-i", str(p), "-map", "0:v:0", "-an",
             "-vf", f"scale=480:-2:flags=area,freezedetect=n={noise_db}dB:d={d}", "-f", "null", "-"])
    st = [float(x) for x in re.findall(r"freeze_start: (-?[\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"freeze_end: (-?[\d.]+)", r.stderr)]
    return [[round(s, 3), round(en[i] if i < len(en) else duration, 3)] for i, s in enumerate(st)]


def media_json(media: Path | None, args: list[str]) -> tuple[dict | None, str]:
    if media is None:
        return None, "media CLI not found"
    r = run([str(media), *args], 600)
    try:
        return json.loads(r.stdout), f"rc={r.returncode}"
    except ValueError:
        return None, f"rc={r.returncode} non-json: {(r.stderr or r.stdout)[-300:]}"


def check_videos(rep: Report, root: Path, ex: dict, media: Path | None, skip_av: bool) -> None:
    lcfg, fcfg = ex["loudness"], ex["freeze"]
    memo: dict[tuple, Any] = {}

    def cached(key: tuple, fn):
        if key not in memo:
            memo[key] = fn()
        return memo[key]

    for v in ex["videos"]:
        rel, p = v["path"], root / v["path"]
        cid = "video:" + rel.removeprefix("deliverables/")
        if not p.is_file():
            rep.add(cid, "FAIL", "missing deliverable", path=rel)
            continue
        sha = sha256(p)
        pr = cached(("probe", sha), lambda: ffprobe(p))
        vs = next((s for s in pr.get("streams", []) if s.get("codec_type") == "video"), {})
        has_audio = any(s.get("codec_type") == "audio" for s in pr.get("streams", []))
        dur = float((pr.get("format") or {}).get("duration") or 0)
        fps = fps_of(vs.get("avg_frame_rate")) or fps_of(vs.get("r_frame_rate"))
        got = {"width": vs.get("width"), "height": vs.get("height"), "codec": vs.get("codec_name"),
               "fps": round(fps, 3) if fps else None, "duration_s": round(dur, 3), "audio": has_audio,
               "sha256": sha, "bytes": p.stat().st_size}
        errs = [f"{k} {got[k]} != {v[k]}" for k in ("width", "height", "codec") if got[k] != v[k]]
        if fps is None or abs(fps - v["fps"]) > 0.01:
            errs.append(f"fps {got['fps']} != {v['fps']}")
        if abs(dur - v["duration"]) > v["tol"]:
            errs.append(f"duration {dur:.3f} outside {v['duration']}±{v['tol']}")
        rep.ok(cid + ":probe", not errs, "; ".join(errs) or
               f"{got['width']}x{got['height']} {got['codec']} {got['fps']}fps {dur:.3f}s", got=got, expected=v)
        mv, note = cached(("mv", sha, v["platform"]),
                          lambda: media_json(media, ["verify", "--platform", v["platform"], "--json", str(p)]))
        if mv is None:
            rep.add(cid + ":media_verify", "FAIL", f"media verify --platform {v['platform']}: {note}")
        else:
            failed = [c for c in mv.get("checks", []) if not c.get("ok")]
            rep.ok(cid + ":media_verify", mv.get("ok") is True,
                   f"media verify --platform {v['platform']} ok={mv.get('ok')}", failed_checks=failed,
                   checks=[c.get("name") for c in mv.get("checks", [])])
        if skip_av:
            rep.add(cid + ":av", "SKIP", "--skip-av: loudness/silence/freeze not decoded")
            continue
        if v.get("loudness"):
            if not has_audio:
                rep.add(cid + ":loudness", "FAIL", "no audio stream")
            else:
                lu = cached(("lu", sha), lambda: ebur128(p))
                i, tp = lu["integrated_lufs"], lu["true_peak_dbtp"]
                good = i is not None and tp is not None and abs(i - lcfg["target_lufs"]) <= lcfg["tol_lu"] \
                    and tp <= lcfg["max_true_peak_dbtp"]
                rep.ok(cid + ":loudness", good, f"I {i} LUFS (target {lcfg['target_lufs']}±{lcfg['tol_lu']}), "
                       f"TP {tp} dBTP (<= {lcfg['max_true_peak_dbtp']})", method="ffmpeg ebur128=peak=true", **lu)
        sh = v.get("silence_hole")
        if sh:
            spans = cached(("sil", sha, sh["noise_db"], sh["min_s"]), lambda: silences(p, sh["noise_db"], sh["min_s"]))
            hit = [s for s in spans if s[0] < sh["before_s"] and (s[1] or dur) - s[0] >= sh["min_s"]]
            rep.ok(cid + ":silence_hole", bool(hit), f"{len(hit)} hole(s) >= {sh['min_s']}s at <= {sh['noise_db']} dB "
                   f"starting before {sh['before_s']}s: {hit[:3]}", spans=spans, rule=sh)
        fz = cached(("fz", sha), lambda: freezes(p, fcfg["noise_db"], fcfg["max_s"], dur))
        long_fz = [f for f in fz if f[1] - f[0] > fcfg["max_s"]]
        rep.ok(cid + ":freeze", not long_fz, f"{len(long_fz)} freeze(s) > {fcfg['max_s']}s",
               method=f"scale=480,freezedetect n={fcfg['noise_db']}dB d={fcfg['max_s']}", freezes=fz)


def check_motion(rep: Report, root: Path, cfg: dict) -> None:
    p = root / cfg["edl"]
    if not p.is_file():
        rep.add("motion_share", "FAIL", f"EDL missing: {cfg['edl']}")
        return
    edl = json.loads(p.read_text())
    segs = edl.get("segments", [])
    total = sum(float(s.get("dur", float(s.get("t1", 0)) - float(s.get("t0", 0)))) for s in segs)
    static = sum(float(s.get("dur", float(s.get("t1", 0)) - float(s.get("t0", 0))))
                 for s in segs if s.get("kind") in cfg["static_kinds"])
    share = (total - static) / total if total else 0.0
    kinds: dict[str, float] = {}
    for s in segs:
        kinds[s.get("kind", "?")] = round(kinds.get(s.get("kind", "?"), 0) + float(s.get("dur", 0)), 3)
    rep.ok("motion_share", share >= cfg["min_share"], f"{share:.4f} (>= {cfg['min_share']}) over {total:.2f}s, "
           f"{len(segs)} segments", edl=cfg["edl"], share=round(share, 4), declared=edl.get("motion_share"),
           seconds_by_kind=kinds, static_kinds=cfg["static_kinds"])


# ---------------------------------------------------------------- images
def d50(img: np.ndarray, cfg: dict) -> tuple[float, float]:
    h, w = img.shape[:2]
    half = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_LANCZOS4)
    g = cv2.cvtColor(half, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lap = cv2.filter2D(g, cv2.CV_32F, LAP_K)
    dark = float((g < cfg["void_dark_level"] * 255.0).mean())
    return float(lap.std()), dark


def check_images(rep: Report, root: Path, files: list[str], ex: dict) -> None:
    cfg = ex["d50"]
    for spec in ex["images"]:
        hits = [r for r in files if fnmatch.fnmatchcase(r, spec["glob"])
                and not any(fnmatch.fnmatchcase(r, x) for x in spec.get("exclude", []))]
        cid = "image:" + spec["glob"]
        cnt_ok = len(hits) == spec["count"] if "count" in spec else len(hits) >= spec.get("min_count", 1)
        bad, rows = [], []
        gate = cfg["gates"].get(spec.get("role", ""))
        for rel in hits:
            img = cv2.imread(str(root / rel), cv2.IMREAD_COLOR)
            if img is None:
                bad.append(f"{rel}: unreadable")
                continue
            h, w = img.shape[:2]
            if (w, h) != (spec["width"], spec["height"]):
                bad.append(f"{rel}: {w}x{h} != {spec['width']}x{spec['height']}")
            if gate is not None:
                sd, dark = d50(img, cfg)
                void = dark >= cfg["void_dark_frac"]
                row = {"path": rel, "d50": round(sd, 2), "dark_frac": round(dark, 3), "gate": gate,
                       "result": "EXEMPT(void-native)" if void else ("PASS" if sd >= gate else "FAIL")}
                rows.append(row)
                if row["result"] == "FAIL":
                    bad.append(f"{rel}: D50 {sd:.2f} < {gate}")
        rep.ok(cid, cnt_ok and not bad, f"{len(hits)} file(s){'' if cnt_ok else ' (count mismatch)'}, "
               f"{len(bad)} problem(s)" + (f", D50 gate {gate}" if gate else ""),
               files=cap(hits), expected={k: spec[k] for k in spec if k != "glob"}, problems=bad, d50=rows,
               method="cv2 INTER_LANCZOS4 50% -> BGR2GRAY -> float32 4-neighbour Laplacian -> std; void-native = "
                      f">={cfg['void_dark_frac']:.0%} px below {cfg['void_dark_level']:.0%} gray")


def ocr_text(img: np.ndarray, tess: str) -> str:
    h, w = img.shape[:2]
    s = min(1.0, 2400.0 / max(h, w))
    if s < 1.0:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    variants = [g, cv2.threshold(g, 170, 255, cv2.THRESH_BINARY_INV)[1],
                cv2.threshold(g, 110, 255, cv2.THRESH_BINARY_INV)[1]]
    out = []
    for var in variants:
        ok, buf = cv2.imencode(".png", var)
        for psm in ("11", "3"):
            r = subprocess.run([tess, "stdin", "stdout", "--psm", psm], input=buf.tobytes(), capture_output=True,
                               timeout=300)
            out.append(r.stdout.decode("utf-8", "replace"))
    return " ".join(out)


def check_ocr(rep: Report, root: Path, ex: dict) -> None:
    tess = shutil.which("tesseract")
    for e in ex["ocr"]:
        cid, p = "ocr:" + e["path"], root / e["path"]
        if not p.is_file():
            rep.add(cid, "FAIL" if e.get("required", True) else "SKIP", "file missing", required=e.get("required"))
            continue
        if not tess:
            rep.add(cid, "SKIP", "tesseract not installed")
            continue
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        text = re.sub(r"[^A-Z0-9]+", " ", ocr_text(img, tess).upper())
        flat = text.replace(" ", "")
        found = {w: (w.upper() in flat) for w in e["words"]}
        rep.ok(cid, all(found.values()), f"{sum(found.values())}/{len(found)} expected words",
               found=found, ocr_excerpt=" ".join(text.split())[:240])


# ---------------------------------------------------------------- 180h, opentv, sums
def check_vigil(rep: Report, root: Path, cfg: dict) -> None:
    p = root / cfg["manifest"]
    if not p.is_file():
        rep.add("vigil_180h", "SKIP", f"{cfg['manifest']} absent")
        return
    m = json.loads(p.read_text())
    items = m.get("items", [])
    durs = [float(i.get("duration_s", -1)) for i in items]
    off = [f"age {i.get('age')}: {d}" for i, d in zip(items, durs) if abs(d - cfg["entry_s"]) > cfg["tol_s"]]
    total = sum(durs)
    missing, size_bad = [], []
    for i in items:
        f = p.parent / i.get("file", "")
        if not f.is_file():
            missing.append(i.get("file"))
        elif i.get("size_bytes") is not None and f.stat().st_size != i["size_bytes"]:
            size_bad.append(i.get("file"))
    label_ok = cfg["label_contains"] in str(m.get("label", ""))
    good = len(items) == cfg["entries"] and not off and abs(total - cfg["total_s"]) <= cfg["tol_s"] * cfg["entries"] \
        and label_ok and not missing and not size_bad
    rep.ok("vigil_180h", good, f"{len(items)} entries, total {total:.3f}s (expect {cfg['total_s']}), "
           f"label ok={label_ok}", out_of_tolerance=off, missing_files=missing, size_mismatch=size_bad,
           label=m.get("label"), total_s=round(total, 3))


def check_opentv(rep: Report, root: Path, files: list[str], cfg: dict, media: Path | None) -> None:
    zips = [r for r in files if fnmatch.fnmatchcase(r, cfg["glob"])]
    if not zips:
        rep.add("opentv", "SKIP", "no opentv/*.zip")
        return
    for rel in zips:
        d, note = media_json(media, ["opentv", "inspect", "--json", str(root / rel)])
        good = d is not None and d.get("ok", True) is not False and note.startswith("rc=0")
        rep.ok("opentv:" + rel, good, f"media opentv inspect {note}",
               keys=sorted(d)[:20] if isinstance(d, dict) else None)


def check_sums(rep: Report, root: Path, files: list[str]) -> None:
    p = root / "SHA256SUMS"
    if not p.is_file():
        rep.add("sha256sums", "SKIP", "SHA256SUMS absent")
        return
    listed, bad, malformed = {}, [], []
    for ln in p.read_text().splitlines():
        m = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", ln)
        if not m:
            malformed.append(ln[:120])
            continue
        listed[m.group(2)] = m.group(1)
    for rel, h in listed.items():
        if not (root / rel).is_file():
            bad.append(f"missing: {rel}")
        elif sha256(root / rel) != h:
            bad.append(f"sha mismatch: {rel}")
    unlisted = [r for r in files if r != "SHA256SUMS" and r not in listed]
    order_ok = list(listed) == sorted(listed)
    rep.ok("sha256sums", not bad and not unlisted and not malformed and order_ok,
           f"{len(listed)} listed, {len(bad)} bad, {len(unlisted)} unlisted, sorted={order_ok}",
           problems=cap(bad), unlisted=cap(unlisted), malformed=cap(malformed))


# ---------------------------------------------------------------- outputs
def environment(media: Path | None) -> dict:
    def first(argv: list[str]) -> str | None:
        r = run(argv, 30)
        return ((r.stdout or r.stderr).strip().splitlines() or [None])[0] if r.returncode == 0 else None
    return {"python": sys.version.split()[0], "numpy": np.__version__, "opencv": cv2.__version__,
            "ffmpeg": first(["ffmpeg", "-version"]), "ffprobe": first(["ffprobe", "-version"]),
            "tesseract": first(["tesseract", "--version"]) if shutil.which("tesseract") else None,
            "media_cli": "found" if media else "not found"}


def scrub(obj: Any, root: Path) -> Any:
    """Make evidence path-relative: package root -> '.', any other absolute path redacted."""
    s = json.dumps(obj).replace(json.dumps(str(root) + "/")[1:-1], "").replace(json.dumps(str(root))[1:-1], ".")
    return json.loads(ABS_RE.sub("<abs>", s))


def verification_doc(rep: Report, media: Path | None, expect_rel: str, root: Path) -> dict:
    rep.checks = scrub(rep.checks, root)
    c = rep.counts()
    return {"kind": "dawn-verification", "schema_version": 4, "version": VERSION, "title": TITLE,
            "generated_at": utcnow(), "generator": "reports/verify_dawn_v4.py", "expect": expect_rel,
            "paths_relative_to": "package root",
            "statement": "All plates, key art, trailers and score in this package are AI-generated (synthetic media) "
                         "or derived from AI-generated sources; cards and type are local typesetting. The 180-hour "
                         "narrative film is a BLUEPRINT and is not rendered.",
            "summary": {"overall": "FAIL" if c["FAIL"] else "PASS", **c},
            "environment": environment(media), "checks": rep.checks}


def write_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=True) + "\n")
    os.replace(tmp, p)


def finalize(root: Path, doc: dict) -> None:
    write_json(root / "reports" / "verification.json", doc)
    files = [r for r in walk(root) if r not in ("manifest.json", "SHA256SUMS")]
    entries = [{"path": r, "bytes": (root / r).stat().st_size, "sha256": sha256(root / r)} for r in files]
    by_top: dict[str, int] = {}
    for e in entries:
        top = e["path"].split("/", 1)[0] if "/" in e["path"] else "."
        by_top[top] = by_top.get(top, 0) + 1
    write_json(root / "manifest.json", {
        "kind": "dawn-package-manifest", "schema_version": 3, "version": VERSION, "title": TITLE,
        "generated_at": utcnow(), "paths_relative_to": "package root",
        "synthetic_media": True, "statement": doc["statement"],
        "verification": {"path": "reports/verification.json", "summary": doc["summary"],
                         "sha256": sha256(root / "reports" / "verification.json")},
        "excluded_from_listing": ["manifest.json", "SHA256SUMS"],
        "totals": {"files": len(entries), "bytes": sum(e["bytes"] for e in entries), "files_by_top": by_top},
        "files": entries})
    lines = [f"{sha256(root / r)}  ./{r}" for r in walk(root) if r != "SHA256SUMS"]
    tmp = root / "SHA256SUMS.tmp"
    tmp.write_text("\n".join(lines) + "\n")
    os.replace(tmp, root / "SHA256SUMS")


def main(argv: list[str] | None = None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("root", nargs="?", default=str(here.parent))
    ap.add_argument("--expect", help="expectations JSON (default ROOT/reports/verify-expect-v4.json)")
    ap.add_argument("--emit-dir", help="write verification.json into this directory")
    ap.add_argument("--finalize", action="store_true", help="write verification.json, manifest.json, SHA256SUMS")
    ap.add_argument("--media", help="path to the media CLI (default REPO/.venv/bin/media, REPO = ROOT/../..)")
    ap.add_argument("--skip-av", action="store_true", help="skip ffmpeg decode checks (loudness/silence/freeze)")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if not root.is_dir():
        ap.error(f"package root not found: {a.root}")
    exp_p = Path(a.expect) if a.expect else root / "reports" / "verify-expect-v4.json"
    if not exp_p.is_file():
        exp_p = here / "verify-expect-v4.json"
    ex = json.loads(exp_p.read_text())
    try:
        expect_rel = exp_p.resolve().relative_to(root).as_posix()
    except ValueError:
        expect_rel = exp_p.name + " (outside package)"
    media = Path(a.media).resolve() if a.media else root.parents[1] / ".venv" / "bin" / "media"
    media = media if media.is_file() and os.access(media, os.X_OK) else None
    for tool in ("ffprobe", "ffmpeg"):
        if not shutil.which(tool):
            ap.error(f"{tool} not on PATH")

    print(f"DAWN v{VERSION} verification: root={root.name} expect={expect_rel} media={'yes' if media else 'NO'}")
    rep = Report()
    files = walk(root)
    check_text(rep, root, files, ex["text"])
    check_sidecars(rep, root, files, ex["sidecars"])
    check_videos(rep, root, ex, media, a.skip_av)
    check_motion(rep, root, ex["motion"])
    check_images(rep, root, files, ex)
    check_ocr(rep, root, ex)
    check_vigil(rep, root, ex["vigil"])
    check_opentv(rep, root, files, ex["opentv"], media)
    if a.finalize:
        rep.add("sha256sums", "SKIP", "regenerated by --finalize; self-checked after write")
    else:
        check_sums(rep, root, files)
    doc = verification_doc(rep, media, expect_rel, root)
    if a.emit_dir:
        write_json(Path(a.emit_dir) / "verification.json", doc)
        print(f"emitted {Path(a.emit_dir) / 'verification.json'}")
    if a.finalize:
        finalize(root, doc)
        post = Report()
        check_sums(post, root, walk(root))
        if post.checks[0]["status"] != "PASS":
            doc["summary"]["overall"] = "FAIL"
        print("finalized: reports/verification.json, manifest.json, SHA256SUMS")
    c = rep.counts()
    print(f"SUMMARY {doc['summary']['overall']}: {c['PASS']} pass, {c['FAIL']} fail, {c['SKIP']} skip")
    return 1 if doc["summary"]["overall"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
