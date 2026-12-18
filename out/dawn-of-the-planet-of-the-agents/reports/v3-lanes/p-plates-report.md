# p-plates: DAWN v3 golden plates + hero stills (production lane report)

Lane p-plates · 2026-12-18. Outputs are in `work/dawn/v3/plates/`. Scratch is `/fast/scratch/dawn-v2/tmp/p-plates/` (`jobs.json`, `ready-to-run.json`, `ledger.jsonl`, `metrics.py`).

**STATUS: STOPPED on the account gate.** AMR returned `HTTP 402 quota_exceeded [insufficient_balance]` on submit, and Main ordered a full stop on paid calls. **5 of 17 stills delivered.** No retries were made and no alternate models were tried. Do not resume until Main sends "go".

## Spend
| item | $ |
|---|---|
| 5 delivered sunburst-high 4K | 5 × 0.053 = **0.265** (confirmed: assets plus sidecars) |
| `saltflat-edgeon-v3.jpg` (nb3 4K) | 0.113 **billing unknown**: `AMR job_failed: generation failed [provider_deadline_exceeded]` after 190 s |
| `korvus-head-v3.png` (sunburst) | 0.053 **billing unknown**: `AMR job_failed: generation failed [provider_deadline_exceeded]` after 371 s |
| `white-room-v3.png`, `second-player-8k.jpg` | 0. Refused at submit with `AMR quota_exceeded: submission failed (HTTP 402) [insufficient_balance]` (4–5 s), so not charged [INFERENCE: refused before task creation] |
| `korvus-body-v3.png` | not submitted (dependency korvus-head failed) |
| **Total** | **$0.265 confirmed, ≤ $0.431 worst case.** Cap is $8. |

Every call ran `dryRun:true` first, all 17 OK. Routes: `/images/edits`, except engineer and saltflat-edgeon, which use `/images/generations`. Out and sidecar were checked absent before each paid submit. After each success, sidecar width/height were checked and file sha256 matched sidecar `output.sha256` (5/5 ✓).

## Delivered stills: measurements
Metric definitions:
- **<8%L** = share of pixels with 8-bit gray/2.55 < 8.
- **D50** = r17 G5: Lanczos 50% → 8-bit gray → 4-neighbour kernel `[0,1,0;1,-4,1;0,1,0]` unnormalised (OpenCV `filter2D`) → SD. This is not ImageMagick `Laplacian:0`.
- Calibration against r17: keyart-01-v2 gives 43.07 (r17: 43.1) and character-dawn-v2 gives 15.66 (r17: 15.7).

| file | px | bytes | cost | task | <8%L % | D50 | meanL | hue shares % | sha | cleared as video reference |
|---|---|---|---|---|---|---|---|---|---|---|
| `monolith1-plate-v3.png` | 3840×2160 | 4,923,693 | $0.053 | mit_djzb87rvygnzzk2t9btbg591 | 92.02 | 22.67 | 3.41 | teal 0.0 / amber 0.09 / crimson 0.0 | ✓ | YES, provisional. Its proportions are the best available (v2 is 1.6). Flag the ~1% under-gate. |
| `dawn-head-v3.png` | 3840×2160 | 10,426,073 | $0.053 | mit_obbzyat3x4xph622da6jj3sm | 1.14 | 27.15 | 35.97 | teal 0.0 / amber 6.11 / crimson 0.0 | ✓ | YES as the identity authority. Fern handedness needs a decision: flop the image or amend canon. |
| `dawn-body-v3.png` | 3840×2160 | 9,956,554 | $0.053 | mit_vf7gu0021g75nku6puwigkjn | 0.32 | 20.4 | 36.84 | teal 0.0 / amber 4.73 / crimson 0.0 | ✓ | YES (same fern caveat). |
| `engineer-jonah-v3.png` | 3840×2160 | 13,693,763 | $0.053 | mit_i93vdz3xxpm49yrt06u5mgrl | 0.14 | 18.72 | 41.53 | teal 0.0 / amber 26.57 / crimson 0.001 | ✓ | YES. |
| `dawn-young-v3.png` | 3840×2160 | 10,740,600 | $0.053 | mit_k7qll1pk6sr6r2a0es12vubr | 0.13 | 10.7 | 40.91 | teal 0.0 / amber 0.17 / crimson 0.0 | ✓ | NO. Mood reference only; needs a reroll for ring and knuckles. |

