#!/usr/bin/env python3
"""Build reports/derived-lineage.json for the DAWN v2 package.

The file maps every derived media file in the package to its source files. A derived
file is a local render, crop, transcode, mix or byte copy. Each source records its
sha256, its sidecar (if any) and its synthetic flag. A derived file counts as
synthetic when any source is synthetic. verify_dawn_v2.py (check 14) reads this map.
It fails a new file that has neither a sidecar nor a lineage entry, and it fails a
sidecar whose synthetic flag contradicts its lineage.

Usage:
  python3 build_derived_lineage.py [ROOT]
      [--trailer DELIVERABLE_REL=EDL_JSON ...]   # final lane: trailer sources from a v3 EDL
      [--repo REPO] [--out PATH]
Re-running keeps the existing "trailers" section unless --trailer flags replace it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any

REPO = Path("/home/vgpnk/Projects/ytchan")
PKG_REL = "out/dawn-of-the-planet-of-the-agents/"
MEDIA_RE = re.compile(r"\.(png|jpe?g|webp|mp4|mov|mp3|wav|flac|m4a|glb)$", re.I)

# work/ paths that were staged into the package under a different prefix
STAGE_MAP = [
    ("work/dawn/v3/plates/", "assets/v3/plates/"),
    ("work/dawn/v3/shots/", "assets/v3/shots/"),
    ("work/dawn/v3/fx/", "assets/v3/fx/"),
    ("work/dawn/v3/cards/", "assets/v3/cards/"),
    ("work/dawn/v3/covers/", "assets/v3/covers/"),
    ("work/dawn/v3/audio/", "assets/v3/audio/"),
    ("work/dawn/v3/3d/", "assets/3d/"),
    ("work/dawn/v3/release/covers-ost-v2/", "assets/covers-ost/"),
    (PKG_REL, ""),
]
# v1 conformed edit segments -> the generated clip they were cut from
# (SOURCE: v1 timeline/dawn-trailer-timeline.json + reports/edl-report.md S1 "reveal shot-02")
SEGMENT_ALIASES = {
    "work/dawn/segments/01_reveal.mp4": "assets/video/shot-02-reveal-kling.mp4",
}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Pkg:
    def __init__(self, root: Path):
        self.root = root
        self.files = sorted(p for p in root.rglob("*") if p.is_file())
        self.by_name: dict[str, list[Path]] = {}
        for p in self.files:
            self.by_name.setdefault(p.name, []).append(p)
        self._sha: dict[Path, str] = {}

    def rel(self, p: Path) -> str:
        return p.relative_to(self.root).as_posix()

    def sha(self, p: Path) -> str:
        if p not in self._sha:
            self._sha[p] = sha(p)
        return self._sha[p]

    def sidecar(self, p: Path) -> dict[str, Any] | None:
        sc = p.with_name(p.name + ".generation.json")
        return json.loads(sc.read_text()) if sc.is_file() else None

    def source(self, p: Path, *, synthetic: bool | None = None, note: str | None = None) -> dict[str, Any]:
        sc = self.sidecar(p)
        syn = sc.get("synthetic") if sc else synthetic
        out = {"path": self.rel(p), "sha256": self.sha(p),
               "sidecar": self.rel(p.with_name(p.name + ".generation.json")) if sc else None,
               "synthetic": syn}
        if note:
            out["note"] = note
        return out

    def find(self, name: str, want_sha: str | None) -> Path | None:
        cands = self.by_name.get(name, [])
        for c in cands:
            if want_sha is None or self.sha(c) == want_sha:
                return c
        return None


def entry(pkg: Pkg, p: Path, sources: list[dict[str, Any]], tool: str, *, synthetic: bool | None = None,
          reason: str | None = None) -> dict[str, Any]:
    syn = synthetic if synthetic is not None else any(s.get("synthetic") is True for s in sources)
    e: dict[str, Any] = {"sha256": pkg.sha(p), "synthetic": syn, "tool": tool, "sources": sources}
    if reason:
        e["reason"] = reason
    return e


def from_sidecar_refs(pkg: Pkg, p: Path, unresolved: list[str]) -> dict[str, Any]:
    sc = pkg.sidecar(p) or {}
    srcs = []
    for ref in (sc.get("request") or {}).get("references") or []:
        q = pkg.find(ref.get("name"), ref.get("sha256"))
        if q is None:
            unresolved.append(f"{pkg.rel(p)} -> {ref.get('name')} ({ref.get('sha256')})")
            srcs.append({"path": None, "name": ref.get("name"), "sha256": ref.get("sha256"),
                         "sidecar": None, "synthetic": ref.get("synthetic"), "note": "not in package"})
            continue
        role = ref.get("role")
        srcs.append(pkg.source(q, synthetic=False if role == "template" else None, note=f"role={role}"))
    post = ((sc.get("output") or {}).get("postprocess") or [None])[0]
    tool = f"{sc.get('provider')}:{sc.get('model')}" + (f" ({post})" if post else "")
    syn = any(s.get("synthetic") is True for s in srcs)
    return entry(pkg, p, srcs, tool, synthetic=syn,
                 reason=None if syn else "local Chromium render of a JetBrains-only HTML template; no generative source")


def map_work_path(s: str) -> str | None:
    s = s.removeprefix(str(REPO) + "/")
    if s in SEGMENT_ALIASES:
        return SEGMENT_ALIASES[s]
    for a, b in STAGE_MAP:
        if s.startswith(a):
            return b + s[len(a):]
    return None


def trailer_entry(pkg: Pkg, deliverable: Path, edl_path: Path, unresolved: list[str]) -> dict[str, Any]:
    edl = json.loads(edl_path.read_text())
    strings: set[str] = set()

    def walk(o: Any) -> None:
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and MEDIA_RE.search(o):
            strings.add(o)

    walk(edl)
    # the audio print is built by a shell recipe named in the EDL ("audio.recipe": "<path> (...)");
    # pull its media inputs too, expanding simple VAR=value assignments
    recipe = ((edl.get("audio") or {}).get("recipe") or "").split(" ", 1)[0]
    rp = REPO / recipe if recipe else None
    if rp and rp.is_file():
        env: dict[str, str] = {}
        text = rp.read_text()

        def expand(s: str) -> str:
            return re.sub(r"\$\{?([A-Z_][A-Z0-9_]*)\}?", lambda m: env.get(m.group(1), m.group(0)), s)

        for m in re.finditer(r"^([A-Z_][A-Z0-9_]*)=([^\s#]+)", text, re.M):
            env[m.group(1)] = expand(m.group(2).strip("\"'"))
        for tok in re.findall(r"[$A-Za-z0-9_./{}-]+\.(?:wav|mp3)\b", text):
            t = expand(tok)
            if t.startswith("/") and "$" not in t:
                strings.add(t)
    srcs, seen = [], set()
    for s in sorted(strings):
        if "/edit/" in s:  # the edit's own outputs, print mix and intermediate stems are not sources
            continue
        m = map_work_path(s)
        q = pkg.root / m if m else None
        if q is None or not q.is_file():
            unresolved.append(f"{pkg.rel(deliverable)} -> {s}")
            continue
        q = q.resolve()
        if q in seen:
            continue
        seen.add(q)
        # stems are lineage-covered; cite their sidecar'd source instead
        lin_src = q
        if "/stems/" in m:
            stem = q.stem
            alt = [c for c in (q.parent.parent / f"{stem}{ext}" for ext in (".mp3", ".wav")) if c.is_file()]
            lin_src = alt[0] if alt else q
        srcs.append(pkg.source(lin_src, synthetic=False if pkg.sidecar(lin_src) is None else None,
                               note=f"edl ref {s}"))
    srcs.sort(key=lambda s: s["path"])
    e = entry(pkg, deliverable, srcs, f"v3 edit build ({edl_path.name}); ffmpeg conform/grade/mix")
    e["edl"] = str(edl_path)
    if recipe:
        e["audio_recipe"] = recipe
    return e


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", nargs="?", default=str(REPO / PKG_REL))
    ap.add_argument("--out", default=None)
    ap.add_argument("--trailer", action="append", default=[], help="DELIVERABLE_REL=EDL_JSON")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    out_path = Path(a.out) if a.out else root / "reports" / "derived-lineage.json"
    pkg = Pkg(root)
    derived: dict[str, Any] = {}
    unresolved: list[str] = []
    R = root

    # 1. local renders with sidecars: cards, end slate, poster, covers, OST covers
    for pat in ("assets/v3/cards/*.png", "assets/v3/cards/*.jpg", "assets/v3/covers/*.jpg", "assets/covers-ost/*.jpg"):
        for p in sorted(R.glob(pat)):
            derived[pkg.rel(p)] = from_sidecar_refs(pkg, p, unresolved)

    # 2. Spotify / YouTube OST packages: covers are byte copies of assets/covers-ost; audio from OST masters
    ost_src = {1: "ost-01-overture-the-controller-r2.mp3", 2: "ost-02-cluster-bloom-r2.mp3",
               3: "ost-03-trigger-war-r2.mp3", 4: "ost-04-new-dawn.mp3"}  # SOURCE p-ost-report.md §1
    cover_by_sha = {pkg.sha(p): p for p in R.glob("assets/covers-ost/*.jpg")}
    for rel_dir in sorted({p.parent for p in R.glob("release/*/covers/*.jpg")}):
        for p in sorted(rel_dir.glob("*.jpg")):
            c = cover_by_sha.get(pkg.sha(p))
            if c is None:
                unresolved.append(f"{pkg.rel(p)} -> no byte-identical assets/covers-ost/*.jpg")
                continue
            derived[pkg.rel(p)] = entry(pkg, p, [pkg.source(c)], "media release --cover-dir (byte copy)")
    for p in sorted(list(R.glob("release/*/audio/*.flac")) + list(R.glob("release/*/video/*.mp4"))):
        n = int(p.name.split(" ", 1)[0])
        srcs = [pkg.source(R / "assets/v3/audio" / ost_src[n], note="via work/dawn/v3/release/masters (two-pass linear loudnorm, 44.1k/24-bit)")]
        tool = "p-ost master.sh + media release --platform " + p.parts[-3].split("-")[0]
        if p.suffix == ".mp4":
            cov = sorted(cover_by_sha.values(), key=lambda c: c.name)
            stem = re.sub(r"[^a-z0-9]+", "-", p.stem.split(" - ", 1)[1].lower()).strip("-")
            cc = next((c for c in cov if c.stem == stem), None)
            if cc:
                srcs.append(pkg.source(cc, note="looped still cover"))
            else:
                unresolved.append(f"{pkg.rel(p)} -> cover for {stem}")
        derived[pkg.rel(p)] = entry(pkg, p, srcs, tool)

    # 3. audio stems (48 kHz WAV conversions / VO loudness trims of generated sources)
    hb = R / "assets/v3/audio/heartbeat-38hz-52to40.wav"
    hb_reason = "local numpy DSP synthesis (38 Hz heartbeat 52->40 bpm, copied from r06); no generative model"
    if hb.is_file():
        derived[pkg.rel(hb)] = entry(pkg, hb, [], "local DSP synth (r06)", synthetic=False, reason=hb_reason)
    for p in sorted(R.glob("assets/v3/audio/stems/*.wav")):
        alt = [c for c in (p.parent.parent / f"{p.stem}{e}" for e in (".mp3", ".wav")) if c.is_file()]
        if not alt:
            unresolved.append(f"{pkg.rel(p)} -> no source beside stems/")
            continue
        src = pkg.source(alt[0], synthetic=False if alt[0] == hb else None)
        e = entry(pkg, p, [src], "p-audio stems.sh (48k pcm_s24le; VO two-pass loudnorm to -16 LUFS)")
        if alt[0] == hb:
            e["reason"] = hb_reason
        derived[pkg.rel(p)] = e

    # 4. FX: procedural local renders (no generative model)
    fx = R / "assets/v3/fx"
    for name, script in (("touchgate-slit-scan-1080p24.mp4", "scripts/touchgate_slitscan.py"),
                         ("white-room-1080p24.mp4", "scripts/white_room.py")):
        p = fx / name
        if p.is_file():
            derived[pkg.rel(p)] = entry(pkg, p, [pkg.source(fx / script, synthetic=False)], f"local numpy+ffmpeg ({script})",
                                        synthetic=False, reason="procedural local render (numpy + JetBrains glyph texture); no generative model")
    if (fx / "hald-dawn.png").is_file():
        p = fx / "hald-dawn.png"
        derived[pkg.rel(p)] = entry(pkg, p, [pkg.source(fx / "dawn-grade-e.vf", synthetic=False)], "ffmpeg haldclut bake (r17 recipe e)",
                                    synthetic=False, reason="64^3 Hald CLUT baked from a filter chain; colour data, no image content")
    for p in sorted((fx / "frames").glob("*.jpg")):
        src = fx / ("touchgate-slit-scan-1080p24.mp4" if p.name.startswith("touchgate") else "white-room-1080p24.mp4")
        derived[pkg.rel(p)] = entry(pkg, p, [pkg.source(src, synthetic=False)], "ffmpeg frame grab / contact sheet",
                                    synthetic=False, reason="review frame of a procedural local render")

    # 5. trailers (final lane)
    prev = json.loads(out_path.read_text()) if out_path.is_file() else {}
    trailers = prev.get("trailers", {}) if not a.trailer else {}
    for spec in a.trailer:
        d_rel, edl = spec.split("=", 1)
        trailers[d_rel] = trailer_entry(pkg, R / d_rel, Path(edl), unresolved)
    derived.update(trailers)

    # 6. deliverables covers / poster / stills: byte copies of staged assets
    asset_by_sha: dict[str, Path] = {}
    for q in pkg.files:
        if pkg.rel(q).startswith("assets/") and MEDIA_RE.search(q.name):
            asset_by_sha.setdefault(pkg.sha(q), q)
    for pat in ("deliverables/*/cover/*", "deliverables/poster/*", "deliverables/stills/*"):
        for p in sorted(R.glob(pat)):
            if not p.is_file() or not MEDIA_RE.search(p.name):
                continue
            src = asset_by_sha.get(pkg.sha(p))
            if src is None:
                unresolved.append(f"{pkg.rel(p)} -> no byte-identical assets/ file")
                continue
            base = derived.get(pkg.rel(src))
            syn = base["synthetic"] if base else None
            s = pkg.source(src, synthetic=syn)
            e = entry(pkg, p, [s], "byte copy (cp --reflink) of staged asset", synthetic=s["synthetic"])
            if not e["synthetic"]:
                e["reason"] = (base or {}).get("reason") or "byte copy of a non-synthetic local render"
            derived[pkg.rel(p)] = e

    # 7. OpenTV export: packages the YouTube trailer deliverable
    yt = sorted(R.glob("deliverables/youtube/video/*trailer*.mp4"))
    for p in sorted(R.glob("opentv/*.opentv.zip")):
        if yt:
            derived[pkg.rel(p)] = entry(pkg, p, [pkg.source(yt[0], synthetic=True)],
                                        "media opentv export (zip of the YouTube trailer deliverable)", synthetic=True)
        else:
            unresolved.append(f"{pkg.rel(p)} -> no deliverables/youtube trailer")

    doc = {
        "kind": "dawn-derived-lineage",
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator": "reports/build_derived_lineage.py",
        "rule": "synthetic = any source synthetic; sources carry sha256 + sidecar + synthetic; non-synthetic entries carry a reason",
        "derived": dict(sorted(derived.items())),
        "trailers": trailers,
        "trailers_status": "populated" if trailers else "pending: final lane runs --trailer deliverables/<p>/video/<file>=work/dawn/v3/edit/edl.json",
        "unresolved": unresolved,
    }
    out_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"{out_path}: {len(derived)} derived entries ({sum(e['synthetic'] for e in derived.values())} synthetic), "
          f"{len(trailers)} trailers, {len(unresolved)} unresolved")
    for u in unresolved:
        print("  UNRESOLVED", u)
    return 0 if not unresolved else 1


if __name__ == "__main__":
    raise SystemExit(main())
