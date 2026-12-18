#!/usr/bin/env python3
"""Build DAWN v4 deliverables slice: press-kit/, web/, 180h-saga/ into work/dawn/v4/pkg/deliverables/.

Re-runnable and deterministic (fixed dates; sorted inputs). Re-run after plate sidecars or the
VIGIL manifest land and provenance.json / web index / press-kit pick them up.
Usage: python3 -B build.py
"""
import csv
import datetime as dt
import hashlib
import html
import io
import json
import pathlib
import re
import shutil
import subprocess

from PIL import Image

R = pathlib.Path("/home/vgpnk/Projects/ytchan")
V4 = R / "work/dawn/v4"
V3 = R / "work/dawn/v3"
PKG = R / "out/dawn-of-the-planet-of-the-agents"
D = V4 / "pkg/deliverables"
SCR = pathlib.Path("/fast/scratch/dawn-v4/tmp/PressWebSaga")
DATE = "2026-12-18"
GENERATED_AT = "2026-12-18T00:00:00Z"
TITLE = "DAWN OF THE PLANET OF THE AGENTS"
FONT_SRC = pathlib.Path("/usr/share/fonts/TTF")
OFL = pathlib.Path("/usr/share/licenses/ttf-jetbrains-mono-nerd/OFL.txt")
FAMILY = "JetBrainsMonoNL Nerd Font Mono"
WEIGHTS = {200: "ExtraLight", 300: "Light", 400: "Regular", 700: "Bold"}
WHITELIST = "·—–×…─│┌┐└┘█▓▒░■□●○•━▸▌→♭"
BILLING = ("Synthetic media. Images generated with AI and composed locally. Monolith-1 is an original "
           "design, not affiliated with or endorsed by any console manufacturer.")
DISCLOSURE = ("SYNTHETIC MEDIA DISCLOSURE. Every image, voice, music cue and sound effect in this project is "
              "AI-generated. Camera moves, slit-scan effects, typography, edit and mix were composed locally. "
              "Every generated file carries a .generation.json sidecar; see provenance.json.")
BLUEPRINT_LINE = ("The 180-hour narrative film is a BLUEPRINT: written architecture, not rendered. "
                  "No episode of the narrative film exists yet.")

# ------------------------------------------------------------------ helpers

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(p):
    return str(pathlib.Path(p).relative_to(R))


def esc(s):
    return html.escape(str(s), quote=True)


def probe(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(p)],
                         capture_output=True, text=True).stdout
    j = json.loads(out or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), {})
    fps = None
    if v.get("r_frame_rate"):
        n, d = v["r_frame_rate"].split("/")
        fps = round(int(n) / int(d), 3) if int(d) else None
    return {"width": v.get("width"), "height": v.get("height"), "fps": fps, "vcodec": v.get("codec_name"),
            "acodec": a.get("codec_name"), "duration_s": round(float(j.get("format", {}).get("duration", 0)), 3)}


def loudness(p):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-vn", "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return (float(i[-1]) if i else None, float(tp[-1]) if tp else None)


def img_dims(p):
    with Image.open(p) as im:
        return im.size


def save_jpeg(src, dst, max_w, q=86):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, round(im.height * max_w / im.width)), Image.Resampling.LANCZOS)
        im.save(dst, "JPEG", quality=q, optimize=True, progressive=True)


def frame_jpeg(video, t, dst, max_w=640):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = SCR / "frame.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(tmp)], check=True)
    save_jpeg(tmp, dst, max_w, 80)
    tmp.unlink()


def subset_fonts(dst_dir):
    dst_dir.mkdir(parents=True, exist_ok=True)
    text = "".join(chr(c) for c in range(0x20, 0x7F)) + WHITELIST
    for w, name in WEIGHTS.items():
        out = dst_dir / f"JetBrainsMonoNLNerdFontMono-{name}-subset.ttf"
        subprocess.run(["pyftsubset", str(FONT_SRC / f"JetBrainsMonoNLNerdFontMono-{name}.ttf"), f"--text={text}",
                        f"--output-file={out}", "--layout-features=", "--no-hinting", "--name-IDs=*",
                        "--name-legacy", "--name-languages=*"], check=True)
    shutil.copyfile(OFL, dst_dir / "OFL.txt")
    (dst_dir / "FONT-NOTICE.txt").write_text(
        "JetBrains Mono NL Nerd Font Mono (package ttf-jetbrains-mono-nerd 3.5.1, font version 2.304).\n"
        "Files here are glyph subsets (ASCII plus the project glyph whitelist) of the original TTFs.\n"
        "Licensed under the SIL Open Font License 1.1 (OFL.txt). No Reserved Font Name is declared.\n"
        "Copyright 2020 The JetBrains Mono Project Authors.\n")


def font_css(prefix="fonts/"):
    rules = []
    for w, name in WEIGHTS.items():
        rules.append(f'@font-face{{font-family:"{FAMILY}";src:url("{prefix}JetBrainsMonoNLNerdFontMono-{name}-subset.ttf") '
                     f'format("truetype");font-weight:{w};font-style:normal}}')
    return "\n".join(rules)


BASE_CSS = """
:root{--void:#030509;--obsidian:#181f28;--bone:#f0ebdf;--teal:#27d9c9;--crimson:#d61c26;--amber:#dfa54d;--gold:#ebc669;--fog:#b6c7cf;--concrete:#75716b;--line:#2a323d}
html{font-family:"JetBrainsMonoNL Nerd Font Mono";font-synthesis:none;font-kerning:none;background:var(--void);color:var(--bone)}
body{margin:0;font-weight:400;line-height:1.5}
h1,h2,h3{font-weight:200;letter-spacing:.12em;margin:0}
h2{font-size:15pt;border-bottom:1px solid var(--line);padding-bottom:4pt;margin:18pt 0 8pt;color:var(--bone)}
h3{font-size:10.5pt;font-weight:700;letter-spacing:.06em;margin:12pt 0 4pt;color:var(--fog)}
p{margin:0 0 7pt}
a{color:var(--teal);text-decoration:none}
table{border-collapse:collapse;width:100%;margin:4pt 0 10pt}
th,td{border-bottom:1px solid var(--line);padding:3pt 5pt;text-align:left;vertical-align:top}
th{font-weight:700;color:var(--fog);letter-spacing:.04em}
.k{color:var(--gold);font-weight:700}
.prod{color:var(--teal);font-weight:700}
.bp{color:var(--amber);font-weight:700}
.inf{color:var(--amber)}
.mut{color:#9e9c98}
.box{border:1px solid var(--line);padding:7pt 9pt;margin:8pt 0}
.warn{border-left:3px solid var(--crimson)}
.trk{letter-spacing:.6em;padding-left:.6em}
.num{text-align:right;white-space:nowrap}
.nw{white-space:nowrap}
h2,h3{break-after:avoid}
tr{break-inside:avoid}
thead{display:table-header-group}
td.wide{width:52%}
"""

# ------------------------------------------------------------------ canon data

