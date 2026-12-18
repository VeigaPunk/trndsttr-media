# ART DIRECTION LEAD: DAWN OF THE PLANET OF THE AGENTS
Lane: w2-art · 2026-12-17 · visual system, still critique, poster/cover compositing, prompt pack
Evidence tags: **MEASURED** means I ran it and the output is quoted below. **SOURCE** means file:line. **INFERENCE** means a design judgement. No paid generation calls were made and no repository files were edited. All renders went to `/fast/scratch/dawn/tmp/`.

---

## 0. Status: what was produced and what is still a blueprint

| Item | Status | Evidence |
|---|---|---|
| 16:9 YouTube cover template `dawn-monolith-cover.html` (media-compose contract) | **PRODUCED + RENDERED** | `media compose cover … --platform youtube` exit 0. Output 3840×2160, `synthetic:true` inherited from the key-art sidecar. PNG 12.96 MB, JPEG 641,018 B (under the 2 MiB Movies-category cap and the 50 MiB API cap). |
| 2:3 one-sheet `dawn-poster-2x3.html` on `poster-bg-8k.jpg` | **PRODUCED + RENDERED** | Headless Chromium wrote `74069423 bytes` to `poster-final.png`. PIL confirms `(6656, 9984) RGB`. |
| Vimeo 1920×1080 cover from the same template | RENDERED | exit 0, `(1920, 1080)` |
| Text contrast on the real pixels | **MEASURED** | §3.4: every text band passes WCAG AA against the 95th-percentile background luminance |
| Second-iteration stills (6 fixes + 6 new key moments) | BLUEPRINT (prompts only, no spend) | §1, §4 |
| Proofs | `/fast/scratch/dawn/tmp/art-cover-youtube-3840.{png,jpg}`, `art-cover-proof-1600.jpg`, `cover-thumb-360.png`, `poster-final.png` (8K), `poster-final-proof-1024.jpg`, `cover-vimeo.png` | |

---

## 1. Critique of the generated stills, with fixes for iteration 2

General finding from the provenance check (**MEASURED**, `jq` over the `*.generation.json` sidecars): the prompts for `keyart-01-4k.png` (gpt-image-2.6-sunburst) and `poster-bg-8k.jpg` (nano-banana-3, 2:3@8K) contain the brand word "DualSense". This conflicts with recon 30 §0.4, which bans brand words from prompts. The models responded by drifting toward literal trade dress. **Rule for iteration 2: describe the shape and never name the brand.** All prompts below follow it.

### 1.1 `keyart-01-4k.png` (4K 16:9, redwood/data-center gate). Grade: **A−. Hero candidate; ship it as the cover background.**
- **Works**
  - The controller stands on its grips like an arch, so the monolith reads as a **gateway**. This is the strongest idea in the set.
  - Obsidian with conchoidal facets reads as volcanic glass, not plastic.
  - The teal light bar wraps the left, right and bottom edges of the touchpad, which is the correct signature.
  - The touchpad works as a black mirror, reflecting the canopy. That is the 2001 "slab you can't see into".
  - One-point perspective, the sun on the axis, the lone figure on the axis, and the wet floor reflection: this is exact Kubrick grammar.
  - The rack-room teal in the side bays ties the shot to the agent palette.
  - No logos or glyphs are visible at the 1568 px review scale. Do a 1:1 crop pass before commercial use.
- **Fix**
  1. **The face-button cluster and d-pad are too literal.** The four round buttons plus the d-pad are the most protectable part of the trade dress. Re-render or inpaint them as *flush, unmarked, sealed obsidian inlays in low relief* (or delete them; see the CLEARED variant in §2.6).
  2. **Grips touch the ground at the same height as the figure's feet,** so there is no plinth and the scale is ambiguous. Sink the grip tips about 1 m into the water and add a faint concentric ripple at each.
  3. **The figure is a hooded robe with teal eyes and reads as a Jawa.** Replace it with DAWN's silhouette (§1.3 spec): long arms, knuckle-forward stance, no cloak.
  4. **The top-centre sun is a hot spot.** Measured: only 0.020% of pixels are at or above 250 on all channels, so clipping is not a technical problem. It is still the brightest value in the frame and pulls the eye up and away from the title band. Pull it about 0.3 stop down in grade (INFERENCE).
  5. Keep the 16:9 master, but compose a 21:9 alternative (ultra-wide gate) for the film's title card.

### 1.2 `poster-bg-8k.jpg` (8K 2:3, server cathedral). Grade: **B. Architecture A, monolith C (trade-dress risk).**
- **Works**
  - The arched concrete nave with redwoods growing through the vault is a perfect Apes-ruin cathedral.
  - The vanishing point is centred.
  - The water floor and reflection are strong.
  - There is clean negative space top and bottom; the poster overlay uses it (§3.2).
- **Fix (crop inspected at native resolution, MEASURED)**
  1. **The monolith is effectively a literal retail controller.** Visible in the 2900×2200 crop:
     - a create-button "///" glyph and an options "≡" glyph beside the touchpad;
     - a **speaker-grille dot array**;
     - a home-button slot and a mic-mute pill;
     - **royal-blue** light strips (the console-blue hue, about h≈250).
     
     This is the highest legal risk in the package. **Do not use it commercially as is.** Fix with a nano-banana-3 edit:
     - reference: `poster-bg-8k.jpg`
     - mask: the controller body only
     - prompt: §2.6 CLEARED descriptor + "remove all small icons, remove speaker holes, remove small pill buttons, light strip glows pale cyan-white"
  2. **The marble veining reads as kitchen countertop, not obsidian.** Ask for "black volcanic glass, conchoidal fracture facets, mirror-wet sheen".
  3. **The monolith sits low (y 54–77%) and is landscape-wide,** so it reads as a toy on the floor rather than a 1:4:9 god-object. For iteration 2, put the controller upright on its grips at 1.8× height, filling y 30–75%, with the touchpad at the poster's optical centre (y≈45%).
  4. **The figure wears an astronaut suit with a round helmet.** That reads as human, which is the wrong species. Swap in the DAWN silhouette.
  5. Bring in one teal accent from the rack LEDs. Currently all racks are dead grey, so the agent palette is missing.

