"""Turns saved nps.gov pages into guide.json, the text that both the site and Ask use.

  python3 -I gather.py FOLDER_WITH_PAGES guide.json DATE

The National Park Service's text is in the public domain. Nothing is rewritten: only menus, players and scripts are left out.
"""
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

PAGES = [  # file, name on the site, id
    ("conditions", "Conditions", "conditions"), ("hours", "Hours and seasons", "hours"), ("fees", "Fees and passes", "fees"),
    ("zion-canyon-shuttle-system", "Shuttle", "shuttle"), ("the-zion-mount-carmel-tunnel", "Large vehicles", "large-vehicles"),
    ("pets", "Pets", "pets"), ("bicycling", "Bikes and e-bikes", "bikes"), ("angels-landing-hiking-permits", "Angels Landing", "angels-landing"),
    ("thenarrows", "The Narrows", "narrows"), ("zion-canyon-trail-descriptions", "Zion Canyon trails", "trails"),
    ("permitsandreservations", "Permits", "permits"), ("campgrounds-in-zion", "Camping", "camping"), ("lodging", "Lodging", "lodging"),
    ("restaurants", "Food", "food"), ("accessibility", "Accessibility", "accessibility"), ("weather-and-climate", "Weather", "weather"),
]
SKIP = re.compile(r"transcript|narration|current weather in zion canyon|hazardous weather|current conditions$|extended graphical|latest news|audio", re.I)
NOISE = re.compile(r"^(embed|embed video|close|copy|duration:|visit our keyboard shortcuts.*|show (less|more).*|about .* pass|nps (photo|graphic).*|open transcript|loading .*|<iframe.*|buy pass|\d+ minutes?, \d+ seconds)$", re.I)
folder, out, day = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]


def clean(text):
    return re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"\s+", " ", text.replace("\u200b", ""))).strip()


pages = []
for file, name, key in PAGES:
    soup = BeautifulSoup((folder / f"{file}.html").read_text("utf-8", "ignore"), "lxml")
    updated = soup.find(string=lambda t: t and "Last updated:" in t)
    main = soup.select_one(".ColumnMain") or soup.select_one("#cs_control_1") or soup.select_one("main")
    for button in main.select("h2 button, h3 button, h4 button, h5 button"):
        button.unwrap()  # the questions of the park's own FAQs
    for bad in main(["script", "style", "nav", "form", "iframe", "button", "video", "figcaption", "noscript"]):
        bad.decompose()
    for bad in main.select("[class*=transcript i],[id*=transcript i],[class*=audio i],[class*=video i],.visually-hidden,.sr-only"):
        bad.decompose()
    for layout in main.select(".CS_Layout_Table, .CS_Layout_TR, .CS_Layout_TD"):
        layout.name = "div"  # the park's pages are laid out with tables
    sections, seen = [], set()
    now = {"title": name, "blocks": []}

    def close():
        if now["blocks"] and not SKIP.search(now["title"]):
            slug = f"{key}-{re.sub('[^a-z0-9]+', '-', now['title'].lower()).strip('-')[:48]}"
            while any(s["id"] == slug for s in sections):
                slug += "-more"
            sections.append({"id": slug, **now})

    for node in main.find_all(["h1", "h2", "h3", "h4", "h5", "p", "li", "tr", "div", "dt", "dd"]):
        kind = node.name
        if kind == "li" and not node.find(["li", "h2", "h3", "h4", "table"]):
            node.attrs["whole"] = True
        if not node.attrs.get("whole") and kind != "tr" and kind[0] != "h" and node.find(["div", "p", "table", "h1", "h2", "h3", "h4", "h5", "dl"] + (["ul", "ol", "li"] if kind != "li" else [])):
            continue
        if kind in ("li", "p", "div", "dd") and node.find_parent("tr"):
            continue
        if kind == "p" and node.find_parent("li"):
            continue
        if kind == "li" and node.find(["li", "h2", "h3", "h4"]):
            text = clean(" ".join(t for t in node.find_all(string=True, recursive=False)))
        elif kind == "tr":
            text = clean(" | ".join(clean(c.get_text(" ")) for c in node.find_all(["td", "th"])))
        else:
            text = clean(node.get_text(" "))
        if not text or NOISE.match(text) or len(text) < 3:
            continue
        if kind[0] == "h" and kind != "hr":
            if text in seen and not now["blocks"]:
                continue
            close()
            now = {"title": text, "blocks": []}
        elif (now["title"], text) not in seen:
            seen.add((now["title"], text))
            now["blocks"].append({"kind": {"li": "li", "tr": "row"}.get(kind, "p"), "text": text})
    close()
    pages.append({"id": key, "name": name, "source": f"https://www.nps.gov/zion/planyourvisit/{file}.htm",
                  "updated": clean(updated.split(":", 1)[1]) if updated and updated.split(":", 1)[1].strip() else None, "sections": sections})
json.dump({"read": day, "pages": pages}, out.open("w"), ensure_ascii=False, indent=1)
print(len(pages), sum(len(p["sections"]) for p in pages), sum(len(b["text"]) for p in pages for s in p["sections"] for b in s["blocks"]))
