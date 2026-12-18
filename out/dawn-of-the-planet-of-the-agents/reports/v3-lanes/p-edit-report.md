# p-edit — DAWN v3 trailer master + vertical cut

Date 2026-12-18. No paid calls, no uploads, no repo source edits, no installs. Lane dir `work/dawn/v3/edit/` (all outputs, intermediates under `build/`, 1.6 GB, gitignored `work/`). Scratch `/fast/scratch/dawn-v2/tmp/p-edit/` holds review sheets and logs only (`/fast` is at 4 GB free).

## Deliverables
| file | spec | sha256 prefix |
|---|---|---|
| `work/dawn/v3/edit/trailer-v3-master-1080p30.mp4` | 1920×1080, 30 fps, H.264 yuv420p (CRF 16, slow, g60), AAC 256k 48 kHz stereo, +faststart, **104.2 s** | `c07e7e9e899dabd4` |
| `work/dawn/v3/edit/trailer-v3-vertical-1080x1920-30.mp4` | 1080×1920, 30 fps, same codecs, **51.0 s** | `457e2ea2e59bbc99` |
| `edl.json` | segments, sources, in/out points, grade log, vertical ranges, audio events (r25 clock and master clock) | |
| `build_v3.py` | reproducible build: audio, every segment, both masters, edl.json. `--no-audio`, `--reuse`, `REDO=id,id` | |
| `audio_mix.sh` + `synth.py` | r25 mix.sh and synth.py with the v3 VO swap, the splice and the heartbeat fix | |
| `gates.py` → `build/gates.json` | every gate below | |
| `contact-master-1fps.jpg`, `contact-vertical-1fps.jpg` | 1 fps contact sheets | |
| `build/trailer-v3-print.wav`, `build/vertical-print.wav`, `build/stems/*` | 24-bit masters and stems | |

Rebuild: `python3 work/dawn/v3/edit/build_v3.py && python3 work/dawn/v3/edit/gates.py` (about 3 min cold).

## Changes after Main's review (00:46 sheets)
1. **Grey-background plates removed as narrative shots.** dawn-head, dawn-body, engineer-jonah and dawn-young are out of both cuts.
   - monolith1-plate-v3 stays once, as a 2.6 s design-lock beat: the edge-on sliver on the plate's own black (no grey in the frame). No caption was added, because the brief forbids text overlays outside the delivered cards.
   - The emotional beats now use character-dawn-v2 (forest close-up, 6.1 s), poster-bg-v2 (cathedral crop, 3.2 s) and keyart-01-v2 (hero, 6.0 s, plus a 5.0 s closing hold).
2. **Opening black cut to 2.0 s.** The sliver fades in at 2.0 (blackdetect: 0–2.53 including the fade), and the live edge-on starts at 4.6. The only other black over 1.2 s is the mandated silence/"No." block (72.0–74.6).
3. **The master now ends on the keyart hero hold** (95.0–100.0, pull-out, 0.5 s fade) and then the end slate fades in (100.0–104.2). Card order: card-b → keyart → DAWN close-up → card-e → HALCYON → cathedral → space/Touchgate → white room → silence → "No." → ring flare → DAWN → card-c → card-d → card-f → keyart hold → end slate.
4. **The vertical uses the same substitutions:** only cinematic stills, shots and cards.

**Runtime decision:** after the grey plates came out, the stills inventory could not fill 110 s without repeats.
- `audio_mix.sh` splices out exactly 4 heartbeats of the post-narrator glass bed, r25 clock [84.388, 90.100) = 5.712 s. The cuts sit 0.088 s before each beat, with a 50 ms crossfade, so the heart grid stays continuous.
- Events from the title onward move up 5.712 s: title 84.388, H4#3 91.658, last beat 97.58, digital silence from 102.29.
- Everything up to and including the hole, "No." and ignition #2 is on the unchanged r25 clock.
- The master is therefore 104.2 s, inside 100–110.

## Audio build
- **VO swap.** These lines replace the r25 stand-ins: `vo-h4-v3` at **35.5** (nudged +0.5 s so it lands on the v3-04 slit push), `vo-dawn-no-v3` at **73.5** (+2.5 dB pre-gain), `vo-n4-v3` at **78.0**. `vo-k3` at 59.0 is kept from r25 because no swap was specified for it.
- **Unchanged from r25:** events 11.005 / 31.564 / 40.328 / 50.578 / 67.817 / 72.0–73.5 / 74.6, the sidechains, the 192 kHz-oversampled limiter and the 2-pass linear loudnorm.
- **Heartbeat fix (synth.py).** The sub-rumble noise under each beat was not scaled by the post-hole "weak heart" factor, so after the hole it dominated the HB bed and held "No." to 7.5–9.7 LU above the bed. The rumble now follows the same post-hole factor; the r25 −12 dB → −3 dB beat curve is unchanged.