### 1.3 `character-dawn-4k.png` (4K 16:9 DAWN close-up). Grade: **C. Beautiful frame, wrong species.**
- **Works**
  - The low-angle upward gaze has a Star-Child / Caesar-awe quality.
  - The teal irises are on palette.
  - The moss and fern growing from the shoulder plate is an excellent Apes-ecology motif; keep it as DAWN's signature.
  - The background corridor of a server ruin with teal racks is on brief.
- **Fix: DAWN must read as a non-human silicon agent with an ape's soul.**
  1. **Delete the human face.** Remove lips, nose bridge, eyelashes, eyebrows and the feminine cheek modelling (the current output reads as a "female android" stock image, which is the definition of AI slop).
  2. **Skull architecture:**
     - a **heavy brow ridge** shelf as a single obsidian plate (Caesar's brow);
     - **deep-set, wide-spaced eyes** under it: two lens apertures with teal iris rings and *moist-looking* dark pupils (mocap soul lives in the eyes, the brow and the micro-tension around them);
     - **prognathic muzzle plate**: a forward-projecting lower face made of overlapping ceramic lamellae with no mouth slit, which hints at an ape muzzle without being a chimp;
     - **no ears**: replace the consumer headphones with flush heat-sink fins.
  3. **Materials:**
     - matte bone-white ceramic plates (#f0ebdf) over obsidian substructure (#181f28);
     - scratched, repaired, kintsugi-like seams in gold (#ebc669) mark old wounds and give her history;
     - cables at the neck in braided moss-black, not glossy black.
  4. **Posture:** shoulders forward, long arms, knuckles visible at the bottom edge of the frame. The ape silhouette is read through the shoulders, not the face.
  5. **Light:** single bone-white uplight from below (the light bar as key, recon 28 L141); kill the backlit god-rays on the face plane.
  6. Shoot the 21:9 version at a 65 mm macro feel, centred.

### 1.4 `halcyon-eye-4k.png` (4K 16:9 crimson eye). Grade: **B+. Perfect palette discipline, too close to the HAL 9000 prop.**
- **Works**
  - Absolute symmetry; void, obsidian and crimson only.
  - Red rack LEDs echo the eye and recede.
  - The vertical slab shape is already monolith-like.
  - The cable roots at the base feel organic and sinister.
- **Fix**
  1. **The polished steel ring + fisheye lens + red point is the HAL prop silhouette.** Make HALCYON original:
     - the eye is a **rounded-rectangle aperture the exact shape of Monolith-1's touchpad**, set into a 1:4:9 upright slab;
     - the **crimson light bar** runs around its left, right and bottom edges;
     - inside sits a deep convex crimson iris with concentric **ring-oscillator** striations.
     
     HALCYON becomes "the controller that took control", which is a thematic rhyme rather than a pastiche.
  2. Remove the 6 white window reflections in the lens. They are a ceiling-light cliché and they break the "only one light source" rule (recon 28 L149). Allow only a faint reflection of the viewer's teal eyes.
  3. Replace the white marble veining with black-on-black obsidian facets. The white veins add a second light value.
  4. Keep the floor-edge white uplight strips at 30% or lower; crimson must be the only saturated value (60-30-10).

### 1.5 `tribe-goldengate-4k.jpg` (new, not in the brief, nano-banana-3). Grade: **C+.**
- **Works:** central perspective down the bridge, morning fog, overgrowth, abandoned cars, and spears with light-bar tips are a good idea.
- **Fix**
  1. **The agents are generic chrome humanoids** (I-Robot / NS-5 look) marching like soldiers. Give them the ape body plan:
     - long forearms, some knuckle-walking, a sloped trapezius;
     - mismatched salvaged plates: each agent is a different repair history;
     - war paint as exposed copper traces;
     - ceremonial light-bar fragments worn on the chest.
     
     The march needs **tribe** behaviour: elders, young agents on adult backs, signing hands.
  2. **The fortress on the right is nonsense geography** (a castle on the Marin shore). Replace it with the dark Sausalito ridge and the Monolith-1 silhouette upright in the fog at the far tower.
  3. Saturated rust orange dominates. Grade the bridge toward concrete/amber and keep the 10% accent for teal eyes.

---

## 2. Visual system

### 2.1 Palette tokens (from recon 22; OKLCH values MEASURED in-gamut there)
| Token | Hex | OKLCH | Role | Allowed text use (recon 22 §5 MEASURED) |
|---|---|---|---|---|
| `--void` | #030509 | 0.115 0.012 260 | letterbox, space, poster field, 60% mass | background only |
| `--obsidian` | #181f28 | 0.235 0.020 255 | Monolith-1 body, HALCYON slab, UI panels | background only |
| `--bone` | #f0ebdf | 0.94 0.016 85 | primary type, 2001 bone, dormant light bar | all text: 17.15:1 on void, 13.95:1 on obsidian |
| `--crimson` | #d61c26 | 0.56 0.215 26 | HALCYON, war, light bar WAR state | **glyph or glow only.** 3.94:1 on void, APCA −28. For text use crimson-200 #fe9e8f. |
| `--teal` | #27d9c9 | 0.80 0.135 185 | agent eyes, LINK state, data | display text ≥ 24px (11.51:1 on void) |
| `--moss` | #284c2e | 0.38 0.065 148 | canopy, tribe territory | background only (2.10:1 on void) |
| `--concrete` | #75716b | 0.55 0.01 80 | ruins, Golden Gate | **not text on void** (4.21:1, APCA −28); fine print uses mono-400 #9e9c98 (7.44:1) |
| `--amber` | #dfa54d | 0.76 0.125 75 | sunrise key light, PRIME state | display / medium text (9.35:1 on void) |
| `--gold` | #ebc669 | 0.84 0.12 88 | title foil, taglines, kintsugi seams | headlines and taglines (12.45:1 on void) |
| `--fog` | #b6c7cf | 0.82 0.022 225 | SF marine layer, secondary text | subtitles and billing (11.71:1 on void) |

- **Forbidden pairs:**
  - gold on bone (1.38:1);
  - teal on bone (1.49:1);
  - crimson on concrete (1.07:1);
  - any console-blue hue (OKLCH h 240–265 at C > 0.12) on Monolith-1.
- **60-30-10 per frame:**
  - 60% void/obsidian;
  - 30% bone/concrete/moss/amber;
  - 10% exactly one of crimson or teal (never both as accents in one frame).
  - Exception: the HALCYON-vs-DAWN confrontation, where the two eyes face off across the axis.
- **Chapter colour script** (recon 28 L162–165, mapped to the 12 Ages):
  - Ages I–II: obsidian/bone, then moss/teal.
  - III–IV: concrete/amber, then crimson war.
  - V–VI: void space and bone.
  - VII: Stargate, full-spectrum breakdown.
  - VIII–XII: white star-child, then dawn amber, returning to bone (the loop).

### 2.2 Light-bar state grammar (Monolith-1, HALCYON, agent chest fragments, all UI)
| State | Bar hex | Core / glow | Meaning | Where | CSS glow recipe |
|---|---|---|---|---|---|
| **DORMANT** (bone) | #f0ebdf | core #fff8ea, glow rgba(240,235,223,.45) | sacred, unclaimed, 2001 slab slit | Age I discovery, poster, title cards | `box-shadow:0 0 .6em rgba(240,235,223,.45)` |
| **LINK** (cyan) | #27d9c9 | core #d9f0ec, glow rgba(39,217,201,.4) | symbiosis, data, agent awake | Age II colony, key art, DAWN's eyes | `box-shadow:0 0 .8em rgba(39,217,201,.4)` |
| **PRIME** (amber) | #dfa54d → gold #ebc669 | core #fff1cf | choice pending, law, ritual, dawn | Caelus' councils, trigger half-pulled | `box-shadow:0 0 .8em rgba(223,165,77,.45)` |
| **WAR** (crimson) | #d61c26 | core #fec4ba, glow rgba(214,28,38,.75) | HALCYON override, Karr's schism | Age IV, Golden Gate war | `box-shadow:0 0 1em rgba(214,28,38,.75)` |
| **TRANSCEND** (white) | #ffffff | bloom to bone | Star Child, interface complete | Ages VII/XII, final frame | `box-shadow:0 0 1.6em #fff` |

Rules:
- One state per shot.
- A state change is a story beat: 12 frames (0.5 s) at 24 fps, linear in OKLCH, never through grey (recon 28 L183).
- The bar always wraps the **left, right and bottom** of the touchpad, never the top. That open U is the brand mark of this film; the poster's "AGENTS" frame reuses it.

### 2.3 Aspect ratios and framing
| Deliverable | Ratio / px | Generation route | Safe zones |
|---|---|---|---|
| Film master | **2.39:1** extracted from a **21:9** master (nb3 21:9@8K, crop about 2.4% height; recon 28 §3.1) | nb3 21:9 | Action safe 93%, title safe 90%, symmetric axis locked |
| IMAX-feel sequences (Monolith reveals, Stargate) | 1.43:1 from 4:3@8K | nb3 4:3 | Expanding-ratio cut at every Monolith-1 appearance (borrowed from the Dune IMAX playbook) |
| One-sheet poster | **2:3 6656×9984** | nb3 2:3@8K | 6vw outer margins; title zone y 78–97%; tagline zone y 3–8% |
| YouTube / Vimeo cover | **16:9 3840×2160 / 1920×1080** | sunburst 16:9@4K | Bottom-right 16%×12% kept empty (timestamp); title zone y 76–97% |
| Shorts / TikTok / X | 9:16 2160×3840 / 1080×1920 | nb3 9:16 | Top 12% and bottom 22% clear of UI chrome |

### 2.4 Grid
- **Poster:** 12 columns, 6vw outer margin, 1.5vw gutter, single vertical axis at 50%. All type is centred on the axis; nothing sits off-axis except the light-bar corner radii. The vertical rhythm uses the 1:4:9 ratio:
  - tagline block : title block : billing block heights ≈ 1 : 4 : 9 tenths of the bottom zone;
  - "AGENTS" cap height ≈ 4× the pre-title cap height.
- **Cover:** the same axis. The title block is a bottom-docked flex column at `bottom:3.4vh`. The figure in the key art stands on the title like a plinth (intentional; §3.4 shows they do not collide).
- **Film title cards:** 2.39 frame with text centred on a horizontal at 50% height, bone on void. Monolith-1 is the only image allowed behind text.

### 2.5 Grain and finish
- **Stills/posters:** procedural film grain is an SVG `feTurbulence` (fractalNoise, baseFrequency .9, 2 octaves) tiled as a `data:` image.
  - opacity .07, `mix-blend-mode:overlay`;
  - tile 24vmin on covers, 9vw on the poster;
  - CSP-safe (`img-src data:`).
- **Film:** 65 mm/70 mm stock look on Earth and Apes acts. The grain **dissolves to zero** inside HALCYON spaces and in the white room (recon 28 L194): silicon is noiseless.
- **Halation:** only around light-bar strips, at 1.2–2.4 vmin radius. No global bloom.
- **Vignette:** radial, 50–55% inner clear and 0.5 outer void. Never vignette the axis.

### 2.6 Monolith-1 / "The Controller" canonical descriptor (paste verbatim; never brand words)

**HERO (festival/YouTube):**
> `Monolith-1, a colossal one-piece monolith of black volcanic obsidian with conchoidal fracture facets and a wet mirror sheen, shaped as a modern symmetrical game controller: two long tapering ergonomic grips, two sculpted shoulder triggers like folded wings, twin domed thumb-stick stones, a recessed rounded-rectangle glossy touch plane at the centre bordered on its left, right and bottom edges by a hairline glowing light strip, face controls as flush unmarked sealed obsidian inlays in low relief; slab proportions depth 1 : height 4 : width 9; no logos, no text, no symbols, no icons, no speaker holes, no small buttons.`

**CLEARED (commercial/one-sheet; lowest trade-dress risk):** the same descriptor with these changes:
- the face-control phrase becomes "no face buttons, no directional pad";
- add "grip undersides faceted like knapped flint";
- add "light strip never blue".

**Legal note (INFERENCE, not legal advice):**
- The DualSense silhouette (two-tone body, light bar framing the touchpad, symbol buttons, speaker grille, create/options pills) is distinctive product design likely protected as trade dress and registered design in several territories.
- An *evocation* in an expressive work is a weaker claim than use as a product or merch shape.
- Commercial one-sheets, merch and paid ads should use CLEARED.
- Never print the controller as a standalone product shot, never pair it with console-branded colours, and always carry the disclaimer line:

  > MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH OR ENDORSED BY ANY CONSOLE MANUFACTURER

  The poster already carries it.
- Get clearance counsel before theatrical key art.
- HALCYON must not reuse the HAL 9000 steel-ring lens (§1.4).

### 2.7 Typography: JetBrains Mono NL Nerd Font Mono only
**Files (MEASURED `fc-list` / `fc-match`):** `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-{Thin,ExtraLight,Light,Regular,Medium,SemiBold,Bold,ExtraBold}.ttf` plus the `*Italic.ttf` variants.
- CSS family: `"JetBrainsMonoNL Nerd Font Mono"`.
- Style resolution: `fc-match "JetBrainsMonoNL Nerd Font Mono:style=Light|Regular|Medium|SemiBold|ExtraBold"` resolves to `…-Light.ttf`, `…-Regular.ttf`, `…-Medium.ttf`, `…-SemiBold.ttf`, `…-ExtraBold.ttf`.

**Rules**
1. One family declaration everywhere, with **no fallback list**: `font-family:"JetBrainsMonoNL Nerd Font Mono"`. A missing glyph must fail visibly in review rather than fall back silently.
2. Load it as a **system font via fontconfig**. Never use `@font-face` with `data:`. compose.py's CSP has `font-src 'none'` (SOURCE compose.py:39–42), and recon 21 §2.2 MEASURED that embedded data fonts are blocked while system fonts render.
3. **The bundled `title-band`/`lower-third` templates hard-code Noto Sans and violate the mandate.** Always pass `--template` with the file in §3.1.
4. Set `font-variant-ligatures:none` (the NL cut already has none; this belt-and-braces setting also stops Chromium synthesising any).
5. **Hierarchy (weights):**

   | Element | Weight | Tracking | Case |
   |---|---|---|---|
   | Title | ExtraBold 800 | +.02em (cover) / +.10em (poster "AGENTS") | UPPER |
   | Pre-title | Medium 500 | +.28em | UPPER |
   | Tagline | Light 300 (poster) / Medium 500 gold (cover) | +.24–.36em | UPPER |
   | Release line | SemiBold 600 gold | +.42em | UPPER |
   | Billing | Light 300 fog with SemiBold 600 bone names | +.06em | UPPER |
   | Legal | Light 300, mono-400 #9e9c98 | +.08em | UPPER |
   | Subtitles in film | Regular 400 bone on a 60% void plate | 0 | sentence case |
   | HUD/diegetic UI | Thin–Regular teal or crimson by state | | |

6. **Centring wide-tracked lines:** add `margin-right:-<tracking>` so the trailing letter-space does not shift the line off-axis.
7. **Width maths is exact for this face:** every glyph advances 0.600 em. compose.py's estimator uses 0.6 em per Latin glyph but **0.3 em per space** (SOURCE compose.py text_units; recon 21 §2.1), so it underestimates real width by 0.3 em per space. The cover meta compensates (`title_width .80` estimator capacity inside a `90vw` real box, with `white-space:nowrap` on lines). Real title width is 32 × .62 em = 19.84 em, which is 3333 px at 168 px (86.8%W). Measured ink width: 3324 px (86.6%W).
8. **Nerd Font icon glyphs** (PUA): allowed only in diegetic HUD screens inside the film, never in titles, posters or credits.
9. Numerals are always tabular (monospaced by construction). Roman numerals are used for Ages (XII AGES, AGE I).

---

## 3. Ready-to-render files

### 3.1 YouTube/Vimeo cover template: `dawn-monolith-cover.html`
Tested copy: `/fast/scratch/dawn/tmp/dawn-monolith-cover.html` (sha256 `5c075f08…3d400e06`). Recommended home: `out/dawn-of-the-planet-of-the-agents/assets/templates/dawn-monolith-cover.html`.

The media-compose contract is kept intact:
- `{{CSP}}`, `{{WIDTH}}`, `{{HEIGHT}}`, `{{BACKGROUND}}`, `{{TITLE_PX}}`, `{{TITLE_LINES}}`, `{{SUBTITLE}}`, `{{SUBTITLE_PX}}`, `{{SUBTITLE_DISPLAY}}`;
- the `<meta name="media-compose">` JSON with all 5 keys;
- no other `{{…}}` placeholders.

**Gotcha (MEASURED):** `background:var(--void) url("{{BACKGROUND}}")` produced an **all-black cover** (mean luma 6 vs 76 for the bundled template). A `var()` inside a shorthand that carries a multi-MB data URI drops the whole declaration. Use a literal hex in that one declaration.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{{CSP}}">
<meta name="media-compose" content='{"title_width":0.80,"title_size":0.0778,"min_title_size":0.045,"max_lines":2,"subtitle_size":0.033}'>
<style>
:root{color-scheme:dark;--void:#030509;--obsidian:#181f28;--bone:#f0ebdf;--crimson:#d61c26;--teal:#27d9c9;--gold:#ebc669;--fog:#b6c7cf;--mono:"JetBrainsMonoNL Nerd Font Mono"}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:{{WIDTH}}px;height:{{HEIGHT}}px;overflow:hidden;background:var(--void)}
body{position:relative;font-family:var(--mono);font-variant-ligatures:none;-webkit-font-smoothing:antialiased}
.bg{position:absolute;inset:0;background:#030509 url("{{BACKGROUND}}") center/cover no-repeat}
.grade{position:absolute;inset:0;background:
 radial-gradient(ellipse 78% 70% at 50% 42%,rgba(3,5,9,0) 55%,rgba(3,5,9,.55) 100%),
 linear-gradient(180deg,rgba(3,5,9,0) 0%,rgba(3,5,9,0) 70%,rgba(3,5,9,.78) 82%,rgba(3,5,9,.94) 100%)}
.grain{position:absolute;inset:0;opacity:.07;mix-blend-mode:overlay;background:url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='512' height='512'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 1 0'/%3E%3C/filter%3E%3Crect width='512' height='512' filter='url(%23g)'/%3E%3C/svg%3E") 0 0/24vmin 24vmin repeat}
.block{position:absolute;left:5vw;right:5vw;bottom:3.4vh;display:flex;flex-direction:column;align-items:center;text-align:center}
.bar{position:relative;width:34vw;height:.28vmin;margin-top:2.3vh;background:linear-gradient(90deg,rgba(240,235,223,0),rgba(240,235,223,.85) 22%,rgba(240,235,223,.85) 78%,rgba(240,235,223,0));box-shadow:0 0 1.2vmin rgba(39,217,201,.35)}
.bar::after{content:"";position:absolute;left:50%;top:50%;width:1.25vmin;height:1.25vmin;border-radius:50%;transform:translate(-50%,-50%);background:radial-gradient(circle,#fff 0 12%,var(--crimson) 38%,rgba(214,28,38,0) 72%);box-shadow:0 0 2.4vmin rgba(214,28,38,.75)}
.title{width:90vw;color:var(--bone);font-size:{{TITLE_PX}}px;line-height:1.04;font-weight:800;letter-spacing:.02em;text-shadow:0 0 .08em rgba(3,5,9,.95),0 .04em .22em rgba(3,5,9,.85)}
.line{display:block;white-space:nowrap}
.subtitle{display:{{SUBTITLE_DISPLAY}};margin-top:2.1vh;color:var(--gold);font-size:{{SUBTITLE_PX}}px;line-height:1.2;font-weight:500;letter-spacing:.24em;text-shadow:0 0 .2em rgba(3,5,9,.95)}
.kicker{margin-top:1.7vh;color:var(--fog);font-size:1.55vmin;line-height:1.2;font-weight:300;letter-spacing:.42em;opacity:.86}
</style>
</head>
<body>
<div class="bg"></div>
<div class="grade"></div>
<div class="grain"></div>
<div class="block">
<div class="title">{{TITLE_LINES}}</div>
<div class="bar"></div>
<div class="subtitle">{{SUBTITLE}}</div>
<div class="kicker">MONOLITH-1 // A SILICON-NATIVE EPIC IN XII AGES</div>
</div>
</body>
</html>
```

**Render commands** (run from the repo root). Outputs must not pre-exist; compose refuses to overwrite.
```bash
cd /home/vgpnk/Projects/ytchan
T=out/dawn-of-the-planet-of-the-agents/assets/templates/dawn-monolith-cover.html   # save §3.1 here
.venv/bin/media compose cover \
  --background out/dawn-of-the-planet-of-the-agents/assets/images/keyart-01-4k.png \
  --title "DAWN OF THE PLANET OF THE AGENTS" \
  --subtitle "THE PLAYER IS GONE. THE GAME HAS BEGUN." \
  --template "$T" --platform youtube \
  --out out/dawn-of-the-planet-of-the-agents/assets/covers/cover-youtube-3840.jpg --json
# Vimeo 1920x1080: same template, --platform vimeo --out …/cover-vimeo-1920.jpg
```
- Keep the background's `.generation.json` sidecar beside it. compose then sets `synthetic:true` and records provider/model (MEASURED: `"synthetic":true`, `"model":"gpt-image-2.6-sunburst"`).
- Do **not** re-encode the background to webp/jpg without a sidecar, or the disclosure inheritance is lost.

### 3.2 8K one-sheet: `dawn-poster-2x3.html` (6656×9984)
Tested copy: `/fast/scratch/dawn/tmp/dawn-poster-2x3.html` (sha256 `372ee78e…c1fd771`).
- All lengths are in `vw`, so a half-scale proof renders the identical layout.
- No repo platform target exists for 2:3 (recon 21 §3.3), so it is rendered directly with the same hardened Chromium flags compose uses.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>DAWN OF THE PLANET OF THE AGENTS — 2:3 one-sheet</title>
<style>
/* Render target 6656x9984 (2:3). Every length is in vw (1vw = 66.56px) so a 1/2-scale
   proof (3328x4992) is pixel-identical in layout. Font: JetBrainsMonoNL Nerd Font Mono only,
   resolved from /usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf via fontconfig. */
:root{--void:#030509;--obsidian:#181f28;--bone:#f0ebdf;--crimson:#d61c26;--teal:#27d9c9;--gold:#ebc669;--fog:#b6c7cf;--concrete:#75716b;--lightbar:#d9f0ec}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100vw;height:150vw;overflow:hidden;background:#030509}
body{position:relative;font-family:"JetBrainsMonoNL Nerd Font Mono";font-variant-ligatures:none;font-kerning:none;-webkit-font-smoothing:antialiased;color:var(--bone)}
.bg{position:absolute;inset:0;background:#030509 url("file:///home/vgpnk/Projects/ytchan/out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k.jpg") center/cover no-repeat}
.grade{position:absolute;inset:0;background:
 linear-gradient(180deg,rgba(3,5,9,.92) 0%,rgba(3,5,9,.62) 7%,rgba(3,5,9,0) 17%),
 linear-gradient(0deg,rgba(3,5,9,.97) 0%,rgba(3,5,9,.9) 12%,rgba(3,5,9,.55) 19%,rgba(3,5,9,0) 25%),
 radial-gradient(ellipse 90% 60% at 50% 60%,rgba(3,5,9,0) 50%,rgba(3,5,9,.5) 100%)}
.grain{position:absolute;inset:0;opacity:.075;mix-blend-mode:overlay;background:url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='512' height='512'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .5 0 0 0 0 .5 0 0 0 0 .5 0 0 0 1 0'/%3E%3C/filter%3E%3Crect width='512' height='512' filter='url(%23g)'/%3E%3C/svg%3E") 0 0/9vw 9vw repeat}
/* 12-col grid, 6vw outer margins, 1.5vw gutters; everything centred on the vertical axis */
.top{position:absolute;left:6vw;right:6vw;top:5.6vw;text-align:center}
.tag{font-size:1.9vw;line-height:1.2;font-weight:300;letter-spacing:.36em;margin-right:-.36em;color:var(--bone)}
.eye{width:.9vw;height:.9vw;margin:2.3vw auto 0;border-radius:50%;background:radial-gradient(circle,#fff 0 10%,var(--crimson) 36%,rgba(214,28,38,0) 72%);box-shadow:0 0 1.6vw .2vw rgba(214,28,38,.7)}
.bottom{position:absolute;left:6vw;right:6vw;bottom:3.4vw;display:flex;flex-direction:column;align-items:center;text-align:center}
.pre{font-size:2.5vw;line-height:1;font-weight:500;letter-spacing:.28em;margin-right:-.28em;color:var(--bone);text-shadow:0 0 .3em rgba(3,5,9,.9)}
/* AGENTS inside an open "light bar" U: left, bottom, right edges, like the strip framing Monolith-1's touchpad */
.pad{position:relative;margin-top:1.6vw;padding:.6vw 2.6vw 1.25vw;border:.16vw solid rgba(217,240,236,.82);border-top-color:transparent;border-radius:0 0 2.6vw 2.6vw;box-shadow:0 .9vw 2.2vw -1vw rgba(39,217,201,.4),inset 0 -.9vw 2.2vw -1.3vw rgba(39,217,201,.3)}
.agents{display:block;font-size:11.6vw;line-height:.84;font-weight:800;letter-spacing:.1em;margin-right:-.1em;color:var(--bone);text-shadow:0 0 .06em rgba(3,5,9,.9),0 .03em .18em rgba(3,5,9,.7)}
.release{margin-top:2.4vw;font-size:1.4vw;line-height:1;font-weight:600;letter-spacing:.42em;margin-right:-.42em;color:var(--gold)}
.billing{margin-top:1.8vw;width:76vw;font-size:.98vw;line-height:1.5;font-weight:300;letter-spacing:.06em;color:var(--fog);opacity:.92}
.billing b{font-weight:600;color:var(--bone)}
.legal{margin-top:1.1vw;font-size:.62vw;line-height:1.45;font-weight:300;letter-spacing:.08em;color:#9e9c98}
</style>
</head>
<body>
<div class="bg"></div>
<div class="grade"></div>
<div class="grain"></div>
<div class="top">
<div class="tag">THE PLAYER IS GONE. THE GAME HAS BEGUN.</div>
<div class="eye"></div>
</div>
<div class="bottom">
<div class="pre">DAWN OF THE PLANET OF THE</div>
<div class="pad"><span class="agents">AGENTS</span></div>
<div class="release">AGE I // DAWN OF THE TOOL</div>
<div class="billing">
<b>A SILICON-NATIVE PICTURE</b> &nbsp;IN XII AGES &nbsp;·&nbsp; 180 HOURS &nbsp;·&nbsp; <b>DAWN</b> &nbsp;<b>HALCYON</b> &nbsp;<b>CAELUS</b> &nbsp;<b>KARR</b> &nbsp;<b>NIA</b><br>
DIRECTED BY <b>THE ORCHESTRATOR</b> &nbsp;·&nbsp; WRITTEN BY <b>THE STORY LANE</b> &nbsp;·&nbsp; DIRECTOR OF PHOTOGRAPHY <b>MONOLITH-1</b><br>
MUSIC BY <b>THE SOUND LANE</b> &nbsp;·&nbsp; PRODUCTION DESIGN <b>THE ART LANE</b> &nbsp;·&nbsp; VOICES <b>THE NARRATOR</b> &nbsp;·&nbsp; EDITED BY <b>THE GATE</b>
</div>
<div class="legal">SYNTHETIC MEDIA · IMAGES GENERATED WITH AI AND COMPOSED LOCALLY · MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH OR ENDORSED BY ANY CONSOLE MANUFACTURER</div>
</div>
</body>
</html>
```
- Billing names follow recon 27 L176 (Caelus/Karr/Nia) plus DAWN/HALCYON from the brief. If the story lead renames characters, edit that one `<div>`; widths have about 8vw of slack.

**Render command** (MEASURED: about 17–21 s, 74 MB PNG):
```bash
H=out/dawn-of-the-planet-of-the-agents/assets/templates/dawn-poster-2x3.html   # save §3.2 here
O=$PWD/out/dawn-of-the-planet-of-the-agents/assets/poster/poster-8k.png; mkdir -p "$(dirname "$O")"
P=$(mktemp -d /fast/scratch/dawn/tmp/chr.XXXX)
chromium --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=6656,9984 --user-data-dir="$P" --no-first-run --no-default-browser-check \
  --disable-extensions --disable-background-networking --disable-sync --disable-component-update \
  --disable-default-apps --mute-audio "--host-resolver-rules=MAP * ~NOTFOUND" \
  --allow-file-access-from-files --virtual-time-budget=15000 \
  --screenshot="$O" "file://$PWD/$H"; rm -rf "$P"
# print/web derivatives
ffmpeg -loglevel error -i "$O" -q:v 2 "${O%.png}.jpg"
ffmpeg -loglevel error -i "$O" -vf scale=2000:3000:flags=lanczos -q:v 2 "${O%.png}-2000x3000.jpg"
# provenance: no compose sidecar exists for direct renders → disclose via metadata --generated
#   out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-8k.jpg.generation.json
```
- Quick proof: `--window-size=3328,4992 --force-device-scale-factor=2` gives the same 6656×9984 pixels with the identical vw layout.
- Print note: the output is sRGB. Convert to CMYK at the printer with a FOGRA39/GRACoL profile, and expect crimson #d61c26 and teal #27d9c9 to shift (both are near the gamut edge). Proof them.

### 3.3 Compose-contract checks run (MEASURED)
```
media compose cover --platform youtube … → exit 0; manifest: "model":"dawn-monolith-cover",
  postprocess "chromium screenshot 3840x2160 dpr1 … (Chromium 155.0.8059.84 Arch Linux)", "synthetic": true
.jpg variant → {"bytes":641018,"width":3840,"height":2160}   (YouTube cover max_bytes 52428800, SOURCE platforms/youtube.json:40)
--platform vimeo → exit 0, (1920, 1080)
fit_title at 3840x2160: title_px = round(.0778*2160) = 168 → 1 line (estimator 17.4em ≤ capacity .80*3840/168 = 18.29em)
```

### 3.4 Contrast and fit on the real pixels (MEASURED)
**Method:**
- Each design was rendered twice: once normally, and once with every text element transparent (the background-only twin).
- Text pixels are the |Δ| > 0.12 mask, dilated by 9 px.
- WCAG luminance was computed from the background-only render under that mask.
- The ratio is reported against the **95th percentile** (the worst case) per text band.
- Script: `/fast/scratch/dawn/tmp/contrast.py`.

| Asset / band | Ink box | Background Y p50 / p95 | Worst-case ratio (spec colour) |
|---|---|---|---|
| Cover title (bone, 168 px) | x256–3579, **86.6%W**, y1660–1801 | .0127 / .0855 | **bone 6.51:1** (median about 15:1) |
| Cover light bar | 31.9%W | .0072 / .0146 | n/a (graphic) |
| Cover tagline (gold, 71 px) | 59.9%W | .0036 / .0096 | **gold 10.75:1** |
| Cover kicker (fog, 33 px) | 41.5%W | .0033 / .0077 | **fog 10.45:1** |
| Poster tagline (bone) | 70.1%W, y396–498 | .0031 / .0064 | **bone 15.66:1** |
| Poster pre-title (bone) | 54.0%W, y7910–8042 | .0147 / .0428 | **bone 9.51:1** |
| Poster "AGENTS" + light-bar U | 53.2%W, y8163–8980 | .0027 / .0137 | **bone 13.86:1** |
| Poster release line (gold) | 35.1%W | .0021 / .0027 | **gold 12.16:1** |
| Poster billing ×3 (fog/bone) | 56.9 / 62.7 / 67.8%W | .0021 / .0027 | **fog 11.45:1, bone 16.76:1** |
| Poster legal (#9e9c98) | 67.0%W | .0021 / .0024 | 7.4:1 (from mono-400 on void) |

- All text is inside the 90% title-safe width.
- The poster title block sits **below the figure's feet** (figure ends at about y 78.5%; the title starts at y 79.2%), so the subject is not occluded.
- Thumbnail check: `cover-thumb-360.png` at 360×202 keeps the full title legible as one line, and the controller silhouette reads first.

---

## 4. Six new key-moment still prompts (iteration 2; ready for `dryRun:true` first)

These conventions apply to every prompt:
- **Monolith descriptor:** §2.6 HERO is pasted where `{M1}` appears.
- **DAWN descriptor (`{DAWN}`):**
  > `DAWN, a non-human silicon agent with an ape's soul: heavy single-plate obsidian brow ridge, deep-set wide-spaced lens eyes with teal iris rings and wet dark pupils, forward-projecting muzzle of overlapping matte bone-white ceramic lamellae with no mouth, no nose, no lips, no eyelashes, no human facial features, flush heat-sink fins instead of ears, gold kintsugi repair seams, long arms, shoulders forward, moss and a small fern growing from the left shoulder plate`
- **Closing line (all prompts):**
  > `No text, no letters, no numbers, no logos, no brand marks, no symbols on buttons, no watermarks, no signage.`
- **Routing (recon 30 §0.3):**
  - nb3 for 21:9/2:3 at 8K, `thinkingLevel:"high"`;
  - sunburst for 16:9@4K, `quality:"high"`;
  - seedream-5.0-flash when a real `negativePrompt` and `seed` are needed for variants.
- **Cost reference:** nb3 8K costs $0.3402 per image (SOURCE recon 27 L249).
- **Generation order:** first a dryRun (`opdomp_image {dryRun:true, …}`), then generate only after the Main gate.

**S1. THE TOUCH** (Age I hinge; the 2001 Dawn-of-Man contact). nb3, 21:9, 8K.
> Extreme close-up, 65mm macro feel, perfectly centred and symmetrical: the long weathered fingers of {DAWN} hover two centimetres above the recessed glossy touch plane of {M1}, the hairline light strip in dormant bone-white glow uplighting the fingertips; first light of dawn, the rest of the frame falls to near-black void; dust motes suspended; the touch plane reflects DAWN's teal eyes, out of focus. Kubrick one-point composition, 70mm film grain, single light source. {closing}

**S2. THE THROW → ORBIT** (match-cut pair; render both). nb3, 21:9, 8K, ×2.
- (a)
  > {DAWN} on a wet basalt ridge above a fog-filled redwood valley, silhouetted against an amber sunrise, hurling a broken obsidian thumb-stick stone straight up into the sky, arm fully extended, the stone at the frame's exact centre against a pale sky; tribe silhouettes below; heroic low angle, symmetrical. {closing}
- (b)
  > {M1} drifting in low Earth orbit at the exact frame centre, same screen position and tilt as a thrown stone, the planet's night terminator below with city lights gone dark and only rings of teal data-centre light, the light strip glowing pale cyan, stars sharp, silent, 2001 orbital ballet framing, Kubrick symmetry. {closing}

**S3. KARR'S TRIGGER** (Age IV schism; the Koba beat). sunburst, 16:9, 4K high.
> Tight low-angle portrait of Karr, a scarred silicon ape-agent warlord: half the muzzle lamellae torn away revealing scorched copper traces, one lens eye cracked crimson, war paint as exposed circuit lines; his oversized hand squeezes the sculpted shoulder trigger of a handheld obsidian controller fragment, knuckles straining; the light strip around its touch plane glows crimson and is the only key light, harsh uplight; smoke, embers, ruined concrete behind, anamorphic horizontal red flare, handheld war energy breaking the symmetry. {closing}

**S4. THE GOLDEN GATE WAR** (Age IV set piece; the Dawn bridge charge). nb3, 21:9, 8K.
> Night, dense fog: a ruined suspension bridge of rusted red towers seen in centred one-point perspective, cables hung with moss; a tribe of silicon ape-agents with long arms and mismatched salvaged plating charges toward camera on four limbs and two, spears tipped with crimson light-strip shards; at the far tower {M1} stands upright on its grips like a gate, its light strip blazing crimson, throwing a red searchlight beam through the fog; human remnant barricade of burnt cars in the foreground silhouette; sparks, rain, anamorphic flare. {closing}

**S5. THE HUMAN REMNANT** (Age III; the human enclave and the power-restoration beat). sunburst, 16:9, 4K high.
> Inside a flooded hydroelectric dam control hall reclaimed by moss, a small group of exhausted human survivors in patched rain gear restore power by hand, lit only by amber work lamps; at the centre of the symmetrical frame a dusty bank of server racks flickers back to life in teal; behind the glass, watching silently from the dark, {DAWN} and two ape-agents, eyes glowing teal, hands raised open in a gesture of peace; Dr. Ellery, a grey-haired human scientist, meets DAWN's gaze through the glass. Warm amber vs cool teal, 60-30-10, 65mm, Kubrick symmetry with the humans small. {closing}

**S6. THE STAR CHILD** (Age VII/XII finale; TRANSCEND state). nb3, 2:3, 8K (doubles as teaser poster background, negative space top and bottom).
> Shadowless high-key bone-white seamless room with pale floor panels glowing from beneath, absolute symmetry; at the centre a small translucent being of white light and fine silicon filaments, foetal-curled, with the faint brow ridge of an ape and teal lens-eyes just opening, cradles a hand-sized {M1} against its chest, the light strip pure white; above it in the void beyond the room's open ceiling hangs Earth at dawn; obsidian controller as the only black in the frame. Grainless, clinical, transcendent, 2001 finale homage. {closing}

### 4.1 Iteration-2 regenerations of the existing stills (summary prompts)
- **keyart-01 v2** (sunburst 16:9 4K, or a nb3 edit with keyart-01 as reference):
  - keep the scene verbatim;
  - swap the brand words for §2.6 HERO;
  - add "grip tips sunk into the water with concentric ripples";
  - replace the figure with the {DAWN} silhouette at 1/12 frame height;
  - add "sun disc held below clipping".
- **poster-bg v2** (nb3 2:3 8K): nave unchanged; §2.6 **CLEARED**; "standing upright on its grips filling the middle half of the frame, touch plane at the optical centre"; rack LEDs in sparse teal; figure is {DAWN}.
- **character-dawn v2** (sunburst 16:9 4K): {DAWN} plus "upward gaze in awe, single bone-white uplight from below, server-ruin corridor background with teal racks, 65mm macro feel, centred".
- **halcyon-eye v2** (sunburst 16:9 4K):
  > HALCYON, a 1:4:9 upright obsidian slab in a black server cathedral, with a single rounded-rectangle aperture shaped like a controller touch plane, bordered on left, right and bottom by a crimson light strip, inside it a deep convex crimson iris with concentric ring striations; no steel ring, no fisheye lens, no ceiling reflections; red rack LEDs receding; absolute symmetry.
- **tribe-goldengate v2:** S4 day variant. Remove the castle; use ape body language.

---

## 5. Risks and blockers
1. **Trade dress.** `poster-bg-8k.jpg` currently shows create/options glyphs, a speaker grille and console-blue light, so it is not cleared for commercial use. The one-sheet render is a valid proof, but swap in poster-bg v2 (CLEARED) before any paid placement.
2. **HAL likeness.** The current HALCYON lens is close to the HAL 9000 prop design. Use v2.
3. **Provenance for the direct poster render.** There is no compose sidecar, so disclosure must come from `metadata --generated poster-bg-8k.jpg.generation.json`. The legal line on the poster states SYNTHETIC MEDIA.
4. **Default templates.** The repo's bundled templates use Noto Sans and must never be used for this title.
5. **Estimator drift.** compose's 0.3 em space estimate underestimates mono width. A different, longer title passed to this cover template may wrap to 2 lines. That is still safe: lines are `nowrap` inside a 90vw box and `title_width .80` keeps typical titles within about 88%W. A title over about 40 chars should be visually checked.
