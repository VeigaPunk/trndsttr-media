"""Puts a finished website inside an Android and an iPhone app.   python wrap.py APP.json SITE_DIR

Copies wrap/android and wrap/ios next to the site's own files and fills in the name, the package, the colours, the page
to start on and the icon. APP.json draws the icon once, as shapes on a 108 by 108 grid with the middle 66 always
visible; it becomes the adaptive icon of Android and, through Chromium, the 1024 pixel icon of iOS. A shape has a "fill"
and, if it shines, a "glow": {"at": [X, Y, RADIUS], "stops": [[0, COLOUR], ...]}.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
app, site = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]).resolve()
words = {"@NAME@": app["name"], "@APP@": app["app"], "@ID@": app["id"], "@REPO@": app["repo"], "@START@": app["start"], "@PAPER@": app["paper"], "@ACCENT@": app["accent"],
         "@VERSION@": app.get("version", "1.0.0"), "@BUILD@": str(app.get("build", 1))}
for kind in ("android", "ios"):
    shutil.rmtree(site / kind, ignore_errors=True)
    shutil.copytree(here / "wrap" / kind, site / kind)
    for f in (site / kind).rglob("*"):
        if f.is_file() and f.suffix not in (".jar", ".png"):
            text = f.read_text()
            for a, b in words.items():
                text = text.replace(a, b)
            f.write_text(text)
java = site / "android/app/src/main/java"
home = java / app["id"].replace(".", "/")
home.mkdir(parents=True)
(java / "MainActivity.java").rename(home / "MainActivity.java")


def vector(shapes, only=None):
    def path(s):
        glow, rule = None if only else s.get("glow"), ' android:fillType="evenOdd"' if s.get("holes") else ""
        if not glow:
            return f'\n    <path android:pathData="{s["d"]}" android:fillColor="{only or s["fill"]}"{rule} />'
        x, y, r = glow["at"]
        items = "".join(f'<item android:offset="{at}" android:color="{color}" />' for at, color in glow["stops"])
        return (f'\n    <path android:pathData="{s["d"]}"{rule}><aapt:attr name="android:fillColor"><gradient android:type="radial" android:centerX="{x}" '
                f'android:centerY="{y}" android:gradientRadius="{r}">{items}</gradient></aapt:attr></path>')
    return ('<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android" xmlns:aapt="http://schemas.android.com/aapt"\n    android:width="108dp" android:height="108dp"\n'
            f'    android:viewportWidth="108" android:viewportHeight="108">{"".join(map(path, shapes))}\n</vector>\n')


icon, drawable = app["icon"], site / "android/app/src/main/res/drawable"
drawable.mkdir(parents=True, exist_ok=True)
(drawable / "ic_launcher_background.xml").write_text(vector(icon["back"]))
(drawable / "ic_launcher_foreground.xml").write_text(vector(icon["front"]))
(drawable / "ic_launcher_monochrome.xml").write_text(vector(icon.get("mono") or icon["front"], "#FF000000"))
rgb = lambda c: "#" + c[-6:]
glows, drawn = "", ""
for n, s in enumerate(icon["back"] + icon["front"]):
    fill = rgb(s["fill"])
    if "glow" in s:
        x, y, r = s["glow"]["at"]
        glows += f'<radialGradient id="g{n}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}">' + "".join(f'<stop offset="{at}" stop-color="{rgb(color)}"/>' for at, color in s["glow"]["stops"]) + "</radialGradient>"
        fill = f"url(#g{n})"
    drawn += f'<path d="{s["d"]}" fill="{fill}"' + (' fill-rule="evenodd"' if s.get("holes") else "") + "/>"
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 14 80 80" width="1024" height="1024">{glows}{drawn}</svg>'
(site / "icon.svg").write_text(svg)
png = site / "ios/App/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon.png"
draw = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1024,height:1024}});
await p.setContent('<body style="margin:0">'+process.argv[1]);await p.screenshot({path:process.argv[2]});await b.close()})()"""
subprocess.run(["node", "-e", draw, svg, str(png)], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-pix_fmt", "rgb24", str(png) + ".rgb.png"], check=True)  # iOS wants no alpha channel
Path(str(png) + ".rgb.png").replace(png)
r, g, b = (int(app["paper"][-6:][i:i + 2], 16) / 255 for i in (0, 2, 4))
(site / "ios/App/Resources/Assets.xcassets/Paper.colorset").mkdir(exist_ok=True)
(site / "ios/App/Resources/Assets.xcassets/Paper.colorset/Contents.json").write_text(json.dumps({"colors": [{"idiom": "universal", "color": {
    "color-space": "srgb", "components": {"red": f"{r:.3f}", "green": f"{g:.3f}", "blue": f"{b:.3f}", "alpha": "1.000"}}}], "info": {"author": "xcode", "version": 1}}, indent=2) + "\n")
(site / ".vercelignore").write_text("android\nios\n")  # the website needs only the pages, and get/, where the two apps are downloaded
(site / "vercel.json").write_text(json.dumps({"headers": [
    {"source": "/get/(.*).apk", "headers": [{"key": "Content-Type", "value": "application/vnd.android.package-archive"}, {"key": "Content-Disposition", "value": "attachment"}]},
    {"source": "/get/(.*).ipa", "headers": [{"key": "Content-Type", "value": "application/octet-stream"}, {"key": "Content-Disposition", "value": "attachment"}]}]}, indent=2) + "\n")
print(f"{app['name']}: {app['id']}, starts on {app['start']}")