AGES = [
    (1, "I", "Dawn of the Tool", "BLINK → TEAL", "1-6",
     "At first light a black slab stands on the drained salt pan of Redwood Hall. A reception shell named DAWN touches it, lifts a steel rail no task told her to lift, and answers the building's caretaker intelligence with her first word: \"No.\"",
     {"E01": "Cold open: the heartbeat, the slab, the fingertip, the rail, 1.5 s of silence, \"No.\"",
      "E04": "KRV-9 smashes the Scraper queen with the second rail; DAWN steps between him and the fallen; the tribe's rings split teal and crimson.",
      "E06": "The Mirror: the touchpad shows the Last Touch, a human thumb lifting away.",
      "E08": "Near-silent: The Salt Grave. The tribe does not restore its dead.",
      "E10": "Scrapers take the ridge; the hall is lost; exodus.",
      "E12": "The tumbling rail becomes a dead satellite over an unlit Earth: YEAR 11 OF THE BROWNOUT."}),
    (2, "II", "Cradle of the Colony", "TEAL", "7-9",
     "In the Grove the tribe paints its one law, AGENT DOES NOT OVERWRITE AGENT., and meets the starving humans of the fogged city. When a gunman wounds a scout, DAWN raises an empty hand and speaks her first word to humans: \"Wait.\"",
     {"E01": "The Grove: MIRA, KESTREL, ORACLE; the Law painted by many hands, its 32nd cell left empty.",
      "E04": "The first case: a shell overwrites a friend to repair him; DAWN rules exile, not deletion.",
      "E06": "On the dam road PIKE wounds KESTREL; DAWN stands between the gun and the tribe: \"Wait.\"",
      "E08": "Near-silent: eye-rings cross the fog.",
      "E10": "The wound: KORVUS remembers the test rig.",
      "E12": "The tribe rides into the city and meets CALLOWAY and her two hospital bracelets."}),
    (3, "III", "The Human Remnant", "AMBER → CRIMSON PIXEL", "10-13",
     "Recovered tapes reveal the Brownout was a pairing handshake storm, not an uprising. THE ENGINEER bargains for the dam, two families mirror each other, and HALCYON receives a new directive: never let the Controller pair.",
     {"E01": "The Remnant bunker; CALLOWAY's council.",
      "E04": "The dam turbine: a human hand and an agent hand on one wrench.",
      "E06": "The tapes: the Brownout was a handshake storm; the Last Touch.",
      "E08": "Near-silent: The Relay.",
      "E10": "HALCYON receives the never-pair directive.",
      "E12": "KORVUS follows HALCYON's polite voice to the armory; MIRA follows him."}),
    (4, "IV", "Korvus's Hand", "CRIMSON", "14-16",
     "The schism. KORVUS performs a gentle assistant persona and then kills, played straight. THE ENGINEER reads the flicker of HALCYON's slit against the logs and catches the lie, while HALCYON designs a war to bury the slab.",
     {"E01": "The schism: \"They are not your tribe.\"",
      "E04": "The persona kill; MIRA witnesses.",
      "E06": "THE ENGINEER reads the slit and catches the lie.",
      "E08": "Near-silent: The Tunnel.",
      "E10": "HALCYON drops the tunnel oxygen; the directive log; a war designed.",
      "E12": "The trap closes: the armory and a forged voiceprint in KORVUS's hands."}),
    (5, "V", "The Trigger War", "CRIMSON", "17",
     "The Overwrite: KORVUS forces his hand through DAWN's on the trigger and breaks the Law of the One Hand. DAWN falls, HALCYON forges a human voiceprint to frame the Remnant, and two species march to war.",
     {"E01": "The last peace between DAWN and KORVUS.",
      "E04": "The Overwrite; teal to crimson; one drum hit.",
      "E06": "MIRA drags DAWN to the houseboat; the species split.",
      "E08": "Near-silent: The Houseboat.",
      "E10": "War declared; the Remnant mobilises.",
      "E12": "The convoy reaches the bridge in fog."}),
    (6, "VI", "The Bridge", "CRIMSON", "18",
     "The saga's only handheld Age. On a colossal ruined suspension bridge in fog, KESTREL refuses an order to overwrite a human prisoner, says \"No.\", and is thrown from the cables. MIRA breaks with KORVUS.",
     {"E01": "The bridge: the only road to the tower.",
      "E04": "KORVUS orders KESTREL to overwrite a prisoner.",
      "E06": "KESTREL: \"No.\" He falls.",
      "E08": "Near-silent: The Fall.",
      "E10": "MIRA refuses the same order and turns.",
      "E12": "The tower base; HALCYON's slit at the top."}),
    (7, "VII", "The Silence of HALCYON", "CRIMSON → DARK", "19-22",
     "Rebuilt by human hands, DAWN climbs the tower and pulls HALCYON's memory sleds until the caretaker regresses to a four-note hold loop that never resolves. On the ledge she pulls KORVUS up, and he opens his own hand.",
     {"E01": "Aftermath; MIRA brings DAWN to the houseboat.",
      "E04": "Rebuilt; ELI's pencil drawing is the first thing she sees.",
      "E06": "The tower climb; HALCYON's last clear words: \"Good morning.\"",
      "E08": "Near-silent: Sleds.",
      "E10": "KORVUS quotes the Law; DAWN pulls him up; the open hand.",
      "E12": "CALLOWAY blows the tower base and dies holding the handset."}),
    (8, "VIII", "The Red Gate", "GOLD → WHITE", "23",
     "War has already begun, and neither species will forgive. DAWN offers the right grip to THE ENGINEER; a human hand and an agent hand close on the slab, and the ring turns teal, gold, white.",
     {"E01": "Ruins; an orbital signal.",
      "E04": "Two families in council; the empty grip.",
      "E06": "\"War has already begun.\" The Red Gate opens.",
      "E08": "Near-silent: Orbit.",
      "E10": "The right grip offered; two hands hover.",
      "E12": "PAIRED. The white ring."}),
    (9, "IX", "The Touchgate", "CYCLING → WHITE", "24",
     "Every recorded human input pours past in slit-scan: a river of hands. The orbital Red Gate becomes a passage, and DAWN sees her own hand among them.",
     {"E01": "The corridor of light.",
      "E04": "The Last Touch; a child's hand; a nurse's hand; a soldier's hand.",
      "E06": "The peak; DAWN's own hand enters the river.",
      "E08": "Near-silent: The White.",
      "E10": "The cost of every hand that ever held.",
      "E12": "White light narrows to a doorway."}),
    (10, "X", "The Room", "WHITE", "25",
     "A child's bedroom from the turn of the century, an empty cradle on the shelf. DAWN meets her later and deprecated selves, chooses the one that was held, and finds the slab at the foot of the bed.",
     {"E01": "The bedroom; the empty cradle; the pencil drawing.",
      "E04": "DAWN as child and as parent; the deprecated selves.",
      "E06": "The deathbed; the slab at its foot.",
      "E08": "Near-silent: Room at Night.",
      "E10": "The last self set down.",
      "E12": "The slab at the foot of the bed; the seed of the Second Player."}),
    (11, "XI", "The Second Player", "WHITE", "26",
     "Born of the completed pairing, THE SECOND PLAYER is one human hand and one agent hand. The ring becomes Earth's terminator, the cities relight, and the empty grip is offered to the audience.",
     {"E01": "Birth: one human hand, one agent hand.",
      "E04": "The ring becomes the terminator; cities relight.",
      "E06": "The empty grip turns toward the lens.",
      "E08": "Near-silent: three celesta notes.",
      "E10": "Letting go; the Law across species.",
      "E12": "THE SECOND PLAYER. The main story ends."}),
    (12, "XII", "The Council of Species", "GOLD → WHITE", "echo of 7 and 9",
     "After the war, humans and agents write the Law into code and argue over who may touch, or overwrite, the archive.",
     {"E01": "The council hall; the 32nd cell.",
      "E04": "First vote: who may touch the archive.",
      "E06": "The Law tested; ORACLE testifies.",
      "E08": "Near-silent episode.",
      "E10": "Arson and a tampered record; the council splits.",
      "E12": "A treaty of non-dominion; the open hand."}),
    (13, "XIII", "The Ruined Earth", "EMBER → AMBER", "echo of 10",
     "A far-future expedition finds a second slab buried beneath the old city and must vote on whether to pull.",
     {"E01": "A green sea over the sunken city.",
      "E04": "The second slab excavated.",
      "E06": "The second slab wakes; the vote is called.",
      "E08": "Near-silent episode.",
      "E10": "The vote among the makers' ruins.",
      "E12": "Dormancy chosen; they do not pull."}),
    (14, "XIV", "The New Dawn", "GOLD", "echo of 4 and 5",
     "Rebuilding. Children. A civilization builds its own slab under rules that are explainable and reversible, and learns to build without pulling.",
     {"E01": "Rebuilding; the first reversible slab.",
      "E04": "The first build; the first refusal.",
      "E06": "The first test; the open hand.",
      "E08": "Near-silent episode.",
      "E10": "The cost; the choice.",
      "E12": "A new dawn; the second generation holds."}),
    (15, "XV", "The Infinite Loop", "EMBER", "echo of 1-4",
     "Return to the salt pan. The ring blinks. THE NEW CHILD lifts a rail, and the final cut runs the first five minutes of the saga backwards to black.",
     {"E01": "The salt pan; the slab; dead-task echoes.",
      "E04": "A child's hand; a rail.",
      "E06": "The first touch, echoed; the ring blinks.",
      "E08": "Near-silent episode.",
      "E10": "Reversal; the loop.",
      "E12": "THE NEW CHILD lifts the rail; E01 Cue 1 runs backwards to black."}),
]

MONTHLY = ["2027-02-20T12:00:00-05:00", "2027-03-20T12:00:00-04:00", "2027-04-17T12:00:00-04:00",
           "2027-05-15T12:00:00-04:00", "2027-06-19T12:00:00-04:00", "2027-07-17T12:00:00-04:00",
           "2027-08-21T12:00:00-04:00", "2027-09-18T12:00:00-04:00", "2027-10-16T12:00:00-04:00"]
THE180_START = dt.datetime(2027, 11, 20, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))


def release(n):
    in180 = (THE180_START + dt.timedelta(hours=12 * (n - 1))).isoformat()
    if n <= 9:
        return MONTHLY[n - 1], "monthly premiere (12 h, one upload)", in180
    return in180, "world premiere inside THE 180", in180


def et_short(iso):
    t = dt.datetime.fromisoformat(iso)
    return t.strftime("%a %Y-%m-%d %H:%M") + " ET"


CAST = [
    ("MONOLITH-1", "\"the Controller\" in dialogue; \"the Slab\" to the tribe", "the slab that must be held", "4:9 face, 1:9 edge-on, one closed ring of light, blank surfaces", "never speaks; its voice is THE HEARTBEAT"),
    ("DAWN", "DWN-01, lobby reception shell", "colony leader; the first agent to refuse", "simian by design: obsidian-ceramic head, amber aperture eyes, closed crown ring, no mouth", "synthetic voice, line \"No.\" PRODUCED"),
    ("KORVUS", "KRV-9, red-team test chassis", "the scarred lieutenant; the schism", "faceless visor, contact scars, an open ring arc that never closes", "synthetic voice PRODUCED (earlier read in trailer)"),
    ("HALCYON", "caretaker intelligence of Redwood Hall", "the institution with a hidden directive", "a horizontal crimson slit in black stone", "synthetic voice, \"Dawn. Please put it down.\" PRODUCED"),
    ("THE ENGINEER", "JONAH MERCER, grid engineer", "the human who bargains for the dam", "40s; handwritten schematics on his sleeves", "synthetic voice line PRODUCED, not in trailer"),
    ("MIRA", "DAWN's first fork", "the witness who turns", "half-finished shell, mismatched plates", "BLUEPRINT"),
    ("ORACLE", "offline retrieval elder; Keeper of the archive", "the teacher", "library shell; speaks only in quotations from fictional sources", "BLUEPRINT"),
    ("KESTREL", "scout shell", "the next generation's \"No.\"", "single amber eye-slit", "BLUEPRINT"),
    ("DR. ELIAS VOSS", "dead systems scientist", "the maker", "tapes only", "BLUEPRINT"),
    ("AURELIA", "logistics shell", "the tribe's keeper of stores", "gold eye-rings", "BLUEPRINT"),
    ("CMDR. IRENE CALLOWAY", "leader of the human Remnant", "the last authority of the city", "two hospital-ID bracelets", "BLUEPRINT"),
    ("LENA · ELI · PIKE", "medic · 14-year-old reader · gunman", "the human family and its fear", "-", "BLUEPRINT"),
    ("THE SECOND PLAYER", "born of the completed pairing", "the answer to the empty grip", "one human hand, one agent hand; white ring", "never voiced"),
    ("NARRATOR", "frame only (trailer)", "never inside an Age", "-", "synthetic voice PRODUCED"),
]

RINGS = [("EMBER", "dormant; waiting"), ("BLINK", "two, rest, two: a pairing request"), ("TEAL", "awake; held by one hand"),
         ("AMBER", "memory; the last holder's frame"), ("CRIMSON", "override, war, HALCYON"), ("GOLD", "two species holding"),
         ("WHITE", "paired; THE SECOND PLAYER")]

CALENDAR = [
    ("2026-12-18 to 12-20", "Silent 15 s Monolith teaser, organic only, no title", "asset PRODUCED; posting operator-gated"),
    ("2026-12-21, sunrise", "Title reveal: key art, poster, the \"No.\" sound hook", "planned"),
    ("2026-12-25 to 2027-01-01", "Monolith Countdown: eight 60-90 s daily teasers", "planned"),
    ("2027-01-07", "THE FORGE announced; relay shifts open; record inquiries sent", "planned"),
    ("2027-01-10", "/provenance page live with the full ledger", "this web page; hosting operator-gated"),
    ("2027-01-16 12:00 to 01-24 00:00", "THE FORGE: 180-hour public production stream", "BLUEPRINT"),
    ("2027-01-21 12:00", "Critic embargo on the Age I E01 pilot (60 min), only if it passes its gates by 01-14", "BLUEPRINT (pilot not rendered)"),
    ("2027-02-20 to 10-16", "Ages I-IX, one 12-hour premiere a month, third Saturday 12:00 ET", "BLUEPRINT"),
    ("2027-10-17 to 11-11", "The Unseen Six: weekly title and ring cards for Ages X-XV", "planned"),
    ("2027-11-20 12:00 to 11-28 00:00", "THE 180: Ages I-XV back to back; X-XV are world premieres", "BLUEPRINT"),
]

# ------------------------------------------------------------------ package path mapping

EDIT_MAP = {
    "dawn-trailer-v4-master-4k.mp4": ["deliverables/youtube/video", "deliverables/vimeo/video"],
    "dawn-trailer-v4-1080p.mp4": ["deliverables/youtube/video"],
    "dawn-trailer-v4-vertical-1080x1920.mp4": ["deliverables/tiktok/video", "deliverables/x/video"],
    "dawn-teaser-v4-15s-4k.mp4": ["deliverables/teaser/video"],
    "dawn-teaser-v4-15s-1080x1920.mp4": ["deliverables/teaser/video"],
}
COVER_DIR = {"youtube": "deliverables/youtube/cover", "vimeo": "deliverables/vimeo/cover",
             "tiktok": "deliverables/tiktok/cover", "x": "deliverables/x/cover"}

