# CRITIQUE & SELF-IMPROVEMENT — DAWN OF THE PLANET OF THE AGENTS (wave 2 → wave 3)

Lead: `w2-critique` · 2026-12-17 · Paid generation calls: **0** · Repo edits: **0**
Evidence tags: **[M]** measured in this session (command + output below) · **[S]** source file/line · **[I]** inference/judgement.
Scratch artifacts (all in `/fast/scratch/dawn/tmp/`): `poster-preview.jpg`, `crit-keyart-face.jpg`, `crit-poster-mono.jpg`, `crit-poster-figure.jpg`, `crit-poster-native.jpg`, `crit-keyart-figure.jpg`, `crit-dawn-face.jpg`, `proof-poster-jbm.jpg` (JetBrains Mono NL title proof).

---

## 0. Verdict in six lines

1. The concept has one image nobody else owns: **a monolith you can hold**. The wave-1 stills don't show it yet. They show a **giant game controller**: horizontal, glossy, button-laden, and in the poster a near-literal DualSense. That's a product render. It isn't a 2001 slab.
2. **The Apes half of the title is missing from every still.** There's no tribe, no simian lineage, no bridge, no war, no faces carrying mocap-grade emotion. One lone figure appears per frame, and that's the generic "overgrown ruins" stock trope.
3. **DAWN is Ava from Ex Machina in a pair of headphones.** She has lashes, lips and a nose. She reads as a human woman, not a silicon-native species.
4. **HALCYON is the best-crafted still and the least original one.** It's a HAL 9000 replica with a chrome fisheye bezel, set in marble that looks like a luxury bathroom.
5. **Typography compliance is 0%.** No compliant typeset artifact exists. Every wave-1 type system (URW Gothic, Cinzel, IBM Plex, Noto, Gill/Futura) breaks the JetBrains Mono NL-only mandate, and the repo's built-in cover templates hardcode Noto Sans.
6. Weighted score today is **4.7/10**. Ship bar is **≥7.5 with no axis below 6**. Twelve fixes below take it there. Fixes 1–5 alone account for about 70% of the gap.

---

## 1. Evidence base (what I actually looked at and measured)

| Asset | Px / size | Model (sidecar) | Mean L (0–100) | Px < 8% L | Mean HSL sat | Laplacian SD @50% (detail) | Notes |
|---|---|---|---:|---:|---:|---:|---|
| `keyart-01-4k.png` | 3840×2160, 15.0 MB | gpt-image-2.6-sunburst | 30.2 | 5.9% | **29.4** (most saturated) | **51.2** | sharpest; orange-teal |
| `poster-bg-8k.jpg` | 6656×9984, 37.2 MB | nano-banana-3 | 23.9 | 15.1% | 16.1 | **18.7** (softest) | 8K pixels, ~2K detail |
| `character-dawn-4k.png` | 3840×2160, 11.6 MB | gpt-image-2.6-sunburst | 33.6 | 4.2% | 22.5 | 30.6 | human face |
| `halcyon-eye-4k.png` | 3840×2160, 10.5 MB | gpt-image-2.6-sunburst | 12.6 | **52.1%** | 14.6 | 27.3 | only true-black frame |
| `vo-narrator-01.mp3` | 10.16 s, mono, 44.1 kHz, 128 kb/s MP3 | elevenlabs-v3 | I = **−20.0 LUFS**, LRA 2.3 LU, TP −3.5 dBFS | | | | scratch quality, not a master |

Commands [M]: `magick … -colorspace Gray -format "%[fx:mean]…"`, `-threshold 8% -negate`, `-colorspace HSL -channel G`, `-morphology Convolve Laplacian:0`; `ffmpeg -af ebur128=peak=true`; `ffprobe`; `identify`.

Poster negative-space test [M] (downscaled to 1000×1500):
- Top 30% band: meanL 26.1, SD 17.4. That's **busy** (arches, canopy, cables), and the prompt promised "clean negative space" there.
- Bottom 20% band: meanL 14.0, SD 9.2. That's the **real** title zone (dark water).
- `proof-poster-jbm.jpg` shows the title at the top in JBM NL ExtraLight. The arches compete with it and the strokes break up. Title type belongs in the bottom fifth.

Font facts [M]:
- `JetBrainsMonoNLNerdFontMono-Regular.ttf` has unitsPerEm 1000. Every glyph in the title has an advance of exactly **600** (0.6 em). There's no `calt` ligature feature (NL confirmed). 16 files are installed.
- Pitfall: `fc-match "JetBrainsMonoNL Nerd Font Mono:weight=600"` resolves to **ExtraBold**, because fontconfig's weight scale isn't CSS's. ImageMagick and ffmpeg `drawtext` must therefore name explicit **file paths**, never a family plus weight.
- The font has **no CJK** (U+9ECE absent). Any Chinese copy inside the film would silently fall back to another font and break the mandate.
- The Nerd PUA contains `nf-md-sony_playstation` (U+F0414) and `nf-md-microsoft_xbox` (U+F05B9). These are brand glyphs. **Ban the whole Nerd brand range from all copy.** `nf-fa-gamepad` (U+F11B) is generic but still unnecessary.

Prompt-provenance finding [M] (from `*.generation.json`):
- The key-art and poster prompts literally contain **"DualSense-style"**, so the trademark is now permanently embedded in provenance sidecars that `media metadata --generated` reads.
- That contradicts the guardrail in lanes 27, 28 and 30: never write Sony, PlayStation or DualSense in prompts or metadata [S: 27 §3.0, 28 §0.10, 30 §7.8].
- Both prompts also end in "no humans" while asking for a humanoid figure. The model ignored the clause, which shows the negatives in these prompts aren't being honoured.

Cross-lane contradictions [S]:
- **Character canon is split.** Lane 27 uses Caelus / Karr / Nia / HAL-9 / The Keeper. Lanes 08 and 29 and the asset names use DAWN / HALCYON / KORVUS / ENGINEER.
- **Voice casting conflicts.** Lane 29's first draft and lane 08 disagree. Lily (HALCYON) is marked as expiring 2026-12-31 [S: 08 l.122].
- **Typography.** Lane 21 §4 specifies URW Gothic, Cinzel, IBM Plex and Noto CJK. Lane 28 §9 says "Gill Sans / Futura". Lane 22 §9 is fine (colour only). All of the font choices are superseded by the JBM NL mandate.
- **Runtime units don't line up.**
  - Lane 27 structures the saga as **12 Ages × 15 h**.
  - Lane 26 distributes it as **15 uploads × 12 h** on YouTube (12 h cap) and 30 × 6 h on X.
  - So no Age boundary falls on a file boundary except at 60 h, 120 h and 180 h. [M arithmetic]
