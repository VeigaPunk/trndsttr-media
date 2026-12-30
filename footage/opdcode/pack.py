#!/usr/bin/env python3
"""Pack a game made in OPD Code so that it plays with no network.

    python footage/opdcode/pack.py GAME_DIR OUT_DIR

OPD Code writes the game's own files, but the page takes three.js from
jsdelivr and its letters from Google Fonts. This copies the game, leaves out
the model's own test files, brings the parts of three.js that the game imports
and its fonts into `vendor/`, and points the page at them. It stops if any
address on the web is left in the result. No key or account is used.
"""
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
from pathlib import Path

# A current browser gets woff2 files from Google Fonts.
BROWSER = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")
LETTERS = ("latin", "latin-ext")
IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)(['"])([^'"\n]+)\1""")
MAP = re.compile(r'(<script type="importmap">)(.*?)(</script>)', re.S)
SHEET = re.compile(r'<link[^>]*href="(https://fonts\.googleapis\.com/css2[^"]*)"[^>]*>')
HINT = re.compile(r'[ \t]*<link[^>]*rel="preconnect"[^>]*>\n?')
WEB = re.compile(r"""https?://(?!www\.w3\.org/)[^\s"'`<>)]+""")
TESTS = ("tools", "test", "tests")


def get(address):
    ask = urllib.request.Request(address, headers={"User-Agent": BROWSER})
    with urllib.request.urlopen(ask, timeout=60) as answer:
        return answer.read()


def imports(text):
    """The names that a script imports."""
    return [name for _, name in IMPORT.findall(text)]


def resolve(name, table):
    """The address of a bare import, by the page's import map."""
    if name in table:
        return table[name]
    for head in sorted((k for k in table if k.endswith("/")), key=len, reverse=True):
        if name.startswith(head):
            return table[head] + name[len(head):]
    return None


def shelf(address):
    """Where a module goes in vendor/. A folder named build would be ignored by most .gitignore files."""
    return re.sub(r"^.*?/npm/", "", address).replace("@", "-").replace("/build/", "/")


def faces(css):
    """The @font-face blocks for the letters the games use, as (label, block)."""
    parts = re.findall(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*{.*?})", css, re.S)
    return [(label, block) for label, block in parts if label in LETTERS]


def copy(game, out):
    for path in sorted(game.rglob("*")):
        part = path.relative_to(game)
        if path.is_dir() or part.parts[0] in TESTS or part.name.startswith(("_", ".")):
            continue
        (out / part).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out / part)


def scripts(out, page, fetch=get):
    """Bring in every module the game takes from the web, and what those import."""
    found = MAP.search(page)
    if not found:
        return page
    table = json.loads(found[2])["imports"]
    queue = [name for path in out.rglob("*.js") for name in imports(path.read_text())]
    here, done = {}, set()
    while queue:
        name = queue.pop()
        address = name if name.startswith("https://") else resolve(name, table)
        if not address or name in done:
            continue
        done.add(name)
        place = Path("vendor") / shelf(address)
        if not name.startswith("https://"):
            here[name] = "./" + place.as_posix()
        if (out / place).exists():
            continue
        body = fetch(address)
        (out / place).parent.mkdir(parents=True, exist_ok=True)
        (out / place).write_bytes(body)
        for inner in imports(body.decode()):
            queue.append(urllib.parse.urljoin(address, inner) if inner.startswith(".") else inner)
    for library in {re.match(r"(.*?/npm/(?:@[^/]+/)?[^/]+)/", resolve(n, table) or n)[1] for n in done}:
        (out / "vendor" / shelf(library + "/LICENSE")).write_bytes(fetch(library + "/LICENSE"))
    table = json.dumps({"imports": dict(sorted(here.items()))}, indent=2)
    return page[:found.start(2)] + "\n" + table + "\n" + page[found.end(2):]


def fonts(out, page, fetch=get):
    """Bring in the page's fonts, and link to a sheet of its own."""
    found = SHEET.search(page)
    if not found:
        return page
    address = found[1].replace("&amp;", "&")
    sheet, names = [], {}
    for label, block in faces(fetch(address).decode()):
        web = re.search(r"url\((https://[^)]+)\)", block)[1]
        if web not in names:
            family = re.search(r"font-family:\s*'([^']+)'", block)[1]
            names[web] = f"{family.replace(' ', '')}-{label}-{len(names)}.woff2"
            (out / "vendor/fonts").mkdir(parents=True, exist_ok=True)
            (out / "vendor/fonts" / names[web]).write_bytes(fetch(web))
        sheet.append(block.replace(web, names[web]))
    if not sheet:
        sys.exit("Google Fonts sent no letters this knows")
    (out / "vendor/fonts/fonts.css").write_text("\n".join(sheet) + "\n")
    page = SHEET.sub('<link rel="stylesheet" href="vendor/fonts/fonts.css">', page, count=1)
    page = SHEET.sub(lambda again: "" if again[1] == found[1] else again[0], page)  # the same sheet, for a page with no script
    return HINT.sub("", re.sub(r"[ \t]*<noscript>\s*</noscript>\n?", "", page))


def left(out):
    """Addresses on the web that the game's own files still name."""
    named = []
    for path in sorted(out.rglob("*")):
        if path.suffix in (".html", ".css", ".js") and "vendor" not in path.relative_to(out).parts:
            named += [f"{path.relative_to(out)}: {web}" for web in WEB.findall(path.read_text())]
    return named


def pack(game, out, fetch=get):
    game, out = Path(game), Path(out)
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty")
    copy(game, out)
    index = out / "index.html"
    page = fonts(out, scripts(out, index.read_text(), fetch), fetch)
    index.write_text(page)
    if left(out):
        sys.exit("still on the web:\n" + "\n".join(left(out)))
    return sum(path.stat().st_size for path in out.rglob("*") if path.is_file())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(f"{pack(sys.argv[1], sys.argv[2]) / 1e6:.2f} MB, plays offline")
