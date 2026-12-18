# p-cards: JetBrains-only typesetting (v3 cards, poster, platform covers)

Lane p-cards · 2026-12-18. Zero paid calls, zero uploads, no repo source edits. Every output is under `work/dawn/v3/{cards,covers}/`.
Labels: **M** = measured in this lane · **I** = inference.
Tools: Chromium 155.0.8059.84 headless (`--headless=new --force-device-scale-factor=1`), tesseract 5.5.3, ImageMagick 7, fontTools 4.67.0, OpenCV 5.0.0. I installed or updated nothing.
Scratch: `/fast/scratch/dawn-v2/tmp/p-cards/` (18 MB after cleanup).
- Build scripts: `lib.py`, `cards.py`, `poster.py`, `covers.py`, `finalize.py`.

## 1. Font and render law: how it is enforced (all M)
- **Single family.** Every page declares only `font-family:"JetBrainsMonoNL Nerd Font Mono"`, with no fallback stack and no `@font-face`: it uses the system family name, so weights 100–800 are all real faces.
  - Also set: `font-synthesis:none; font-kerning:none; font-variant-ligatures:none; liga/calt 0`.
- **No network.** CSP on every page: `default-src 'none'; img-src file: data:; font-src 'none'; connect-src 'none'`.
- **Centring.** One convention: `.trk{letter-spacing:var(--ls);padding-left:var(--ls)}` (r16 §5.2). Multi-line blocks use `text-wrap:balance`, with the width set so the balanced break lands on `DAWN OF THE PLANET` / `OF THE AGENTS`.
- **`<card>.metrics.json`** sits next to every PNG/JPG, in the r30 shape:
  - `items[]` holds one entry per rendered line box: `text` and `rect` (the caps ink band, `lineTop+.25em`, height `.89em`, so OCR crops of tightly-led lines don't bleed into the next line). It also carries `lineBox` (the full 1.32em content box), `advCentreOffsetPx`, `inFrame` and `inSafe`.
  - `elements[]` holds the computed family, weight, size, letter-spacing, `copyExact`, `allowedChars`, `noPua`, `noCJK`, and `advanceProbe06em`.
  - `advanceProbe06em` is a canvas `measureText` check that width = n×0.6em. Any silent fallback breaks it.
  - Also included: `fontChecks` per weight used, and `viewportMatchesRender`.
- **Bug found and fixed in the harness method.** `--dump-dom` runs with a viewport 143 px shorter than `--window-size` (1920×937 at 1920×1080). `--screenshot` uses the full window, which I verified with a 100vh/100vmin pixel probe. Any `vmin`/`vh` text then measured smaller in the DOM pass than it renders.
  - First symptom: the 16:9 cover kicker's OCR crop cut off its first and last letters.
  - Fix: `render()` grows the dump-dom window until `innerWidth×innerHeight == W×H`. Every metrics file records `viewportMatchesRender:true` and `metricsWindowExtraPx:143`.
  - **r30 / any metrics producer that uses vw/vh/vmin needs the same fix.**

## 2. Deliverables (pixel sizes and bytes are M, from `magick identify` / stat)
| file | px | bytes | notes |
|---|---|---:|---|
| cards/card-b-v3.png | 1920×1080 | 1,295,441 | `DAWN OF THE PLANET` / `OF THE AGENTS` (Medium 100px, ls .12em, balanced) + `IT WAS NEVER A MONOLITH.` at **44px** Light inside a 1.5px rounded bone ring |
| cards/card-c-v3.png | 1920×1080 | 1,359,271 | title (Medium 84) + 15-tick ruler + `IN XV AGES · 180:00:00` at **40px** + `SAT 12:00 ET` at **56px** gold |
| cards/card-d-age1.png | 1920×1080 | 1,341,121 | `I / XV` · `AGE I — DAWN OF THE TOOL` (Light 64) · `■□□□□□□□□□□□` (12 boxes = the 12 episodes of Age I, E01 lit) · `E01 / 12 · THE SALT FLAT RELIC` |
| cards/card-e-halcyon.png | 1920×1080 | 324,138 | crimson pill + `HALCYON // CARETAKER INTELLIGENCE // REDWOOD HALL` + 62-column log. Dot leaders are computed and asserted to exactly 62 columns, at fog α.38. It ends with **`WAR`** in Bold crimson. |
| cards/card-f-end.png | 1920×1080 | 270,711 | blink-blink-pause dots drawn in CSS (no ●○ glyphs) · `PAIRED.` ExtraBold 120px inside a 2px, 48px-radius light ring · `PLAYER TWO: ACCEPTED` |
| cards/end-slate-v3.png | 1920×1080 | 376,535 | title · cast `WITH DAWN · HALCYON · KORVUS · THE ENGINEER · MIRA` · 8 credit rows on a monospace gutter, including `TYPE  JETBRAINS MONO NL · SIL OFL 1.1` · boxed disclosure `SYNTHETIC MEDIA — IMAGES, VIDEO, VOICES AND MUSIC GENERATED WITH AI, COMPOSED LOCALLY.` + `MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH ANY HARDWARE MAKER.` · `SAT 12:00 ET · 180:00:00 · IN XV AGES` |
| cards/dawn-poster-v3.jpg | 6656×9984 | 14,866,470 | q95 4:4:4, opaque. **Print-surrogate**, not true 8K (§3). |
| cards/dawn-poster-v3.png | 6656×9984 | 63,212,869 | lossless master of the same render |
| cards/dawn-poster-v3-web.jpg | 2000×3000 | 1,296,557 | q92, opaque. **Web edition**: the one to ship. |
| covers/cover-youtube-v3.jpg | 3840×2160 | 2,346,225 | ≤ 50 MiB YouTube profile cap |
| covers/cover-vimeo-v3.jpg | 1920×1080 | 695,505 | |
| covers/cover-tiktok-v3.jpg | 1080×1920 | 436,455 | |
| covers/cover-x-v3.jpg | 1080×1920 | 436,455 | **byte copy** of tiktok (sha equal), under X's 5,000,000 B cap |

Every image has a `.generation.json`:
- Cards: `synthetic:false`, pure CSS, with the template sha.
- Poster and covers: `synthetic:true`, with background sha and provider/model, plus the template sha and the crop/render/encode steps.

Sources:
- Card HTML: `work/dawn/v3/cards/src/*.html`.
- Cover templates: `work/dawn/v3/covers/templates/dawn-monolith-cover-v3.html` and `dawn-monolith-cover-9x16-v3.html`.
  - They are `media compose`-compatible: `{{CSP}} {{WIDTH}} {{HEIGHT}} {{BACKGROUND}} {{TITLE_PX}} {{SUBTITLE_PX}} {{SUBTITLE_DISPLAY}}`, plus `{{TITLE}} {{SUBTITLE}} {{KICKER}} {{CARD}} {{METRICS}}`.
  - Each has a `*.rendered.html` filled instance.

## 3. Poster v3 (Route C per r27)
- **Background.** `poster-bg-v2-8k.jpg -crop 5990x8986+333+699` (0.90, symmetric about the centre), then Lanczos back to 6656×9984.
- **Gate** (`r27/gate_poster.py --poster --moon-roi 0.0,0.15 --obj 0.268,0.775`). I read the object top and bottom off the 2% grid overlay. **M**:
  - Object height trigger-tip→waterline = **≈50.7% H** ✓ (r27 read 50.5).
  - Moon centre x 0.5061 against ring axis 0.5000 = **+0.61% W** ✓, within ±2%. Uncropped it was +0.47%, so the crop moved it by 0.14 pt.
  - Moon cy 9.5% H, against the object top at ≈26.8%.
  - Bottom-22% band meanL **6.69** / SD **4.88** ✓.
  - **D_native 17.58, D_4k 22.16: both below the r27 gate of 25** ✗.
  - So the 6656 file is labelled **"print-surrogate, NOT true 8K (or 4K) detail"** in its sidecar (`edition`, `honesty_label`). The 2000×3000 web edition is the honest ship (r27 measured D=29.65 at 2000×3000).
- **Type.** All in vw, so the same HTML renders both sizes.
  - Top kicker: `THE PLAYER IS GONE. THE GAME HAS BEGUN.` (Regular 1.45vw) in the dark top ~3%, over a top grade. That's as close as I can get to r27's "no type over the vault" rule while keeping the requested line.
  - Bottom block, all inside the dark water band: title in two balanced lines (Medium 5.6vw, ls .12em, bone); tagline `IT WAS NEVER A MONOLITH.` inside a bone rounded rect (r27 allows the box around the tagline only); credit `IN XV AGES · 180 HOURS · DAWN HALCYON KORVUS ENGINEER MIRA`, with names in SemiBold bone.
  - Two legal lines at 1.1vw: `SYNTHETIC MEDIA · AI-GENERATED IMAGES, COMPOSED LOCALLY` / `MONOLITH-1 IS AN ORIGINAL DESIGN, NOT AFFILIATED WITH OR ENDORSED BY ANY HARDWARE MAKER`.
  - The old red top dot and boxed `AGENTS` are dropped (r27 §5).
- **Two layout fixes, M:**
  - The legal line first wrapped at `MONOLITH-` / `1`. I split it into two explicit lines with `nowrap`.
  - `GENERATED WITH AI` failed OCR at 2000 px: tesseract read `AI`→`AL` at 400/500 weight and .04–.08em tracking. The glyphs were visually clean. Rewording to `AI-GENERATED` passes.
- **1/8-scale read (I, from the numbers):**
  - At 250 px wide the title cap height ≈ 0.73×5.6vw ≈ 10 px ✓ (≥ 7).
  - The tagline is ≈ 3.7 px, the credit and legal lines smaller. They're for full-size viewing only.

## 4. Covers: v3 compared with v2 (M, gold-ink pixel mask + DOM)
| | gold subtitle lines | gold ink-centre offset |
|---|---|---|
| v2 youtube 3840 | 1 | **−14.5 px** |
| v3 youtube 3840 | 1 | −6.0 px |
| v2 vimeo 1920 | 1 | −7.5 px |
| v3 vimeo 1920 | 1 | −2.5 px |
| v2 tiktok = x (sha-identical) | **2: `…THE GAME HAS` / `BEGUN.` (stranded word, 133 px line)** | −3 / −5 px |
| v3 tiktok = x | **2: `THE PLAYER IS GONE.` / `THE GAME HAS BEGUN.`** (19+19 chars, identical extents x273–800) | −3.0 / −3.0 px |

- **What the v3 residual is.** It's glyph sidebearing: the trailing `.` inks only the left part of its 0.6em cell. It is not tracking: DOM advance-box centre offset is ≤ 0.01 px on every line of every file.
- **Template changes vs v2:**
  - `.trk` padding compensation on title, subtitle and kicker.
  - `text-wrap:balance`.
  - `font-synthesis:none`, `font-kerning:none`.
  - Kicker 1.55→2.0vmin (16:9) and 1.5→2.2vmin (9:16), weight 300→400 (r16 advisory 4).
  - `XII` → `XV` Ages.
  - 9:16 subtitle 0.030→0.034 of width.
  - 9:16 bottom grade starts at 56% (was 60%) so the title sits on a calm field.
- **Backgrounds:**
  - 16:9: `keyart-01-v2-4k.png`, unchanged from v2.
  - 9:16: the same 0.90 crop as the poster (2000×3000 intermediate), which gives a larger object.
- **"Noto→JBM".** The v2 custom templates already named JBM. The Noto risk was `media compose`/`release` falling back to `template=title-band`. These v3 covers are rendered directly from the fixed JBM templates, so no Noto path exists.
- **Advisory (I).** TikTok profile grids crop covers to centre 3:4, which keeps y 12.5–87.5%. The title (y 74.6–82%) survives. The subtitle and kicker (y 87–95%) are cropped in the grid view, as in v2. Raising the block would cover the standing figure. Left as is.

## 5. Checks: every file passes (M)
- **Every metrics file:**
  - `allFontFamiliesExact`, `allCopyExact`, `allAllowedChars`, `noPua`, `noCJK`, `allAdvanceProbe` (0.6em advance holds, so no fallback was used), `noOverflowClip`, `allInFrame`, `allInSafe` (cards and covers 5%; poster 4% / 1.5%), and `viewportMatchesRender` are all true.
  - `maxAbsCentreOffsetPx` ≤ 0.01.
  - Every used weight passes `document.fonts.check` (300/400/500/600/700/800 as used).
- **Glyph audit.** fontTools cmap of `JetBrainsMonoNLNerdFontMono-Regular.ttf` over the union of all rendered text:
  - Non-ASCII set = `U+00B7 ·`, `U+00D7 ×`, `U+2014 —`, `U+25A0 ■`, `U+25A1 □`.
  - All are in the font; 0 PUA, 0 CJK, 0 missing.
  - `■□` were explicitly required for card D. No `▮▯●○` are used (the card F dots are CSS).
- **OCR** (r30 method: DOM rect crop, pad 16, scale ≤4×, threshold sweep {30,50,65,80} × {gray, max-channel} × {1.0, 0.6 scale} × psm {7, then 6}; pass = ratio ≥ .88 ∧ worst word ≥ .6 ∧ digits equal; dot leaders collapsed):
  - **Every line passes on all 13 metrics files.** Minimum ratio 0.964, on card E's leader row.
  - Re-run on the final JPGs (not the PNGs): youtube 3/3, vimeo 3/3, x 5/5, poster-web 7/7.
  - Needed beyond strict r30: psm 6 (cover-tiktok title line 1 fails psm 7 with letter splitting but reads exactly in psm 6), and the max-channel mode (crimson `WAR`).
- **Clipping.** `scrollWidth ≤ clientWidth` on every element. Every line rect is inside the frame and safe area. The poster legal line no longer breaks mid-word.
- **Brand hygiene.** `rg -i 'dualsense|playstation|sony|golden gate|kubrick|hal 9000'` over `work/dawn/v3/cards work/dawn/v3/covers` returns 0 hits.

## 6. Rebuild
```
cd /fast/scratch/dawn-v2/tmp/p-cards
python3 cards.py            # 6 cards → work/dawn/v3/cards
magick /home/vgpnk/Projects/ytchan/out/dawn-of-the-planet-of-the-agents/assets/images/poster-bg-v2-8k.jpg -crop 5990x8986+333+699 +repage -filter Lanczos -resize 6656x9984! -quality 95 poster-bg-crop90-8k.jpg   # deleted after use to save /fast space
python3 poster.py           # 2000 then 6656 (or: python3 poster.py 2000)
python3 covers.py           # youtube/vimeo/tiktok + x copy
python3 finalize.py         # sidecars, 8K PNG copy, gold-ink checks, inventory
```

## Summary
1. **Title cards.** I built 5 cards (b-v3, c-v3, d-age1, e-halcyon, f-end) and the end slate, all 1920×1080 in JetBrains Mono only, each with an r30-shape `.metrics.json`. Every file passes font, glyph, clipping, safe-area and OCR checks, and lines are centred to within 0.01 px.
2. **Poster v3.** It uses a 0.90 crop of the v2 background, which gives an object height of about 50.7% with the moon +0.61% W off the ring axis. Detail measures D_native 17.58 / D_4k 22.16, under the gate of 25, so the 6656×9984 JPG (14.9 MB) and PNG (63 MB) are labelled print-surrogate, not true 8K. The 2000×3000 web edition (1.3 MB) is the one to ship.
3. **Covers.** youtube 3840×2160 (2.35 MB), vimeo 1920×1080, and tiktok 1080×1920 (436 KB), with x a byte copy under 5 MB. They come from new balanced JBM templates in `work/dawn/v3/covers/templates/`. The v2 stranded `BEGUN.` is gone (now 19+19 characters), and the subtitle's offset from centre drops from −14.5 px to −6.0 px at 3840; what's left comes from the trailing period's glyph shape.
4. **Glyph audit.** Across all text, the only non-ASCII characters are `· × — ■ □`, all present in the font, with zero PUA, CJK or missing glyphs. OCR passes on every line of all 13 metrics files and on the final JPGs.
5. **Harness bug.** Chromium `--dump-dom` measures with a viewport 143 px shorter than `--screenshot` renders. It's fixed here (`viewportMatchesRender:true`), and r30 needs the same fix for any layout that uses vh or vmin.
