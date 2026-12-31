"""Makes a site from OPD Code ready to release: no test files, its own copy of its letters, an icon.   python offline.py SITE OUT

The pages the models write link to Google Fonts, which an app without a network cannot reach. This takes the letters of
every page into vendor/fonts and stops if anything the pages load still comes from the web. Nothing else is changed.
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "opdcode"))
from pack import HINT, SHEET, faces, get  # noqa: E402

LEAVE_OUT = re.compile(r"^(tests?|testes|tools)/|(^|/)[_.]|^(probe|teste?|check)[\w.-]*$|\.(md|py|sh|map)$|\.test\.js$")
site, out = Path(sys.argv[1]), Path(sys.argv[2])
if out.exists() and any(out.iterdir()):
    sys.exit(f"{out} is not empty")
for path in sorted(site.rglob("*")):
    part = path.relative_to(site).as_posix()
    if path.is_file() and not LEAVE_OUT.search(part):
        (out / part).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out / part)
names, sheet, seen = {}, [], set()
folder = out / "vendor/fonts"
for page in sorted(out.rglob("*.html")):
    text, up = page.read_text(), "../" * (len(page.relative_to(out).parts) - 1)
    links = list(SHEET.finditer(text))
    for found in links:
        for label, block in faces(get(found[1].replace("&amp;", "&")).decode()):
            web = re.search(r"url\((https://[^)]+)\)", block)[1]
            if web not in names:
                family = re.search(r"font-family:\s*'([^']+)'", block)[1]
                names[web] = f"{family.replace(' ', '')}-{label}-{len(names)}.woff2"
                folder.mkdir(parents=True, exist_ok=True)
                (folder / names[web]).write_bytes(get(web))
            block = block.replace(web, names[web])
            if block not in seen:
                seen.add(block)
                sheet.append(block)
    if links:
        text = text[:links[0].start()] + f'<link rel="stylesheet" href="{up}vendor/fonts/fonts.css">' + SHEET.sub("", text[links[0].end():])
        text = HINT.sub("", re.sub(r"[ \t]*<noscript>\s*</noscript>\n?", "", text))
    if 'rel="icon"' not in text:
        text = text.replace("</title>", f'</title>\n<link rel="icon" href="{up}icon.svg" type="image/svg+xml">', 1)
    page.write_text(text)
if sheet:
    (folder / "fonts.css").write_text("\n".join(sheet) + "\n")
loads = [f"{p.relative_to(out)}: {m}" for p in sorted(out.rglob("*")) if p.suffix in (".html", ".css", ".js")
         for m in re.findall(r"""(?:(?:src|href)=["']|url\(["']?|import\s+["']|from\s+["']|fetch\(["'`])(https?://[^"'`)\s]+)""", p.read_text())
         if not re.search(rf"""<a\b[^>]*{re.escape(m)}""", p.read_text())]
if loads:
    sys.exit("still loaded from the web:\n" + "\n".join(loads))
print(f"{sum(p.stat().st_size for p in out.rglob('*') if p.is_file()) / 1e6:.2f} MB in {sum(p.is_file() for p in out.rglob('*'))} files, plays offline")