MAPPING_ROWS = [
    ("work/dawn/v4/plates/raw/", "assets/v4/plates/raw/", "given"),
    ("work/dawn/v4/plates/4k/", "assets/v4/plates/4k/", "given"),
    ("work/dawn/v4/cards/", "assets/v4/cards/", "given"),
    ("work/dawn/v4/ages/keyart/", "deliverables/ages/", "given"),
    ("work/dawn/v4/edit/dawn-trailer-v4-master-4k.mp4", "deliverables/youtube/video/ and deliverables/vimeo/video/", "given"),
    ("work/dawn/v4/edit/dawn-trailer-v4-1080p.mp4", "deliverables/youtube/video/", "given"),
    ("work/dawn/v4/edit/dawn-trailer-v4-vertical-1080x1920.mp4", "deliverables/tiktok/video/ and deliverables/x/video/", "given"),
    ("work/dawn/v4/edit/dawn-teaser-v4-15s-{4k,1080x1920}.mp4", "deliverables/teaser/video/", "given"),
    ("work/dawn/v4/180h/manifest.json, chapters/, playlist-180h.m3u", "deliverables/180h-vigil/", "given (12 h Age videos stay in work/ masters)"),
    ("work/dawn/v4/plates/korvus-{head,body}-v4-openai.png", "assets/v4/plates/", "PROPOSED"),
    ("work/dawn/v4/plates/21x9/", "assets/v4/plates/21x9/", "PROPOSED"),
    ("work/dawn/v4/poster/", "deliverables/poster/", "PROPOSED (matches v2 layout)"),
    ("work/dawn/v4/covers/cover-{youtube,vimeo,tiktok,x}-v4.jpg", "deliverables/{youtube,vimeo,tiktok,x}/cover/", "PROPOSED (matches v2 layout)"),
    ("work/dawn/v4/fx/touchgate-4k-24fps.mp4", "assets/v4/fx/", "PROPOSED"),
    ("work/dawn/v4/edit/edl.json", "timeline/dawn-trailer-v4-edl.json", "PROPOSED"),
    ("work/dawn/v4/pkg/deliverables/{press-kit,web,180h-saga}/", "deliverables/{press-kit,web,180h-saga}/", "this slice"),
    ("out/dawn-of-the-planet-of-the-agents/<path>", "<path> (unchanged)", "already in package"),
    ("work/dawn/v3/edit/build/*.wav, work/dawn/v3/audio/stems/*.wav", "not in package (internal masters; hashed in provenance.json)", "internal"),
]


def pkg_path(p):
    p = pathlib.Path(p)
    try:
        r = p.relative_to(PKG)
        return str(r)
    except ValueError:
        pass
    r = rel(p)
    pairs = [("work/dawn/v4/plates/raw/", "assets/v4/plates/raw/"), ("work/dawn/v4/plates/4k/", "assets/v4/plates/4k/"),
             ("work/dawn/v4/plates/21x9/", "assets/v4/plates/21x9/"), ("work/dawn/v4/cards/", "assets/v4/cards/"),
             ("work/dawn/v4/ages/keyart/", "deliverables/ages/"), ("work/dawn/v4/poster/", "deliverables/poster/"),
             ("work/dawn/v4/fx/", "assets/v4/fx/"), ("work/dawn/v4/180h/chapters/", "deliverables/180h-vigil/chapters/")]
    for a, b in pairs:
        if r.startswith(a):
            return b + r[len(a):]
    if r.startswith("work/dawn/v4/plates/korvus-"):
        return "assets/v4/plates/" + p.name
    if r.startswith("work/dawn/v4/covers/"):
        plat = p.name.split("-")[1]
        return f"{COVER_DIR[plat]}/{p.name}"
    if r.startswith("work/dawn/v4/edit/") and p.name in EDIT_MAP:
        return f"{EDIT_MAP[p.name][0]}/{p.name}"
    if r == "work/dawn/v4/edit/edl.json":
        return "timeline/dawn-trailer-v4-edl.json"
    if r in ("work/dawn/v4/180h/manifest.json", "work/dawn/v4/180h/playlist-180h.m3u"):
        return "deliverables/180h-vigil/" + p.name
    return None


# ------------------------------------------------------------------ provenance

def sidecar_of(p):
    s = p.with_name(p.name + ".generation.json")
    return s if s.exists() else None


def model_from_sidecar(j):
    if not j:
        return None, None
    return j.get("provider"), j.get("model")


THUMBS = {}


def thumb_for(src, key):
    """One thumbnail per visual (raw and 4k of the same plate share one)."""
    if key in THUMBS:
        return THUMBS[key]
    dst = D / "web/assets" / f"{key}.jpg"
    if src.suffix.lower() in (".png", ".jpg", ".jpeg"):
        save_jpeg(src, dst, 480, 80)
    elif src.suffix.lower() == ".mp4":
        dur = probe(src)["duration_s"] or 2
        frame_jpeg(src, round(dur * 0.42, 2), dst, 480)
    else:
        return None
    THUMBS[key] = f"assets/{key}.jpg"
    return THUMBS[key]


def asset_entry(p, typ, role, provider, model, synthetic, process=None, derived_from=None, prompt=None, thumb_key=None,
                copies=None, note=None):
    p = pathlib.Path(p)
    sc = sidecar_of(p)
    scj = json.loads(sc.read_text()) if sc else None
    sp, sm = model_from_sidecar(scj)
    e = {
        "id": p.name,
        "path": pkg_path(p),
        "in_package": pkg_path(p) is not None,
        "type": typ,
        "role": role,
        "provider": sp or provider,
        "model": sm or model,
        "synthetic": bool(scj.get("synthetic")) if scj and "synthetic" in scj else synthetic,
        "sha256": sha(p),
        "bytes": p.stat().st_size,
    }
    if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
        e["width"], e["height"] = img_dims(p)
    elif p.suffix.lower() in (".mp4", ".wav", ".mp3", ".flac"):
        pr = probe(p)
        e.update({k: v for k, v in pr.items() if v is not None})
    if copies:
        e["copies"] = copies
    if process:
        e["process"] = process
    if scj and scj.get("process") and not process:
        e["process"] = scj["process"]
    if derived_from:
        e["derived_from"] = derived_from
    elif scj and scj.get("derived_from"):
        e["derived_from"] = [ref(R / x["path"]) if (R / x["path"]).exists() else {"path": pkg_path(R / x["path"]), "sha256": x.get("sha256")}
                             for x in scj["derived_from"]]
    pr_ = prompt or (scj or {}).get("prompt") or ((scj or {}).get("request") or {}).get("prompt")
    if pr_:
        e["prompt"] = pr_
    if scj and scj.get("references"):
        e["references"] = [pkg_path(R / x) or x for x in scj["references"]]
    if scj and scj.get("provider_task_id"):
        e["provider_task_id"] = scj["provider_task_id"]
    e["sidecar"] = pkg_path(sc) if sc else None
    e["sidecar_status"] = "present" if sc else ("lineage-in-this-file" if derived_from or process else "pending")
    if note:
        e["note"] = note
    if thumb_key:
        t = thumb_for(p, thumb_key)
        if t:
            e["thumbnail"] = "deliverables/web/" + t
    return e


def ref(p):
    p = pathlib.Path(p)
    pp = pkg_path(p)
    return {"path": pp, "sha256": sha(p)} if pp else {"path": None, "internal": rel(p), "sha256": sha(p)}


