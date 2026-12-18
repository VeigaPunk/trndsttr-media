# CRITIQUE V2 — DAWN OF THE PLANET OF THE AGENTS (post-v2 rescore)

Parent synthesis · 2026-12-18 · Evidence: `reports/verification.json`, `reports/critique-input.md`, `reports/v3-lanes/*.md`.
Scale identical to `CRITIQUE_AND_ITERATION.md`: 1 = absent/harmful · 5 = present but generic · 8 = distinctive and ship-ready · 10 = canon-defining.

## Scorecard (v1 baseline 4.7 mean → v2)

| # | Axis | v1 | v2 | Evidence for the v2 score |
|---|---|:-:|:-:|---|
| 1 | Concept originality | 7 | **7.5** | Same owned idea ("a monolith you can hold"), now executed dead-serious: no wink in the cut, firmware-string typography, legal line on poster. Concept itself unchanged. |
| 2 | 2001 DNA | 6 | **8** | True 4:9 slab plate (H:W 2.09 vs 2.10–2.40 target; edge-on 0.095 vs 0.10–0.12), pre-dawn 1:9 edge-on reveal, procedural white room (ivory void + orbiting ring), glyph-built Touchgate slit-scan, planet→corridor shot, measured 1.551 s digital silence, crescent alignment on poster (moon −0.61% of width). |
| 3 | Apes DNA | 3 | **5.5** | DAWN v3 finally reads as a new species (split brow plates, sealed muzzle, knuckle-lean ape body plan, crown ring) and carries the trailer's two emotional beats. Still **no tribe formation, no KORVUS, no bridge war in the cut** — blocked by the HTTP 402 balance stop (plates + shots in `ready-to-run.json`). Weakest axis. |
| 4 | Controller-monolith clarity | 5 | **8.5** | Closed unbroken ring, zero face buttons/d-pad/grille, archway grips, edge-on 1:9 sliver, design plate at 4:9; two-read works visually. Plate is 1% off exact published ratios. |
| 5 | Emotional resonance | 4 | **6.5** | Whispered "No." (v3 VO) over digital zero with 12.4 LU contrast; DAWN forest close-up as the human-scale beat. No two-hander / hand-over-ring (blocked); two stills repeat. |
| 6 | Visual craft | 6 | **7** | keyart detail D50 64.2, covers 59–62, poster web edition D50 42.3, true blacks pass on heroes; but the 104 s cut is still mostly Ken Burns stills (3 generative shots + 2 procedural FX), poster native detail 22.5 < 25 (shipped honest as web edition + print surrogate, never marketed 8K). |
| 7 | Typography | 2 | **9** | JBM NL only everywhere: 6 cards + end slate + poster + 4 covers + 4 OST covers; OCR 46/46 lines pass; 17/17 templates JBM-only; 0 non-allowlist characters; stranded-word and centering bugs fixed; XV AGES corrections applied. |
| 8 | Sound | 6 | **8.5** | −14.0 LUFS / TP −2.5 after AAC (LRA 7.9), dialogue stem −16.0, digital silence 1.551 s (inner peak −inf), "No." +12.4 LU over the 38 Hz heartbeat (52→40 bpm), A–D–B♭–A music box, D–A→B♭ flat sixth, no Daisy Bell; 4× oversampled limiter fix. One older KORVUS line remains in the cut. |
| 9 | Box-office / cultural wedge | 4 | **7** | Fresh Dunesday numbers (Doomsday tracking cut to $355–390M, RT 41–44, $101.3M overseas day 1; Dune $87–97M, RT 77–79); attention-hours crown rebased (178–196M person-hours); honest records (181h01m epilogue option; never "longest film"); AI-film landscape + 5 positioning moves. Live beats remain operator-gated. |
| 10 | 180 h feasibility | 4 | **8** | 15 Ages × 12 episodes upload-aligned (14/14 clean YouTube 12 h cuts vs 2/14); measured latency (Seedance 127 s for 12 s; Kling ~23 s per output-second; ≥3 concurrent); ~$94k single pass, ~$166–188k with retries; ~116 days at 3 concurrent; pilot E01 ≈ $573, cap $1,700; 180h stated as BLUEPRINT. |

**Mean: 7.55** (v1 4.7). Weighted (axes 3/4/5/7 ×1.5): **7.52**.

## Verdict

All automated hard gates pass — `verify_dawn_v2.py --finalize` 14/14, 86/86 sidecars valid, 130 media probed, 46/46 OCR lines, 102/102 new-file coverage, 0 hard brand hits (2 documented homage warnings inside v3 shot sidecar prompts, absent from public text and metadata).

The v1 ship bar required mean ≥ 7.5, no axis < 6, and axes 3/4/7 ≥ 7. v2 meets the mean and clears axes 4 and 7, but **axis 3 (Apes DNA) sits at 5.5 because the blockbuster images — the tribe, KORVUS, the Bridge — are still unproduced.** The blocker is the account balance (HTTP 402), not design or tooling: 12 calls (~$1.68) are staged in `reports/v3-lanes/p-plates-report.md` / `ready-to-run.json`, and the bridge-war / two-hander / star-child motion calls are specified in `docs/recon-v2/28-motion-v3.md`. On top-up, run those first: KORVUS head → bridge ranks 21:9 → two-hander → migration/bridge motion, then re-cut and re-score axis 3.

## Stop rules for the next round

1. Finish the 12 blocked image calls only after the KORVUS head sheet (it gates the body plate, the Bridge key art and the two-hander).
2. Any new paid call after the 402 must re-run that day's dryRun; never resubmit on an unknown outcome.
3. Freeze the PoC again only when axis 3 ≥ 7 and the two repeated stills in the cut are replaced by new motion.
4. Every voice line that must survive the 2026-12-31 ElevenLabs default-voice expiry must be generated before then (HALCYON's two remaining E01 lines are the first order).