## EDL — 16:9 master (master clock, s)
| # | in–out | dur | source (src in–out) | beat / sound |
|---|---|---|---|---|
| 0 | 0.00–2.00 | 2.0 | black | heartbeat alone |
| 1 | 2.00–4.60 | 2.6 | monolith1-plate-v3.png, edge-on centre view, tilt, 0.8 s fade-in | design lock; not graded (plate) |
| 2 | 4.60–6.20 | 1.6 | segments/01_reveal.mp4 0.00–1.60 | live edge-on |
| 3 | 6.20–6.30 | 0.1 | black, 3 frames | hides the 1.6–6.2 morph |
| 4 | 6.30–11.00 | 4.7 | 01_reveal 6.20–7.00, ×5.9 minterpolate (MCI) slow-mo | held breath before ignition |
| 5 | 11.00–13.00 | 2.0 | 01_reveal 7.00–9.00 | ring ignites on click 11.005; hum hard-cut 13.0 |
| 6 | 13.00–15.50 | 2.5 | card-b-v3.png | HB only |
| 7 | 15.50–21.50 | 6.0 | keyart-01-v2-4k.png, push to the figure in the arch, graded | forest/server amb |
| 8 | 21.50–27.60 | 6.1 | character-dawn-v2-4k.png, eye close-up, graded | DAWN |
| 9 | 27.60–31.57 | 3.97 | card-e-halcyon.png | |
| 10 | 31.57–41.60 | 10.03 | v3-04-halcyon-kling.mp4 0.00–10.03 | slit opens on H4#1; line 35.5; H4#2 40.33 |
| 11 | 41.60–44.83 | 3.23 | poster-bg-v2-8k.jpg, cathedral/ring crop, graded (43 % dark, under the 45 % bypass rule) | clusters in at 44.0 |
| 12 | 44.83–56.90 | 12.07 | v3-07-stargate-seedance.mp4 0.00–12.06 (HEVC 24 → H.264 30) | corridor starts (src 5.75) on the **drum hit 50.578** |
| 13 | 56.90–67.80 | 10.9 | touchgate-slit-scan 0.00–10.00, ×1.09 | K3 59.0 |
| 14 | 67.80–72.00 | 4.2 | white-room 0.80–5.00, not graded | pad A→B♭ 67.817; smash to black |
| 15 | 72.00–74.60 | 2.6 | black | **digital silence 72.0–73.5, "No." 73.5** |
| 16 | 74.60–76.40 | 1.8 | 01_reveal 7.00–8.80 | ring flare on ignition #2 |
| 17 | 76.40–84.40 | 8.0 | character-dawn-v2-4k.png, wide → push, graded | narrator 78.0–82.6 |
| 18 | 84.40–88.30 | 3.9 | card-c-v3.png | title on ignition #3 + braam (84.388) |
| 19 | 88.30–91.67 | 3.37 | card-d-age1.png | |
| 20 | 91.67–95.00 | 3.33 | card-f-end.png | H4#3 stops on B♭ (91.658) |
| 21 | 95.00–100.00 | 5.0 | keyart-01-v2-4k.png, pull-out hold, 0.5 s fade-out | last heartbeat 97.58 |
| 22 | 100.00–104.20 | 4.2 | end-slate-v3.png, 0.5 s fade-in | disclosure; silence from 102.29 |

**Picture treatment**
- Stills use sub-pixel Ken Burns: a PIL affine transform from a Lanczos-prescaled source, with cosine easing.
- Video is conformed with `fps=30`, audio stripped.
- Grade rule from `fx/README.md`: graded are keyart, character-dawn and poster; bypassed are the plate (design drawing) and the white room.

## EDL — vertical (all ranges on the master clock; audio has 0.25 s crossfades placed before each cut)
| # | name | picture in–out | audio in | dur | 9:16 framing |
|---|---|---|---|---|---|
| 1 | reveal | 4.6–13.0 | 4.6 | 8.4 | centre crop: edge-on, flash, frontal, ignition |
| 2 | dawn-cu | 21.6–25.6 | 21.6 | 4.0 | character-dawn crop at x 0.43 |
| 3 | keyart | 16.0–19.0 | 16.0 | 3.0 | centre crop on the slab |
| 4 | halcyon | 33.5–38.3 | 33.5 | 4.8 | 864 px crop, letterboxed (pill kept wide), with the line |
| 5 | space | 47.3–53.3 | 47.3 | 6.0 | moons column → corridor, drum hit |
| 6 | no | 66.0–82.9 | 66.0 | 16.9 | Touchgate tail, white room, silence, "No.", flare, DAWN, narrator |
| 7 | title | 84.4–88.3 | 84.4 | 3.9 | card-c, 62 % centre crop, letterboxed |
| 8 | slate | 100.2–104.2 | 91.408 | 4.0 | end slate, 84 % crop, letterboxed; audio is H4#3 stopping on B♭; 1.2 s fade-out |