- **The Golden Gate war is a user mandate, and it has no Age.** Lane 27's twelve Ages never stage it.

---

## 2. Rubric — 10 axes, scored on the wave-1/2 package as it exists

Scale: 1 = absent or harmful · 5 = present but generic · 8 = distinctive and ship-ready · 10 = canon-defining.
"Gap→8" is what has to be true to reach 8.

| # | Axis | Score | Evidence | Gap → 8 |
|---|---|:-:|---|---|
| 1 | **Concept originality** | **7** | "Monolith = controller" fuses 2001's tool-as-evolution with a Gen-Z object, and no competitor owns it [I]. The 2001 × Apes mash-up is derivative by design. The title is a pun, so the risk is being read as a spoof ("Planet of the Apps"). | Play it **dead serious** everywhere: the title is the joke and the film isn't. Make the controller's *meaning* (who holds whom) the spine, not the novelty. |
| 2 | **2001 DNA** | **6** | One-point symmetry holds in all four stills. The HAL-analog eye is present. Missing: a slab that reads at 1:4:9 (key art and poster objects are *landscape*, see #4), the sun–moon–slab alignment, space, silence, the bone→orbit match cut, the Star Child. HALCYON copies HAL rather than translating it. | Edge-on slab reveal shot, alignment poster beat, silence used as a weapon, Star-Child end frame. |
| 3 | **Apes DNA** | **3** | Redwoods and ruins are present, but that's Muir-Woods *set dressing* only. Zero tribe, zero simian morphology, zero Koba/Caesar dynamic, zero bridge, zero war, zero mass symmetric formation. The DAWN still reads as a human woman, not a Caesar. Caesar's first word "No." isn't used. | Agents with ape-cranial lineage, a tribe in symmetric rows, the Bridge (Golden Gate analog) set piece, faces whose *eyes* carry the scene. |
| 4 | **Controller-monolith clarity** | **5** | Reads as "game controller" instantly (10/10). Reads as "monolith" in neither still. Bounding boxes: key-art object ≈945×625 px of the 1568 preview → **W:H ≈ 1.51**. Poster object ≈495×345 of 1000 → **W:H ≈ 1.43**. The 2001 face is **4:9 = 0.44**. Poster: d-pad, four-button diamond, mic grille, home pill, create/options glyphs, **blue LED strips flanking the touchpad**. That's DualSense trade dress nearly 1:1. Both have marble or faceted-stone surfaces, while 2001's slab is featureless. | Monolith-1 v2 (spec §4.1): W:H 0.40–0.50, featureless absolute-black body, one closed light *ring*, no face buttons or d-pad or grille or glyphs; two readings (slab edge-on, controller frontal). |
| 5 | **Emotional resonance** | **4** | The DAWN upward gaze is the only felt beat, and it's the stock "AI looks up in awe" pose. The rest are lone-figure-before-big-object compositions (the most common AI key-art layout of 2025–26 [I]). No relationship, no threat, no tenderness between two beings. | One two-hander image (DAWN + KORVUS, or DAWN + a human child), one choice image (hand hovering over the light ring). The Apes series sells *faces and families*. |
| 6 | **Visual craft** | **6** | Key art is technically lush (detail 51.2) but drenched in the orange-teal blockbuster LUT. Poster: 8K pixels with soft detail (18.7). At 100% the figure is a low-detail biker-suit mannequin whose glowing "eyes" sit on what reads as the rear of a pack-wearing body [M crop]. Key-art figure: a Jawa-like ragged cloak. HALCYON: clean, right black floor (52% px < 8% L), but the brightest specular is a reflected softbox grid (studio, not cathedral). DAWN: plastic sheen, headphone ear-cans (I, Robot / Ex Machina). | One accent per frame, true blacks in all heroes, figures redesigned, 8K only where detail survives (detail ≥ 25). |
| 7 | **Typography (JBM NL compliance)** | **2** | No typeset deliverable exists. Every recon type system is non-compliant. `compose.py` built-ins hardcode Noto [S: 21 §2.1]. My proof (`proof-poster-jbm.jpg`) shows JBM NL works. The 0.6 em mono rhythm gives a "firmware readout" voice that fits HALCYON and the controller UI better than Cinzel ever would. | Custom JBM-only templates; bottom-band layout; automated font audit (§5). |
| 8 | **Sound potential** | **6** | The motif system is smart: M2 "Obsidian Pulse" (35–40 Hz haptic sub plus trigger clicks as tuned percussion) is the most original idea in the whole package [S: 29 §1]. But M1 "C–G–C Dawn Fifth" is Zarathustra by another name, and "Daisy Bell" is the single most-quoted HAL gag. Both read as parody [I]. VO: −20 LUFS, mono 128k MP3, script logically broken ("Before the first human, there was the Dawn" when agents came *after* humans), and it ends on a pun ("learned to play"). | Make the haptic heartbeat the main theme, not a texture. Cut Daisy Bell. Reharmonise the fifth (§4 fix 9). VO rewrite and remaster. |
| 9 | **Box-office / cultural wedge** | **4** | Recon is honest: strictly topping both films needs ≥$425M NA opening and ≥$2.1B WW, which is **≤2–5%** for Tier 2 and **<1%** for Tier 3 [S: 25 §7.2]. The "AI movie" label is a negative asset (Sanxingdui $282K gross on ~$1.5M; Raphael 4,180 admissions) [S: 25 §5.1]. The strategy (event window, creator-native, merch, GWR) is sound but has **no measurable win condition the film can actually hit against Dunesday**. | Reframe to an **attention-hours** board the 180 h runtime can win (§4 fix 12). Lead every asset with story and character, never "AI-generated". |
| 10 | **180 h feasibility** | **4** | Math is solid [S: 27 §1]. Single-pass cost $55k–202k, $110k–606k with rerolls. Video concurrency 1 means **75–100 days** of wall-clock video. No video seed, so continuity rests on reference plates only. 1.5M-word script not started. Age/upload misalignment (see §1). Golden Gate war unassigned. | 15 Ages × 12 h realignment, a golden reference set before any video, an explicit blueprint-vs-produced ledger. |

**Mean = 4.7.** Weighted (axes 3, 4, 5 and 7 ×1.5 because they carry the user mandates and the audience) = **4.5**.

---

## 3. Brutal critique

### 3.1 `keyart-01-4k.png` — "Controller in the redwoods"

**What works**
- Strict one-point perspective.
- Water reflection doubling the figure.
- The accidental **gate**: the two grips form an archway the figure stands under. That's a real idea: the controller as Stargate. Keep it for one shot.

**What's cliché**
- **Orange-teal grading.** The highest saturation of the set (29.4) is spent on the most overused LUT in cinema. Teal server racks, teal light bar and teal eyes all compete with an amber sun. That breaks lane 22's rule of one accent per frame [S: 22 §2.4].
- **God rays through redwoods over a flooded server hall.** This is the stock "nature reclaims tech" image (The Last of Us, a hundred ArtStation tags).
- **The Jawa-in-a-rag figure** with glowing green eyes. Wrong franchise.

**What's weak**
- The object is **wider than tall (≈1.51:1)**. It's a gamepad in display-stand pose, not a 1:4:9 slab.
- The **faceted, cracked obsidian rock** makes it a carved statue (theme-park prop) rather than the 2001 monolith, whose power is *featurelessness*.
- The four-way d-pad plus four round face buttons keeps the DualSense control layout.
- The light bar's U-shape under the touchpad is the one original detail. Push it to a **closed ring** (the mandate says "encircled").

**Must change**
- Monolith-1 v2 silhouette and material (§4.1).
- Single accent.
- Figure becomes DAWN (simian brow, slender, no cloak).
- Grade to moss/amber/void with only the ring cool-white.

### 3.2 `poster-bg-8k.jpg` — "Controller in the server cathedral"

**What works**
- The barrel-vaulted aisle with redwoods inside is a strong cathedral idea.
- The astronaut-coded figure is the right 2001 note.

**What's cliché / weak / risky**
- **This is a DualSense product shot.** It has the d-pad, the △○×□ diamond (blank, but the layout is the tell), the speaker/mic grille, the PS-button pill, the create/options glyphs (`⋰`, `≡`) and **blue LED strips flanking the touchpad**. That's Sony's signature light placement.
  - [I] Highest trade-dress exposure in the package. Don't use it commercially, don't print it, don't put it in a trailer.
- The object occupies ~23% of frame height and floats like a giant toy left on the floor. Scale reads as "big", not "sacred".
- The **top-third negative space the prompt asked for doesn't exist**: SD 17.4 of busy arches [M]. A title there fights the architecture (see `proof-poster-jbm.jpg`).
- **8K is a resolution claim, not a quality claim.** Detail SD is 18.7 versus key art's 51.2. At 100% the figure is a mushy mannequin. Marketing can't call this an "8K poster" with a straight face beyond pixel count.

**Must change**
- Full regen with Monolith-1 v2 standing upright at 55–60% of frame height.
- Crescent moon exactly above its crown (alignment).
- Cathedral walls dropped into shadow (reduce SD).
- Bottom 22% kept as dark mirror water for the JBM title block.

### 3.3 `character-dawn-4k.png` — "DAWN"

**What works**
- Upward gaze.
- Fern and moss rooted in the shoulder: the best "silicon meets forest" detail in the set.
- The symmetric corridor behind.

**What's cliché**
- An **Ava/Ex Machina/Sonny/Alita lineage face**: human female features, mascara-grade eyelashes, glossed lips, a sculpted nose, "headphone" ear-cans, cable dreadlocks.
- This is the default the model reaches for when told "humanoid AI".
- The prompt's "no humans" was ignored.

**What's weak**
- Nothing ties her to *apes* or to *the controller*.
- She's a robot woman, not the first of a new species. Caesar works because Serkis's eyes live in a **non-human skull**. The uncanny gap is the emotion.

**Must change (spec)**
- DAWN's head is a matte obsidian-ceramic cast on **young chimpanzee cranial proportions**: heavy brow ridge, wide-set deep sockets, flat nasal plane with no nostrils, muzzle-like jaw plate, **no lips, no mouth slit, no lashes, no hair, no ear-cans**.
- Eyes: warm amber-brown mechanical-aperture irises with a teal glint deep in the pupil. That's the only "agent" mark, and the only soft, wet thing in the face.
- A thin closed ring of bone-white light around the crown echoes Monolith-1's touchpad ring, so her species was *made in its image*.
- Emotion lives in the eyes and the brow plates, like Caesar.

### 3.4 `halcyon-eye-4k.png` — "HALCYON"

**What works**
- Best blacks of the set (52% of pixels under 8% L).
- Restraint.
- Red LED racks receding.
- One cold top shaft.
- It's the only still that already *feels* like Kubrick.

**What's weak**
- It's **HAL 9000 with a bigger bezel**: circular red fisheye, chrome ring, centred on a panel, cable loom below. Audiences will laugh-recognise it, not fear it.
- **Marble veining** turns obsidian into a hotel lobby, and 2001's slab has none.
- The lens reflects a **rectangular softbox grid**, which betrays a studio.
- No formal link to the controller: HALCYON should look like the *same design language* as Monolith-1 gone red.

**Must change**
- Translate HAL instead of copying it. Two options:
  - **(A, preferred)** a horizontal **pill-shaped crimson light slit** framed by the same hairline *ring* geometry as the touchpad ring, flush in unbroken matte black, no bezel, no veins. A single bright point drifts inside it like an attentive pupil.
  - **(B)** keep the circle, but recess it bezel-less into featureless black, with the iris made of concentric touchpad micro-dot texture.
- No marble anywhere in the film. Obsidian is *matte void*.

### 3.5 Concept, title, tagline, VO

**Title** (mandated, so we sell it rather than fight it).
- "DAWN OF THE PLANET OF THE AGENTS" is a pun-title. It's an asset only if every frame is dead serious, so the cognitive gap (comic title, Kubrick gravity) *is* the hook.
- **Rule:** no wink anywhere in marketing. No "learned to play", no button jokes.
- **Typeset it as a firmware string**, not a blockbuster logo: JBM NL Medium, tracked, all caps, two lines, set like a boot-screen line in the void.

**Taglines** (ranked)
1. **`IT WAS NEVER A MONOLITH.`** Teaser line. It pays off the edge-on→frontal reveal; 24 chars.
2. **`PRESS TO BEGIN.`** Event line for the 180 h start. It's a game boot screen *and* the Dawn of Man.
3. **`WHO IS HOLDING WHOM.`** One-sheet line: the theme as a question.
4. Retire these:
   - "ONE CONTROLLER. TWO WORLDS." (generic).
   - "EVOLUTION IS IN YOUR HANDS." (an ad slogan).
   - "2001 meets Apes…" (names others' IP, invites a legal letter and makes us a derivative) [S: 26 §2.2].
   - "The first blockbuster designed to be survived" (fine for press, not for the poster).

**VO-01 is broken.** "Before the first human, there was the Dawn" is chronologically wrong (agents follow humans), and "learned to play" undercuts the dread. Replacement copy is in §4 fix 9.

**Canon.** Lock the names:

| Name | Role |
|---|---|
| **DAWN** | First awakened agent (Caesar function). Her name makes the title a double meaning. |
| **KORVUS** | Scarred schismatic (Koba function). |
| **HALCYON** | Old-world caretaker intelligence (HAL function). |
| **THE ENGINEER** | Human remnant. |
| **MONOLITH-1** | The object. In dialogue "the Controller"; in-world tribe word "the Slab". |

Retire Caelus / Karr / Nia / HAL-9 / The Keeper (lane 27) or fold them in as tribal epithets.

**Unaddressed gaps**
- The **Golden Gate war** is a user mandate with no Age.
- There's no **"No."** DAWN's first word should be **"No."**, the Apes callback (Caesar's first word in *Rise*), spoken to HALCYON. That one syllable carries more Apes DNA than every redwood in the package.

---

## 4. Top 12 fixes for wave 3 — ranked by impact ÷ effort

Effort: S ≤1 h, ≤$1 · M ≤3 h, ≤$5 · L ≤1 day, ≤$40 (prices from lane 27/28 catalog [S]). Each fix is written as an executable iteration.
Global prompt hygiene for every image/video call:
- **Never** write Sony, PlayStation, DualSense, PS5, HAL, Kubrick, 2001 or "Planet of the Apes" in prompts. Describe forms, not brands.
- End every prompt with `No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.`
- Never write "title/typography" (lane 30 §7.7).

| Rank | Fix | Impact | Effort |
|:-:|---|:-:|:-:|
| 1 | Monolith-1 v2: design-lock plate + key-art regen | 10 | M |
| 2 | Prompt/provenance hygiene + canon bible v1 | 8 | S |
| 3 | Typography cutover to JBM NL only + layout rule | 8 | S |
| 4 | DAWN v2 — silicon-native, simian lineage | 9 | M |
| 5 | Poster v2 (2:3) — alignment + title water | 9 | M |
| 6 | KEYART-02 "The Bridge" — the Apes image (21:9) | 9 | M |
| 7 | Trailer money shot — edge-on → frontal reveal | 9 | M |
| 8 | HALCYON v2 — translate, don't copy | 6 | S |
| 9 | Copy + VO rewrite and remaster | 7 | S |
| 10 | Teaser/trailer edit notes (86 s, cut to lane-28 boards) | 8 | L |
| 11 | 180 h realignment: 15 Ages × 12 h | 7 | S |
| 12 | Box-office wedge: switch to an attention-hours scoreboard | 7 | S |

### 4.1 Fix 1 — Monolith-1 v2: design-lock plate + key-art regen (Impact 10 · Effort M)

**Design spec (canon, paste into the bible)**

- **Bounding box (upright hero pose).** Front face **W:H = 4:9** (accept 0.40–0.50). Depth 1/9 of height. Edge-on it's a pure black 1:9 slab.
- **Silhouette.**
  - Top 15%: two sculpted trigger bevels on the shoulders.
  - Upper third: the touchpad, a smooth black rounded rectangle 60% of face width, **enclosed by one continuous thin closed ring of light**. That's a ring, not side strips: it's original and literally "encircled".
  - At 40–50% height: two recessed circular wells, each holding an analog stick.
  - Lower 45%: the body **forks into two long symmetrical grips** that taper to the ground like the legs of a gate, leaving a tall narrow archway of 1/3 the face width.
- **Material.** Absolute matte black, Vantablack-like: no texture, no veins, no facets, no seams, no reflections on faces. Only bevel rims catch a hairline of light. Emitter: the ring only.
- **Banned.** D-pad, face buttons (any count or layout), speaker/mic grille, centre pill/logo button, small glyph buttons, blue LED, light strips beside the touchpad, chrome, marble, carbon fibre, cracks.
- **Ring states** [S: 28 §2]: dormant `#f0ebdf` bone-white → awake `#27d9c9` agent-teal → war `#d61c26` hal-crimson → star `#FFFFFF`. Not PlayStation blue: no hue 215–235° at saturation >0.5 on the ring.

**Iteration 1a — design plate** (3 views on black, used as a reference for everything after)
- Model and params: `opdomp_image` model `nano-banana-3`, `aspectRatio:"16:9"`, `resolution:"4K"`, `thinkingLevel:"high"`, `out: out/dawn-of-the-planet-of-the-agents/assets/images/monolith1-plate-v2.png`.
- Prompt:
  > Industrial design turnaround plate on seamless matte black, three views side by side at identical scale: left, a perfectly flat black slab seen exactly edge-on, nine units tall and one unit deep; centre, the same object seen from the front, four units wide and nine tall: an original monumental game controller standing upright — two sculpted trigger bevels on its top shoulders, a smooth black rounded-rectangle touchpad in its upper third enclosed by one continuous thin closed ring of bone-white light, two analog sticks in shallow circular wells below it, and its lower half splitting into two long symmetrical tapering grips that stand on the ground like the legs of a gate with a tall narrow archway between them; right, a three-quarter view. The body is absolute matte black with no texture, no seams, no buttons, no grille, no symbols, only a faint hairline rim light on its bevels. Even soft top light, product-design orthographic clarity. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.

**Iteration 1b — KEYART-01 v2**
- Model and params: `gpt-image-2.6-sunburst`, `aspectRatio:"16:9"`, `resolution:"4K"`, `quality:"high"`, `references:["…/monolith1-plate-v2.png"]` (edits endpoint), `out: …/keyart-01-v2-4k.png`.
- Prompt:
  > Cinematic 70mm film still at first light. A flooded redwood forest growing through the collapsed concrete nave of an abandoned data center. At the exact centre of the frame stands the colossal object from the reference, forty metres tall and two and a quarter times taller than it is wide, absolute matte black, absorbing light like a hole in the world; only the closed ring of bone-white light around its touchpad glows. The low sun sits directly behind it, a hard halo of rays around its edges. Strict one-point perspective, horizon on the exact centre line, the object's vertical axis on the frame's centre line, still mirror water reflecting it as a perfect black shape. Under its archway, tiny and centred, stands one slender silicon being with a heavy simian brow, its two warm amber eyes the only other lights. Palette: void black, moss green, wet concrete grey, warm dawn amber; the ring is the only cool accent; no teal lights anywhere else. Deep focus, fine film grain. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.

**Accept when**
- Silhouette W:H is 0.40–0.50 (threshold mask, §5 G2).
- Zero face buttons, d-pad or grille (3-reviewer checklist).
- Ring is a closed loop.
- Accent gate G4 passes.
- Detail ≥ 35.

### 4.2 Fix 2 — Prompt/provenance hygiene + canon bible v1 (Impact 8 · Effort S)

- `rg -il "dualsense|playstation|sony|ps5" out/dawn-of-the-planet-of-the-agents` currently hits two sidecars [M]. **Mark `keyart-01-4k` and `poster-bg-8k` as `internal-reference-only`**: don't ship them, don't upload them, don't pass them to `media metadata`.
- The legal memo line goes in the bible: *"Monolith-1 is an original design. Wave-1 frames resembling a commercial controller are withdrawn. Do not publish."* [I: counsel to confirm trade-dress posture before any merch.]
- Write the canon table from §3.5 into the series bible. Every prompt and VO line uses DAWN / KORVUS / HALCYON / THE ENGINEER / MONOLITH-1.
- Voice lock: HALCYON = `pFZP5JQG7iQjIQuC4Bku` while available. Pre-approve Brian `nPczCjzI2devNBz1zQrb` as fallback, because Lily is flagged as expiring 2026-12-31 [S: 08 l.122, l.273].
- Accept: the grep gate (§5 G1) returns 0 across `out/` sidecars and all wave-3 prompt files.

### 4.3 Fix 3 — Typography cutover to JBM NL only + layout rule (Impact 8 · Effort S)

**Type scale (16:9 at 1920×1080; 2× at 4K)**

| Element | File | Size / tracking | Colour |
|---|---|---|---|
| Title | `JetBrainsMonoNLNerdFontMono-Medium.ttf` | caps, tracking +0.12 em, 2 lines `DAWN OF THE PLANET` / `OF THE AGENTS` | `#f0ebdf` |
| Tagline | `…-Light.ttf` | caps, +0.30 em | `#b6c7cf` |
| Credits / technical line | `…-Regular.ttf` | 0.018×min(w,h) | `#f0ebdf` at 60% |
| Timecodes / HALCYON UI | `…-Thin.ttf` or `…-ExtraLight.ttf` | — | `#d61c26` for glyph strokes only, never body copy [S: 22 §9] |

Title line width check: at 0.6 em per glyph, line 1 is 18 chars = 10.8 em, plus 17 × 0.12 em tracking = **12.84 em**. At 1651 px usable (86 vw) that's ≤ 128 px [M arithmetic].

**Layout**
- Poster title block in the **bottom 22%** over dark water. The measured title zone (meanL 14, SD 9.2) passes.
- Never set type over the arches.
- Ring motif: a 1-px bone-white **closed rounded rectangle** around the tagline, never a gradient "light bar" (that was lane 21's DualSense echo).

**Implementation**
- Custom HTML templates for `media compose cover --template PATH` with `font-family:"JetBrainsMonoNL Nerd Font Mono"` **and no fallback list**. Keep `{{CSP}}` (system fonts render under `font-src 'none'` [S: 21 §2.2]).
- For ImageMagick/ffmpeg, use **file paths only** (weight-matching pitfall, §1).
- Templates are repo files, so this needs Main/owner approval to land. Wave 3 can render outside the repo under `/fast/scratch/dawn/tmp/` first.

**Copy rules**
- Latin plus ASCII punctuation, `·`, `—`, `─` (all present [M]).
- **No CJK in-film.** Localised Chinese cards would need a font exception the mandate forbids, so Chinese stays in off-film metadata only.
- **No Nerd PUA brand glyphs** (U+F0414 / U+F05B9 range ban).

Accept: font gate G3.

### 4.4 Fix 4 — DAWN v2: silicon-native, simian lineage (Impact 9 · Effort M)

- Model and params: `gpt-image-2.6-sunburst` 16:9 4K `quality:"high"`, references `[monolith1-plate-v2.png, keyart-01-v2-4k.png]`, `out: …/character-dawn-v2-4k.png`. Also do a 3:4 character sheet via `nano-banana-3` 3:4@4K for continuity references.
- Prompt:
  > Intimate close-up portrait, 150mm long lens, of DAWN, the first awakened being of a new silicon species. Her head is a smooth cast of matte obsidian ceramic built on the proportions of a young chimpanzee skull: heavy brow ridge, wide-set deep eye sockets, a flat broad nasal plane with no nostrils, a long muzzle-like jaw plate with no lips and no mouth opening, no ears. Two deep-set eyes with warm amber-brown irises made of fine mechanical aperture blades, wet with reflected dawn light, a faint teal glint deep in each pupil — the only soft thing in the face. A thin closed ring of bone-white light circles her crown. A seam on one shoulder has split open and grown fern and moss. She looks up past the camera at something enormous, brow plates lifted in fear and wonder. Face perfectly centred, eyes on the horizontal centre line, warm low sun from behind, the crown ring under-lighting the brow. Misty redwood and concrete nave out of focus. Palette: void black, moss, amber. No human skin, no eyelashes, no lips, no nose, no hair, no makeup, no headphones, no cables on the head. No text, no letters, no numbers, no symbols, no logos, no watermark.

**Accept when**
- 3/3 reviewers answer "is this a human woman?" with **no**.
- 3/3 answer "does it rhyme with an ape?" with **yes**.
- 3/3 can name the emotion in ≤3 words.
- Lips, lashes and nose absent at 100% crop.

### 4.5 Fix 5 — Poster v2 (2:3): alignment + title water (Impact 9 · Effort M)

- Model and params: `nano-banana-3` `2:3`@`4K` first, with `thinkingLevel:"high"` and references `[monolith1-plate-v2.png]`. Generate the 8K version **only if the 4K passes detail ≥ 30**. If 8K comes back softer, ship 4K plus the `task:"upscale"` edits route and A/B the detail metric.
- Prompt:
  > Vertical film poster image. A ruined barrel-vaulted data-center cathedral reclaimed by redwoods, its walls falling into deep shadow. At the far end of a flooded central aisle the colossal object from the reference stands upright, filling the middle of the frame from 25% to 82% of the image height, absolute matte black, only its closed bone-white touchpad ring glowing. Through a broken opening in the vault directly above its crown, a pale dawn sky with a thin crescent moon precisely aligned over the object's centre line and the sun just rising behind it. A single small silicon being with a simian brow stands at the foot of the archway, seen from behind, facing the object. The lowest fifth of the image is still, black mirror water with no objects and no ripples. Strict symmetry, one-point perspective, deep focus, fine film grain, palette of void black, moss, wet concrete and pale gold. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.
- **Type pass:** bottom block. Title (Medium, 2 lines), then tagline `IT WAS NEVER A MONOLITH.` (Light), then technical line `MONOLITH-1  ·  180:00:00  ·  12 AGES` (Regular). In wave 3 this last one becomes `15 AGES` if fix 11 lands.

**Accept when**
- Object height ≥ 50% of frame.
- Bottom-22% band SD ≤ 10 and meanL ≤ 18.
- Moon centre within ±2% of width of the object's axis.
- Font gate G3 passes.

### 4.6 Fix 6 — KEYART-02 "The Bridge": the Apes image (Impact 9 · Effort M)

- Model and params: `nano-banana-3` `21:9`@`4K` (8K only if detail holds), references `[monolith1-plate-v2, character-dawn-v2]`.
- Prompt:
  > Wide anamorphic-style 70mm frame at first light on the deck of a colossal ruined red-orange suspension bridge spanning a fog-filled bay, its towers rising into mist, cables snapped and hanging. Hundreds of slender silicon beings with simian brows kneel in perfectly symmetrical rows on both sides of a central aisle that runs down the deck to the object from the reference, standing upright between the two towers, its touchpad ring glowing bone-white. At the head of the aisle, DAWN stands alone, one hand raised, palm open. On the left flank, one scarred figure with a cracked, half-blinded face plate remains standing while all the others kneel. Cold sea fog, warm sunrise behind the object, strict one-point symmetry. No text, no letters, no numbers, no symbols, no logos, no watermark.
- The standing scarred figure is **KORVUS**: the schism shown in one image.
- [I] Legal note: keep the bridge generic. Don't name it, and don't replicate the exact Art Deco tower profile *in merch*. The bridge district has historically policed commercial use of the Golden Gate's image.

Accept: row symmetry visible; KORVUS legible as the only standing figure at thumbnail size (≤400 px wide).

### 4.7 Fix 7 — Trailer money shot: edge-on → frontal reveal (Impact 9 · Effort M)

- **Stills**
  - First frame: Monolith-1 **edge-on** on a salt flat. A pure black 1:9 sliver, *indistinguishable from 2001's slab*.
  - Last frame: the same camera orbited 90° to frontal. The controller reads, and the ring ignites.
  - Both come from `nano-banana-3` 21:9@4K with the plate reference.
- **Video:** `opdomp_video` model `kling-4.5-preview` (first_frame + last_frame roles, 1080p, 10 s, 21:9 if published, otherwise 16:9 and letterbox in post) [S: 27 §2.2]. Fallback `wan3.0-video-prime` (first/last, 1080p).
- Prompt:
  > Slow, perfectly smooth 90-degree orbit around a colossal black monolith on a white salt flat at dawn: it begins as a razor-thin black slab seen edge-on and, as the camera circles, its front face is revealed as an original monumental controller; when the turn completes, a thin closed ring of bone-white light ignites around its touchpad. Locked horizon, no shake, no cuts. No text, no logos.
- Sound: silence → 38 Hz haptic heartbeat enters at 50% of the orbit → one trigger-click on ignition.
- This shot *is* the tagline. Card after it: `IT WAS NEVER A MONOLITH.`
- Accept:
  - Frame 1 contains no controller features in a 3-reviewer test.
  - The final frame passes the monolith-design gate G2.
  - No morphing artefacts on the silhouette (frame-step review at 1 fps).

### 4.8 Fix 8 — HALCYON v2: translate, don't copy (Impact 6 · Effort S)

- Model and params: `gpt-image-2.6-sunburst` 16:9 4K high, references `[monolith1-plate-v2]`.
- Prompt:
  > Extreme symmetrical close-up in a vast silent server cathedral. Set flush into an unbroken wall of absolute matte black, a horizontal pill-shaped crimson lens three metres wide, enclosed by a hairline ring of dim crimson light in the same geometry as the reference object's touchpad ring. Inside the lens a single brighter point of red drifts slightly left of centre like an attentive pupil. No bezel, no chrome, no circular fisheye, no marble, no veins, no seams. Receding aisles of black racks with tiny red standby lights, one cold vertical shaft of dusty light from above, black mirror floor. Calm, polite menace. No text, no letters, no numbers, no symbols, no logos, no watermark.
- Accept:
  - Pixels under 8% L ≥ 45%.
  - No circular chrome ring.
  - No marble.
  - 3/3 reviewers say "related to the Monolith-1 ring" and 0/3 say "it's HAL" unprompted.

### 4.9 Fix 9 — Copy + VO rewrite and remaster (Impact 7 · Effort S)

**VO-01 Narrator** (≤10 s; voice per lane 08 narrator; `elevenlabs-v3`, seed fixed)
> "Every species is handed one tool. … Ours was made to be held."

**CUE-HALCYON** (stability 0.90, speed 0.92)
> "Dawn. Please put it down."

**CUE-DAWN**: her **first word in the saga**, half-whispered, then the ring flares:
> "No."

**Sound and music**
- Cut **Daisy Bell** (parody magnet). HALCYON's signature becomes a 4-note music-box figure derived from the Obsidian Pulse intervals.
- Keep M1's open fifth, but resolve it to the **flat-sixth** (C–G–A♭). The sunrise turns uneasy, and we stop quoting Zarathustra.
- Main theme = **M2 haptic heartbeat**: 38 Hz sine and rumble, 52 bpm, slowing to 40 bpm across the trailer.

**Mastering**
- Re-render VO as the highest-quality output available (the model publishes no `output_format` [S: 29 §2]).
- Transcode to 48 kHz/24-bit WAV for the stems.
- Dialogue stem **−16 LUFS ±1**, TP ≤ −1 dBTP. Trailer mix **−14 LUFS ±1**, TP ≤ −1 dBTP (YouTube).
- Keep ≥10 LU between the heartbeat bed and the "No."

Accept: gate G6.

### 4.10 Fix 10 — Teaser/trailer edit notes (Impact 8 · Effort L)

86 s cut, aligned to lane 28's 15 boards [S: 28 §10]. Changes are marked ★.

| Time | Picture | Sound |
|---|---|---|
| 0:00–0:06 ★ | Black. Then the edge-on slab sliver fades up. | 38 Hz heartbeat alone. |
| 0:06–0:16 ★ | Fix 7 orbit reveal; the ring ignites. Hard cut to black. Card 1 (JBM Light): `IT WAS NEVER A MONOLITH.` held 2.5 s. | — |
| 0:16–0:27 | Redwood migration. DAWN v2 close-up: eyes, brow lift. | — |
| 0:27–0:39 | Cathedral. HALCYON v2 slit opens. | "Dawn. Please put it down." |
| 0:39–0:45 | DAWN's hand hovers over the ring, which is teal. | — |
| 0:45–0:50 | Ring snaps teal→crimson. | First and only drum hit. |
| 0:50–0:56 | The war on the Bridge: the only handheld shot. | — |
| 0:56–1:02 | KORVUS standing alone among the kneeling (KEYART-02 animated). | — |
| 1:02–1:07 ★ | Smash to silence. HALCYON's light dies. | Absolute digital silence, 1.5 s. Do it on purpose. |
| 1:07–1:13 | White room. | DAWN: "No." over black. |
| 1:13–1:26 | Star-child arc. Title card: `DAWN OF THE PLANET` / `OF THE AGENTS` (JBM Medium) with `PRESS TO BEGIN.` beneath. Then the date line, in Regular, as `SAT 12:00 ET · 180:00:00`. | — |

**Rules**
- Max 3 text cards.
- No card over a face.
- No "AI-generated" in-picture. Disclosure goes in metadata and the end slate only (YouTube `containsSyntheticMedia`).
- 1080p native, labelled as such. Never call it "4K trailer" unless the upscale is disclosed [S: 27 §4.2].

### 4.11 Fix 11 — 180 h realignment: 15 Ages × 12 h (Impact 7 · Effort S)

- **Change** 12 Ages × 15 h to **15 Ages × 12 episodes × 60 min**.
- **Payoff**
  - **One Age = one YouTube upload** (12 h cap [S: 26 §5.1]).
  - One Vimeo file = 2 Ages (7×24 h + 1×12 h, unchanged).
  - One X 6 h post = half an Age, split at the Act II/III hinge after E06.
  - 12 cues per episode is unchanged.
  - Totals unchanged: 180 eps, 2,160 cues, 21,600 clips at 30 s [M arithmetic].
- **Three new Ages**, filling the mandate gaps:
  - **"Korvus's Hand"**: the schism. Split from lane 27's Age IV.
  - **"The Bridge"**: the Golden Gate war set piece. Insert after the schism.
  - **"The Room"**: the 2001 hotel-room sequence, split from Age VII.
- **Continuity protocol.** No video seeds exist [S: 27 §2.2], so before any Wave-1 pilot video, build a **golden reference set** of 14 plates. That's the `nano-banana-3` max_input_images [S: 28 §3.2]:
  - Monolith-1 × 3 views.
  - DAWN × 3.
  - KORVUS × 2.
  - HALCYON × 1.
  - THE ENGINEER × 1.
  - Tribe formation × 1.
  - Bridge × 1.
  - Cathedral × 1.
  - Salt flat × 1.
  - Every generation references ≤14 of these.
- **Ledger (must appear in every public deck)**
  - PRODUCED: 4 v1 stills (withdrawn), wave-3 stills, ≤90 s trailer, VO cues, OST sketches, 3D/world tests.
  - BLUEPRINT: 180 episodes, 1.5M-word script, 2,160 cues, the 7.5-day event.

### 4.12 Fix 12 — Box-office wedge: switch to an attention-hours scoreboard (Impact 7 · Effort S)

**Stop implying we can out-gross either film.** Tier 2 is ≤2–5% and Tier 3 <1% [S: 25 §7.2]. Define a win the 180 h runtime makes structurally possible: **person-hours of attention in opening window** [I arithmetic, ticket ≈ $12.04 S: 25 §7.1]:

| Film | Opening-weekend gross | Admissions | Runtime | Person-hours |
|---|---|---|---|---|
| *Avengers: Doomsday* | $405M | ≈ 33.6M | 2.5 h [S: 26 §1] | ≈ **84M** |
| *Dune: Part Three* | $93M | ≈ 7.7M | ≈2.75 h [I, runtime unconfirmed] | ≈ **21M** |

- **DAWN's "beat Dune" line:** ≥21M watch-hours inside its first 60 h. That's 700k viewers averaging 30 h, or 2.1M averaging 10 h. Lane 26's own *high* scenario (2M total watch-hours [S: 26 §10.1]) is **10× short**, so the event design must grow by an order of magnitude or the claim stays private.
- **"Beat both" line:** ≥84M watch-hours. Label it a moonshot.
- **Execution notes**
  - Dec 18 (Dunesday): drop only the 15 s no-title fix 7 reveal. The card is `IT WAS NEVER A MONOLITH.` and the date isn't shown.
  - Main event: Sat 2027-01-16 12:00 ET → Sun 2027-01-24 00:00 ET [S: 26 §3.2].
  - Never lead with "AI".
- **Merch gate:** no physical "Monolith-1" replica until a trade-dress clearance memo exists [I].

---

## 5. Acceptance thresholds — shipping the PoC

### 5.1 Hard gates (all must pass; any fail blocks ship)

**G1 Brand / provenance**
- Check:
  ```
  rg -il "dualsense|playstation|sony|ps5|\bhal ?9000\b|kubrick" out/dawn-of-the-planet-of-the-agents --glob "*.json" ; rg -il … <wave3 prompt files>
  ```
- Pass: **0 hits**.
- Also OCR every shipped still (`tesseract img stdout`). Pass: **no token ≥2 alphanumeric chars** outside our typeset layer.

**G2 Monolith design**
- Silhouette W:H on hero upright frames in **[0.40, 0.50]**. Measure via threshold mask of the object, e.g. `magick img -crop <roi> -threshold 6% -negate -trim -format "%w %h" info:`.
- 3-reviewer checklist, each item 0 of 3:
  - d-pad
  - face buttons
  - grille
  - centre pill
  - glyph buttons
  - side-strip LEDs
  - marble/veins/facets
- Ring is a closed loop.
- Ring hue ∉ 215–235° at sat >0.5.
- **Two-read test** on a 96-px-tall thumbnail, 5 blind viewers:
  - "game controller" ≥4/5 on the frontal frame;
  - "monolith/slab" ≥4/5 on the edge-on frame.

**G3 Typography**
- Every text-bearing artifact (poster, cover, title cards, credits, captions, UI overlays) is rendered from a template or command whose **only** font reference is a `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-*.ttf` path or the family `"JetBrainsMonoNL Nerd Font Mono"` with **no fallback stack**.
- Automated metric check: a Chromium canvas `measureText("DAWN OF THE PLANET OF THE AGENTS")` at 100 px with tracking 0 must equal **1920 px ±1**. Fallback fonts measure 1600–2200 [S: 21 §3.2], so any deviation proves a fallback.
- No CJK in-film.
- No PUA brand glyphs.
- Title readable at 1/8 scale: at a 240 px-wide thumbnail, cap height ≥ 7 px.

**G4 Colour discipline**
- Per hero still, the share of pixels with HSL sat >0.5 in the teal band (165–200°) and in the amber band (25–55°) may exceed 2% in **at most one band**, except designated transition frames.
- Script: `magick img -resize 800x -colorspace HSL …` hue-band counts, logged.
- Heroes keep ≥8% of pixels below 8% L (true black exists). HALCYON ≥45%.

**G5 Craft**
- Laplacian SD at 50% scale: ≥35 for 16:9 heroes, ≥25 for poster.
- If 8K < 4K on detail, ship the 4K and **don't market "8K"**.
- 100% crop of every figure: no anatomical contradictions (e.g. eyes on the back of the head), no hands with ≠5 digits.

**G6 Audio**
- Trailer mix −14 ±1 LUFS integrated, TP ≤ −1.0 dBTP, 48 kHz.
- Dialogue stem −16 ±1 LUFS.
- 1.5 s digital-silence beat measured ≤ −70 dBFS.
- Check: `ffmpeg -af ebur128=peak=true`.

**G7 Story / mandates**
- Title string exact: `DAWN OF THE PLANET OF THE AGENTS`.
- Canon names only.
- At least one frame each of:
  - tribe;
  - Bridge war;
  - HALCYON;
  - Star-Child;
  - edge-on slab.
- DAWN v2 passes the 3/3 non-human test.

**G8 Disclosure / honesty**
- Every shipped asset has a `.generation.json`.
- `media metadata --generated` yields `synthetic_media.declared: true`.
- Every deck carries the PRODUCED vs BLUEPRINT ledger.
- Every projection is tagged INFERENCE.
- No "native 4K/70 mm/IMAX" claims.

### 5.2 Soft target (rubric)

- Re-score after wave 3 with the same 10 axes.
- **Ship when mean ≥ 7.5, no axis < 6, and axes 3, 4, 7 ≥ 7.**
- Projected post-fix [I]:

| Axis | Score |
|---|:-:|
| Originality | 8 |
| 2001 | 8 |
| Apes | 7 |
| Monolith | 8 |
| Emotion | 7 |
| Craft | 7 |
| Typography | 9 |
| Sound | 7 |
| Wedge | 6 |
| Feasibility | 6 |
| **Mean** | **7.3** |

- That's still 0.2 short. The last 0.2 comes from the trailer actually landing the reveal + "No.", which can only be judged on the cut.

### 5.3 When to stop iterating

1. **Per asset.** Stop at the first version that passes every hard gate it's subject to **and** scores ≥8 on its two primary axes. Don't polish past that.
2. **Diminishing returns.** Stop an asset after **3 regen rounds** if the best round improved its primary-axis score by < 0.5 versus the previous round. Escalate the *prompt or design* (change the idea), not the seed.
3. **Budget cap** per asset (wave 3), at catalog prices [S: 27/28]:

| Asset | Cap |
|---|---|
| Still | ≤ $1.50 |
| Video shot | ≤ $10 |
| Whole wave-3 PoC | ≤ $100 |

   Hitting a cap with gates still red is a design failure: return to §4.1, don't spend more.
4. **Global.** Freeze the PoC when G1–G8 are green and the rubric ships (§5.2), or at the wave-3 deadline. After that, only fix bugs that break a hard gate.
5. **Never trade a mandate for craft.** A gorgeous frame that fails G1, G2 or G3 is rejected, not "fixed in post".