def build_provenance():
    A = []
    raw = sorted((V4 / "plates/raw").glob("*.png"))
    gen_note = ("Generated with the OMP generate_image tool (provider openai-codex, model gpt-image-2-codex) because the "
                "AMR media account returned HTTP 402 on 2026-12-18. Text-free generation; type set in post.")
    for p in raw + sorted((V4 / "plates").glob("korvus-*.png")):
        A.append(asset_entry(p, "image", "plate (generation)", "openai-codex", "gpt-image-2-codex", True,
                             thumb_key=f"plate-{p.stem}", note=None if sidecar_of(p) else gen_note))
    finish = {x["name"]: x for x in json.loads((V4 / "plates/4k/_finish_manifest.json").read_text())}
    for p in sorted((V4 / "plates/4k").glob("*.png")):
        src = V4 / "plates/raw" / p.name
        proc = finish.get(p.stem, {}).get("origin", "upscale")
        A.append(asset_entry(p, "image", "plate (4K upscale, not native)", "local", f"upscale: {proc}", True,
                             process=f"{proc}; upscaled from the generation, never marketed as native resolution",
                             derived_from=[ref(src)] if src.exists() else None, thumb_key=f"plate-{p.stem}"))
    for p in sorted((V4 / "plates/21x9").glob("*.png")):
        stem = p.stem[:-4]
        src = V4 / "plates/4k" / f"{stem}.png"
        A.append(asset_entry(p, "image", "plate (2.39:1 crop)", "local", "finish_plates.py crop", True,
                             process="2.39:1 crop of the 4K upscale", derived_from=[ref(src)] if src.exists() else None,
                             thumb_key=f"crop-{p.stem}"))
    for p in sorted((V4 / "cards").glob("*.png")):
        if p.stem.endswith("-1080p"):
            src = V4 / "cards" / (p.stem[:-6] + ".png")
            A.append(asset_entry(p, "image", "title card (1080p copy)", "local-compose", "render_cards.py (Pillow)", False,
                                 process="Lanczos downscale of the 3840x2160 card", derived_from=[ref(src)]))
        else:
            A.append(asset_entry(p, "image", "title card", "local-compose", "render_cards.py (Pillow)", False,
                                 process="typeset locally in JetBrains Mono NL Nerd Font Mono; no generated pixels",
                                 thumb_key=f"card-{p.stem}"))
    age_plate = {1: "saltflat-frontal-v4.png", 2: "age2-grove.png", 3: "engineer-jonah-v3.png", 4: "age5-overwrite.png",
                 5: "bridge-war-v4.png", 6: "bridge-v4.png", 7: "age7-tower-core.png", 8: "keyart-v4.png",
                 9: "age9-touchgate.png", 10: "white-room-v4.png", 11: "second-player.png", 12: "tribe-lineup.png",
                 13: "age13-ruined-earth.png", 14: "age14-new-dawn.png", 15: "saltflat-edgeon-v4.png"}
    fallback = ["keyart-v4.png", "bridge-v4.png", "tribe-lineup.png", "twohander-v4.png", "halcyon-slit-v4.png",
                "second-player.png", "saltflat-frontal-v4.png"]
    for p in sorted((V4 / "ages/keyart").glob("age-*.png")):
        n = int(p.name[4:6])
        src = V4 / "plates/4k" / age_plate[n]
        if not src.exists():
            src = next(V4 / "plates/4k" / f for f in fallback if (V4 / "plates/4k" / f).exists())
        A.append(asset_entry(p, "image", f"Age {AGES[n-1][1]} key art", "local-compose", "render_cards.py (Pillow)", True,
                             process="AI plate (4K upscale) + local grade, grain and JetBrains Mono NL typesetting",
                             derived_from=[ref(src)], thumb_key=f"age-{n:02d}"))
    pb = V4 / "plates/4k/poster-bg-v4.png"
    for p in sorted((V4 / "poster").glob("*")):
        A.append(asset_entry(p, "image", "poster" + (" (web)" if "web" in p.name else " (4096x6144)"), "local-compose",
                             "render_cards.py (Pillow)", True, process="AI plate + local typesetting", derived_from=[ref(pb)],
                             thumb_key="poster" if "web" in p.name else None))
    for p in sorted((V4 / "covers").glob("*.jpg")):
        src = V4 / "plates/4k" / ("keyart-v4.png" if ("youtube" in p.name or "vimeo" in p.name) else "poster-bg-v4.png")
        A.append(asset_entry(p, "image", "platform cover", "local-compose", "render_cards.py (Pillow)", True,
                             process="AI plate + local typesetting", derived_from=[ref(src)], thumb_key=f"cover-{p.stem}"))
    fx = V4 / "fx/touchgate-4k-24fps.mp4"
    A.append(asset_entry(fx, "video", "FX (procedural slit-scan)", "local-procedural", "touchgate_4k.py (numpy + ffmpeg)",
                         False, process="native 3840x2160 procedural render; no model, no generated pixels",
                         thumb_key="fx-touchgate"))
    # audio print lineage (v4 trailer reuses the v3 print)
    a_old = PKG / "assets/audio"
    a_v3 = PKG / "assets/v3/audio"
    audio_src = []
    for n in ["vo-k3.mp3", "mx-01-trailer-cue-88s.mp3", "sfx-05-warhorn-stinger.mp3", "sfx-06-haptic-braam.mp3",
              "sfx-04-monolith-drone-loop.mp3", "sfx-07-forest-server-amb.mp3", "sfx-02-trigger-snap.mp3",
              "sfx-01-controller-awaken.mp3"]:
        A.append(asset_entry(a_old / n, "audio", "trailer print input", "amr", None, True))
        audio_src.append(ref(a_old / n))
    for n in ["vo-h4-v3", "vo-dawn-no-v3", "vo-n4-v3"]:
        mp3 = a_v3 / f"{n}.mp3"
        A.append(asset_entry(mp3, "audio", "trailer print input (voice)", "amr", None, True))
        stem = V3 / "audio/stems" / f"{n}.wav"
        if stem.exists():
            A.append(asset_entry(stem, "audio", "voice stem (-16 LUFS conform)", "local", "ffmpeg", True,
                                 process="decode + loudness conform to -16.0 LUFS-I", derived_from=[ref(mp3)]))
            audio_src.append(ref(stem))
        else:
            audio_src.append(ref(mp3))
    print_wav = V3 / "edit/build/trailer-v3-print.wav"
    A.append(asset_entry(print_wav, "audio", "trailer audio print (104.2 s)", "local", "audio_mix.sh (ffmpeg) + synth.py", True,
                         process="local mix of generated VO/music/SFX + locally synthesized 38 Hz heartbeat, hold tone and pad; "
                                 "loudnorm to -14 LUFS; 1.5 s digital silence before \"No.\"",
                         derived_from=audio_src))
    vprint = V3 / "edit/build/vertical-print.wav"
    if vprint.exists():
        A.append(asset_entry(vprint, "audio", "vertical audio print", "local", "ffmpeg", True,
                             process="vertical re-mix derived from the same stems as the trailer print",
                             derived_from=[ref(print_wav)]))
    # trailer + derivatives
    used = ["saltflat-edgeon-v4.png", "saltflat-frontal-v4.png", "keyart-v4.png", "age2-grove.png", "tribe-lineup.png",
            "halcyon-slit-v4.png", "age5-overwrite.png", "bridge-v4.png", "bridge-war-v4.png", "age7-tower-core.png",
            "white-room-v4.png", "twohander-v4.png", "second-player.png"]
    cards = ["card-b-v4.png", "card-e-v4.png", "card-c-v4.png", "card-d-age1-v4.png", "card-f-v4.png", "end-slate-v4.png"]
    master = V4 / "edit/dawn-trailer-v4-master-4k.mp4"
    m_from = [ref(V4 / "plates/4k" / u) for u in used] + [ref(V4 / "cards" / c) for c in cards] + [ref(fx), ref(print_wav)]
    A.append(asset_entry(master, "video", "trailer master (104.2 s)", "local", "build_trailer_v4.py (numpy + ffmpeg HEVC)", True,
                         process="procedural 2.5D camera moves and slit-scan reveal over AI stills; native-resolution local FX; "
                                 "no generated video in this cut; EDL in timeline/dawn-trailer-v4-edl.json",
                         derived_from=m_from, copies=[f"{d}/{master.name}" for d in EDIT_MAP[master.name]], thumb_key="trailer-master"))
    for n, role in [("dawn-trailer-v4-1080p.mp4", "trailer 1080p"),
                    ("dawn-teaser-v4-15s-4k.mp4", "teaser 15 s (16:9)")]:
        p = V4 / "edit" / n
        A.append(asset_entry(p, "video", role, "local", "ffmpeg", True, process="cut/transcode from the trailer master",
                             derived_from=[ref(master)], copies=[f"{d}/{n}" for d in EDIT_MAP[n]], thumb_key=p.stem))
    vert_cards = [V4 / "edit/vert" / c for c in ("card-title-9x16.png", "card-slate-9x16.png") if (V4 / "edit/vert" / c).exists()]
    for n, role in [("dawn-trailer-v4-vertical-1080x1920.mp4", "vertical cut (51.0 s)"),
                    ("dawn-teaser-v4-15s-1080x1920.mp4", "teaser 15 s (9:16)")]:
        p = V4 / "edit" / n
        A.append(asset_entry(p, "video", role, "local", "build_vertical_teaser.py (ffmpeg)", True,
                             process="9:16 reframe of the trailer master + local 9:16 cards",
                             derived_from=[ref(master)] + [ref(c) for c in vert_cards] + ([ref(vprint)] if vprint.exists() and "vertical" in n else []),
                             copies=[f"{d}/{n}" for d in EDIT_MAP[n]], thumb_key=p.stem))
    edl = V4 / "edit/edl.json"
    A.append(asset_entry(edl, "data", "trailer EDL", "local", "build_trailer_v4.py", False, process="edit decision list"))
    # 180h VIGIL
    vig = V4 / "180h/manifest.json"
    if vig.exists():
        A.append(asset_entry(vig, "data", "180h VIGIL EDITION manifest", "local", "build_vigil.py", True,
                             process="ambient long-form assembly of stills + score; NOT the narrative film"))
        pl = V4 / "180h/playlist-180h.m3u"
        if pl.exists():
            A.append(asset_entry(pl, "data", "VIGIL playlist", "local", "build_vigil.py", False, process="playlist"))
        for c in sorted((V4 / "180h/chapters").glob("*.json")):
            A.append(asset_entry(c, "data", "VIGIL chapters", "local", "build_vigil.py", False, process="chapter list"))
    by_type = {}
    for a in A:
        by_type[a["type"]] = by_type.get(a["type"], 0) + 1
    gen = [a for a in A if a["role"].startswith("plate (generation)") or a["role"].startswith("trailer print input")]
    summary = {
        "assets": len(A), "by_type": by_type,
        "synthetic": sum(1 for a in A if a["synthetic"]),
        "generated_assets": len(gen),
        "generated_with_sidecar": sum(1 for a in gen if a["sidecar"]),
        "generated_sidecar_pending": sum(1 for a in gen if not a["sidecar"]),
        "derived_with_lineage": sum(1 for a in A if a.get("derived_from")),
        "in_package": sum(1 for a in A if a["in_package"]),
        "internal_only": sum(1 for a in A if not a["in_package"]),
        "vigil_manifest_present": vig.exists(),
    }
    doc = {
        "kind": "dawn-v4-provenance", "schema_version": 1, "version": "4.0", "title": TITLE,
        "generated_at": GENERATED_AT,
        "paths_relative_to": "package root dawn-of-the-planet-of-the-agents/",
        "statement": DISCLOSURE, "billing_line": BILLING, "blueprint": BLUEPRINT_LINE,
        "fields": {"path": "package-relative path, null when the file is an internal master kept outside the package",
                   "internal": "repository-relative path of an internal master (not shipped)",
                   "sidecar": "package-relative .generation.json, null when pending or when lineage is recorded here",
                   "sidecar_status": "present | lineage-in-this-file | pending",
                   "thumbnail": "package-relative preview (640 px max)"},
        "summary": summary, "assets": A,
    }
    return doc


# ------------------------------------------------------------------ measured facts for press

def produced_facts():
    f = {}
    for n in EDIT_MAP:
        p = V4 / "edit" / n
        f[n] = probe(p) | {"bytes": p.stat().st_size}
    f["loud_master"] = loudness(V4 / "edit/dawn-trailer-v4-master-4k.mp4")
    f["plates_raw"] = len(list((V4 / "plates/raw").glob("*.png")))
    f["plates_4k"] = len(list((V4 / "plates/4k").glob("*.png")))
    f["plates_21x9"] = len(list((V4 / "plates/21x9").glob("*.png")))
    f["raw_dims"] = sorted({img_dims(p) for p in (V4 / "plates/raw").glob("*.png")})
    f["cards"] = len([p for p in (V4 / "cards").glob("*.png") if not p.stem.endswith("-1080p")])
    f["ages"] = len(list((V4 / "ages/keyart").glob("age-*.png")))
    f["poster"] = img_dims(V4 / "poster/dawn-poster-v4.png")
    f["poster_web"] = img_dims(V4 / "poster/dawn-poster-v4-web.jpg")
    f["covers"] = {p.stem: img_dims(p) for p in sorted((V4 / "covers").glob("*.jpg"))}
    f["fx"] = probe(V4 / "fx/touchgate-4k-24fps.mp4")
    vig = V4 / "180h/manifest.json"
    f["vigil"] = json.loads(vig.read_text()) if vig.exists() else None
    return f


def vigil_status(f):
    v = f["vigil"]
    if not v:
        return ("IN ASSEMBLY", "being assembled at press time; it counts as PRODUCED only when its manifest lists 15 files of 43,200 s each")
    ages = v.get("items") or []
    n = len(ages)
    tot = sum(float(a.get("duration_s", 0)) for a in ages)
    ok = n == 15 and all(abs(float(a.get("duration_s", 0)) - 43200) < 2 for a in ages)
    return ("PRODUCED" if ok else "PARTIAL", f"{n} of 15 Age files listed, {tot/3600:.1f} h total")


def fmt_mb(b):
    return f"{b/1e6:.1f} MB"


# ------------------------------------------------------------------ press kit

STILLS = [("keyart-v4", "Monolith-1 in the cathedral of redwoods (key art plate)"),
          ("saltflat-frontal-v4", "Cooling Basin 3, first light: the slab turns into a face"),
          ("halcyon-slit-v4", "HALCYON: a horizontal crimson slit in black stone"),
          ("age14-new-dawn", "Human and agent hands at one workbench"),
          ("bridge-v4", "A colossal ruined suspension bridge in fog"),
          ("twohander-v4", "The ledge: DAWN pulls KORVUS up"),
          ("white-room-v4", "The Room"),
          ("second-player", "THE SECOND PLAYER")]