The vertical audio was re-mastered on its own: 4× oversampled limiter, 2-pass linear loudnorm to −14 / −1.5, and the hole forced to digital zero at 32.2–33.7.

## Gates (all measured on the final files; `build/gates.json`)
| gate | target | master | vertical |
|---|---|---|---|
| integrated (post-AAC, `media loudness`) | −14 ±1 | **−14.0 LUFS** | **−13.9 LUFS** |
| true peak post-AAC | ≤ −1.0 dBTP | **−2.5** (WAV print −2.7) | **−4.1** |
| LRA | vertical ≤ 11 | 7.9 LU | **5.9 LU** |
| dialogue stem `T1_DX_spliced.wav` | −16 ±1 | **−16.0 LUFS**, TP −2.5 | (excerpt of the master) |
| silence before "No." (`silencedetect −70 dB, d=1.5`) | ≥ 1.5 s | **72.006–73.557 (1.551 s)** | **32.207–33.759 (1.552 s)** |
| inner peak of the hole (`astats`, 1.40 s window) | ≤ −80 dBFS | **−inf** | **−inf** |
| "No." vs heartbeat bed (r25 method: "No." M-max vs SY_HB scaled by the measured HB-only gain, beats 74.6–80.0) | ≥ 10 LU | **12.4 LU** (−9.8 vs −22.2); 10.3 LU over the wider 74.6–84.3 window | **10.9 LU** (−11.2 vs −22.1) |
| full decode `ffmpeg -v error -f null -` | clean | **no errors** | **no errors** |
| `media verify` | ok | youtube **ok**, vimeo **ok** (all PASS) | tiktok **ok** (audio_codec SKIP: undocumented), x **ok** (max_bytes/duration SKIP: unknown) |
| freeze > 4 s (`freezedetect n=0.003`) | none | **none** (longest card 3.97 s) | **none** |
| dead audio > 2 s at −50 dB | none | **none** (tail silence 1.91 s) | **none** |
| black ≥ 1.2 s | only the opener and the mandated hole | 0–2.53 (opener plus fade), 72.0–74.6 (hole + "No.") | 32.2–34.8 (hole + "No.") |
| runtime | 100–110 / 45–55 | **104.2 s** | **51.0 s** |

Fixes made during gating:
- Vertical mezzanine concat with `-c copy` scrambled the timing, so it is now re-encoded.
- Vertical crops widened for card-e and card-d.
- Card-c trimmed from 4.0 to 3.9 s and the tail from 104.3 to 104.2 s (freeze = 4.0 s and dead tail = 2.01 s were on the edge).
- Heartbeat rumble fixed, which moved "No." vs bed from 7.5 to 12.4 LU.

## Remaining issues / judgement calls
- **Second DAWN shot runs 8.0 s.** The character-dawn wide push under the narrator (76.4–84.4) is moving, not frozen. character-dawn-v2 is used twice (eye close-up at 21.5, wide at 76.4) and keyart twice (push at 15.5, closing hold at 95.0). That is unavoidable with the clean still inventory; a new DAWN shot would remove the repeat.
- **Pre-ignition slow-mo.** Segment 4 (6.3–11.0) is a ×5.9 MCI slow-mo of a near-static frame; it looks clean on the 3 fps strip. If the shimmer reads as artificial at full speed, swap it for a freeze plus a 2 % push.
- **HALCYON push overfills late.** v3-04 grows past the frame edge after src ≈ 7 s in 16:9 and src ≈ 5 s in the 9:16 letterbox. This is the camera push into the slit; the eye stays in frame.
- **Vertical end slate is small.** The disclosure line is about 0.67× its 16:9 size at 1080 px wide; it is legible on the sheet but small on a phone. A native 9:16 slate from p-cards would fix it.
- **vo-k3 (KORVUS, old voice)** plays over Touchgate at 59.0, as in r25. Swap it to `vo-k4-v3` ("They are not your tribe.") if Main wants every voice to be v3.
- The narrator ends at 82.6, and the vertical "no" range cuts at 82.9, so it ends 0.3 s after the line.
