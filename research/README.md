# Research provenance

Raw reports from the 2026-12-09 reconnaissance behind `platforms/*.json`, `catalog/tools.json` and the docs. Most are in Simplified Chinese (the working language of the lane that produced them); commands, identifiers and URLs are verbatim. Each report labels its claims `documented`, `environment_observed`, `empirically_tested` or `unavailable`.

**These are provenance, not authority.** The integrators re-read the pivotal official sources before encoding a fact; where a report and the curated files disagree, the curated files and the platform pages win. Known corrections are listed below.

## Layout

| Path | What | Count |
| --- | --- | --- |
| [`recon-wave/`](recon-wave/) | Lead synthesis (English) and the eight scout handoffs it coordinated: prior art and FFmpeg fit, encoding and packaging, editing and interchange, subtitles/TTS/QC, YouTube, Vimeo and Pornhub, TikTok and X, browser/ADB host readiness | 9 |
| [`tools/`](tools/) | One report per candidate tool, judged against the FFmpeg n9.0.2 baseline and the [trndsttr gate](../docs/POSTURE.md) | 31 |
| [`platforms/`](platforms/) | One report per platform sub-topic (ingest, API lifecycle, components, web UI, Android, clients, success evidence) and per fallback runtime | 32 |

Together the tool and platform reports are 63 independent lanes. All are read-only: no installs, no logins, no form submissions, no uploads.

## Corrections

- `recon-wave/S8BrowserAdbHost.md` and the lead synthesis call Andypip "nonexistent / unavailable". That is wrong for the reference host: Andypip is a private local emulator CLI. The upload writer ran it, and `media upload android status` reported `emulator-5590` ready ([FALLBACKS.md](../docs/FALLBACKS.md)). The public-package search in the report was simply the wrong place to look.
- `recon-wave/S8BrowserAdbHost.md` says TikTok and YouTube have no official publish API. They do; see the S5 and S7 handoffs and [`docs/platforms/`](../docs/platforms/).
- The Vimeo "chapters cannot be added through the API" claim refers to text tracks of type `chapters`; a separate chapters resource exists. See [`docs/platforms/vimeo.md`](../docs/platforms/vimeo.md).
- Pornhub limits from the 2025 Playbook (65-char titles, 8 categories, 10 GB) conflict with newer help-center articles (100, 4, 50 GB). Both are recorded in [`docs/platforms/pornhub.md`](../docs/platforms/pornhub.md); the catalog stores the conservative values.
- Host paths were rewritten to `~/` and the sample is referenced by basename only.
