#!/usr/bin/env python3
"""Lint every file in the PressWebSaga slice: G1 brands/claims, CJK/PUA, absolute paths, glyph whitelist,
forbidden font names, HTML links (staging-internal and package-root via mapping), PDF fonts/pages."""
import json
import pathlib
import re
import subprocess
import sys
from html.parser import HTMLParser

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build  # noqa: E402

D = build.D
G1 = re.compile(r"(?i)(?<![A-Za-z0-9])(sony|playstation|dualsense|ps5|xbox|nintendo|planet of the apes|golden gate|"
                r"kubrick|hal ?9000|daisy|stargate|star ?child|koba|caesar|marvel|avengers|dune)(?![A-Za-z0-9])")
CLAIM = re.compile(r"(?i)(native 4k|\b8k\b|\bimax\b|\b70 ?mm|longest film|longest livestream|ai actors?)")
CJK = re.compile(r"[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\uFF00-\uFFEF]")
PUA = re.compile(r"[\uE000-\uF8FF\U000F0000-\U000FFFFD\U00100000-\U0010FFFD]")
ABS = re.compile(r"(/home/|/fast/|/usr/|/tmp/|/mnt/|file://|[A-Za-z]:\\\\)")
FONTBAN = re.compile(r"(?i)(?<![A-Za-z0-9])(noto|dejavu|liberation|sans-serif|serif|monospace|arial|helvetica|times)(?![A-Za-z0-9])")
ALLOWED = set(chr(c) for c in range(0x20, 0x7F)) | set(build.WHITELIST) | {"\n", "\t"}
TEXT_EXT = {".html", ".json", ".csv", ".md", ".txt"}

# reverse mapping package path -> source file
REV = {}


def load_rev():
    prov = json.loads((D / "web/provenance.json").read_text())
    for a in prov["assets"]:
        pass
    for p in list((build.V4).rglob("*")) + list(build.PKG.rglob("*")):
        if p.is_file() and "pkg/deliverables" not in str(p):
            pp = build.pkg_path(p)
            if pp:
                REV[pp] = p
    for name, dirs in build.EDIT_MAP.items():
        for d in dirs:
            REV[f"{d}/{name}"] = build.V4 / "edit" / name


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.links.append(v)


def main():
    load_rev()
    res = {"files": 0, "errors": [], "warnings": [], "links_checked": 0}
    for p in sorted(D.rglob("*")):
        if not p.is_file() or not any(str(p.relative_to(D)).startswith(s) for s in ("press-kit", "web", "180h-saga")):
            continue
        res["files"] += 1
        rp = str(p.relative_to(D))
        if p.suffix in TEXT_EXT:
            t = p.read_text()
            if p.name == "OFL.txt":
                for rx, lab in ((CJK, "CJK"), (PUA, "PUA")):
                    if rx.search(t):
                        res["errors"].append(f"{rp}: {lab}")
                continue
            for rx, lab in ((G1, "G1 brand/franchise"), (CJK, "CJK"), (PUA, "PUA"), (ABS, "absolute path")):
                hits = sorted({m.group(0) for m in rx.finditer(t)})
                if hits:
                    res["errors"].append(f"{rp}: {lab}: {hits}")
            if p.name != "provenance.json":
                hits = sorted({m.group(0) for m in CLAIM.finditer(t)})
                if hits:
                    res["errors"].append(f"{rp}: claim words: {hits}")
                bad = sorted({c for c in t if c not in ALLOWED})
                if bad:
                    res["errors"].append(f"{rp}: glyphs outside whitelist: {[hex(ord(c)) for c in bad]}")
            else:
                bad = sorted({c for c in t if c not in ALLOWED})
                if bad:
                    res["warnings"].append(f"{rp}: non-whitelist glyphs in provenance JSON: {[hex(ord(c)) for c in bad]}")
            if p.suffix == ".html":
                fam = re.findall(r"font-family\s*:\s*([^;}\n]+)", t)
                if any(f.strip().strip('"') != build.FAMILY for f in fam):
                    res["errors"].append(f"{rp}: font-family other than JBM: {set(fam)}")
                if FONTBAN.search(re.sub(r"<style>.*?</style>", "", t, flags=re.S)) or FONTBAN.search(t):
                    res["errors"].append(f"{rp}: forbidden font word: {sorted(set(m.group(0) for m in FONTBAN.finditer(t)))}")
                if "<script" in t.lower() or re.search(r"(?i)(src|href)=\"https?:", t):
                    res["errors"].append(f"{rp}: script or external resource")
                if "Content-Security-Policy" not in t:
                    res["errors"].append(f"{rp}: no CSP meta")
                L = Links()
                L.feed(t)
                for u in L.links:
                    if u.startswith(("http:", "https:", "mailto:", "#")):
                        continue
                    res["links_checked"] += 1
                    target = (p.parent / u).resolve()
                    # path relative to the package root when the deliverables tree sits at deliverables/
                    virt = (pathlib.Path("/PKG/deliverables") / p.parent.relative_to(D) / u)
                    import os
                    vp = os.path.normpath(str(virt))
                    if target.exists():
                        continue
                    if vp.startswith("/PKG/"):
                        pr = vp[len("/PKG/"):]
                        if pr in REV and REV[pr].exists():
                            continue
                    res["errors"].append(f"{rp}: broken link {u}")
        if p.suffix == ".pdf":
            fonts = subprocess.run(["pdffonts", str(p)], capture_output=True, text=True).stdout.splitlines()[2:]
            names = {l.split()[0] for l in fonts if l.strip()}
            if not names or any("JetBrainsMono" not in n for n in names):
                res["errors"].append(f"{rp}: non-JBM fonts {names}")
            info = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
            pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
            res.setdefault("pdf_pages", {})[rp] = pages
            if p.name == "fact-sheet.pdf" and pages != 1:
                res["errors"].append(f"{rp}: fact sheet has {pages} pages")
            txt = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True).stdout
            for rx, lab in ((G1, "G1"), (CJK, "CJK"), (PUA, "PUA"), (ABS, "abs path"), (CLAIM, "claim")):
                if rx.search(txt):
                    res["errors"].append(f"{rp}: {lab} in PDF text {sorted({m.group(0) for m in rx.finditer(txt)})}")
        if p.suffix in (".jpg", ".png"):
            from PIL import Image
            with Image.open(p) as im:
                lim = 640 if rp.startswith("web/assets") else 2000
                if im.width > lim:
                    res["errors"].append(f"{rp}: {im.width}px wide > {lim}")
                if im.info.get("exif"):
                    res["warnings"].append(f"{rp}: exif present")
    print(json.dumps(res, indent=1))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