Gate notes:
- **G4 blacks (≥8%) and G5 D50 (≥35 for heroes) are hero-frame gates.** They don't apply to grey-background identity sheets. The sheets are 0.1–1.1% black by design, with D 10.7–27.2 on a flat grey field.
- The Monolith plate is void-native: 92% black, so it gets a bypass under r17 §124.
- Every file is ≤ 15,728,640 B, so all 5 are legal nb3 references (G-bytes ✓).
- OCR/text: no glyphs visible on visual review [eye check only, no OCR run].
- No crimson is baked into any reference (crimson share ≤ 0.001%) ✓.

### Per-file visual review
- **monolith1-plate-v3.png**: 3 views (front / edge-on / ¾) on a black studio. Ring is closed in the front and ¾ views. No d-pad, buttons or grille. Bbox measured at threshold L>12; the base was read visually because the floor glow inflates the bbox. **Front h/w ≈ 2.09** including the trigger bevels and ≈1.98 without them. The GP-01 gate is 2.10–2.40, so this is **marginal FAIL by about 1%**, but it is much better than v2's 1.59–1.66. **Edge-on w/h ≈ 180/1900 = 0.095** (≈10.5:1). The GP-02 gate is 0.10–0.12, so this is **marginal FAIL**: slightly thinner than 1:9. Archway top sits at ≈49% of object height (gate 40–50%) ✓. The trigger bevels read slightly as 'ears'.
- **dawn-head-v3.png**: Profile / front / ¾ at the same scale. Split brow plates ✓. Bone-white lamellae muzzle, closed with no mouth ✓. Vent slats, heat-sink fins, no ears/lashes/brows/hair ✓. Amber aperture eyes ✓. Crown ring is visible in profile as a band ✓. Gold kintsugi seams and scratches read as living material (some 'sculpture' read remains). **Fern sits on her RIGHT shoulder** (image-left in the front view), but canon says left. The handedness is mirrored.
- **dawn-body-v3.png**: Front / side / back. Knuckles reach below the knees in front ✓. Knuckle-lean in the side view ✓. Sloped trapezius, bowed legs, gripping feet ✓. Head matches the dawn-head sheet ✓. Closed crown ring ✓. **Fern on her RIGHT shoulder**, mirrored the same way as the head sheet. Some human-style musculature on the glutes and thighs.
- **engineer-jonah-v3.png**: Front full body, portrait and profile. Tired, kind, mid-40s. Ink circuit diagrams on the forearms, copper coil over the shoulder, unbranded tools, no insignia ✓. The profile faces right; the prompt asked for left. Background is mid-grey, so the black share is low by design.
- **dawn-young-v3.png**: Juvenile DWN-01: same muzzle and eyes, rounder cranium, hands folded, clean unscarred shell, no fern ✓. **Crown ring is not legible** (dimmed to nothing, which matches the prompt but fails legibility). **Knuckles do NOT reach below the knees.** The thin limbs and large head drift toward a 'grey alien' read. The third view is near-front rather than ¾. Usable only as a mood reference, not a locked plate.

## Failures (verbatim, never resubmitted)
- `saltflat-edgeon-v3.jpg`: `RuntimeError('AMR job_failed: generation failed [provider_deadline_exceeded]')`, 190 s.
- `korvus-head-v3.png`: `RuntimeError('AMR job_failed: generation failed [provider_deadline_exceeded]')`, 371 s.
- `white-room-v3.png`: `RuntimeError('AMR quota_exceeded: submission failed (HTTP 402) [insufficient_balance]')`.
- `second-player-8k.jpg`: same 402.
- `korvus-body-v3.png`: skipped because its dependency `korvus-head-v3.png` failed.
- `twohander-ring-crimson-v3.png`: not made. The r28 recipe needs `twohander-ring-teal-v3.png`, which hasn't been generated. Recipe, free and local:
  ```
  magick T.png -colorspace HSL -fx "(u.r>0.42&&u.r<0.56&&u.g>0.45&&u.b>0.12)?1:0" -channel R -separate +channel -morphology Dilate Disk:3 -blur 0x3 mask.png
  magick T.png \( T.png -modulate 100,130,194 \) mask.png -compose over -composite twohander-ring-crimson-v3.png
  ```

## Ready-to-run on top-up (12 calls)
Exact tool arguments (prompt, model, refs, params, out) are in **`/fast/scratch/dawn-v2/tmp/p-plates/ready-to-run.json`**.
- Every call passed a free `dryRun:true` this session. Refs not yet generated were stood in by their v2 equivalents.
- Common params:
  - sunburst: `aspectRatio 16:9, resolution 4K, quality high, outputFormat png, options.complexity high`.
  - nb3: `thinkingLevel high, outputFormat jpeg, background opaque`.
