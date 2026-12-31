"""resolve.py STORY.json LANG TAKES OUT.json : turns "@mark" and "@mark+N" clip times into seconds, from the marks web.js printed for that clip."""
import json, re, sys
from pathlib import Path
story, lang, takes, out = sys.argv[1:]
takes = Path(takes); s = json.loads(Path(story).read_text())
def marks(src):
    log = takes / src.replace("LANG", lang).replace(".mp4", ".log")
    return {m[2]: float(m[1]) for m in re.finditer(r"^mark ([\d.]+) (\w+)$", log.read_text(), re.M)}
def t(v, src):
    if isinstance(v, str) and v.startswith("@"):
        name, _, more = v[1:].partition("+")
        return round(marks(src)[name] + float(more or 0), 2)
    return v
for shot in s["shots"]:
    for part in shot["parts"]:
        for slot in part["slots"]:
            for k in ("start", "end"):
                if k in slot:
                    slot[k] = t(slot[k], slot["src"])
Path(out).write_text(json.dumps(s, ensure_ascii=False, indent=1))
