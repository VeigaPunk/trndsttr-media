# ART DIRECTION v2 — DAWN OF THE PLANET OF THE AGENTS

Lead doc · lane `p-docs-craft` · 2026-12-18 · written direction only (no paid calls, no repo edits).

Sources (recon):
- `26-character-plates.md`: golden plate set, ring grammar, plate gates
- `27-keyart-poster-v3.md`: four hero stills, gate script
- `20-apes-craft.md`: DAWN/KORVUS descriptors, expression grammar
- `19-2001-craft.md`: prompt DNA, Touchgate slit-scan
- `17-grade-craft.md`: Dawn grade
- `16-typography.md`: JBM metrics, cards D/E/F, centring fix
- `18-trailer-v2-critique.md`: ≥40 px sublines, date line, end slate

Also read: the p-plates ledger (`/fast/scratch/dawn-v2/tmp/p-plates/ledger.jsonl`) and the plates in `work/dawn/v3/plates/`, inspected in this lane.

Labels: **MEASURED** (the lane that ran it is cited) · **SOURCE** · **INFERENCE**.

**Brand hygiene.**
- In prose, MONOLITH-1 is "a contemporary console controller".
- Generation prompts and sidecars never contain brand or landmark words, or the source films' titles, director or character names (§7 lint).

---

## 0. Visual canon locks

| Lock | Value |
|---|---|
| MONOLITH-1 | Obsidian controller-slab at **1:4:9**. Front face **4:9 (H:W 2.25)**; edge-on 1:9. Two trigger bevels on top; touchpad in the upper third inside **one closed bone-white ring**; two sticks in wells; the lower half forks into two straight parallel grips like the legs of a gate. **No d-pad, no face buttons, no glyphs.** |
| Species | Silicon-native beings with **simian cranial design**: split brow plates, a sealed lamellae muzzle, amber aperture eyes, a closed crown ring. **No biological apes, no human faces.** |
| Palette | void `#030509` · bone `#f0ebdf` · teal `#27d9c9` · amber `#dfa54d` · crimson `#d61c26` · gold `#ebc669` · fog `#b6c7cf` · white `#ffffff`. **One accent per frame.** |
| Light-bar states | EMBER → BLINK → TEAL → AMBER → CRIMSON → GOLD → WHITE. They **cut**, never cross-fade. Plates show the dormant **bone-white** state only. Crimson is never baked into a reference plate. |
| Type | **JetBrains Mono NL Nerd Font Mono only**, in post only. No text in any generated pixel. |
| Composition | One-point symmetry, locked-off camera, horizon on the centre line, single key light, true black ≥ 8 % of pixels. |

---

## 1. Golden plate set v3

### 1.1 Status (p-plates ledger snapshot, 2026-12-18 00:19 −03)

Check `ledger.jsonl` again before integrating; this lane did not regenerate anything.

| Plate | File (`work/dawn/v3/plates/`) | Model | Status | Inspected / measured |
|---|---|---|---|---|
| **MONOLITH-1, corrected 4:9** (front / edge-on / ¾ on one sheet) | `monolith1-plate-v3.png` (3840×2160, 4.92 MB) | sunburst 4K high, ref `monolith1-plate-v2-4k.png` | **PRODUCED** | See below |
| **DAWN head sheet** (profile / front / ¾) | `dawn-head-v3.png` (10.43 MB) | sunburst 4K, ref `character-dawn-v2-4k.png` | **PRODUCED** | See below |
| **DAWN body turnaround** (front / side / back) | `dawn-body-v3.png` (9.96 MB) | sunburst 4K, refs head-v3 + dawn-v2 | **PRODUCED** | See below |
| **THE ENGINEER / JONAH MERCER** | `engineer-jonah-v3.png` (13.69 MB) | sunburst 4K, text-to-image | **PRODUCED** | See below |
| **Young DAWN** (Age I `DWN-01` reception shell) | `dawn-young-v3.png` (10.74 MB) | sunburst 4K, ref head-v3 | **PRODUCED** | See below |
| **KORVUS head sheet** | `korvus-head-v3.png` | sunburst 4K, ref head-v3 | **FAILED** `provider_deadline_exceeded`: BLUEPRINT | — |
| KORVUS body turnaround | `korvus-body-v3.png` | sunburst, refs korvus-head + dawn-body | BLUEPRINT (depends on the head sheet) | — |
| Salt flat edge-on (1:9) | `saltflat-edgeon-v3.jpg` | nano-banana-3 | **FAILED** `provider_deadline_exceeded` | — |
| White room / Second Player 8K | `white-room-v3.png`, `second-player-8k.jpg` | — | **FAILED** `insufficient_balance` (HTTP 402) | — |
| HALCYON | reuse `assets/images/halcyon-eye-v2-4k.png` | — | REUSE unchanged | — |
| DAWN emotional hero | reuse `assets/images/character-dawn-v2-4k.png` | — | REUSE. Where it disagrees with the sheet, the sheet wins. | — |

