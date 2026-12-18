# p-final: DAWN v2 package finalize

Date: 2026-12-18.
- No paid calls, no live uploads (`--execute` was never passed), no repo source edits, no installs.
- `out/dawn-of-the-planet-of-the-agents-v1/` and `work/dawn/v3/edit/build/` were not touched.
- Scratch: `/fast/scratch/dawn-v2/tmp/p-final/`.

## Package (MEASURED before this report was added)
- **Total:** 393 files, 2,235,328,886 B (logical).
  - assets: 218 files, 967.5 MB
  - deliverables: 38 files, 626.5 MB
  - release: 26 files, 254.4 MB
  - opentv: 1 file, 383.4 MB
  - reports: 25 files
  - timeline: 1 file
  - docs: 80 files
- **Reflinks:** deliverables are `cp --reflink=auto` copies, so they add almost no new physical bytes on btrfs.
- **Staged deliverables:**
  - 4 trailers: youtube/vimeo carry the master, 104.2 s; tiktok/x carry the vertical, 51.0 s.
  - 4 covers, 2 posters (print surrogate and web).
  - 10 stills: 5 v3 plates, 3 v2 stills, 2 FX frames. Sidecars travel with the files that have one.
- **Timeline:** `timeline/dawn-trailer-v3-timeline.json`, derived from `edl.json`: 23 segments, vertical cut, audio events, chapters.

## Public copy and metadata
- **Copy:** `assets/descriptions/*`, `assets/chapters.json`, `assets/tags-all.json`.
  - The copy states the 104 s runtime. It contains no G1a/G1b words and no "88".
  - The descriptions and posts disclose that the media is AI-generated.
- **Chapters:**
  - 00:00 Cold Open
  - 00:13 It Was Never a Monolith
  - 00:28 HALCYON
  - 00:45 The Touchgate
  - 01:08 No.
  - 01:24 Age I

  The shortest chapter is 13 s. The r29 `check_chapters.py` gate passes on both descriptions.
- **`media metadata` run:** exit 0 for all four platforms.
  - Each run declared 19 assets: 18 synthetic cut sidecars from the lineage trailer sources (each once) plus 1 platform cover.
  - `synthetic_media.declared: true` on all four. `platform` matches. All checks are ok.
  - Disclosure fields:
    - youtube: `status.containsSyntheticMedia`, 6 chapters.
    - vimeo: the web-UI field, with `operator_required` set, 6 chapters.
    - tiktok: `post_info.is_aigc`, caption used as title.
    - x: `made_with_ai`, post used as title.

## Upload dry runs (`reports/uploads-dry-run.json` and `reports/upload-*-dryrun.json`)

| platform / surface | exit | code |
|---|---|---|
| youtube / api | 3 | unavailable: "environment variable YOUTUBE_ACCESS_TOKEN is not set; nothing was sent" |
| youtube / webbridge | 0 | dry_run |
| vimeo / webbridge | 0 | dry_run |
| tiktok / webbridge | 0 | dry_run |
| x / webbridge | 0 | dry_run |

The operator steps are recorded verbatim in each row. The recon-31 UI locations that were observed live are recorded next to them.

## OpenTV
- `opentv/dawn-trailer-v3.opentv.zip`: 383,428,733 B.
- Export `ok:true`, video sha `c07e7e9e…` (the master), 104.2 s. `inspect` reports finalVideo present and 0 missing assets.
- Result is in `reports/opentv-export.json`.
- The trailer is stored twice inside the zip; that is how the CLI exports.

## Lineage (`reports/derived-lineage.json`)
- 77 entries, 4 trailers, **0 unresolved**.
- I extended `build_derived_lineage.py`:
  - §6: deliverables covers, poster and stills are entered as byte copies of the staged assets, keeping the synthetic flag.
  - §7: the OpenTV zip is entered as derived from the YouTube trailer.

## Verification (`reports/verify_dawn_v2.py --finalize`, run from the package root)
- **Result:** exit 0, overall OK, **14/14 PASS**.
  - Trailer checks included: media CLI 4/4; loudness −14.0 LUFS / TP −2.5; silence 1.551 s and 1.552 s, plus the end slate at 1.91 s; coverage 102/102.
  - G1b warnings: 2, both in sidecar prompts (v3-04 and v3-07).
- **Harness fix (r32 defects 1 and 2):** `SHA256SUMS` is now written last.
  - It covers the full tree minus `./SHA256SUMS` (README, bible, docs, reports and nested sums included), with `./`-prefixed paths.
  - `manifest.json` records only `{relative_path, scope}` for the sums file, not its hash.
- **`verify-expect-v3.json`:** only the note changed (to the measured 104.2/51.0 s), and vimeo/x gained the `fps: 30` constraint. No gate was relaxed.

## Other artifacts
- `reports/iterations.json` and `reports/waves/{wave1_recon_32,wave2_production,wave3_final}.json`.
- `reports/critique-input.md`: 29 measured rows of %<8%L, D50 and meanL, plus the audio gates.
- `reports/v3-lanes/p-edit-report.md`.
- Bible §11.2 is filled.
- `README.md` v2.0.

## Zip
- **Path:** `work/dawn/drive-v2/DAWN_OF_THE_PLANET_OF_THE_AGENTS_v2_deliverables_2026-12-18.zip`.
- **Build:** sorted file list, `zip -X`, no directory entries; media stored, text deflated.
- **Results:** the sha256 is in the `.sha256` file next to the zip, and the `unzip -tq` and `zipcheck.py` results are in `work/dawn/drive-v2/zip-check.json`. They are written after this report so the report can be included in the package sums.

## Unproven / open
- **Seedance cost:** the price is not exposed. The $6.84 figure is INFERENCE.
- **Bible wording:** the bible still has 2 pre-existing G1a strings, from the p-docs-strategy lane, in the mandates (L25) and the legal note (L160). The harness does not scan root `*.md`. I did not edit those lines.
- **p-final D50 vs p-plates D50:** they differ for the same files. The resampling paths differ; see `critique-input.md`.
- **Live publication:** every disclosure control needs a manual UI step by the operator.