- Prompts are the r26/r27/r20 verbatim prompts with these documented adaptations:
  - KORVUS uses the v3 canon: left-eye blank visor, exposed right amber eye, torn muzzle, open crown arc, no red light.
  - The tower two-hander KORVUS sentence is swapped to that canon, and the second ref is korvus-head-v3.
  - The poster prompt says "37% of frame width" instead of 44%, so it agrees with 4:9 at 56% height, plus a "(its left-hand front view)" clarifier for the 3-view plate.
  - keyart-01-v3 is the v2 sidecar prompt plus 4:9 / grips / archway-at-45% / god-rays wording.
  - The salt-flat edge-on is new nb3 text-only with a dark pre-dawn sky.
  - Ban-list lint is clean: no franchise/landmark tokens; only the lighting word "dawn" remains.

| out | model | ratio @ res | refs | $ | wave |
|---|---|---|---|---|---|
| `korvus-head-v3.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `dawn-head-v3.png` | $0.0530 | B1 |
| `korvus-body-v3.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `korvus-head-v3.png`, `dawn-body-v3.png` | $0.0530 | B1 |
| `saltflat-edgeon-v3.jpg` | nano-banana-3 | 16:9 @ 4K | — | $0.1130 | B1 |
| `white-room-v3.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `dawn-head-v3.png` | $0.0530 | B1 |
| `second-player-8k.jpg` | nano-banana-3 | 16:9 @ 8K | `monolith1-plate-v3.png`, `dawn-head-v3.png` | $0.3402 | B1 |
| `saltflat-frontal-v3.jpg` | nano-banana-3 | 16:9 @ 4K | `saltflat-edgeon-v3.jpg`, `monolith1-plate-v3.png` | $0.1130 | B2 |
| `migration-fog-bridge-v3.jpg` | nano-banana-3 | 16:9 @ 4K | `dawn-body-v3.png`, `dawn-head-v3.png` | $0.1130 | B2 |
| `bridge-ranks-8k.jpg` | nano-banana-3 | 21:9 @ 8K | `monolith1-plate-v3.png`, `character-dawn-v2-4k.png` | $0.3402 | B2 |
| `twohander-ring-teal-v3.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `dawn-head-v3.png` | $0.0530 | B2 |
| `twohander-tower-v3.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `dawn-head-v3.png`, `korvus-head-v3.png` | $0.0530 | B2 |
| `keyart-01-v3-candidate.png` | gpt-image-2.6-sunburst | 16:9 @ 4K | `monolith1-plate-v3.png` | $0.0530 | B2 |
| `poster-bg-v3-8k.jpg` | nano-banana-3 | 2:3 @ 8K | `monolith1-plate-v3.png`, `keyart-01-v2-4k.png` | $0.3402 | B2 |

**Total estimate: $1.68** at catalog prices (sunburst-high 0.053, nb3 4K 0.113, nb3 8K 0.3402). That's 6 sunburst, 3 nb3-4K and 3 nb3-8K.

Order (dependencies):
1. Run first: `korvus-head`, `saltflat-edgeon`, `white-room`.
2. Then: `korvus-body` (needs korvus-head), `second-player-8k`, `saltflat-frontal` (needs saltflat-edgeon).
3. Then the rest of B2. `twohander-tower` needs korvus-head.

Keep at most 3 calls in flight.

Recommended pre-run decisions for Main:
- (a) Accept monolith1-plate-v3 at h/w 2.09 / edge 0.095 as the reference, or spend $0.053 on one reroll. It's the parent ref for 5 B2 calls.
- (b) Fern handedness on dawn-head/body: either `magick -flop`, which flips the profile direction too, or amend canon to the right shoulder.
- (c) Reroll dawn-young ($0.053) with "crown ring clearly visible" and "knuckles below the knees".

Gates to run after generation:
- **Poster:** `cd /fast/scratch/dawn-v2/tmp/r27 && python3 gate_poster.py <out> --poster --obj T,B --moon-roi 0.0,0.22`.
  - Object 20→76% of height (must be ≥ 50% H).
  - Moon within ±2% W.
  - Bottom 22%: meanL ≤ 18 and SD ≤ 10.
  - D_4k ≥ 25.
- **Any 8K:** run `metrics.py`. Native D50 < 25 means **"ship at 4K label, never market as 8K"**.
- **Second-player:** black ≥ 45%.
- **Bridge:** D_4k ≥ 35 and mirror correlation ≥ 0.75.

## Installs
None. Used the existing ImageMagick, python3, numpy, opencv and Pillow.