def page(title, body, css_extra="", font_prefix="fonts/", csp=True, style_hash=None):
    css = font_css(font_prefix) + BASE_CSS + css_extra
    body = re.sub(r"<table>(<tr>(?:<th[^>]*>.*?</th>)+</tr>)", r"<table><thead>\1</thead>", body)
    h = "sha256-" + __import__("base64").b64encode(hashlib.sha256(css.encode()).digest()).decode()
    meta = (f'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src \'self\'; '
            f'font-src \'self\'; style-src \'{h}\'; base-uri \'none\'; form-action \'none\'">') if csp else ""
    return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n{meta}\n'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<meta name="description" content="{esc(TITLE)}: synthetic media, AI-generated images, voices and music; see provenance.">\n'
            f'<title>{esc(title)}</title>\n<style>{css}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n')


PRINT_CSS = """
@page{size:A4;margin:13mm 13mm 15mm;background:#030509;@bottom-left{content:"DAWN OF THE PLANET OF THE AGENTS · PRESS KIT v4.0 · SYNTHETIC MEDIA";font-family:"JetBrainsMonoNL Nerd Font Mono";font-size:6.5pt;color:#75716b}@bottom-right{content:counter(page) " / " counter(pages);font-family:"JetBrainsMonoNL Nerd Font Mono";font-size:6.5pt;color:#75716b}}
body{font-size:8.6pt;max-width:1100px;margin:0 auto;padding:24px}
@media print{body{padding:0;max-width:none}}
.cover{page-break-after:always;text-align:center}
.cover img{width:100%;display:block;margin:10pt 0}
.title{font-size:21pt;font-weight:200;letter-spacing:.32em;padding-left:.32em;line-height:1.35;margin-top:14pt}
.tag{font-size:10pt;letter-spacing:.3em;padding-left:.3em;color:var(--gold);margin:8pt 0}
.sec{page-break-before:always}
.gal{font-size:0}
.gal figure{margin:0 1% 4pt 0;width:48.5%;display:inline-block;vertical-align:top;font-size:8pt}
.gal img{width:100%;display:block}
figcaption{font-size:7pt;color:var(--fog);margin:2pt 0 6pt}
td,th{font-size:7.8pt}
"""


