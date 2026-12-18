# CRITIQUE_V2 input: measured asset table (p-final, 2026-12-18)

All values MEASURED by p-final on the staged package files unless marked otherwise.

- **%<8%L**: share of pixels whose 8-bit grey / 2.55 < 8 (G4 true black: ≥8% on heroes, ≥45% on HALCYON).
- **D50**: Laplacian SD per r17 G5: OpenCV `INTER_LANCZOS4` 50% → 8-bit grey → 4-neighbour kernel `[0,1,0;1,-4,1;0,1,0]` (`filter2D`, float32) → SD. Gate ≥35 hero / ≥25 poster. Void frames (cards, black plate) should be masked; values here are unmasked.
- **D50 (p-plates)**: the plates lane's own D50 for the same file. It differs from the p-final number, so the two resampling paths are not identical (the p-plates path is not reproduced here). Use one method consistently when scoring.
- Trailers: medians over 1 fps frames, including the black opener, the silence hole and fades.

| file | dims / duration | bytes | %<8%L | D50 | D50 (p-plates) | meanL |
|---|---|---:|---:|---:|---:|---:|
| `assets/covers-ost/halcyon-s-music-box.jpg` | 3000x3000 | 294,606 | 28.82 | 28.22 | — | 23.7 |
| `assets/covers-ost/no.jpg` | 3000x3000 | 276,174 | 44.04 | 19.22 | — | 14.06 |
| `assets/covers-ost/obsidian-heart.jpg` | 3000x3000 | 212,139 | 91.31 | 26.55 | — | 7.0 |
| `assets/covers-ost/the-flat-sixth.jpg` | 3000x3000 | 357,787 | 37.17 | 27.69 | — | 23.91 |
| `assets/v3/cards/card-b-v3.png` | 1920x1080 | 1,295,441 | 89.8 | 33.21 | — | 7.68 |
| `assets/v3/cards/card-c-v3.png` | 1920x1080 | 1,359,271 | 92.42 | 29.78 | — | 7.43 |
| `assets/v3/cards/card-d-age1.png` | 1920x1080 | 1,341,121 | 93.57 | 23.37 | — | 6.46 |
| `assets/v3/cards/card-e-halcyon.png` | 1920x1080 | 324,138 | 98.09 | 41.5 | — | 5.53 |
| `assets/v3/cards/card-f-end.png` | 1920x1080 | 270,711 | 96.76 | 24.88 | — | 5.81 |
| `assets/v3/cards/dawn-poster-v3.png` | 6656x9984 | 63,212,869 | 45.58 | 22.35 | — | 16.24 |
| `assets/v3/cards/end-slate-v3.png` | 1920x1080 | 376,535 | 97.2 | 61.24 | — | 6.26 |
| `deliverables/poster/dawn-poster-v3-web.jpg` | 2000x3000 | 1,296,557 | 45.36 | 42.3 | — | 16.25 |
| `deliverables/poster/dawn-poster-v3.jpg` | 6656x9984 | 14,866,470 | 45.59 | 22.49 | — | 16.24 |
| `deliverables/stills/character-dawn-v2-4k.png` | 3840x2160 | 10,204,319 | 10.62 | 23.76 | — | 30.62 |
| `deliverables/stills/dawn-body-v3.png` | 3840x2160 | 9,956,554 | 0.32 | 33.62 | 20.4 | 36.84 |
| `deliverables/stills/dawn-head-v3.png` | 3840x2160 | 10,426,073 | 1.14 | 44.91 | 27.15 | 35.97 |
| `deliverables/stills/dawn-young-v3.png` | 3840x2160 | 10,740,600 | 0.13 | 16.94 | 10.7 | 40.91 |
| `deliverables/stills/engineer-jonah-v3.png` | 3840x2160 | 13,693,763 | 0.14 | 27.39 | 18.72 | 41.53 |
| `deliverables/stills/keyart-01-v2-4k.png` | 3840x2160 | 13,926,649 | 15.11 | 64.19 | — | 29.92 |
| `deliverables/stills/monolith1-plate-v3.png` | 3840x2160 | 4,923,693 | 92.02 | 29.86 | 22.67 | 3.41 |
| `deliverables/stills/poster-bg-v2-8k.jpg` | 6656x9984 | 33,715,313 | 46.06 | 18.38 | — | 15.51 |
| `deliverables/stills/touchgate-mid-5s.jpg` | 1920x1080 | 552,639 | 69.53 | 31.42 | — | 6.55 |
| `deliverables/stills/white-room-mid-3s.jpg` | 1920x1080 | 54,815 | 5.05 | 11.11 | — | 92.01 |
| `deliverables/tiktok/cover/cover-tiktok-v3.jpg` | 1080x1920 | 436,455 | 48.77 | 43.72 | — | 17.34 |
| `deliverables/vimeo/cover/cover-vimeo-v3.jpg` | 1920x1080 | 695,505 | 30.15 | 62.01 | — | 26.23 |
| `deliverables/x/cover/cover-x-v3.jpg` | 1080x1920 | 436,455 | 48.77 | 43.72 | — | 17.34 |
| `deliverables/youtube/cover/cover-youtube-v3.jpg` | 3840x2160 | 2,346,225 | 30.27 | 59.37 | — | 26.33 |
| `deliverables/youtube/video/dawn-trailer-v3-1080p.mp4` | 1920x1080 · 104.2 s | 191,812,834 | 59.47 | 29.07 | — | 11.77 |
| `deliverables/tiktok/video/dawn-trailer-v3-1080x1920.mp4` | 1080x1920 · 51.0 s | 57,288,720 | 56.91 | 14.88 | — | 12.04 |