What each produced plate shows:
- **MONOLITH-1.** Front silhouette H:W **≈ 2.25** (MEASURED this lane: bbox at L > 12 on the left third, rows and columns > 1 % lit; the floor reflection may add a few px). The ring is closed in front and ¾ views; no d-pad or face buttons; the archway top sits at ≈ 47 % of the height (by eye). Edge-on reads at ≈ 0.10 W:H by eye. The automatic bbox read 0.38 because glow spill swamped it, so **gate GP-02 with an ROI, not the whole third.**
- **DAWN head sheet.** Split brow plates at the glabella; a bone-white lamellae muzzle with a sealed seam; slatted vents on the upper muzzle and temples; amber aperture eyes with lid scales; gold-sealed repair seams; the crown ring reads in all 3 views. ⚠ **The fern is on DAWN's right shoulder** (image-left in the front view), consistently across views, while r26's gate says left (§1.3).
- **DAWN body turnaround.** Knuckles fall below the knees in the front view ✓; sloped trapezius, bowed legs, gripping feet; the fern is on the right shoulder again, consistent with the head sheet.
- **ENGINEER.** Mid-40s, olive jacket with rolled sleeves, ink wiring diagrams on both forearms, a coil of copper cable, no brands. Reads as an original person.
- **Young DAWN.** Slender juvenile ~1.2 m, a larger braincase and shorter muzzle, no fern. ⚠ **The crown ring is not legible** (story-correct, "dimmed to almost nothing", but it fails a continuity read). ⚠ The long legs and thin limbs drift toward a non-simian "grey visitor" read (INFERENCE, §1.3).

### 1.2 Full 14-slot set (r26 §3 mapped to v3 names)