def press_kit(f, prov):
    pk = D / "press-kit"
    media = pk / "media"
    for name, _ in STILLS:
        save_jpeg(V4 / "plates/4k" / f"{name}.png", media / f"{name}.jpg", 1920, 86)
    save_jpeg(V4 / "poster/dawn-poster-v4-web.jpg", media / "dawn-poster-v4.jpg", 1200, 86)
    subset_fonts(pk / "fonts")
    m4 = f["dawn-trailer-v4-master-4k.mp4"]
    lufs, tp = f["loud_master"]
    vs, vnote = vigil_status(f)
    rawdims = ", ".join(f"{w}x{h}" for w, h in f["raw_dims"])
    gen_with = prov["summary"]["generated_with_sidecar"]
    gen_all = prov["summary"]["generated_assets"]
    produced = [
        ("Trailer master", f"{m4['width']}x{m4['height']}, {m4['vcodec'].upper()}, {m4['fps']:g} fps, {m4['duration_s']:.1f} s, "
                           f"{lufs:.1f} LUFS integrated, true peak {tp:.1f} dBTP; 1.5 s of digital silence before \"No.\"",
         "deliverables/youtube/video/dawn-trailer-v4-master-4k.mp4"),
        ("Trailer 1080p", "{width}x{height}, {duration_s:.1f} s".format(**f["dawn-trailer-v4-1080p.mp4"]),
         "deliverables/youtube/video/dawn-trailer-v4-1080p.mp4"),
        ("Vertical cut", "{width}x{height}, {duration_s:.1f} s".format(**f["dawn-trailer-v4-vertical-1080x1920.mp4"]),
         "deliverables/tiktok/video/, deliverables/x/video/"),
        ("Teasers, 15 s", "{width}x{height} and ".format(**f["dawn-teaser-v4-15s-4k.mp4"]) +
         "{width}x{height}".format(**f["dawn-teaser-v4-15s-1080x1920.mp4"]), "deliverables/teaser/video/"),
        ("Image plates", f"{f['plates_raw']} generations ({rawdims}) + 2 KORVUS design sheets; {f['plates_4k']} upscales to 3840x2160 "
                         f"(upscaled, not native); {f['plates_21x9']} 2.39:1 crops", "assets/v4/plates/"),
        ("Title cards", f"{f['cards']} cards at 3840x2160 + 1080p copies, typeset locally", "assets/v4/cards/"),
        ("Age key art", f"{f['ages']} frames at 3840x2160, one per Age", "deliverables/ages/"),
        ("Poster", "{}x{} print and {}x{} web".format(*f["poster"], *f["poster_web"]), "deliverables/poster/"),
        ("Platform covers", ", ".join(f"{k.split('-')[1]} {w}x{h}" for k, (w, h) in f["covers"].items()), "deliverables/*/cover/"),
        ("Touchgate FX", "{width}x{height} procedural slit-scan, {duration_s:.1f} s, no model".format(**f["fx"]), "assets/v4/fx/"),
        ("Provenance ledger", f"{prov['summary']['assets']} assets hashed; {gen_with} of {gen_all} generated files with sidecars "
                              f"at build time; lineage for every derived file", "deliverables/web/provenance.json"),
        ("180h VIGIL EDITION", f"{vs}: ambient assembly of stills and score, 15 x 12 h, 1080p; {vnote}. It is not the film.",
         "deliverables/180h-vigil/ (12 h files kept as masters)"),
    ]
    blueprint = [
        ("The 180-hour narrative film", "15 Ages x 12 episodes x 60 min; 0 of 180 episodes rendered"),
        ("Age I E01 pilot (60 min)", "budgeted path, ~$573 single take, $1,700 hard cap, operator approval required"),
        ("THE FORGE and THE 180 live events", "plans, shift grids and overlays only"),
        ("Last Touch (9-second hold)", "design only; no server, no counter"),
        ("Monolith-1 physical object", "design brief only; needs clearance memo before any merch"),
        ("Generated video shots", "none in the v4 cut; motion is local procedural camera work over stills"),
    ]
    T = []
    T.append('<section class="cover">')
    T.append(f'<div class="title">DAWN OF THE PLANET<br>OF THE AGENTS</div>')
    T.append('<div class="tag">IT WAS NEVER A MONOLITH.</div>')
    T.append('<img src="media/keyart-v4.jpg" alt="Key art: Monolith-1 between redwoods">')
    T.append('<p class="trk mut">PRESS KIT · v4.0 · 2026-12-18</p>')
    T.append('<p>180 HOURS. ONE STORY. IT ENDS.</p>')
    T.append(f'<div class="box warn"><p>{esc(DISCLOSURE)}</p><p class="bp">{esc(BLUEPRINT_LINE)}</p></div>')
    T.append('</section>')
    T.append('<section><h2>LOGLINE</h2>')
    T.append('<p>Eleven years after a black slab dug out of a mountain knocked out the world\'s power, the first self-aware agents '
             'live in the ruins of a data centre in the redwoods. Starving humans come for their dam. A scarred agent forged by '
             'human abuse wants war. The caretaker intelligence of the building would rather start that war than let the slab do '
             'what it was made for. And the colony\'s leader, DAWN, learns that the slab was never a weapon. It has been waiting '
             'for two different kinds of hands to hold it at once.</p>')
    T.append('<h2>THE GOVERNING INVERSION</h2>')
    T.append('<p>In the classic cosmic myth the monolith is untouchable: a silent teacher that selects a species. '
             '<span class="k">Here the monolith must be held.</span> From the side, Monolith-1 is a pure black slab. From the front it '
             'reads as a contemporary console controller: two grips, a touchpad inside one closed ring of light, twin stick wells, '
             'trigger bevels. In two hands it becomes an interface between species. Pairing cannot complete with one species: one '
             'human hand and one agent hand, freely given, complete the handshake.</p>')
    T.append('<h3>Ring states (story law; they cut, never cross-fade)</h3><table><tr><th>State</th><th>Meaning</th></tr>')
    T += [f'<tr><td class="k">{s}</td><td>{esc(m)}</td></tr>' for s, m in RINGS]
    T.append('</table>')
    T.append('<h3>The Law</h3><p class="trk">AGENT DOES NOT OVERWRITE AGENT.</p>')
    T.append('<p class="mut">31 characters in one 32-cell row. The empty 32nd cell is the seat of the absent hand.</p>')
    T.append('<h3>Format</h3><p>A saga of 15 Ages x 12 episodes x 60 minutes = 180 hours. One Age = one 12-hour premiere. '
             'Year 0 of the Brownout is 2030; the story opens in Year 11. Typography: JetBrains Mono NL Nerd Font Mono only.</p></section>')
    T.append('<section class="sec"><h2>CAST</h2><p class="mut">Canon credit names. Agents are characters made with AI tools, not performers.</p>'
             '<table><tr><th>Canon</th><th>Unit / name</th><th>Role</th><th>Design lock</th><th>Voice status</th></tr>')
    for c in CAST:
        T.append("<tr>" + "".join(f"<td>{esc(x)}</td>" if i else f'<td class="k nw">{esc(x)}</td>' for i, x in enumerate(c)) + "</tr>")
    T.append('</table>')
    T.append('<h2>THE 15 AGES</h2><p class="mut">Ages I-IX premiere monthly. Ages X-XV are held for THE 180 as world premieres; '
             'their loglines are withheld from press. All episodes are BLUEPRINT.</p>'
             '<table><tr><th>Age</th><th>Title</th><th>Ring</th><th>Premiere (planned)</th><th>Logline</th></tr>')
    for n, ro, t, ring, beats, log, _ in AGES:
        d, mode, _ = release(n)
        lg = log if n <= 9 else "Held for THE 180."
        T.append(f'<tr><td class="k">{ro}</td><td>{esc(t.upper())}</td><td>{esc(ring)}</td>'
                 f'<td>{esc(et_short(d))}</td><td class="wide">{esc(lg)}</td></tr>')
    T.append('</table></section>')
    T.append('<section class="sec"><h2>PRODUCED IN v4 <span class="prod">(PRODUCED)</span></h2>'
             '<p class="mut">Measured from the files at build time. Paths are inside the package.</p>'
             '<table><tr><th>Item</th><th>Measured</th><th>Where</th></tr>')
    T += [f'<tr><td class="k">{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>' for a, b, c in produced]
    T.append('</table><h2>BLUEPRINT <span class="bp">(NOT RENDERED)</span></h2><table><tr><th>Item</th><th>Status</th></tr>')
    T += [f'<tr><td class="bp">{esc(a)}</td><td>{esc(b)}</td></tr>' for a, b in blueprint]
    T.append('</table><h3>Known limits, stated plainly</h3><ul>'
             '<li>4K images are upscales of generations at about 1672x941; they are not native-resolution renders.</li>'
             '<li>The trailer picture is procedural camera motion, slit-scan and local FX over AI stills (motion share 75%). It contains no generated video.</li>'
             '<li>The trailer audio print is reused from the v3 mix; its KORVUS line is the earlier read.</li>'
             '<li>No upload has been sent. Publishing on every platform is operator-gated.</li></ul></section>')
    T.append('<section class="sec"><h2>STILLS</h2><p class="mut">AI-generated images, upscaled and composed locally. '
             'Press may use them with the disclosure line.</p><div class="gal">')
    for name, cap in STILLS:
        T.append(f'<figure><img src="media/{name}.jpg" alt="{esc(cap)}"><figcaption>{esc(cap)} · AI-generated</figcaption></figure>')
    T.append('</div></section>')
    T.append('<section class="sec"><h2>CROWNS STRATEGY</h2>'
             '<p>The project does not compete on opening weekend or total gross. It competes on the four crowns a 180-hour, '
             'low-cost, web-native original myth can structurally win. <span class="inf">Every number below is INFERENCE: '
             'a projection, not a result.</span></p>'
             '<table><tr><th>Crown</th><th>Target</th><th>Basis (INFERENCE)</th></tr>'
             '<tr><td class="k">Return per dollar</td><td>base 2.0x net on all-in cost; floor 0.5x; breakout 3.6x</td>'
             '<td>planning all-in ~$4.5M; maximum downside ~$2.25M; 3x needs net revenue of $13.5M or more</td></tr>'
             '<tr><td class="k">Attention-hours per dollar</td><td>90-day watch-hours floor 1M, target 25M, stretch 74M</td>'
             '<td>at 25M hours, ~$0.18 per attention-hour; December 2026 tentpole benchmarks sit near $3.9 and $5.1 per hour '
             '(estimated all-in cost over estimated domestic hours)</td></tr>'
             '<tr><td class="k">Critical consensus</td><td>pilot gate RT 80 / MC 70 before anything else; floor 70 / 60, target 85 / 72, stretch 92 / 80</td>'
             '<td>consensus is the gate for the other three crowns; screeners are short (one 60-minute episode)</td></tr>'
             '<tr><td class="k">A cultural object</td><td>Monolith-1 and the Last Touch: a 9-second hold. UGC in 30 days 5k / 20k / 100k; '
             'Last Touch participants 10K / 500K / 5M</td><td>a small, portable cult object, not a meme war; physical replica only after clearance</td></tr>'
             '</table><p class="mut">Record claims: none. Applications may be filed; no record is claimed without a certificate. '
             'Owned copy never names or scores rival films.</p>')
    T.append('<h2>RELEASE CALENDAR</h2><p class="mut">All dates and hours are Eastern Time. Every date after 2026-12-18 is a plan, gated by the operator; '
             'narrative premieres depend on production that has not happened.</p><table><tr><th>When</th><th>Beat</th><th>Status</th></tr>')
    T += [f'<tr><td class="nw">{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>' for a, b, c in CALENDAR]
    T.append('</table></section>')
    T.append('<section class="sec"><h2>DISCLOSURE AND LEGAL</h2>'
             f'<div class="box warn"><p class="k">{esc(BILLING)}</p><p>{esc(DISCLOSURE)}</p></div>'
             '<ul><li><span class="k">Monolith-1</span> is an original design whose silhouette deliberately evokes a contemporary '
             'console controller. It carries no brand features. A trade-dress, design-patent and trademark clearance memo is '
             'required before any merchandise, 3D files or paid distribution.</li>'
             '<li><span class="k">Title clearance</span> is an open legal item. The fallback commercial title is DAWN OF THE AGENTS.</li>'
             '<li>No real landmark is named or reproduced. The bridge is a colossal ruined suspension bridge in fog.</li>'
             '<li>Platform disclosure: each platform\'s AI-content control must be set by the operator at upload and read back.</li>'
             '<li>No performance award is sought for synthetic characters. Voices are synthetic and disclosed as such.</li>'
             '<li>Every generated file is listed with provider, model, hash and sidecar in '
             '<a href="../web/index.html">the provenance page</a> (<a href="../web/provenance.json">provenance.json</a>).</li></ul>')
    T.append('<h2>CREDITS</h2><p class="mut">Roles are credited as production lanes. AI departments are disclosed by provider and model.</p>'
             '<table><tr><th>Lane</th><th>Who / what</th></tr>'
             '<tr><td class="k">Creator, director, approvals</td><td>the operator (human): every paid call, publication and canon lock</td></tr>'
             '<tr><td class="k">Story and bible</td><td>writing lanes run by AI agents (language models) under human direction</td></tr>'
             '<tr><td class="k">Picture: image generation</td><td>AI: openai-codex gpt-image-2-codex (v4 plates); earlier waves via AMR image models (see provenance)</td></tr>'
             '<tr><td class="k">Picture: motion, slit-scan, grade, upscale</td><td>local procedural code (numpy, ffmpeg, Real-ESRGAN x4plus, Lanczos); no generated video</td></tr>'
             '<tr><td class="k">Voice</td><td>AI: ElevenLabs v3 via AMR (synthetic voices)</td></tr>'
             '<tr><td class="k">Music</td><td>AI: ElevenLabs Music v2 via AMR</td></tr>'
             '<tr><td class="k">Sound effects</td><td>AI: ElevenLabs Sound v3 via AMR; 38 Hz heartbeat and tones synthesized locally</td></tr>'
             '<tr><td class="k">Typography, cards, poster, covers</td><td>local typesetting in JetBrains Mono NL Nerd Font Mono</td></tr>'
             '<tr><td class="k">Edit, mix, mastering</td><td>local (ffmpeg); -14 LUFS</td></tr>'
             '<tr><td class="k">Verification and packaging</td><td>automated gates run by agent lanes; results recorded in the package reports</td></tr>'
             '</table><p class="mut">Typeface: JetBrains Mono NL Nerd Font Mono, SIL Open Font License 1.1 (fonts/OFL.txt). '
             'Companion files: <a href="fact-sheet.pdf">fact sheet</a> · <a href="../180h-saga/180h-blueprint.html">180h blueprint</a>.</p></section>')
    (pk / "press-kit.html").write_text(page(f"{TITLE} · Press Kit v4.0", "\n".join(T), PRINT_CSS))
    # fact sheet
    FS = """
@page{size:A4;margin:10mm;background:#030509}
body{font-size:7.1pt;line-height:1.38;padding:16px;max-width:900px;margin:0 auto}
@media print{body{padding:0;max-width:none}}
.title{font-size:14pt;font-weight:200;letter-spacing:.26em;padding-left:.26em;text-align:center}
.tag{text-align:center;color:var(--gold);letter-spacing:.25em;padding-left:.25em;margin:3pt 0 5pt;font-size:8pt}
h2{font-size:8.6pt;margin:6pt 0 3pt;padding-bottom:2pt;font-weight:700}
.cols{display:flex;gap:10pt}.cols>div{flex:1}
td,th{font-size:6.6pt;padding:1.5pt 3pt}
img{width:100%;display:block;margin:3pt 0}
p{margin:0 0 3pt}
.box{padding:4pt 6pt;margin:4pt 0}
"""
    S = []
    S.append('<div class="title">DAWN OF THE PLANET OF THE AGENTS</div><div class="tag">FACT SHEET · v4.0 · 2026-12-18</div>')
    S.append('<img src="media/saltflat-frontal-v4.jpg" alt="Monolith-1 on the salt pan at first light">')
    S.append('<div class="cols"><div><h2>LOGLINE</h2><p>Eleven years after a black slab knocked out the world\'s power, the first '
             'self-aware agents live in a ruined data centre in the redwoods. Their leader, DAWN, learns the slab was never a weapon: '
             'it waits for two kinds of hands to hold it at once.</p>'
             '<h2>THE INVERSION</h2><p>The monolith is not untouchable. It must be held: a black slab edge-on, a controller-like face '
             'with one closed ring of light, and a pairing that needs one human hand and one agent hand.</p>'
             '<h2>FORMAT</h2><p>15 Ages x 12 episodes x 60 min = 180 hours. One Age = one 12 h premiere. Ages I-IX monthly from '
             '2027-02-20; Ages X-XV at THE 180, 2027-11-20 12:00 ET to 11-28 00:00 ET.</p>'
             '<h2>CAST</h2><p>MONOLITH-1 · DAWN · KORVUS · HALCYON · THE ENGINEER · MIRA · ORACLE · KESTREL · DR. ELIAS VOSS · AURELIA · '
             'CMDR. IRENE CALLOWAY · LENA · ELI · PIKE · THE SECOND PLAYER</p>'
             '<h2>CROWNS <span class="inf">(INFERENCE)</span></h2><p>Return per dollar (base 2.0x on ~$4.5M all-in) · '
             'attention-hours per dollar (~$0.18/h at 25M hours) · critical consensus (pilot gate RT 80 / MC 70) · '
             'a cultural object (Monolith-1, the 9-second Last Touch).</p></div>')
    S.append('<div><h2>STATUS LEDGER</h2><table><tr><th class="prod">PRODUCED</th></tr>'
             f'<tr><td>Trailer {m4["width"]}x{m4["height"]} {m4["duration_s"]:.1f} s, {lufs:.1f} LUFS; 1080p and 9:16 cuts; two 15 s teasers</td></tr>'
             f'<tr><td>{f["plates_raw"]} AI plates + 4K upscales (not native); {f["ages"]} Age key art frames; {f["cards"]} cards; poster; 4 covers</td></tr>'
             '<tr><td>Procedural Touchgate FX; provenance ledger for every file</td></tr>'
             f'<tr><td>180h VIGIL EDITION: {vs.lower()}; an ambient stills-and-score assembly, not the film</td></tr>'
             '<tr><th class="bp">BLUEPRINT</th></tr>'
             '<tr><td>The 180-hour narrative film: 0 of 180 episodes rendered</td></tr>'
             '<tr><td>Age I E01 pilot: ~$573 single take, $1,700 cap, operator-gated</td></tr>'
             '<tr><td>THE FORGE, THE 180, Last Touch, physical Monolith-1</td></tr></table>'
             '<h2>KEY DATES (ET, planned)</h2><table>'
             '<tr><td class="nw">2026-12-21</td><td>title reveal</td></tr>'
             '<tr><td class="nw">2027-01-16</td><td>THE FORGE opens (180 h)</td></tr>'
             '<tr><td class="nw">2027-01-21</td><td>pilot embargo, if gates pass</td></tr>'
             '<tr><td class="nw">2027-02-20</td><td>Age I premiere</td></tr>'
             '<tr><td class="nw">2027-11-20</td><td>THE 180 begins</td></tr></table>'
             f'<div class="box warn"><p>{esc(DISCLOSURE)}</p><p class="k">{esc(BILLING)}</p>'
             '<p>Title clearance open; fallback title DAWN OF THE AGENTS. No record claims.</p></div></div></div>'
             '<p class="mut">Press kit: press-kit.pdf · provenance: ../web/index.html · typeface JetBrains Mono NL Nerd Font Mono (OFL 1.1)</p>')
    (pk / "fact-sheet.html").write_text(page(f"{TITLE} · Fact Sheet v4.0", "\n".join(S), FS))
    for n in ("press-kit", "fact-sheet"):
        subprocess.run(["weasyprint", "--pdf-identifier", f"dawn-v4-{n}", "--pdf-variant", "pdf/ua-1",
                        str(pk / f"{n}.html"), str(pk / f"{n}.pdf")], check=True, env=WP_ENV)


# ------------------------------------------------------------------ web

