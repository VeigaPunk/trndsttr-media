"""The packer that makes a game from OPD Code play offline. Nothing here goes online."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("pack", Path(__file__).parents[1] / "footage/opdcode/pack.py")
pack = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pack)

CDN = "https://cdn.jsdelivr.net/npm/three@0.160.0"
PAGE = f"""<html><head>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bungee&amp;display=swap" rel="stylesheet">
<script type="importmap">{{ "imports": {{
  "three": "{CDN}/build/three.module.js", "three/addons/": "{CDN}/examples/jsm/" }} }}</script>
</head><body><svg xmlns="http://www.w3.org/2000/svg"></svg><script type="module" src="js/main.js"></script></body></html>"""
SHEET = """/* cyrillic */
@font-face { font-family: 'Bungee'; src: url(https://fonts.gstatic.com/s/no.woff2) format('woff2'); }
/* latin */
@font-face { font-family: 'Bungee'; src: url(https://fonts.gstatic.com/s/yes.woff2) format('woff2'); }"""
WEB = {
    "https://fonts.googleapis.com/css2?family=Bungee&display=swap": SHEET,
    "https://fonts.gstatic.com/s/yes.woff2": "letters",
    f"{CDN}/build/three.module.js": "export const REVISION = '160';",
    f"{CDN}/examples/jsm/utils/A.js": "import { x } from 'three';\nimport { b } from './B.js';",
    f"{CDN}/examples/jsm/utils/B.js": "export const b = 1;",
    f"{CDN}/LICENSE": "The MIT License",
}


def fetch(address):
    return WEB[address].encode()


@pytest.fixture
def game(tmp_path):
    root = tmp_path / "game"
    for name, text in {
        "index.html": PAGE, "css/style.css": "body{}", "_gp.js": "left over", "tools/test.mjs": "a test",
        "js/main.js": "import * as THREE from 'three';\nimport { a } from 'three/addons/utils/A.js';\nimport './ui.js';",
        "js/ui.js": "export {};",
    }.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    return root


def test_the_packed_game_names_nothing_on_the_web(game, tmp_path):
    out = tmp_path / "out"
    pack.pack(game, out, fetch)
    page = (out / "index.html").read_text()
    assert "googleapis" not in page and "gstatic" not in page and "jsdelivr" not in page
    table = json.loads(re.search(r'importmap">(.*?)</script>', page, re.S)[1])["imports"]
    assert set(table) == {"three", "three/addons/utils/A.js"}
    assert all((out / place).is_file() for place in table.values())


def test_what_a_module_imports_comes_along(game, tmp_path):
    out = tmp_path / "out"
    pack.pack(game, out, fetch)
    assert (out / "vendor/three-0.160.0/examples/jsm/utils/B.js").is_file()
    assert (out / "vendor/three-0.160.0/LICENSE").read_text() == "The MIT License"


def test_no_folder_is_called_build(game, tmp_path):
    """Most .gitignore files leave such a folder out, and an app built from git then has no three.js."""
    out = tmp_path / "out"
    pack.pack(game, out, fetch)
    assert not [path for path in out.rglob("*") if path.name == "build"]


def test_only_latin_letters_are_kept(game, tmp_path):
    out = tmp_path / "out"
    pack.pack(game, out, fetch)
    sheet = (out / "vendor/fonts/fonts.css").read_text()
    assert sheet.count("@font-face") == 1 and "https://" not in sheet
    assert len(list((out / "vendor/fonts").glob("*.woff2"))) == 1


def test_the_models_own_tests_stay_out(game, tmp_path):
    out = tmp_path / "out"
    pack.pack(game, out, fetch)
    assert not (out / "tools").exists() and not (out / "_gp.js").exists()


def test_an_address_left_on_the_web_stops_it(game, tmp_path):
    (game / "js/ui.js").write_text("fetch('https://example.com/data.json');")
    with pytest.raises(SystemExit, match="example.com"):
        pack.pack(game, tmp_path / "out", fetch)


def test_it_never_writes_over_a_folder_with_files(game, tmp_path):
    with pytest.raises(SystemExit, match="not empty"):
        pack.pack(game, game, fetch)


def test_a_second_link_to_the_same_letters_goes(game, tmp_path):
    index = game / "index.html"
    link = '<link href="https://fonts.googleapis.com/css2?family=Bungee&amp;display=swap" rel="stylesheet">'
    index.write_text(index.read_text().replace("</head>", f"<noscript>{link}</noscript>\n</head>"))
    pack.pack(game, tmp_path / "out", fetch)
    page = (tmp_path / "out/index.html").read_text()
    assert "googleapis" not in page and "noscript" not in page and page.count("vendor/fonts/fonts.css") == 1
