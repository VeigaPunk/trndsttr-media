# p-video-a · DAWN v3 motion Wave A report

Lane p-video-a · 2026-12-18 · paid video generation (cap $12). Evidence labels: MEASURED / SOURCE / INFERENCE.
Outputs: `work/dawn/v3/shots/` · ledger `work/dawn/v3/shots/LEDGER.jsonl` (submit rows include reference roles; landed rows hold sha/wall) · scratch `/fast/scratch/dawn-v2/tmp/p-video-a/`.

## Summary
| shot | file | model | spec (ffprobe, MEASURED) | wall-clock (sidecar) | cost | verdict |
|---|---|---|---|---|---|---|
| V3-04 | `v3-04-halcyon-kling.mp4` | kling-4.5-preview | h264 1920×1080, **24 fps**, 241 frames, 10.042 s, 6.7 Mb/s; AAC 44.1 kHz stereo (mean −25.2 dB, peak −12.9 dB: **scratch audio, strip in conform**) | 03:06:57→03:10:32 = **215 s** | $2.198 (catalog $0.2198/s × 10 s) | **KEEP.** One continuous centred dolly-in from the server-cathedral wide (racks, top light shaft, floor reflection) to a full-frame crimson slit. Bright pupil sits left of centre throughout. No cut or morph (checked at 6 fps over 3.6–5.2 s); no text. |
| V3-07 | `v3-07-stargate-seedance.mp4` | doubao-seedance-2-5-260628 | **hevc** 1920×1080, **24 fps**, 289 frames, 12.064 s, 18.9 Mb/s; AAC **32 kHz** stereo (mean −27.4 dB, peak −5.1 dB) | 03:06:57→03:09:04 = **127 s** | **not exposed** (see below) | **KEEP.** About 0–5 s: banded amber/bone gas giant with a vertical moon line, slow push. Then a corridor of light: teal → amber → crimson → white, one-point and dead centre, with ring flashes at the vanishing point (a small crimson ring, then a bone-white ring in the white phase). No text or glyphs. The streak planes run left/right (vertical walls), not floor/ceiling. |

Both tasks ran concurrently (submitted together, no 429). Total wall-clock for Wave A: **215 s**.

## Calls (exact)
- **V3-04:** `kling-4.5-preview`, `durationSeconds:10`, `resolution:"1080p"`, `aspectRatio:"adaptive"`, `watermark:false`. One reference, `out/dawn-of-the-planet-of-the-agents/assets/images/halcyon-eye-v2-4k.png`, role **first_frame** (sha256 fb5c4ade…). Prompt is r28 V3-04 verbatim.
  - jobId `opendesign-video`, provider task `vwt_2230e25d-af84-4521-9e77-646723226c23`.
  - Output sha256 `020a04fa46dcc52ee47dba587c16752b1a7c92e15f8331740cfbbc806f2ad5a3`, 8 547 002 B. Sidecar bytes and sha match the file.
- **V3-07:** `doubao-seedance-2-5-260628`, `durationSeconds:12`, `resolution:"1080p"`, `aspectRatio:"16:9"`, `generateAudio:true`, no references (text-only, per r28).
  - The prompt is r28 V3-07 with the r19 S4a gas-giant alignment added as an opening clause ("banded gas giant in amber and bone… small moons strung in a perfect vertical line… plunges through it as space tears open into…"). "no objects" was dropped so the opening would not contradict the planet. The dry run passed before submitting.
  - jobId `opendesign-video-2`, provider task `vwt_e1fef35e-1cd4-4256-a3bc-aa523140c447`.
  - Output sha256 `27c32581b904a5f2fea76c69ccb2d13cc8c439b0e1b2d15fd81f54e9599cf49b`, 28 748 138 B. Sidecar bytes and sha match the file.
- **Process** (both shots):
  - Ran the dry run first and it passed.
  - Checked that neither the `out` file nor its sidecar existed before submitting.
  - Made one paid POST per shot and wrote the ledger row straight after.
  - The async download landed and `opdomp_status` reported remote `succeeded`.
  - No errors, no 429/401/402/outcome_unknown, no retries.

## First live Seedance 2.5 measurement (MEASURED)
- **Wall-clock: 127 s for 12 s at 1080p with audio**, which is ≈ 10.6 s of wall-clock per output second. That is faster than kling (215 s for 10 s, ≈ 21.5 s/s) and far below r28's 3–6 min INFERENCE. Plan Wave B seedance at about 2–3 min per shot.
- **Container differs from kling:**
  - Video is **HEVC/H.265**, not h264, at 18.9 Mb/s and 24 fps (no conform needed).
  - Audio is AAC **32 kHz**.
  - Re-encode or resample in the conform if the timeline is h264 / 48 kHz.
- **Native audio:** the track is real and non-silent (mean −27.4 dB, peak −5.1 dB). r28 says discard it for V3-07 (the L3 cluster owns the beat).
- **Cost: NO token or cost field is exposed anywhere this lane can read.**
  - The sidecar has no usage block.
  - `opdomp_status` remote returns only `{id, status:"succeeded", assetCount:1}`.
  - The real Seedance charge has to be read from the AMR workspace usage/billing page, which this lane could not reach without credentials. **The $0.57/s figure is still unverified.**
  - At that estimate V3-07 would cost $6.84 (INFERENCE).

## Spend
| item | $ |
|---|---|
| V3-04 kling 10 s | 2.198 (catalog rate) |
| V3-07 seedance 12 s | unknown; ≈ 6.84 at the $0.57/s estimate (INFERENCE) |
| **lane total** | **≈ $9.04 estimated, under the $12 cap**. Only the kling share is confirmed by the catalog rate. |

## Contact frames (scratch)
- `v3-04-mid.jpg` (t = 5.0 s)
- `v3-04-sheet.jpg` (8 frames, 1.25 s apart)
- `v3-04-transition.jpg` (3.6–5.2 s at 6 fps, continuity check)
- `v3-07-mid.jpg` (t = 6.0 s)
- `v3-07-sheet.jpg` (8 frames, 1.5 s apart)

## Conform notes
- **V3-04:** `-map 0:v` / `-an` (kling scratch AAC). It is 24 fps native.
  - The opening wide shows server racks and floor reflection. If the slot needs only the pure slit, trim to about 5 s onward, where the pill fills the frame by about 7.5 s.
- **V3-07:** strip the native audio.
  - Cut points: the planet hold runs about 0–4.5 s, and the corridor starts around 5 s. Composite the JBM glyph slit-scan over the corridor section in post.
  - Decode is HEVC.

## Failures
None.

Installs/updates: none.