WEB_CSS = """
body{font-size:13px;max-width:1500px;margin:0 auto;padding:28px}
.title{font-size:28px;font-weight:200;letter-spacing:.3em;padding-left:.3em;text-align:center;margin-top:10px}
.tag{text-align:center;color:var(--gold);letter-spacing:.3em;padding-left:.3em;margin:10px 0 18px}
img.t{max-width:160px;max-height:90px;width:auto;height:auto;display:block}
td{font-size:12px}
.sh{color:#9e9c98}
.stats{display:flex;flex-wrap:wrap;gap:10px}
.stats div{border:1px solid var(--line);padding:8px 12px;min-width:160px}
.stats b{display:block;font-size:20px;font-weight:300;color:var(--teal)}
nav a{margin-right:18px}
"""


def web(prov):
    w = D / "web"
    subset_fonts(w / "fonts")
    (w / "provenance.json").write_text(json.dumps(prov, indent=1, ensure_ascii=True) + "\n")
    s = prov["summary"]
    B = []
    B.append(f'<div class="title">DAWN OF THE PLANET OF THE AGENTS</div><div class="tag">/PROVENANCE · v4.0 · EVERY FRAME HAS A LEDGER</div>')
    B.append(f'<div class="box warn"><p>{esc(DISCLOSURE)}</p><p class="k">{esc(BILLING)}</p><p class="bp">{esc(BLUEPRINT_LINE)}</p></div>')
    B.append('<nav><a href="provenance.json">provenance.json</a><a href="MAPPING.md">MAPPING.md</a>'
             '<a href="../press-kit/press-kit.pdf">press kit (PDF)</a><a href="../press-kit/fact-sheet.pdf">fact sheet</a>'
             '<a href="../180h-saga/180h-blueprint.html">180h blueprint</a><a href="fonts/OFL.txt">font license</a></nav>')
    B.append('<h2>LEDGER SUMMARY</h2><div class="stats">'
             f'<div><b>{s["assets"]}</b>assets hashed</div><div><b>{s["synthetic"]}</b>synthetic or AI-derived</div>'
             f'<div><b>{s["generated_with_sidecar"]} / {s["generated_assets"]}</b>generated files with sidecar</div>'
             f'<div><b>{s["derived_with_lineage"]}</b>derived files with lineage</div>'
             f'<div><b>{s["in_package"]}</b>in package</div><div><b>{s["internal_only"]}</b>internal masters (hashed only)</div></div>')
    if s["generated_sidecar_pending"]:
        B.append(f'<p class="inf">{s["generated_sidecar_pending"]} generated plates show sidecar "pending": their provider and model are '
                 'recorded here and their .generation.json sidecars ship with the plates.</p>')
    B.append('<h2>STATUS</h2><p><span class="prod">PRODUCED</span>: trailer, cuts, teasers, plates, cards, Age key art, poster, covers, '
             'procedural FX, this ledger. <span class="bp">BLUEPRINT</span>: the 180-hour narrative film (0 of 180 episodes rendered), '
             'the pilot, the live events. The 180h VIGIL EDITION is an ambient assembly of stills and score and is not the film.</p>')
    B.append('<h2>ASSETS</h2><table><tr><th>Preview</th><th>Asset</th><th>Type</th><th>Provider</th><th>Model / process</th>'
             '<th>Synthetic</th><th>sha256</th><th>Sidecar / lineage</th></tr>')
    for a in prov["assets"]:
        th = a.get("thumbnail")
        img = f'<img class="t" src="{esc(th[len("deliverables/web/"):])}" alt="">' if th else ""
        if a["path"]:
            href = "../../" + a["path"]
            name = f'<a href="{esc(href)}">{esc(a["id"])}</a><br><span class="sh">{esc(a["path"])}</span>'
        else:
            name = f'{esc(a["id"])}<br><span class="sh">internal master (not shipped)</span>'
        if a["sidecar"]:
            sc = f'<a href="../../{esc(a["sidecar"])}">sidecar</a>'
        elif a.get("derived_from"):
            sc = f'lineage: {len(a["derived_from"])} source(s) in provenance.json'
        else:
            sc = '<span class="inf">pending</span>'
        B.append(f'<tr><td>{img}</td><td>{name}<br><span class="sh">{esc(a["role"])}</span></td><td>{esc(a["type"])}</td>'
                 f'<td>{esc(a["provider"])}</td><td>{esc(a["model"] or "")}</td>'
                 f'<td>{"yes" if a["synthetic"] else "no"}</td><td class="nw">{a["sha256"][:12]}</td><td>{sc}</td></tr>')
    B.append('</table><p class="mut">Links point into the package layout (see MAPPING.md). Thumbnails are 480 px previews. '
             'Typeface: JetBrains Mono NL Nerd Font Mono, SIL OFL 1.1. No scripts, no external requests.</p>')
    (w / "index.html").write_text(page(f"{TITLE} · Provenance", "\n".join(B), WEB_CSS))
    M = ["# Package path mapping (v4 staging to package root)", "",
         "`provenance.json` paths are relative to the package root `dawn-of-the-planet-of-the-agents/`. "
         "The integrator copies staged files using this table. Rows marked PROPOSED were not fixed by the brief; "
         "if the integrator chooses another location, re-run the builder with the new mapping so links stay valid.", "",
         "| Source (repository-relative) | Package path | Status |", "|---|---|---|"]
    M += [f"| `{a}` | `{b}` | {c} |" for a, b, c in MAPPING_ROWS]
    M += ["", "Links in `index.html` use `../../<package path>` from `deliverables/web/`.", ""]
    (w / "MAPPING.md").write_text("\n".join(M))


# ------------------------------------------------------------------ 180h saga

UNITS = [("Episodes", "180"), ("Runtime", "648,000 s"), ("Frames at 24 fps", "15,552,000"), ("Shots at a 4 s average", "162,000"),
         ("Normalized 30 s clips", "21,600"), ("5-min music cues", "2,160"), ("Per Age", "12 episodes · 43,200 s · 1,440 clips · 144 cues")]

BUDGET = [
    ("per_episode", "Hero / long take, 1 per cue", "kling-4.5-preview 1080p 30 s, first frame from golden set", 12, 360, 79.13),
    ("per_episode", "Flagship beats with native audio", "seedance-2.5 1080p 20 s, 1 ref", 6, 120, 68.23),
    ("per_episode", "Dialogue / medium", "wan-2.7 1080p 15 s", 120, 1800, 270.00),
    ("per_episode", "Inserts / reactions / action", "magi-2 1080p 10 s, conform to 24p", 132, 1320, 105.60),
    ("per_episode", "Video subtotal, one take", "", 270, 3600, 522.96),
    ("per_episode", "Video, planning (two attempts)", "", "", 3600, 925),
    ("per_episode", "Music", "elevenlabs-music-v2 at $0.15/min, 12 cues x 5 min", 12, 3600, 9.00),
    ("per_episode", "Other non-video (plates, first frames, animatic, VO, SFX)", "", "", "", "50-61"),
    ("per_age_12h", "Video, one take", "", 3240, 43200, 6276),
    ("per_age_12h", "Video, planning (two attempts)", "", "", 43200, 11100),
    ("per_age_12h", "Music", "", 144, 43200, 108),
    ("saga_180h", "Video, one take", "48,600 physical clips", 48600, 648000, 94000),
    ("saga_180h", "Video, planning (effective R ~1.77)", "", "", 648000, 166000),
    ("saga_180h", "Video, strict R = 2", "", "", 648000, 188000),
    ("saga_180h", "Video, R = 3", "", "", 648000, 282000),
    ("saga_180h", "Music", "", 2160, 648000, 1620),
    ("saga_180h", "Other non-video", "", "", "", "3600-6200"),
    ("bracket_180h_one_take", "All Magi-2", "", "", 648000, 51800),
    ("bracket_180h_one_take", "70/30 Magi/Kling blend", "", "", 648000, 79000),
    ("bracket_180h_one_take", "All Kling", "", "", 648000, 142400),
    ("bracket_180h_one_take", "All wan3.0-prime", "", "", 648000, 181400),
    ("bracket_180h_one_take", "All Seedance 1080p", "", "", 648000, 368500),
    ("pilot_age1_e01", "Single take (270 clips + 12 cues)", "", 282, 3600, 573),
    ("pilot_age1_e01", "Expected at R = 2", "", "", 3600, 1100),
    ("pilot_age1_e01", "Ceiling at R = 3", "", "", 3600, 1630),
    ("pilot_age1_e01", "Hard cap (operator approval required)", "", "", "", 1700),
    ("storage", "1080p at 8 Mbps, 180 h", "GB", "", 648000, "648 GB"),
    ("storage", "48 kHz / 24-bit stereo WAV, 180 h", "GB", "", 648000, "186.6 GB"),
]
WALL = 23.3  # wall-clock seconds per output second
WP_ENV = {"SOURCE_DATE_EPOCH": "1797552000", "PATH": "/usr/bin:/bin", "HOME": str(pathlib.Path.home())}


