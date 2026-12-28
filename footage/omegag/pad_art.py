"""Draw the on-screen controller as PNG layers: a base, one lit layer per control, sticks.

    python pad_art.py OUT_DIR        needs node with Playwright and a Chromium
"""

import json
import pathlib
import subprocess
import sys

W, H = 640, 440
SHAPE = ("M150 96 C105 96 82 126 70 172 C50 246 30 318 40 366 C48 404 96 410 124 372 L166 312 "
         "C180 296 196 290 216 290 L424 290 C444 290 460 296 474 312 L516 372 C544 410 592 404 600 366 "
         "C610 318 590 246 570 172 C558 126 535 96 490 96 Z")
LOOKS = {
    "dualsense": dict(body="#e8eaf0", edge="#ffffff", core="#17181e", ink="#5d606d", key="#f7f8fb", line="#b9bdca", pad="#eef0f5"),
    "ds4": dict(body="#23252e", edge="#3c3f4c", core="#15161b", ink="#a6a9b6", key="#30333f", line="#4a4e5e", pad="#1b1d24"),
}
ON = "#4d7cff"
FACE = {"triangle": (490, 144), "circle": (526, 180), "cross": (490, 216), "square": (454, 180)}
DPAD = {"dpad_up": (150, 152, 0), "dpad_right": (178, 180, 90), "dpad_down": (150, 208, 180), "dpad_left": (122, 180, 270)}
STICKS = {"l": (232, 256), "r": (408, 256)}


def glyph(name, x, y, colour):
    s = f'fill="none" stroke="{colour}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'
    return {
        "triangle": f'<path d="M{x} {y-9} L{x+9} {y+7} L{x-9} {y+7} Z" {s}/>',
        "circle": f'<circle cx="{x}" cy="{y}" r="8.5" {s}/>',
        "cross": f'<path d="M{x-7} {y-7} L{x+7} {y+7} M{x+7} {y-7} L{x-7} {y+7}" {s}/>',
        "square": f'<rect x="{x-8}" y="{y-8}" width="16" height="16" {s}/>',
    }[name]


def part(name, look, lit):
    fill, ink, line = (ON, "#ffffff", "#b3c8ff") if lit else (look["key"], look["ink"], look["line"])
    if name in FACE:
        x, y = FACE[name]
        return f'<circle cx="{x}" cy="{y}" r="19" fill="{fill}" stroke="{line}" stroke-width="1.5"/>' + glyph(name, x, y, ink)
    if name in DPAD:
        x, y, a = DPAD[name]
        return f'<path transform="rotate({a} {x} {y})" d="M{x-12} {y-15} h24 v20 l-12 11 l-12 -11 Z" fill="{fill}" stroke="{line}" stroke-width="1.5" stroke-linejoin="round"/>'
    if name in ("l1", "r1", "l2", "r2"):
        x = 150 if name[0] == "l" else 490
        y, h, w = (68, 22, 104) if name[1] == "1" else (22, 38, 84)
        return (f'<rect x="{x-w/2}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{line}" stroke-width="1.5"/>'
                f'<text x="{x}" y="{y+h/2+6}" text-anchor="middle" font-size="17" font-weight="700" fill="{ink}">{name.upper()}</text>')
    if name in ("share", "options"):
        x = 202 if name == "share" else 438
        return f'<rect x="{x-6}" y="118" width="12" height="26" rx="6" fill="{fill}" stroke="{line}" stroke-width="1.5"/>'
    if name == "touchpad":
        return f'<path d="M222 104 H418 L408 204 Q406 214 394 214 H246 Q234 214 232 204 Z" fill="{fill if lit else look["pad"]}" stroke="{line}" stroke-width="1.5"/>'
    if name == "ps":
        return f'<circle cx="320" cy="250" r="14" fill="{fill if lit else look["core"]}" stroke="{line}" stroke-width="1.5"/><text x="320" y="255.500" text-anchor="middle" font-size="13" font-weight="700" fill="{ink}">PS</text>'
    raise KeyError(name)


PARTS = [*FACE, *DPAD, "l1", "r1", "l2", "r2", "share", "options", "touchpad", "ps"]


def layers(kind):
    look = LOOKS[kind]
    wells = "".join(f'<circle cx="{x}" cy="{y}" r="40" fill="{look["core"]}" stroke="{look["line"]}" stroke-width="2"/>' for x, y in STICKS.values())
    core = f'<path d="M196 214 H444 L470 300 Q440 288 424 290 H216 Q200 288 170 300 Z" fill="{look["core"]}"/>'
    body = f'<path d="{SHAPE}" fill="{look["body"]}" stroke="{look["edge"]}" stroke-width="2"/>'
    out = {"base": "".join(part(p, look, False) for p in ("l2", "r2", "l1", "r1")) + body + core + wells
           + "".join(part(p, look, False) for p in PARTS if p[:2] not in ("l1", "r1", "l2", "r2"))}
    glow = '<g filter="url(#g)" opacity="0.9">{0}</g>{0}'
    for p in PARTS:
        out[p] = glow.format(part(p, look, True))
    for lit in (False, True):
        a, b = (ON, "#b3c8ff") if lit else ("#2a2c36", look["line"])
        out["stick_on" if lit else "stick"] = f'<circle cx="320" cy="220" r="27" fill="{a}" stroke="{b}" stroke-width="2.500"/><circle cx="320" cy="220" r="17" fill="none" stroke="{b}" stroke-width="1.500" opacity=".6"/>'
    bar = '<path d="M219 108 L229 206 M421 108 L411 206" stroke="{0}" stroke-width="6" stroke-linecap="round"/>'
    for name, colour in {"orange": "#ff8c00", "blue": "#2878ff", "pink": "#ff3caa"}.items():
        out["bar_" + name] = glow.format(bar.format(colour))
    return out


def main(out):
    out = pathlib.Path(out)
    jobs = []
    for kind in LOOKS:
        (out / kind).mkdir(parents=True, exist_ok=True)
        for name, body in layers(kind).items():
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="JetBrains Mono,JetBrainsMonoNL NFM,Inter,sans-serif">'
                   f'<defs><filter id="g" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter></defs>{body}</svg>')
            jobs.append([svg, str(out / kind / f"{name}.png")])
    script = """
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: %d, height: %d }, deviceScaleFactor: 2 });
  for (const [svg, path] of jobs) {
    await p.setContent('<body style="margin:0;background:transparent">' + svg);
    await p.screenshot({ path, omitBackground: true });
  }
  await b.close();
})();""" % (W, H)
    subprocess.run(["node", "-e", script], input=json.dumps(jobs), text=True, check=True)


if __name__ == "__main__":
    main(sys.argv[1])