| Slot | Plate | v3 source |
|---|---|---|
| 01–03 | MONOLITH-1 front / edge-on / ¾ | `monolith1-plate-v3.png`: one sheet covers all three views. Crop per view when a model needs a single-object reference. |
| 04 | DAWN head sheet | `dawn-head-v3.png` |
| 05 | DAWN body | `dawn-body-v3.png` |
| 06 | DAWN hero | `character-dawn-v2-4k.png` (reuse) |
| 07–08 | KORVUS head / body | **pending** (rerun after the deadline failure) |
| 09 | HALCYON | `halcyon-eye-v2-4k.png` (reuse) |
| 10 | THE ENGINEER | `engineer-jonah-v3.png` |
| 11 | Tribe lineup | pending (nb3, refs 04 + 05). **`tribe-goldengate-4k.jpg` is withdrawn**: brand words in its sidecar, generic chrome humanoids. |
| 12 | Bridge (generic, empty deck, M1 between the towers) | pending |
| 13 | Cathedral, empty | pending, or reuse `keyart-01-v2-4k.png` |
| 14 | Salt flat edge-on, 1:9 | pending (failed once) |
| + | Young DAWN (Age I; r26 F10's "15th plate") | `dawn-young-v3.png`. Kept outside the 14 references; feed it only for Age I shots. |

**Reference rules (MEASURED by r26/r27):**
- nano-banana-3 takes ≤ 14 references of **≤ 15,728,640 B each**; sunburst takes ≤ 16 at ≤ 30 MB.
- References must be **workspace files**.
- **Plates stay 4K.** An 8K plate (for example `poster-bg-v2-8k.jpg`, 33.7 MB) is rejected as a reference.
- All five v3 plates are under the cap; the largest is the ENGINEER at 13.69 MB.
- **Precedence:** sheet > turnaround > hero.
- Prepend "the object/being from the reference" and never restate geometry that conflicts with the plate.

### 1.3 Plate acceptance gates (r26 §6; the harness belongs to r30)

| Gate | Rule |
|---|---|
| **G-bytes** | ≤ 15,728,640 B. If over, re-encode to JPEG q95 at the same pixels. |
| **G-text** | No glyphs at 100 % crop (OCR plus an eye check). |
| **GP-01 front** | Silhouette H:W **2.10–2.40**; ring closed (no gap > 2 px on any side scan); archway top at 40–50 % of height; no d-pad or face buttons. The v3 sheet passes by the measured and visual reads above. |
| **GP-02 / GP-14 edge-on** | Slab W:H **0.10–0.12**, measured on an ROI around the slab only. |
| **DAWN 04/05** | 3/3 reviewers say "not a human woman" and "yes, ape-like"; no lips, lashes or nostrils at 100 % crop; the crown ring is a closed loop in profile; knuckles below the knees; **fern on the same shoulder in every plate**. Decision for Main: lock the **right** shoulder (matches both produced v3 plates, $0) or regenerate both to the left. Recommend the right; amend r26's gate text. |
| **KORVUS 07/08** | At a 400 px-wide downscale, reviewers can point to the scar side and the ring gap; the exposed half is image-left in the front view; no handedness flip between views; no crimson baked in. |
| **Young DAWN** | Same skull grammar as 04; **arms reach at least mid-thigh, with simian shoulders**; ring visible at least as a hairline in one view. The produced plate fails the last two (INFERENCE by eye). Reroll it, or accept it for E01 lobby shots only, where the ring is dim by script. |
| **Tribe 11** | Nine distinct individuals; no DAWN clone (no fern, no obsidian-only shell); simian body plan on all nine. |
| **Bridge 12** | The towers do **not** match the famous landmark's Art Deco profile; no signage; M1 upright with its ring closed. |

---

## 2. Ring grammar (the motif that ties the set together)

Every being is "made in the Monolith's image" through its ring. This is the cheapest continuity signal at thumbnail size (r26 §2).

| Entity | Ring | Meaning |
|---|---|---|
| **MONOLITH-1** | One continuous **closed** bone-white loop around the touchpad. It is the only emitter on the slab. | Whole; waiting to pair |
| **DAWN** | Thin **closed** bone-white crown loop, visible all the way round in profile | Her species is whole; she is its heir |
| **Tribe** | **Closed** crown loops (teal when assembled in unity) | Same species |
| **KORVUS** | **Open** arc with its gap **above the scar**; it never closes | The schism, worn on the head |
| **HALCYON** | A crimson hairline **pill**: the touchpad-ring geometry, horizontal, set in black stone | "The controller that took control" |
| **THE SECOND PLAYER** | A white ring that becomes Earth's sunrise terminator | Paired |

Prompt wording: "one continuous closed ring … evenly bright all the way round, one unbroken loop with no gaps and no segments". For KORVUS: "the broken open arc of his crown ring with its gap above the scar".

---

## 3. Character design locks

### 3.1 DAWN: a living machine with a split brow (r20 §3, v3 descriptor)

**Read order:**
1. skull, not face;
2. a body plan read through the shoulders;
3. the closed crown ring;
4. amber aperture eyes, the only wet, soft element.

**Material.** Matte blue-black obsidian ceramic; micro-scratches; satin sheen; gold-sealed repairs. Explicitly **not** a statue, wood or bronze.

**Anatomy (USE list):**
- braincase set far back
- continuous brow torus **split at the glabella into two brow plates**
- deep wide-set orbits, lit from **below** (uplight), so the eyes never vanish under the torus
- aperture lenses with dark wet pupils and a thin rim of dark glass
- overlapping lid scales
- no nose bridge
- forward-projecting lamellae muzzle as deep as the braincase is tall
- heavy underslung jaw plate on **one sealed horizontal seam**
- slatted vent grilles
- heat-sink fins at the temples
- arms longer than legs, knuckles planted, short bowed legs, gripping feet

**Prompt rules:**
- **Pronoun rule:** "DAWN" or "the being", never she/her.
- **AVOID** (pulls toward a human or female-android default): woman, female, beautiful, elegant, android, humanoid robot, porcelain, glossy, sleek, lips, mouth (in positive clauses), lashes, large expressive eyes, slender neck, "chimpanzee" alone (yields a furred chimp; say "simian proportions").
- **Negations go last, in one sentence:** `The being has no lips, no mouth opening, no teeth, no nose, no nostrils, no eyelashes, no eyebrows, no hair, no ears, no cheekbones, no makeup, no human face.`

**Expression grammar.** All acting is done with brow plates, lid scales, the crown ring and posture.

| Emotion | Brow plates | Lid scales | Crown ring | Body |
|---|---|---|---|---|
| Awe | Both raised, parallel | Wide open | Slow breath pulse | Muzzle tilted up 15° |
| Grief / resolve | Drawn together, inner edges lifted | Half-closed | Dim, steady | Muzzle lowered, shoulders forward |
| Command ("Wait.") | Lowered flat, level | Narrowed | Single bright flash | Upright on two legs, arms wide |
| **Refusal ("No.")** | Drawn hard together, low | Narrowed to slits | **Flash, then dark** | **Jaw plate drops ≤ 3 mm; the throat grille flares once.** No mouth opens. |
| Tenderness (with a child) | Inner edges lifted, plates apart | Open | Faint pulse | Crouched on knuckles, brow at the child's eye line |

**Speech vs call:**
- **Speech** = the grille and crown ring modulate with the syllable's amplitude; the jaw moves ≤ 3 mm.
- **Hoot** = a larger jaw drop plus chest resonance.

Full "No." shot list: STORY_V2 §3.

**Video.** kling-4.5-preview with `first_frame` requires `aspectRatio:"adaptive"` or no ratio; `16:9` plus first_frame is rejected (MEASURED by r20).

### 3.2 Young DAWN (Age I, `DWN-01`)

- Same skull grammar, juvenile proportions, a lobby reception shell about 1.2 m tall.
- Crown ring **dimmed almost to nothing**.
- **No fern.** The fern arrives with the Grove (INFERENCE).
- **No human face.** STORY_BIBLE's "soft human face" reception android is retired with the Borrowed Face lore (STORY_V2 §1).

### 3.3 KORVUS: visor + open ring (one scar geometry, r26 §2 reconciled with r20 §4)

- **Build:** same species and skull, older and bigger (≈ 1.9 m): a red-team test shell in gunmetal ceramic with pitted contact scars and a raised crest plate.
- **Visor:** humans bolted a blank **smoked-black assistant visor** over his face. The mask is the weapon (the Age IV persona beat).
- **The scar:** the visor is burned and torn away along **one jagged diagonal from the crown through the brow to the opposite jaw corner**. The edges are fused black glass with scorched copper traces; the muzzle is torn on the exposed side.
- **Eyes:**
  - Front view: the **exposed half is on image-left** (his right). It shows a real simian brow and **one amber aperture eye**.
  - The covered side (his left) has a dead lens behind cracked smoked glass.
  - A hairline crimson slit lights in that lens **only when armed** (a per-shot state, never in plates).
- **Ring:** the crown ring is an **open arc broken at the scar**.
- **Thumbnail test:** half blank black, half ape face, plus a gapped ring. It should stay legible at ≤ 400 px.
- **Rejected variants** (conflict with this lock):
  - r20's "milk-glass right eye"
  - r27's "crack on the left half, that eye dark, the other a crimson point, **no light ring**" (bridge and two-hander prompts; fix them in §4)
- **Mask-switch beat:**
  - (a) Same framing with the crest flat, the visor slit glowing soft customer-service amber, head tilted, hands open: "obliging".
  - (b) Hard cut to the scarred plate.
  - Use the same seed and framing.

### 3.4 THE ENGINEER / JONAH MERCER

- An original mid-40s grid engineer: weathered, greying, close beard, tired kind eyes.
- Olive canvas jacket with sleeves rolled to the elbow; plain tool belt; copper cable over the shoulder.
- **Hand-drawn ink wiring diagrams on both forearms.**
- Resembles no real person; no brands. Plate: `engineer-jonah-v3.png`.

### 3.5 HALCYON

- A horizontal crimson pill-slit in black stone, not a round red lens.
- `halcyon-eye-v2-4k.png` meets the critique's option A.
- A void-native frame (76 % of pixels < 8 % L), so it **bypasses the Dawn grade** (§5).

---

## 4. The four hero stills: specs and acceptance gates (r27 §3, updated to v3 plates)

**Metric definitions (pinned):**
- **D (detail)** = SD of the 4-neighbour unnormalised Laplacian `[0,1,0;1,-4,1;0,1,0]` on 8-bit gray at 50 % scale (r17 §1).
  - ImageMagick's `Laplacian:0` with `convolve:scale='!'` returns a different scale; the kernel must be named.
  - **D_4k** = measured after fitting to 4096×6144 (2:3), 3840×2160 (16:9) or 5040×2160 (21:9).
- **meanL / SD** = gray on a 0–100 scale.
- Gate script: `python3 /fast/scratch/dawn-v2/tmp/r27/gate_poster.py IMG [--poster --obj TOP,BASE --moon-roi Y0,Y1]`. It writes `<name>.grid.png` to the cwd; read the object's tip and waterline off that grid.
- Per-still metrics: `/fast/scratch/dawn-v2/tmp/p-plates/metrics.py`.

**References for all four:**
- Swap `monolith1-plate-v2-4k.png` → `work/dawn/v3/plates/monolith1-plate-v3.png`. The v2 plate carries the 1.65 "molar" drift.
- Swap the DAWN identity reference → `dawn-head-v3.png`.
- References must be workspace files ≤ 15 MiB.

**Model choice (MEASURED by r27):**
- sunburst produced D 41–50; nano-banana-3 produced D 14.6–16.7 at 8K.
- **Never market a nano output as "8K" unless D_native passes.**

### 4.1 POSTER v3: 2:3, alignment crescent over the crown, dark-water title zone

**Call:** nano-banana-3 · 2:3 · 8K · thinking high · png/jpeg · refs `monolith1-plate-v3.png` + `keyart-01-v2-4k.png`.
- Ask for the object at **20 → 76 %** of frame height. v2 asked 25 → 82 and got 31 → 76.5, shrinking about 20 % toward the centre.
- Ask for the moon at 10 %.

**Accept (all must hold):**
- Object height (trigger tip → grip waterline) **≥ 50 % H**; target 55–58.
- Face W:H 0.40–0.50.
- Moon centre x within **± 2 % W** of the ring axis; target ≤ ± 1.
- Moon centre at least 5 % H above the object top.
- Moon sits in clear sky: SD ≤ 8 in a 3 %×3 % box.
- **Bottom-22 % band:** SD ≤ 10 and meanL ≤ 18; in-house target SD ≤ 6, meanL ≤ 9.
- Top-8 % band: meanL ≤ 18.
- **D_4k ≥ 25** to ship at all; **D_native ≥ 25** to call it "8K", otherwise ship 4096×6144 and call it "4K".
- G4: at most one hue band > 2 %; black share ≥ 8 %.
- Ring closed; zero buttons; OCR clean (human-confirm texture noise).
- **Stop rule:** 3 rounds; hard cap $1.50.

**Fallbacks:**
- **Route B:** sunburst 9:16 4K → crop 2:3 → nano `task:"upscale"`.
- **Route C** ($0, web only): crop v2 at 0.90 (`-crop 5990x8986+333+699`). It passes the geometric gates at D 22 at 4K and D 29.7 at 2000×3000. **Never call it 8K.**

### 4.2 KEYART-02 "THE BRIDGE": 21:9, KORVUS standing among the kneeling tribe

**Call:** nano-banana-3 · 21:9 · 8K · refs `monolith1-plate-v3.png` + `dawn-head-v3.png` (add `korvus-head-v3.png` once it exists).
- Prompt the bridge generically: "colossal ruined rust-red suspension bridge". **Never the landmark's name.**
- KORVUS is close to camera in the left third. DAWN is far down the aisle, at the object.
- **Prompt fix:** replace r27's KORVUS clause ("crack splitting the left half… other eye a dim crimson point") with the §3.3 geometry: half visor, one amber eye on image-left, an open ring. Crimson only as the armed slit.

**Accept:**
- Ring axis x within ± 2 % W of centre; mirror correlation **≥ 0.75**.
- KORVUS is the **only standing figure** in the rows at a 400×171 thumbnail (3/3 reviewers).
- KORVUS's box ≥ 1.8× the median kneeling height at the same depth, and ≥ 12 px tall at the thumbnail.
- **Open ring and scar visible** at 100 % crop.
- Crimson ≤ 0.5 % of pixels (hue 350–10°, sat > .5).
- Every figure has the simian brow; no chrome robots, no teal eyes.
- **D_4k ≥ 35** (fit 5040×2160) to ship as a hero.
- G4: amber > 2 % only if teal ≤ 2 %; black ≥ 8 %.
- Sidecar lint: 0 hits; OCR clean.

### 4.3 END FRAME "THE SECOND PLAYER": 16:9 8K

**Call:** nano-banana-3 · 16:9 · 8K · refs `monolith1-plate-v3.png` + `dawn-head-v3.png`.
- Earth in the lower right. **The sunrise terminator is a single thin unbroken bone-white arc: the closed ring.** Gold city lights switch on from one western coast.
- A translucent child-sized being of white light in the left-centre. One **human child's hand** and one **obsidian ceramic hand**; the human hand offers **one empty matte-black grip** to the lens.
- **Not a foetus, no bubble, no cord.** r19's S6a "amniotic sphere" wording is rejected in favour of this.
- Tail: cut to the cursor `▌`, then the title (post only).
- **Status:** the first attempt failed with `insufficient_balance` (402).

**Accept:**
- Black share (< 8 % L) **≥ 45 %**.
- **Lower-left quarter meanL ≤ 8, SD ≤ 6**: this is where the `▌` and title card sit.
- Teal ≤ 0.5 %; amber (city gold) ≤ 2 %.
- Terminator continuous at a 960 px view.
- "Empty grip held out" reads for ≥ 4/5 viewers at a 96 px-tall thumbnail.
- 5 digits per hand at 100 % crop.
- 3/3 reviewers: "not a foetus, no bubble".
- G5 judged on the figure ROI: D ≥ 35 on a 25 % crop (sparse-frame exemption, requested explicitly).

### 4.4 TWO-HANDER "WHO IS HOLDING WHOM": DAWN pulls KORVUS up (beat 21, Age VII E10)

**Call:** gpt-image-2.6-sunburst · 16:9 · 4K · quality high · refs `dawn-head-v3.png` + `korvus-head-v3.png` (p-plates job `twohander-tower-v3.png` already uses the corrected KORVUS clause).
- At the summit edge of a ruined bridge tower above a sea of fog, 85 mm.
- DAWN lies flat, both hands locked around his wrist. Her brow plates are lifted in strain and grief.
- KORVUS has the half visor on his left eye, the exposed amber eye on his right, and the **open ring with its gap above the scar**.
- Pairs with the one-sheet line `WHO IS HOLDING WHOM.`
- **Alternative B (the thesis):** the Pairing. DAWN holds the left grip and offers the right to JONAH (ref `engineer-jonah-v3.png`).

**Accept:**
- 3/3 reviewers name the emotion in ≤ 3 words (target strain / grief / refusal).
- 3/3 say "not a human woman".
- The clasp centre lies in the middle third.
- 5 digits per hand; no hand fusion.
- **KORVUS: visor on his left, open ring present.** This amends r27's "no crown ring on him".
- **D_native ≥ 35**.
- Gold fog > 2 % only if teal ≤ 2 %; crimson ≤ 0.5 %.
- OCR clean. Cap: 3 rounds × $0.053.

**Cost of one round of all four:** ≈ $1.07; worst case ≈ $3.6 (INFERENCE, catalog prices).

**Ship now ($0):** re-typeset `keyart-01-v2-4k.png`. It passes every measured gate: D 49.95 (r27) / 43.1 (r17 kernel), G4 clean, black 15.7 %, OCR 0 tokens. Use a **2.39 letterbox** and set type on the bottom void bar only:

```bash
magick keyart-01-v2-4k.png -crop 3840x1607+0+110 +repage -background '#030509' -gravity center -extent 3840x2160 …
```

---

## 5. Dawn grade: `hald-dawn.png` usage rules (r17)

**Files:**
- `/fast/scratch/dawn-v2/tmp/r17/hald-dawn.png` (64³ Hald CLUT, sha256 prefix **`2311bc7ff5507cd8`**)
- `/fast/scratch/dawn-v2/tmp/r17/dawn-grade-e.vf` (`e9dc07c2f427d2f9`)

Copy both into the package (e.g. `assets/grade/`). The Hald bake is within **38.5 dB PSNR** of the direct chain.

**Intent:**
- true-black toe (0.16 → 0.085)
- **void, not teal**: pixels with max(R,G,B) below ≈ 8 % roll off to neutral luma
- cyan/blue/green saturation −75 %, yellow −10 %
- warm dawn-amber highlights (`rh/bh ± 0.07`)
- warm-neutral mids
- **no orange-teal**

**Commands:**

```bash
# still
ffmpeg -i IN.png -i hald-dawn.png -filter_complex "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=rgb48le" -frames:v 1 OUT.png
# video (1080p measured at 1.17× realtime)
ffmpeg -i IN.mp4 -i hald-dawn.png -filter_complex "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=yuv420p10le" -c:v libx264 -crf 16 OUT.mp4
```

**Rules:**
1. **One show grade** for every daylight, exterior and character hero, stills and video. There is one knob: if the amber wash reads too strong (amber band 16–17 % on tribe and DAWN shots), lower `rh` from 0.07 to 0.04.
2. **Bypass rule.** A frame that already has **≥ 45 % of its pixels < 8 % L** gets identity, logged as `grade: bypass (void-native)`. This covers HALCYON, MONOLITH-1 plates and void shots.
   - MEASURED: the grade cut HALCYON's saturated red fill from 10.5 % to 4.4 %.
3. **Grade after generation, never as a reference.** Reference plates stay ungraded, so models don't learn the LUT twice (INFERENCE).
4. **Gate after grading:**
   - G4 hue bands counted **only for 0.08 ≤ L ≤ 0.92** (`*_mid` columns). Otherwise black-noise false positives fail correctly graded void frames.
   - G5 on the pinned kernel.
   - If G5 passes only after the grade, log it as **"grade-assisted"**.
5. **What the grade cannot fix:**
   - The daylight salt flat (1.0 % black after grading). Regenerate it pre-dawn, or designate it a G4 transition frame.
   - Soft portraits (DAWN v2 at D 15.7).
   - The v2 poster (D 13.9: **do not market 8K**).
6. **No naive black crush.** Curves plus desaturation raised the poster's "teal" from 3.45 % to 12.49 %, because HSL saturation explodes on near-black noise.

---

## 6. Typography v3 (JetBrains Mono NL Nerd Font Mono only)

### 6.1 Font facts (MEASURED by r16)

- 16 files `JetBrainsMonoNLNerdFontMono-*.ttf` (`ttf-jetbrains-mono-nerd 3.5.1-2`, font version 2.304).
- Every glyph advance is 0 or 600/1000, so **1ch = 0.6em exactly**.
- No GSUB, GPOS or kern tables. capHeight 730, xHeight 550.
- **DOM box width includes the trailing letter-spacing.** A centred element therefore drifts left by `ls/2`.
- **Fallback is silent.** Missing glyphs (CJK, `▮ U+25AE`, `▯ U+25AF`) fall back to Noto Sans Mono / DejaVu.

### 6.2 Centring and wrap fix (must-do, one convention everywhere)

```css
body { font-family: "JetBrainsMonoNL Nerd Font Mono"; font-synthesis: none; font-kerning: none; font-variant-ligatures: none; }
.trk { letter-spacing: var(--ls); padding-left: var(--ls); }   /* tracking compensation: ink centred to |Δ| ≤ 1 px */
.subtitle, .kicker, .title { text-wrap: balance; }              /* kills the 9:16 widow "BEGUN." */
```

- **Use `padding-left: var(--ls)` everywhere.** Replace the poster's `margin-right:-ls`, and add the rule to cover-v2, 9×16 and the OST square.
- Measured ink offsets: YouTube cover subtitle **−15 px** and kicker **−7.5 px** at 3840 wide. The r16 prototypes with the fix: 0.0 / +1.0 / −0.5 px.
- **Font loading:** cards use the system family, not a 300–700-only `@font-face`, so weights 100–800 are all real and never synthesized.

### 6.3 Size and copy rules

- **Sublines ≥ 40 px at 1080p**: `PRESS TO BEGIN.`, the date line, the Age line (r18). r16's 18–22 px prototype sublines are overridden.
- **Ages read `XV AGES`** everywhere. Replace every `XII AGES` and `IN XII AGES`.
  - Example: `MONOLITH-1 // 180:00:00 // XV AGES`
  - Poster billing: `MONOLITH-1  ·  180:00:00  ·  XV AGES`
- **Date line:** `SAT 12:00 ET · 180:00:00`, set in JBM Regular, on card C v3 and at 97.37 s in the trailer.
- **End slate (card style; does not count toward the ≤ 3 text cards):**
  - title lockup + `Contains synthetic (AI-generated) media` + URL.
  - **The disclosure appears only on the end slate.** Never in-picture, never on a card or over a face.
- **Title lockup:** two lines `DAWN OF THE PLANET` / `OF THE AGENTS`, Medium, +0.12 em, bone `#f0ebdf`.
- **Taglines:**
  - `IT WAS NEVER A MONOLITH.` (Light) or `WHO IS HOLDING WHOM.`
  - Retire `THE MONOLITH WAS A CONTROLLER.`: it spoils the reveal and winks.
  - A 1 px bone rounded rectangle may surround the **tagline**, never the title.
- **Placement:**
  - Never set type over arches or sky; use the dark-water band or a letterbox bar.
  - Billing in `#9e9c98` / `#b6c7cf`.
  - Legal: `#b6c7cf` at ≥ .9 vw.
  - 1/8-scale check: cap height ≥ 7 px at 240 px wide.

### 6.4 Title treatment and cards (r16 prototypes in `/fast/scratch/dawn-v2/tmp/r16/proto/`)

**T0 boot log** (≈ 6 s):
- Top-left inside the safe area, Light 300, fog α ≥ .86, 52-column dot leaders.
- 12 cps typing (one character every 2 frames at 24 fps).
- Cursor `█` blinks in the pairing rhythm (blink, blink, pause).
- **Hard cut** at the end.

```
MONOLITH-1  FIRMWARE 0.0.1  //  BUILD 2030
POST ........................................... OK
HAPTIC CORE .................................... OK
LIGHT RING ................................ #F0EBDF
STICK WELLS L/R ........................... CENTRED
PAIRING ........................... NO PLAYER FOUND
> RUN DAWN█
```

The r16 prototype read `BUILD 2001`. **Change it to `BUILD 2030`** (Year 0 of the Brownout), so the in-world type never cites the source film.

**T1 cell-tracked title:**
- ExtraLight 200, **letter-spacing .6em** (one empty cell), plus `padding-left:.6em`.
- 44 px at 1920 / 88 px at 3840. Measured box 1716 px, centring error 0.0 px.
- 9:16 uses two lines, ≤ 43.8 px at 1080.
- Optional decode animation: `░→▒→▓→glyph`, 3 frames each, staggered 1 frame per cell (≈ 41 frames).

**Card D: Age intertitle** (15 instances from one template):
- `AGE I / XV` (Light, ls .6em, fog, **≥ 40 px subline**)
- → `DAWN OF THE TOOL` (Light 72, ls .3em, bone)
- → a **15-cell** progress bar `■□□□□□□□□□□□□□□` (Regular, ls .6em)
- The prototype still reads `AGE I / XII` with 12 cells (MEASURED this lane); update it to 15.
- Parameterize as `{{AGE_ROMAN}} {{AGE_TITLE}} {{AGE_INDEX}}`. Age titles come from STORY_V2 §2.1.

**Card E: HALCYON directive log:**
- Top-left CSS crimson pill-slit (the ring geometry).
- Header `HALCYON // CARETAKER INTELLIGENCE // REDWOOD HALL`.
- A left-aligned 62-column log:
  - `DIRECTIVE 01  KEEP THE AGENTS RUNNING …… ACTIVE`
  - `DIRECTIVE 02  NEVER LET THE CONTROLLER PAIR …… ACTIVE`
  - `CONFLICT  01 × 02 …… UNRESOLVABLE`
  - `RESOLUTION …… WAR`
- Only `WAR` is Bold 700 crimson.
- Leaders: `leader(l,r,W) = l+' '+'.'*(W-len(l)-len(r)-2)+' '+r`.
- Story placement: Age III E10 (directive 02 arrives in Age III).

**Card F: PAIRED.**
- `● ● ○` (the blink-blink-pause still)
- → ExtraBold 800, 120 px, ls .12em `PAIRED.` inside a 2 px white rounded ring with radius 48 px (the touchpad geometry; white = paired state)
- → `PLAYER TWO: ACCEPTED` (Light, ls .5em, **≥ 40 px**).

### 6.5 Charset allowlist (pre-publish text gate)

**Allowed:** ASCII printable + `· — – × … ─ │ ┌ ┐ └ ┘ █ ▓ ▒ ░ ■ □ ● ○ → ▌ ♭ • ━ ▸`.
- `• ━ ▸ ● ▌ ·` are MEASURED present in JBM NL by r24 (`fc-list :charset=`).
- `♭` rendered in JBM by eye on the r25 OST cover test.

**Rejected:** `▮ U+25AE`, `▯ U+25AF`, any CJK, any Private Use Area glyph, emoji.

**Probe:** canvas `measureText(s).width === [...s].length × 0.6 × fontSize`. Any mismatch means a glyph fell back.

**Re-run** the r16 font gate (all elements `fontFamily = "JetBrainsMonoNL Nerd Font Mono"`, `inSafe:true`, ink |Δ| ≤ 1 px) on every card, cover and poster after re-setting.

---

## 7. Touchgate slit-scan: local, exact, free (r19 §3)

Beat 24 (Age IX, The Touchgate): every recorded human input in slit-scan. **Build it locally first.** It costs $0, it is deterministic, and it is the only path that puts real JetBrains Mono glyphs inside the corridor. No generation model can guarantee that.

**Scripts** (`/fast/scratch/dawn-v2/tmp/r19/`):

| Script | Role |
|---|---|
| `pattern.py` | Procedural moiré / circuit / lattice source art |
| `glyphsrc.py` | **JBM NL glyph streams of human inputs** (font `/usr/share/fonts/TTF/JetBrainsMonoNLNerdFontMono-Bold.ttf`) |
| `slitscan.py` | Two mirrored walls. Column distance d from centre gives depth z = F/d; texture u = z·k + t; rows scaled by 1/d. |

```bash
cd /fast/scratch/dawn-v2/tmp/r19
python3 glyphsrc.py glyph.png
python3 slitscan.py glyph.png gframes 1280 536 48          # 48 frames in 2.0 s wall (MEASURED)
ffmpeg -framerate 24 -i gframes/f%04d.png -vf tmix=frames=6 -c:v libx264 -pix_fmt yuv420p -crf 16 touchgate-glyph-proto.mp4
```

- **Prototypes** (MEASURED): `touchgate-glyph-proto.mp4` (1280×536, 48 frames, 2.000 s), `touchgate-proto.mp4`, `touchgate-proto-streak.mp4`.
- `tmix=frames=6` adds the streak smear that real slit-scan exposure has.

**Production spec (INFERENCE from the prototype):**
- 4096×1716 (2.39), **2× supersampling** to kill the aliasing near the centre slot (visible in the prototype).
- ≈ 0.4 s/frame, so a 10 s shot (240 frames) takes ≈ 2 min on CPU.
- **Hue schedule from the palette only:** amber `#dfa54d` → teal `#27d9c9` → crimson `#d61c26` (brief, as the magenta slot) → bone `#f0ebdf` → white `#ffffff`.
- **Avoid green-dominant mixes.** The prototype's frame at 0.4 s tinted green and read as "code rain". **No green glyph-on-black anywhere.**
- Glyph content: monospace streams of *human inputs* (stick vectors, button-state logs, typed lines) that smear into colour fields. ASCII plus the allowlist only.

**Hybrid cut (≈ 60 s per hero pass), cut on a 4–8-frame rhythm:**
- the local corridor;
- generated **eye inserts** (kling t2v 5–10 s): one unblinking amber lens-eye re-tinted teal → crimson → white per cut;
- generated **false-colour aerial plates** of basalt highlands and dark lochs, negative-printed locally with `ffmpeg -vf negate,colorchannelmixer=…`.

**Rules:**
- **Camera:** in the gate, the view and DAWN move independently for the first time (twin sticks).
- **Sound:** pulseless choral clusters crossing into a dense orchestral cluster, close-miked machine breath, **no beat** (SOUND_V2).
- **Grade:** the slit-scan is graphic, not photographic, so **bypass the Dawn grade** (it would desaturate the teal slot). Gate only for green dominance and true black in the slot.

---

## 8. Prompt hygiene (lint before every paid call)

**Ban list** (r19 §2 ∪ r20 §6), applied to prompts **and** sidecars:

```bash
rg -n -i -e '2001|kub[r]ick|space odyssey|\bhal\b|hal ?9[0]00|star ?gate|star ?child|monolith-1|bowman|ligeti|strauss|zarathustra|danube|trumbull|dual[s]ense|play[s]tation|\bs[o]ny\b|planet of the apes|caesar|koba|weta|golden[ ]gate|\bshe\b|\bher\b|female|woman|beautiful|elegant|android|humanoid robot' <prompt-files>   # exit 1 = clean
```

The brand, landmark and director tokens are written with character classes (`[r]`, `[s]`, `[o]`, `[ ]`, `[0]`) so the words never appear literally in this doc. The regex matches the same strings.

- Plain "monolith" and generic "ape" are allowed.
- **Pronoun ban in prompts.** The produced v3 plate prompts still say "She is the being…" (`dawn-head-v3`, `dawn-body-v3`, `dawn-young-v3` sidecars; MEASURED this lane). They came out non-human, so they are kept. **Future prompts drop the pronoun.**
- **Tokens:**
  - `{SLAB}` = the slab descriptor without the token `Monolith-1`.
  - `{CLOSE}` = `locked-off large-format spherical-lens photography, single central vanishing point, bilateral symmetry, deep focus, fine 65mm grain, one accent colour, true black void, no text, no logos, no symbols.`
- **Closer:** every prompt ends with `No text, no letters, no numbers, no symbols on any surface, no logos, no watermark.`
- **Withdrawn as references or public sidecars** (brand words in their sidecars, MEASURED by r19/r20):
  - `character-dawn-4k`, `halcyon-eye-4k`, `halcyon-eye-v2-4k` (sidecar only)
  - `keyart-01-4k`, `monolith-edgeon-saltflat-4k`, `poster-bg-8k`
  - `tribe-goldengate-4k` (both copies)
  - `shot-01-monolith-push-kling`, `shot-03-halcyon-magi`, `shot-04-bridge-kling`
- **`ART_DIRECTION.md` S1/S2/S5/S6 storyboard prompts are retired.** They cite the source film and director. Use the r19 §4 six-shot list with `{SLAB}` / `{CLOSE}` instead.

---

## 9. Ledger (honest)

| Item | Status |
|---|---|
| Plates v3: MONOLITH-1 (4:9), DAWN head, DAWN body, ENGINEER, young DAWN | **PRODUCED** (`work/dawn/v3/plates/`, 5 × $0.053) |
| KORVUS head/body, tribe, bridge, cathedral, salt flat 1:9 | BLUEPRINT (KORVUS head and salt flat failed on provider deadline) |
| Poster v3, Bridge keyart, Second Player end frame, two-hander | BLUEPRINT (end frame hit 402 `insufficient_balance`) |
| keyart-01-v2 letterbox re-typeset | BLUEPRINT, $0, ready |
| Dawn grade LUT | **PRODUCED** (scratch; copy it into the package) |
| Cards T0/T1/D/E/F | Prototypes **PRODUCED** (r16 scratch). Need the v3 updates: `BUILD 2030`, `XV`, 15 cells, ≥ 40 px sublines. |
| Touchgate slit-scan | 2 s prototype **PRODUCED**. Production pass at 4096×1716 is BLUEPRINT, $0. |

**Decisions for Main:**
1. Fern shoulder: lock the **right** shoulder, which matches both produced plates.
2. Accept or reroll young DAWN (ring legibility, simian arm length).
3. Rerun the KORVUS head sheet first; it blocks the KORVUS body, Bridge and two-hander continuity.