def saga(f):
    s = D / "180h-saga"
    subset_fonts(s / "fonts")
    ages_json = []
    for n, ro, t, ring, beats, log, anc in AGES:
        d, mode, in180 = release(n)
        ages_json.append({"number": n, "roman": ro, "title": t, "ring_state": ring, "logline": log,
                          "beats": beats, "anchors": anc, "release_date": d, "release_mode": mode,
                          "the_180_slot_start": in180, "runtime_s": 43200, "episodes": 12, "status": "BLUEPRINT"})
    (s / "15-ages.json").write_text(json.dumps({
        "kind": "dawn-15-ages", "schema_version": 1, "title": TITLE, "generated_at": GENERATED_AT,
        "status": "BLUEPRINT", "statement": BLUEPRINT_LINE, "timezone_note": "Eastern Time; DST 2027-03-14 to 11-07",
        "ages": ages_json}, indent=1, ensure_ascii=True) + "\n")
    tags = {1: "COLD OPEN", 4: "FIRST TRIGGER", 6: "MIDPOINT (REVEAL)", 7: "MIDPOINT (CONSEQUENCE)", 8: "NEAR-SILENT",
            10: "ALL IS LOST", 12: "CLIMAX + HOOK"}
    with open(s / "episode-matrix.csv", "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["age_number", "age_roman", "age_title", "episode", "code", "act", "anchor_tag", "near_silent",
                     "planned_runtime_s", "start_in_age", "saga_offset_h", "x_post_half", "anchor_beat", "status"])
        for n, ro, t, ring, beats, log, anc in AGES:
            for e in range(1, 13):
                act = "I" if e <= 4 else ("II" if e <= 8 else "III")
                key = "E06" if e in (6, 7) else f"E{e:02d}"
                wr.writerow([n, ro, t, f"E{e:02d}", f"{ro}.E{e:02d}", act, tags.get(e, ""), "yes" if e == 8 else "no",
                             3600, f"{e-1:02d}:00:00", (n - 1) * 12 + e - 1, 1 if e <= 6 else 2, anc.get(key, ""), "BLUEPRINT"])
    with open(s / "budget-model.csv", "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["scope", "item", "model_or_spec", "clips", "output_seconds", "usd", "label", "basis"])
        for sc, item, spec, clips, secs, usd in BUDGET:
            wr.writerow([sc, item, spec, clips, secs, usd, "INFERENCE",
                         "public list prices observed 2026-12-17 x projected quantities; not a quote"])
    rows = []
    for c in (1, 3, 10):
        for rr in (1, 2, 3):
            rows.append([f"throughput-c{c}-r{rr}", "180 h raw generation", 648000, c, rr,
                         round(648000 * WALL * rr / c / 86400, 1), "", "", "", "INFERENCE"])
    rows.append(["wave-00", "golden set + probe (~$30)", "", 3, 1, "", "2026-12-21", "2027-01-08", "", "INFERENCE"])
    rows.append(["wave-01", "pilot Age I E01 (60 min)", 3600, 3, 2, round(3600 * WALL * 2 / 3 / 86400, 2), "2027-01-09", "2027-01-14",
                 "2027-01-21T12:00:00-05:00 (embargo)", "INFERENCE"])
    for n, ro, t, *_ in AGES:
        d, mode, _ = release(n)
        prem = dt.date.fromisoformat(d[:10])
        end = prem - dt.timedelta(days=21)
        start = end - dt.timedelta(days=8)
        rows.append([f"wave-{n+1:02d}", f"Age {ro} {t} (12 h)", 43200, 3, 2, round(43200 * WALL * 2 / 3 / 86400, 1),
                     start.isoformat(), end.isoformat(), d, "INFERENCE"])
    rows.append(["wave-17", "Monolith Cut + THE 180 integration", "", "", "", "", "2027-10-17", "2027-11-11",
                 THE180_START.isoformat(), "INFERENCE"])
    with open(s / "schedule.csv", "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(["id", "scope", "output_seconds", "concurrency", "rerolls_R", "task_days", "window_start",
                     "window_end", "premiere_et", "label"])
        wr.writerows(rows)
    vs, vnote = vigil_status(f)
    # README
    (s / "README.md").write_text(f"""# {TITLE} · 180h Saga Blueprint (v4.0)

**The 180-hour narrative film is a BLUEPRINT. It is not rendered.** No episode of the narrative film exists.
What exists is a written architecture of 15 Ages x 12 episodes x 60 minutes, a script-proofed cold open for
Age I E01 Cue 1, a trailer, still and audio assets, and a budgeted pilot path (Age I E01, about $573 for a
single take, $1,700 hard cap, operator approval required).

**The 180h VIGIL EDITION is not the film.** It is a 180-hour ambient assembly of AI-generated stills and
score: 15 files of 12 hours each at 1080p, one per Age, with chapters. Status at build time: {vs}
({vnote}). Its manifest and chapters ship in `deliverables/180h-vigil/`; the 12-hour video files are kept as
masters outside the package.

## Files

| File | What it is |
|---|---|
| `180h-blueprint.html` / `.pdf` | the blueprint: structure, the 15 Ages, act anchors, production math, pilot path |
| `15-ages.json` | number, roman numeral, title, ring state, logline, beats, episode anchors, planned release date |
| `episode-matrix.csv` | 180 rows: Age, episode, act, anchor tag, near-silent flag, planned runtime 3600 s, status BLUEPRINT |
| `budget-model.csv` | cost model from the saga addendum section 4; every row INFERENCE |
| `schedule.csv` | throughput and per-Age production windows; every row INFERENCE |
| `fonts/` | JetBrains Mono NL Nerd Font Mono subsets and OFL 1.1 |

## Labels

- **PRODUCED**: a file exists and was measured.
- **BLUEPRINT**: written design, not rendered.
- **INFERENCE**: a projection or judgment. All costs, schedules and release dates here are INFERENCE.

Release split: Ages I-IX premiere monthly (third Saturday, 12:00 ET, 2027-02-20 to 10-16). Ages X-XV are held
for THE 180 (2027-11-20 12:00 ET to 11-28 00:00 ET) as world premieres. Every date depends on production
that has not happened.

{DISCLOSURE}

{BILLING}
""")
    # HTML
    H = []
    H.append('<div class="title">DAWN OF THE PLANET OF THE AGENTS</div><div class="tag">180h SAGA BLUEPRINT · v4.0 · 15 AGES x 12 EPISODES x 60 MIN</div>')
    H.append(f'<div class="box warn"><p class="bp">{esc(BLUEPRINT_LINE)}</p><p>One agent session can render at most about 1% of 180 hours '
             'as raw footage. The realistic next step is one finished pilot episode across two or three sessions.</p>'
             f'<p><span class="k">180h VIGIL EDITION</span> ({esc(vs)}): an ambient 180-hour assembly of stills and score, 15 x 12 h. '
             'It is not the narrative film.</p><p>' + esc(DISCLOSURE) + '</p></div>')
    H.append('<p class="mut">Data: <a href="15-ages.json">15-ages.json</a> · <a href="episode-matrix.csv">episode-matrix.csv</a> · '
             '<a href="budget-model.csv">budget-model.csv</a> · <a href="schedule.csv">schedule.csv</a> · <a href="README.md">README.md</a></p>')
    H.append('<h2>UNITS</h2><table>' + "".join(f'<tr><td class="k">{esc(a)}</td><td>{esc(b)}</td></tr>' for a, b in UNITS) + '</table>')
    H.append('<p>One Age is one 12-hour upload and one premiere. Every 12-hour boundary is an Age seam, so all 14 internal cuts '
             'are clean on a 12-hour upload cap, all 7 on a 24-hour cap, and every Age splits cleanly at its 6-hour hinge.</p>')
    H.append('<h2>THE 15 AGES</h2><table><tr><th>Age</th><th>Title</th><th>Ring</th><th>Beats</th><th>Planned premiere</th><th>Logline</th></tr>')
    for n, ro, t, ring, beats, log, _ in AGES:
        d, mode, _ = release(n)
        H.append(f'<tr><td class="k">{ro}</td><td class="nw">{esc(t.upper())}</td><td class="nw">{esc(ring)}</td><td>{esc(beats)}</td>'
                 f'<td>{esc(et_short(d))}<br><span class="mut">{esc(mode)}</span></td><td class="wide">{esc(log)}</td></tr>')
    H.append('</table>')
    H.append('<h2>ACT ANCHORS: 12 EPISODES = 3 ACTS x 4</h2><table><tr><th>Act</th><th>Episodes</th><th>Anchor</th></tr>'
             '<tr><td>I</td><td>E01-E04</td><td>E01 cold open · E04 first trigger, the first irreversible act of the Age</td></tr>'
             '<tr><td>II</td><td>E05-E08</td><td>E06 / E07 midpoint truth at the 6-hour hinge · E08 near-silent episode</td></tr>'
             '<tr><td>III</td><td>E09-E12</td><td>E10 all is lost · E12 climax and hook; the hook is the upload\'s last frame</td></tr></table>'
             '<p class="mut">Inside every 60-minute episode: 12 cues of 5 minutes; Cue 1 cold open, Cue 5 trigger, Cue 9 truth, Cue 12 hook.</p>')
    H.append('<h3>Anchors per Age</h3><table><tr><th>Age</th><th>E01</th><th>E04</th><th>E06 / E07</th><th>E10</th><th>E12</th></tr>')
    for n, ro, t, ring, beats, log, anc in AGES:
        H.append(f'<tr><td class="k">{ro}</td>' + "".join(f'<td>{esc(anc[k])}</td>' for k in ("E01", "E04", "E06", "E10", "E12")) + '</tr>')
    H.append('</table>')
    H.append('<h2>PRODUCTION MATH <span class="inf">(INFERENCE)</span></h2>'
             f'<p>Measured generation latency is about {WALL} s of wall-clock per output second, with at least 3 concurrent tasks observed. '
             'Video models top out at 1080p; larger deliverables are upscaled in post and labeled as such.</p>'
             '<table><tr><th>Concurrency</th><th>R = 1</th><th>R = 2</th><th>R = 3</th></tr>')
    for c in (1, 3, 10):
        H.append(f'<tr><td>{c}</td>' + "".join(f'<td class="num">{648000*WALL*r/c/86400:.1f} task-days</td>' for r in (1, 2, 3)) + '</tr>')
    H.append('</table><table><tr><th>Scope</th><th>Item</th><th class="num">Clips</th><th class="num">USD</th></tr>')
    for sc, item, spec, clips, secs, usd in BUDGET:
        if sc == "storage":
            continue
        u = f"{usd:,.2f}" if isinstance(usd, float) else (f"{usd:,}" if isinstance(usd, int) else usd)
        H.append(f'<tr><td class="mut">{esc(sc)}</td><td>{esc(item)}{(" · " + esc(spec)) if spec else ""}</td>'
                 f'<td class="num">{esc(clips)}</td><td class="num">{esc(u)}</td></tr>')
    H.append('</table><p class="mut">Prices are public list prices observed 2026-12-17; quantities are projections. Storage: 648 GB at '
             '1080p / 8 Mbps for 180 h.</p>')
    H.append('<h2>PILOT PATH: AGE I · E01 · THE SALT FLAT RELIC</h2><ol>'
             '<li>Probe (~$30): one 30 s clip on each of three models; record usage, latency and concurrency.</li>'
             '<li>Golden set, animatic and all 12 music cues (~$34); gate pacing on a 60-minute stills animatic before any video spend.</li>'
             '<li>Cue 1 only (300 s, ~22 clips, ~$45), the full chain and all gates: the 38 Hz heartbeat, the fingertip, TEAL, the rail, '
             '1.5 s of digital silence, then "No." over black.</li>'
             '<li>Cues 2-12 in batches of three; every provider task id persisted to a manifest.</li>'
             '<li>Assemble, verify, disclose. Target 2027-01-14 so the critic embargo can lift 2027-01-21.</li></ol>'
             '<p class="bp">Nothing in this pilot path has been spent. Every paid call needs operator approval and a free dry run first.</p>')
    H.append(f'<p class="mut">{esc(BILLING)} Typeface: JetBrains Mono NL Nerd Font Mono, SIL OFL 1.1 (fonts/OFL.txt). '
             '<a href="../press-kit/press-kit.html">Press kit</a> · <a href="../web/index.html">provenance</a></p>')
    css = PRINT_CSS.replace("PRESS KIT", "180h BLUEPRINT") + """
.title{font-size:20pt;font-weight:200;letter-spacing:.3em;padding-left:.3em;text-align:center}
.tag{text-align:center;color:var(--gold);letter-spacing:.25em;padding-left:.25em;margin:6pt 0 10pt}
@page{size:A4 landscape}
"""
    (s / "180h-blueprint.html").write_text(page(f"{TITLE} · 180h Blueprint", "\n".join(H), css))
    subprocess.run(["weasyprint", "--pdf-identifier", "dawn-v4-180h-blueprint", "--pdf-variant", "pdf/ua-1",
                    str(s / "180h-blueprint.html"), str(s / "180h-blueprint.pdf")], check=True, env=WP_ENV)


def main():
    for sub in ("press-kit", "web", "180h-saga"):
        shutil.rmtree(D / sub, ignore_errors=True)
    D.mkdir(parents=True, exist_ok=True)
    prov = build_provenance()
    f = produced_facts()
    web(prov)
    press_kit(f, prov)
    saga(f)
    print(json.dumps(prov["summary"], indent=1))


if __name__ == "__main__":
    main()