## Gates (MEASURED, from `reports/verification.json` and `reports/v3-lanes/p-edit-report.md`)

| gate | master 16:9 | vertical 9:16 |
|---|---|---|
| runtime | 104.2 s, 1920×1080, 30 fps | 51.0 s, 1080×1920, 30 fps |
| loudness post-AAC | −14.0 LUFS-I, TP −2.5 dBTP, LRA 7.9 | −13.9 LUFS-I, TP −4.1, LRA 5.9 |
| dialogue stem | −16.0 LUFS | — |
| digital silence before "No." | 72.006–73.557 (1.551 s), inner peak −inf | 32.207–33.759 (1.552 s), −inf |
| "No." over heartbeat bed | 12.4 LU | 10.9 LU |
| end-slate silence | 102.29–104.2 (1.91 s) | — |
| `media verify` | youtube ok, vimeo ok | tiktok ok, x ok |
| freeze > 4 s / dead audio > 2 s | none / none | none / none |

- Title-card OCR: 6/6 required cards PASS (JetBrains Mono NL only; 17/17 HTML templates JetBrains-only).
- G1a hard brand hits: 0. G1b homage warnings: 2 (sidecar prompts of v3-04 and v3-07; not public text).
- Sidecars: every generative asset has `synthetic:true`; local renders are covered by `reports/derived-lineage.json` (0 unresolved).

## Known weak points for scoring (SOURCE: p-edit, p-plates reports)
- Motion share is limited: 3 generative shots (reveal, HALCYON, stargate) + 2 procedural FX; stills carry the rest with Ken Burns moves.
- character-dawn-v2 and keyart-01-v2 each appear twice in the master.
- monolith1-plate-v3 D50 is under the ≥35 hero gate. It appears for 2.6 s as a design-lock beat on native black.
- The 4 grey-background character plates (dawn-head/body/young, engineer-jonah) are out of the cut. They ship only as reference stills.
- The vertical end slate is letterboxed; its disclosure line is about 0.67× the 16:9 size.
- The KORVUS line (vo-k3) is the earlier r25 voice, not a v3 line.
