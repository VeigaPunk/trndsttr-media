# trndsttr-media

An agent-operable media toolchain, not another video editor. Local CLIs shape and check media; native platform APIs and explicit browser/Android handoffs publish it. Evidence and the manifests this tool writes remain the ground truth.

- FFmpeg/ffprobe first. A companion is adopted only for a measurable capability FFmpeg lacks.
- Direct CLIs and official HTTP APIs. **No MCP.**
- Upload surfaces in decision order: official API → Kimi WebBridge local HTTP → `agent-browser` CLI → ADB.
- No inferred private endpoints, no client-side patch to invent a missing server capability, no credential extraction, no CAPTCHA bypass.
- A command that ran is not necessarily a successful upload. Every integration states what actually ran.
- Generated media is an input, not a deliverable; a generated asset makes synthetic-media disclosure an operator step before any live upload.

**Status (2026-12-17).** 2026-12-17 lunar run: the local `media timeline`/`media edit` pipeline produced and independently verified a 5-platform package (youtube, vimeo, tiktok, x, pornhub) from a 563→910 s (347 s) trim with captions, flashes, overlays and synthesized SFX; two paid `gpt-image-2.6-flare` image calls, recursive self-improvement microbenchmarks and rosebutton parsing were verified, with no live upload in that run ([`evidence/lunar-spellcast-2026-12-17.json`](evidence/lunar-spellcast-2026-12-17.json)). In the follow-up live publish wave, YouTube, Vimeo, TikTok and X were published publicly and verified via their direct URLs (X used its 720x1280 fallback), while Pornhub remains `operator_required` at its age/eligibility upload gate ([`evidence/lunar-publish-2026-12-17.json`](evidence/lunar-publish-2026-12-17.json)). The local pipeline (probe, plan, render, verify, loudness, metadata) and the six platform profiles are tested. Generation: AMR image generation, AMR video generation at the Go-Pro unlimited caps (`magi-2` 1080p/5 s, `happywan` 480p/5 s) and offline cover composition are live-tested; two other video submissions were rejected by the account tier, and the remaining video models were not run. Live uploads run through Kimi WebBridge. Music packaging (`media release`) built five 21-track OST packages on 2026-12-12. The live OST run published all 21 tracks on Vimeo and X and 21 public TikTok posts (20 captions verified; track 16 retains a duplicated filename prefix). YouTube stopped at the channel's daily-upload/one-time-verification gate. Spotify removed all 21 Spotify-for-Creators episodes under its primarily-music policy; **there is no Spotify music-catalog release.** Details and URLs: [`evidence/ost-upload-2026-12-12.json`](evidence/ost-upload-2026-12-12.json) and [`docs/OST-RELEASE.md`](docs/OST-RELEASE.md). Pornhub has no live upload.

## One command for every platform

```sh
media ledger import evidence/*.json      # once per machine: remember what is already published
media publish job.json                   # dry run: render, check and describe for every platform in the job
media publish job.json --execute --yes   # upload; rerun the same command to continue after any stop
```

A rerun encodes nothing that is current and never sends bytes a platform already acknowledged. Platforms that need the same encode share it, and API uploads run at the same time. Twelve platforms publish directly: YouTube, Vimeo, TikTok, X, Instagram, Facebook, LinkedIn, Bluesky, Mastodon, Telegram, Dailymotion and PeerTube; `media channels` shows the token each one needs and which are missing. The job format and the rules are in [`docs/PUBLISH.md`](docs/PUBLISH.md). Tokens can come from the operator's own gateway instead of being pasted before each run, and xsnap can supply source material: [`docs/GATEWAY.md`](docs/GATEWAY.md). To improve the pipeline itself, follow the loop in [`AGENTS.md`](AGENTS.md).

## Prerequisites

| Requirement | Needed by | Notes |
| --- | --- | --- |
| Python ≥ 3.11 | everything | No runtime dependencies (`dependencies = []` in `pyproject.toml`) |
| `ffmpeg` and `ffprobe` on `PATH` | `probe`, `plan`, `render`, `verify`, `loudness`, `metadata`, `compose cover`, `release`, `generate` | Override with `--ffmpeg` / `--ffprobe` |
| Local Chromium | `media compose cover`, and the cover step of `media release` | First of `chromium`, `google-chrome-stable`, `chromium-browser` on `PATH`, or `--chromium PATH` |
| `MODEL_API_KEY` (optional) | `media generate video --model muse-video-2.0` | Meta Model API key, billed per second; clips from the Muse app need no key. See [`docs/MUSE.md`](docs/MUSE.md) |
| `AMR_API_KEY` | `media generate` with AMR models | Read from the environment; never printed, never written to a manifest. `compose cover` needs no key, but reads it if set and refuses inputs containing the value |
| Kimi WebBridge daemon | `media upload webbridge` | Loopback HTTP, default `http://127.0.0.1:10086` |
| `agent-browser` CLI | `media upload agent-browser` | `--agent-browser PATH`, plus `--executable-path` for the browser binary |
| `adb` | `media upload android` | `andypip` is queried for `status` only and is optional |
| `VIMEO_ACCESS_TOKEN` (or `--token-env NAME`) | `media upload api --platform vimeo --execute` | Token is read from the environment, never from the command line |
| The other direct platforms' tokens and targets | `media upload api --platform … --execute` | Listed by `media channels`; read from the environment, never printed |
| `YOUTUBE_ACCESS_TOKEN` (or `--token-env NAME`) | `media upload api --platform youtube --execute` | Token is read from the environment, never printed, never logged |
| `TRNDSTTR_MEDIA_TOKEN_HELPER` (optional) | `media upload api`, `media publish`, `media channels` | A command run as `HELPER NAME` that prints the value of a token variable the environment lacks, such as the gateway's `afg-token`; see [`docs/GATEWAY.md`](docs/GATEWAY.md) |

No model key and no network access are needed for `probe`, `plan`, `render`, `verify`, `loudness`, `metadata` or `release`.

## Quick start

```sh
uv tool install /path/to/trndsttr-media      # installs the `media` console script
media --version                              # media 0.1.0
media probe video.mp4 --json
media plan video.mp4 --platform youtube --json
media render video.mp4 --platform tiktok --out out/tiktok.mp4
media verify out/tiktok.mp4 --platform tiktok --json
```

Or run from a checkout without installing:

```sh
PYTHONPATH=src python -m trndsttr_media --help
```

## Command reference

Every invocation below was read from `PYTHONPATH=src python -m trndsttr_media <verb> --help`.

| Command | Writes | Purpose |
| --- | --- | --- |
| `media probe INPUT [--json] [--ffprobe]` | — | Sanitized ffprobe `streams[]` / `format` (plus a derived `format.container`) |
| `media plan INPUT --platform ID [--frame F] [--fit F] [--clip S:D] [--poster-at S] [--cover IMAGE] [--json] [--ffprobe]` | — | Decide `passthrough` / `remux` / `transcode` and print reasons, warnings and skipped checks; audio-only inputs are planned against the profile's `music` block, and `--cover` probes a candidate cover and uses its dimensions as the cover target |
| `media render INPUT --platform ID [--frame F] [--fit F] [--clip S:D] [--poster-at S] [--cover IMAGE] [--normalize] --out FILE [--poster-out PNG] [--overwrite] [--reuse] [--ffmpeg] [--ffprobe]` | `--out`, `<out>.manifest.json`, optional `--poster-out` | Encode to the platform profile and verify the result before committing it; `--cover` supplies the still image for a `wrap` plan and `--normalize` applies the profile's `loudnorm` filter |
| `media verify INPUT --platform ID [--json] [--ffprobe]` | — | Check a file against the profile; exit 0 pass, 1 fail |
| `media loudness INPUT [--json] [--ffmpeg] [--ffprobe]` | — | EBU R128 measurement (`ebur128=peak=true`) |
| `media metadata INPUT --platform ID --title T [--description D] [--chapters F.json] [--tags F.json] [--generated MANIFEST]… --out FILE [--overwrite] [--ffprobe]` | `--out` (JSON) | Validate title/description/tags/chapters against the profile; declare synthetic media from generation manifests |
| `media timeline SCRIPT [--clip-end SECONDS] [--include-unlabeled-chapters] [--out FILE] [--overwrite] [--json]` | `--out` (JSON) | Parse a compact `[M]M:SS` / `HH:MM:SS` timestamp script into a deterministic `media-timeline` JSON document and optionally write it atomically |
| `media edit INPUT --platform PLATFORM --out FILE [--timeline FILE] [--style FILE] [--sfx FILE] [--crop X:Y:W:H] [--frame {landscape,portrait,square}] [--fit {contain,cover,stretch}] [--clip START:DURATION] [--poster-at SECONDS] [--poster-out PNG] [--overwrite] [--ffmpeg FFMPEG] [--ffprobe FFPROBE]` | `--out`, `<out>.manifest.json`, optional `--poster-out` | Crop, fit, caption, flash, overlay and mix SFX in one FFmpeg pass and write the deliverable plus `<out>.manifest.json` |
| `media compose cover --background PATH --title T [--subtitle S] [--template NAME\|PATH] --platform ID --out PATH [--chromium] [--json]` | `--out` + `<out>.generation.json` | Headless Chromium renders an HTML template over the background at the platform cover size |
| `media release --source DIR --platform ID --out DIR [--artist NAME] [--background PATH\|auto] [--cover-dir DIR] [--normalize] [--recursive] [--overwrite] [--json] [--ffmpeg] [--ffprobe]` | `<out>/audio/NN - Title.flac` or `<out>/video/NN - Title.mp4`, `<out>/covers/<slug>.jpg` on the distributor route, plus `release.json`, `release.csv`, `SHA256SUMS` | Build a distributor FLAC package or one static-cover MP4 per track from a folder of audio files |
| `media generate models [--kind image\|video] [--json]` | — | List the image and video models of AMR, and of Muse when `MODEL_API_KEY` is set |
| `media generate image --prompt P --model M --out PATH [--platform ID] [--ref PATH]… [--seed N] [--role cover] [--json]` | `--out` + `<out>.generation.json` | AMR image; fits the platform cover target when `--platform` is given |
| `media generate video --prompt P --model M --out PATH --duration SECONDS [--platform ID] [--ref PATH]… [--seed N] [--continue CLIP] [--edit CLIP] [--json]` | `--out` + `<out>.generation.json` | AMR or Muse video, chosen by the model id; the raw provider clip is kept. `--continue` and `--edit` take an earlier Muse clip |
| `media generate import CLIP --out PATH [--prompt P] [--model M] [--platform ID] [--json]` | `--out` + `<out>.generation.json` | Bring in a clip made in the Muse app, unchanged, with the manifest the disclosure gate reads; see [`docs/MUSE.md`](docs/MUSE.md) |
| `media upload api --platform ID --file FILE …` | — (stdout JSON only) | Native API publishing on every platform but Pornhub and Spotify, which report `unavailable` |
| `media channels [--platform ID]` | — (stdout JSON only) | What each platform needs for direct publishing, and what this shell still lacks |
| `media upload webbridge {status,inspect,attach} --platform ID …` | — (stdout JSON only) | Kimi WebBridge daemon in the user's browser |
| `media upload agent-browser {status,inspect,attach} --platform ID …` | — (stdout JSON only) | `agent-browser` CLI in an isolated, signed-out session |
| `media upload android {status,share} [--file FILE] …` | — (stdout JSON only) | ADB push + `ACTION_SEND` handoff |
| `media publish JOB.json [--only ID]… [--execute --yes] [--ack-disclosure] [--again]` | Deliverables, manifests, metadata and `publish.json` in the job's output folder | Bring every platform of a job up to date; see [`docs/PUBLISH.md`](docs/PUBLISH.md) |
| `media ledger {list,import,record,forget,verify} …` | The publish ledger in the local state folder | Show and maintain the record of what was uploaded where |
| `media opentv {inspect,extract,plan,render,verify,metadata,release,export} …` | — (`extract`/`export` write a folder or `.opentv.zip`; `plan`/`render`/`verify`/`metadata`/`release` follow the matching pipeline verb) | Read an OpenTV project folder or `.opentv.zip` safely, deliver its final video/audio through the existing plan/render/verify/metadata/release helpers, and package an MP4 as an OpenTV-importable project |

Shared conventions:

- `--platform` ids are `youtube`, `vimeo`, `tiktok`, `x`, `instagram`, `facebook`, `linkedin`, `bluesky`, `mastodon`, `telegram`, `dailymotion`, `peertube`, `pornhub`, `spotify` (the files in [`platforms/`](platforms/)). An unknown id exits 2 and lists the available ones. `spotify` is a music-only profile: it accepts no video, and its `music.role` is `distributor`, so audio enters the catalogue through a distributor or label, not an upload surface.
- `--frame` is `landscape`, `portrait` or `square`; the default is the profile's `default_frame`. `--fit` is `contain` (default), `cover` or `stretch`.
- `--clip START:DURATION` is in seconds; a clip always forces a re-encode.
- Output paths are exactly what you pass: `render` never derives a name from the input, and it refuses to overwrite an existing `--out` or `--poster-out` without `--overwrite`.
- `media upload …` prints one JSON object rooted at `{"success", "code", "message", …}`. Live steps record their outcome in the publish ledger; nothing else is written.
- `--kind {auto,video,audio}` is accepted on `api`, `webbridge`, `agent-browser` and `android`; `auto` probes the file and infers `audio` when there is no video stream. No surface sends an audio file: a wrap platform returns `invalid_arguments` with the hint `media render SONG --platform <id> --cover ART --out OUT.mp4`, and `spotify` returns `operator_required` on the browser and Android surfaces, where no ingest input exists.
- `TRNDSTTR_MEDIA_PLATFORMS` overrides the directory the profiles are loaded from.

Exit codes:

| Exit | Meaning |
| --- | --- |
| 0 | Success (upload: `dry_run`, `ready`, `inspected`, `attached`, `share_started`, `transfer_verified`, `upload_accepted`, `published`, `draft_sent`, `already_uploaded`) |
| 1 | Runtime failure (missing executable, ffprobe/ffmpeg failure, failed verification, network/transfer errors, an unknown AMR model, a failed or timed-out generation job) |
| 2 | Invalid request (`MediaError` / `PlatformError`, upload or AMR `invalid_arguments`, argparse usage errors) |
| 3 | Stop gate, the operator acts: `operator_required`, `selector_required`, `unavailable`, `auth_failed`, `insufficient_scope`, `rate_limited`, `quota_exceeded`, `disclosure_unacknowledged`, `already_handed_off`, `reconcile_required`, `still_processing`, `upload_in_progress`, `ledger_unavailable` — on the upload surfaces and on `media generate` (a missing `AMR_API_KEY` exits 3) |

## Complete local workflow

The local half needs no key and no network.

```sh
media probe source.mp4 --json                      # what is it?
media plan source.mp4 --platform youtube --json    # passthrough / remux / transcode, and why
media render source.mp4 --platform youtube --out out/youtube.mp4 \
       --poster-at 30 --poster-out out/poster.png  # + out/youtube.mp4.manifest.json
media verify out/youtube.mp4 --platform youtube --json
media loudness out/youtube.mp4 --json              # measurement only
printf '["pipeline","ffmpeg"]' > tags.json
printf '[{"time":"00:00","title":"Intro"}]' > chapters.json
media metadata out/youtube.mp4 --platform youtube --title "Title" \
       --description "…" --tags tags.json --chapters chapters.json \
       --out out/youtube.metadata.json
```

What each artifact contains:

- **`media-render` manifest** (`<out>.manifest.json`): `command.program`/`command.args` (argv, with paths relativized to basenames), `input`/`output` with sha256 and the sanitized probe, `platform`, `action`, `reasons`, `decisions`, `checks`, `ffmpeg_version`, `evidence: empirically_tested`, and a `poster` block when a frame was extracted. The manifest is written **only** if every check passes; otherwise `render` exits 1 and leaves no manifest and no partial output.
- **`media-metadata` document**: `kind: media-metadata`, the title/description/tags/chapters (chapters carry a computed `seconds`), the profile `limits`, a `checks` list, and `synthetic_media` (null unless a declared manifest was passed).
- `plan` reports `reasons` for the chosen action, `warnings` (for example an input already over `max_bytes`) and `skipped` for constraints the profile leaves undocumented — an empty codec list or a `null` limit is *unknown*, not "unlimited", and is reported as skipped rather than silently passing.

Transcoding profile: `libx264`, `yuv420p`, CRF 20, preset `medium`, AAC 192 kb/s at 48 kHz, `-movflags +faststart`. Passthrough/remux uses `-c copy`. Music audio uses `-map 0:a:0 -vn`, `pcm_s24le` for WAV or `flac` for FLAC at the profile's `music.sample_rate`, with `loudnorm` when `--normalize` is set. For `render`, `--out` must map to a container the profile accepts: `.mp4`, `.m4v` or `.mov` for video, `.wav` or `.flac` where a music profile lists them.

## OpenTV project interop

`media opentv` reads and writes OpenTV project folders and `.opentv.zip` / `.opendesign-tv.zip` archives (stdlib only, no network).

```sh
media opentv inspect project.opentv.zip --json
media opentv extract project.opentv.zip --out out/project --overwrite
media opentv plan project.opentv.zip --platform youtube --json
media opentv render project.opentv.zip --asset assets/videos/final.mp4 --platform youtube --out out/youtube.mp4
media opentv verify project.opentv.zip --asset assets/videos/final.mp4 --platform youtube --json
media opentv metadata project.opentv.zip --asset assets/videos/final.mp4 --platform youtube --title "Title" --out out/meta.json
media opentv release project.opentv.zip --asset assets/audio/track.wav --platform spotify --out out/spotify
media opentv export source.mp4 --out out/project.opentv.zip --name "My Project"
```

- An OpenTV project is `project.json` (schemaVersion 1), `canvases/*.canvas.json`, `assets-index.json` and `assets/`; `--asset` accepts a project-relative path, asset id, name or file name and defaults to the final video. `--aspect-ratio` accepts the ten OpenTV project ratios (`auto`, `9:16`, `16:9`, `1:1`, `4:3`, `3:4`, `3:2`, `2:3`, `21:9`, `2.39:1`).
- Archives are validated before extraction: relative POSIX paths only, no `..`, absolute, backslash or trailing-dot segments, no symlinks, and capped entry count/size. `inspect` reads in place and never executes project content.
- `plan`, `render`, `verify`, `metadata` and `release` delegate to the matching pipeline helpers, so platform profiles, checks and the synthetic-media disclosure declaration stay identical to a direct `media` invocation.
- `export` accepts an MP4 or an OpenTV project. An MP4 becomes a minimal single-editor OpenTV project (`project.json`, `canvases/canvas-1.canvas.json`, `assets-index.json`, `assets/videos/final.mp4`); a project input is re-exported with its canvases, nodes, edges and `assets/` preserved (the selected video becomes the final video). The output folder or archive imports into OpenTV via `POST /api/projects/import?wait=1` or its CLI.
- `tests/test_opentv.py` covers project folders, archives and the CLI offline with synthetic FFmpeg fixtures.

## Timeline and edit workflow

`media timeline` and `media edit` turn a compact timestamp script plus two JSON contracts into a caption/flash/overlay/SFX-driven edit in one FFmpeg pass.

- **`media-timeline`** (`kind: "media-timeline"`, `schema_version: 1`): whitespace-tokenized script of compact 3–4 digit `[M]M:SS` tokens or explicit `MM:SS` / `HH:MM:SS` timestamps with label words. The first timestamp is the trim start; the terminal unlabeled timestamp (or `--clip-end SECONDS`) is the trim end. Labeled spans become `cues[]` (slug via `slugify`, with `relative_seconds` = source − trim start), interior unlabeled spans become `markers[]`, and `chapters[]` start at `00:00`, strictly increase and stay below the trim duration (`--include-unlabeled-chapters` adds `Untitled MM:SS` chapters for markers). The document carries `trim`, `timestamps`, `cues`, `markers`, `chapters` and `checks`; `--out` writes atomically and refuses to replace an existing file without `--overwrite`.
- **`media-style`** (`kind: "media-style"`, `schema_version: 1`): required `font` (TTF path, relative to the style JSON or absolute) plus layout/color defaults `font_size`, `fg`, `bg`, `box_alpha`, `border`, `border_width`, `shadow`, `caption_y` (fraction of output height), `display_seconds` and `fade_seconds`. `captions` is an object keyed by a cue slug, marker slug or raw timestamp; each value is `{text, accent?, display_seconds?, flash?{color, alpha, seconds}}`. `overlays[]` entries are `{file (relative to the style JSON), at, duration, width, x ("center" or integer px), y, alpha?}`. Captions whose start is at or after the trim duration, and overlays/tracks outside the window, are skipped.
- **`media-sfx`** (`kind: "media-sfx"`, `schema_version: 1`): `source_gain_db` (default `0`) and `tracks[]` entries `{file (relative to the sfx JSON), at, duration?, gain_db?, label?}`. Every track file must exist; the mix uses `amix normalize=0` with source gain, delay/trim and a limiter, encoded AAC 192 kb/s 48 kHz stereo. `media edit` writes `<out>.manifest.json` (kind `media-edit`) recording the input/output probes, filtergraph, caption/overlay/SFX decisions and checks.

```sh
RAW='923 lunar spell cast 1017 allience approval 1100 lunar spell cast 1114 chidori needs editing for spell compatibility 1124 1256 lunar spell cast 1301 1333 cockblock evidence 1506 blame lag 1510'
media timeline "$RAW" --out out/lunar-timeline.json --overwrite
media edit source.mp4 --platform tiktok --timeline out/lunar-timeline.json \
  --style out/style.json --sfx out/sfx.json --frame portrait --fit contain \
  --out out/tiktok.mp4 --poster-at 250 --poster-out out/poster.png --overwrite
media edit out/tiktok.mp4 --platform youtube --frame landscape --fit cover \
  --crop 0:180:1080:608 --out out/youtube.mp4 --overwrite
```

Palette extraction from cue frames uses the rosebuttonxxt PNG reader and color core:

```sh
node scripts/lunar_palette.mjs --frames DIR [--out FILE] [--max-frames N]
```

It decodes every `*.png` with `readPng`, samples a deterministic 17×11 grid in the top animation region (`x` 40..1000 step 60, `y` 120..620 step 50), validates each `hex6` / `rgb` / `oklch` / `nearest-name` value with `parseColor` plus a `hex6` round-trip, and emits a `lunar-palette` JSON with `frames`, `palette`, `accents`, `samples` and `checks`. It resolves rosebuttonxxt from `RB_XXT_DIR`, the sibling `../../rosebuttonxxt` checkout, or a host fallback; Node ≥ 24 ESM, no third-party dependencies.

The 2026-12-17 lunar run built and independently verified a 5-platform package with this workflow; measured results, hashes and limitations are in [`evidence/lunar-spellcast-2026-12-17.json`](evidence/lunar-spellcast-2026-12-17.json).

## Generation workflow

`media generate` and `media compose cover` each write the asset plus a `<asset>.generation.json` provenance sidecar. Neither ever overwrites an existing asset or sidecar, and a failed provider, probe, FFmpeg or manifest step leaves no partial file.

```sh
export AMR_API_KEY=…        # only media generate reads it; never on the command line or in a repo file
media generate models --kind image
media generate image --model nano-banana-3 --platform youtube \
       --prompt "Paper-cut landscape, no text" --out work/bg.jpg     # + work/bg.jpg.generation.json
media compose cover --background work/bg.jpg --title "Pipeline 2.0" --subtitle "trndsttr-media" \
       --template title-band --platform youtube --out work/cover.jpg  # + work/cover.jpg.generation.json
media generate video --model magi-2 --platform youtube \
       --duration 5 --prompt "Slow geometric shapes, no text" --out work/clip.mp4
```

How provenance flows:

1. **Manifest.** `generate` writes `provider: amr`, `model`, the public `request` (prompt, target size, duration, seed, per-reference `{name, sha256}`), `provider_task_id`, `output` (name, sha256, bytes, dimensions, duration, `postprocess[]`), `synthetic: true`, UTC `started_at`/`finished_at` and `evidence: empirically_tested`. `compose cover` writes `provider: local-compose`, `model` = template name, the title/subtitle in `request`, and references to the background (with its own `synthetic`/provider/model) and the template; `synthetic` is inherited from the background's sidecar when its sha256 matches — a mismatching sidecar is an error, not a silent downgrade. Names are basenames; keys, signed URLs and host paths never enter the file.
2. **Declaration.** `media metadata --generated MANIFEST` (repeatable) reads the sidecars. Any manifest with `synthetic: true` adds a `synthetic_media` section (`declared`, `field`, `value`, `surface`, `assets[{role, model, sha256}]`, `operator_required`) taken from the platform's `generation.disclosure`, plus a `synthetic_media` check. A platform with no disclosure block is an error, not a silent omission.
3. **Gate.** `media upload … --metadata-file FILE` re-validates that section against the profile (surface, field, value **and value type** must match, and the file's `platform` must equal `--platform`); a hand-edited declaration is refused with `invalid_arguments`. With `--execute` and no `--ack-disclosure`, the command stops with `disclosure_unacknowledged` (exit 3) before any transport step. With `--ack-disclosure` the result carries the operator step and `evidence: operator_required`. Direct clients whose API has an AI field send it; on Vimeo and in browsers the operator sets the control.
4. **Operator step.** You set the platform's control yourself.

| Platform | Disclosure field | Value | Surface | What the operator does |
| --- | --- | --- | --- | --- |
| YouTube | `status.containsSyntheticMedia` | `true` | api | Studio → Attributes → "AI use" = Yes. The Data API upload sends it when `--synthetic-media true` is passed; browser handoffs leave the Studio control to the operator. Not readable back via `videos.list`. |
| Vimeo | Includes AI-generated content that appears real | `true` | web | Video settings → Content: tick it, then Audio and/or Visuals. The API exposes `metadata.ai_content` read-only. |
| TikTok | `post_info.is_aigc` | `true` | api | App: More options → AI-generated content. Sent by a direct post; upload-to-inbox has no `post_info`. |
| X | `made_with_ai` | `true` | api | Per post in `POST /2/tweets`; no documented UI toggle, so disclose in the post text on browser surfaces. Sent by the API client. |
| Instagram, Facebook | `is_ai_generated` | `true` | api | Sent by the API client. |
| Dailymotion | `is_ai_altered` | `true` | api | Sent by the API client. |
| LinkedIn, Bluesky, Mastodon, Telegram, PeerTube | none found | — | none | Say it in the post text. |
| Pornhub | AI-generated content self-declaration (upload form) | fully or partially AI-generated | web | Select it in the upload form; the exact label is unpublished. No public API. |

The YouTube profile applies the flag whenever any generated asset is used, which is stricter than Google's exemption for AI-made thumbnails.

Model notes (from [`catalog/generation.json`](catalog/generation.json) and [`docs/GENERATION.md`](docs/GENERATION.md)):

- `--role` accepts only `cover`. An image output must end in `.png`, `.jpg` or `.jpeg` and be in the platform target's `formats`; with `--platform` the result is FFmpeg scale+cropped to `generation.targets.cover` exactly and checked against `max_bytes`.
- `--duration` must be a whole number of seconds that the model publishes; an unsupported duration is refused before the job is submitted.
- `compose cover` needs no key and no network: the page runs under a CSP that allows no scripts, no web fonts and no network, Chromium maps every hostname to `NOTFOUND`, and the title uses whatever matching system fonts the host has. A screenshot of the wrong size (DPR drift) fails. Bundled templates are `title-band` (default) and `lower-third`; `--template` also accepts an `.html` path with a `<meta name="media-compose">` layout block.
- Video tier limits are account-side: `doubao-seedance-2-5-flash-261115` and an earlier `magi-2` 4 s submit returned HTTP 429 `tier_limit_exceeded` before a task existed; the client maps that to `quota_exceeded` and stops. It never falls back to another model.

## Music releases

Audio is not a video upload. Spotify publishes no audio-upload API — tracks enter the catalogue through a distributor or label ([Spotify for Artists](https://support.spotify.com/us/artists/article/getting-music-on-spotify)) — and YouTube takes no audio-only file, so a track is wrapped in a still-cover video ([YouTube Help](https://support.google.com/youtube/troubleshooter/2888402)); the YouTube Music catalogue is distributor/DDEX-only as well ([YouTube Music](https://support.google.com/youtube/answer/4603579)). Sources accessed 2026-12-12. `media release` builds both packages locally, and no upload surface pretends to ingest audio.

1. **Discover.** `media release --source DIR` reads the direct-child audio files (`.mp3`, `.wav`, `.flac`, `.ogg`, `.m4a`) sorted by name; `--recursive` also descends into subdirectories such as an `original-ogg/` copy. A title comes from the format tags when present and from the filename otherwise: `_` and `-` become spaces, so `Ol'_Fan` is `Ol' Fan` and `good-ol-banger` is `good ol banger`; the casing is left alone, so edit `release.csv` for editorial titles.
2. **Cover.** Each track resolves `<cover-dir>/<slug>.jpg|png` first; otherwise `media compose cover` renders one at the profile's cover target (3000x3000 for Spotify) over `--background`. `--background auto` synthesises a deterministic 1920x1920 gradient PNG with FFmpeg `lavfi gradients` — no network, no model, no key.
3. **Package.** The profile's `music.role` chooses the deliverable. `spotify` is `distributor`: audio only, `<out>/audio/NN - Title.flac` (24-bit at the profile's sample rate, 44.1 kHz for Spotify), with a 3000x3000 cover per track under `<out>/covers/`; FLAC is the default because FFmpeg writes 24-bit WAV as `WAVE_FORMAT_EXTENSIBLE`, which Spotify's WAV rule rejects. `youtube` is `wrap_video`: `<out>/video/NN - Title.mp4`, the cover held for the track length at 30 fps, H.264 `yuv420p`, AAC 192 kb/s, `-shortest -movflags +faststart`. `--normalize` applies the profile `loudnorm` and `release.json` records the setting; the filter is single-pass, so measure the result rather than assuming the target.
4. **Upload.** No surface sends audio. With `--kind audio` (or `auto` on an audio-only file), `spotify` stops with `operator_required` on the browser and Android surfaces (there is no ingest input), and a wrap platform (`youtube`, `vimeo`, `tiktok`, `x`) returns `invalid_arguments` with the hint `media render SONG --platform <id> --cover ART --out OUT.mp4`. Upload a wrapped MP4 as a video (the YouTube Data API reaches the channel, not the YouTube Music catalogue) and hand the distributor package to the operator's distributor; `media upload api --platform spotify` returns `unavailable` with the Spotify distributor page.

```sh
media plan track.mp3 --platform spotify --json          # audio_passthrough or audio_transcode
media release --source /path/to/ost --platform spotify --out out/ost-spotify \
       --artist "Artist" --background auto --normalize --json
media release --source /path/to/ost --platform youtube --out out/ost-youtube \
       --artist "Artist" --background auto --json
```

`release.json` is the run record: `kind: media-release`, `schema_version: 1`, `platform`, `artist`, `source`, `out`, `normalize`, `tracks[]` (`index`, `source`, `title`, `sha256`, `deliverable`, `ok`, and `error` when a track failed), `checks` and `evidence`. `release.csv` carries `file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`; the tool issues neither ISRC nor UPC. `SHA256SUMS` records the deliverable hashes. A failed track is recorded with `ok: false` and its partial deliverable is deleted; the run continues and exits 1 if any track failed, 0 when all succeeded, 2 on invalid arguments. The runbook for the operator's OST folder is [`docs/OST-RELEASE.md`](docs/OST-RELEASE.md).

## Upload workflow and fallback order

The four surfaces are a decision sequence the **operator** walks; the CLI never rotates surfaces or retries in a loop. Only mutating actions (`api`, `attach` and `share`) perform a live step, and each requires `--execute --yes`; `--execute` alone is refused, and without both flags those actions print a dry-run plan instead of sending anything. `status` and `inspect` are read-only probes that reject `--execute`/`--yes`; an Android `share` dry run still queries the device (device list and `ACTION_SEND` handlers) before printing its plan.

| Order | Surface | Command | Success means | Live status |
| --- | --- | --- | --- | --- |
| 1 | Native API | `media upload api --platform vimeo` | Vimeo's `Upload-Offset` (PATCH reply and a follow-up HEAD) equals the file size | Protocol tested against a loopback fake only; no live Vimeo upload |
| 1 | Native API | `media upload api --platform youtube` | A `videos.insert` session returned a `video_id`; processing is a separate state | Implemented against Data API v3; **no live upload** |
| 1 | Native API | `media upload api --platform …` for TikTok, X, Instagram, Facebook, LinkedIn, Bluesky, Mastodon, Telegram, Dailymotion and PeerTube | The platform returned the post's id (`published`) or holds a draft (`draft_sent`) | Tested against a local stand-in only; **no live post** |
| 1 | Native API | `media upload api --platform pornhub` | Never; no public upload API | `unavailable` |
| 1 | Native API | `media upload api --platform spotify` | Never — ingestion is distributor/label-only | `unavailable`; build the package with `media release` |
| 2 | Kimi WebBridge | `media upload webbridge status\|inspect\|attach` | The daemon set the file on one `input[type=file]` | `status`/`inspect` observed on vimeo.com; attach tested on a loopback page only; **two live YouTube uploads** were done through the Studio dialog |
| 3 | `agent-browser` | `media upload agent-browser status\|inspect\|attach` | `agent-browser upload` returned success | `status`/`inspect` observed on vimeo.com; no attach on a platform |
| 4 | Android | `media upload android status\|share` | `am start` reported `Status: ok` for `ACTION_SEND` with a MediaStore content URI | `status` observed; the emulator's YouTube app registers no SEND handler, so `share` stops with `unavailable` |

Vimeo and YouTube results never assert publication; direct clients report the platform's own acceptance. Browser and Android results always carry `publication: "not_asserted"` and a `handoff_required` instruction. On `spotify` no surface has an ingest input: `api` returns `unavailable`, the browser and Android surfaces stop with `operator_required`, and the deliverable stays the `media release` package for the operator's distributor.

```sh
export VIMEO_ACCESS_TOKEN=…
media upload api --platform vimeo --file out/youtube.mp4 --title "Title" --privacy nobody      # dry run
media upload api --platform vimeo --file out/youtube.mp4 --title "Title" --privacy nobody \
       --metadata-file out/youtube.metadata.json --ack-disclosure --check-status --execute --yes

media upload webbridge status  --platform youtube            # GET /status + list_tabs; no navigation
media upload webbridge inspect --platform youtube            # find_tab, else navigate(newTab) + snapshot + read-only probe
media upload webbridge attach  --platform youtube --file out/youtube.mp4 \
       --metadata-file out/youtube.metadata.json --ack-disclosure --execute --yes

media upload agent-browser inspect --platform youtube --headed --executable-path /usr/bin/chromium
media upload android share --file out/youtube.mp4 --execute --yes
```

Stop triggers, identical on every surface:

- **Auth** — HTTP 401, a missing token, a missing scope, or a page that left the platform host (login, consent, 2FA) stops with `auth_failed` / `insufficient_scope` / `operator_required`.
- **CAPTCHA or human verification** — the operator completes it in the browser and reruns. It is never bypassed.
- **Rate limit / quota** — HTTP 429 → `rate_limited`; Vimeo 4101/4102/4104 → `quota_exceeded`.
- **Policy, audience, consent and rights prompts** — operator only.
- **Ambiguous UI** — zero or several file inputs → `selector_required`. The tool never clicks "Create", "Upload" or "Publish" and never patches the DOM.
- **Network** — the Vimeo PATCH gets exactly one resume (HEAD for the server offset, then PATCH the remainder). Nothing else is retried within a run; a rerun continues the open upload.
- **Synthetic media** — see the disclosure gate above.

Entry URLs are official and host-checked; `--entry-url` may override them only with an https URL on that platform's own hosts. Pornhub has no verified upload route, so a browser surface there requires an operator-supplied `--entry-url` or stops with `operator_required`. `spotify`'s entry URL is the distributor provider page, `https://artists.spotify.com/providers`.

## Platform matrix

Profiles are machine-readable and versioned: [`platforms/<id>.json`](platforms/), documented in [`docs/platforms/`](docs/platforms/). The frames below are editorial rendering options, not platform maxima.

| Platform | Official API | Default frame | Max bytes / duration | Title / description / tags (chars) | Generated cover target | Live upload |
| --- | --- | --- | --- | --- | --- | --- |
| YouTube | Data API v3 `videos.insert` (resumable) | landscape | 256 GiB / 12 h | 100 / 5000 / 500 | 3840x2160 jpg or png, ≤ 50 MiB | **Yes** — via Kimi WebBridge, most recently 2026-12-17; the API client has run only against a local fake |
| Vimeo | API 3.4 `POST /me/videos` + tus | landscape | 300 GB / 24 h | 128 / 5000 / — | 1920x1080 jpg or png | **Yes** — via Kimi WebBridge, most recently 2026-12-17; the API client has run only against a local fake |
| TikTok | Content Posting API (audit-gated; inbox is the honest route) | portrait | 4 GB / 10 min | 2200 / — / — | 1080x1920 jpg (web/app only) | **Yes** — via Kimi WebBridge, most recently 2026-12-17 |
| X | API v2 chunked upload + `POST /2/tweets` | portrait | account-tier dependent | 280 weighted / — / — | 1080x1920 jpg or png, ≤ 5 MB (`preview_image` untested) | **Yes** — via Kimi WebBridge, most recently 2026-12-17 |
| Instagram | Graph API Reels container | portrait | 300 MB / 15 min | 2200 / — / — | 1080x1920 jpg, needs a public URL | No |
| Facebook | Graph API `video_reels`, Pages only | portrait | — / 90 s | — | — | No |
| LinkedIn | Videos API + Posts API | landscape | 500 MB / 30 min | 3000 / — / — | — | No |
| Bluesky | `app.bsky.video.uploadVideo` + `createRecord` | landscape | 300 MB / 10 min | 300 / — / — | — | No |
| Mastodon | `/api/v2/media` + `/api/v1/statuses` | landscape | set by the server | 500 by default / — / — | — | No |
| Telegram | Bot API `sendVideo` | landscape | 50 MB / — | 1024 / — / — | — | No |
| Dailymotion | API v2 | landscape | account-dependent (4 GB / 2 h standard) | 255 / 3000 / — | 1920x1080 jpg or png, paid accounts | No |
| PeerTube | Resumable upload | landscape | set by the instance | — | — | No |
| Pornhub | **None public** | landscape | 10 GB conservative / — | 65 conservative / — / — | 640x360, formats undocumented | No |
| Spotify | **None public** — distributor/label ingestion | — | — | — | 3000x3000 jpg or png | No — package only |

## Evidence and status

Labels are defined in [`docs/POSTURE.md`](docs/POSTURE.md): `documented`, `environment_observed`, `empirically_tested`, `unavailable`, `operator_required`. A documentation page, login page, upload dialog, file picker, transcoded MP4, HTTP 200 or send-button click is **not** a successful video publication. Upload receipt, processing success and public visibility are three separate states.

| Claim | Status | Record |
| --- | --- | --- |
| Local pipeline, profiles, catalog | Tested | `python scripts/improve.py gate`; current counts in [`improve/baseline.json`](improve/baseline.json) |
| YouTube upload via Kimi WebBridge | Live, 2026-12-09, two videos, both switched to Public and present in the channel RSS feed | [`evidence/youtube-upload-2026-12-09.json`](evidence/youtube-upload-2026-12-09.json), [`…-2026-12-09b.json`](evidence/youtube-upload-2026-12-09b.json) |
| AMR image generation | Live, 2026-12-11: `gpt-image-2.6-flare` (native probe), `nano-banana-2-lite` through the CLI, `nano-banana-3`, `seedream-5.5`, `seedream-5.0-flash` (twice) | [`evidence/generation-2026-12-11.json`](evidence/generation-2026-12-11.json), [`evidence/generation-unlimited-2026-12-11.json`](evidence/generation-unlimited-2026-12-11.json) |
| AMR video generation | Live, 2026-12-11 at the Go-Pro unlimited caps: `magi-2` 1080p/5 s (1920x1080, 25 fps, 5.2 s) and `happywan` 480p/5 s (854x480, 24 fps, 5.04 s) | same two files |
| Other video models | `doubao-seedance-2-5-flash-261115` and an earlier `magi-2` 4 s submit: HTTP 429 `tier_limit_exceeded` before a task existed | [`evidence/generation-2026-12-11.json`](evidence/generation-2026-12-11.json) |
| Cover composition over a generated background | Live: 3840x2160 JPEG with `synthetic: true` inherited; also `lower-third` at 1080x1920 | [`evidence/generation-2026-12-11.json`](evidence/generation-2026-12-11.json) |
| Generated asset through `compose → plan → render → verify → metadata` | Live, all local, no upload | [`research/opendesign/live-unlimited-2026-12-11.md`](research/opendesign/live-unlimited-2026-12-11.md) |
| All twelve API clients, including resume, lost answers and rerun | Local stand-ins only; no live API upload | [`docs/FALLBACKS.md`](docs/FALLBACKS.md) |
| YouTube, Vimeo, TikTok and X through the browser | Live and publicly reachable, 2026-12-17 | [`evidence/lunar-publish-2026-12-17.json`](evidence/lunar-publish-2026-12-17.json), [`evidence/ytchan-surface-proof-2026-12-17.json`](evidence/ytchan-surface-proof-2026-12-17.json) |
| Pornhub | No upload: the account is outside the Model and Content Partner programs | [`evidence/lunar-publish-2026-12-17.json`](evidence/lunar-publish-2026-12-17.json) |
| Upload of a generated asset | Live, 2026-12-17, with the AI disclosure set and read back on YouTube, Vimeo, TikTok and X | [`evidence/lunar-publish-2026-12-17.json`](evidence/lunar-publish-2026-12-17.json) |
| Music release packaging | `media release` packages locally; the 2026-12-12 wrapped OST videos went live on Vimeo, X and TikTok, not on YouTube or Spotify | [`evidence/ost-upload-2026-12-12.json`](evidence/ost-upload-2026-12-12.json) |

Go-Pro allowances (`documented`, accessed 2026-12-11): 10 unlimited items, 14 d unlimited yearly / 7 d unlimited monthly, covering Nano Banana 3 at 1K, Seedream 5.5 at 1K, Seedream 5.0 at 1K, Magi-2 at 1080p/5 s and HappyWan at 480p/5 s. The Seedream 5.0 badge maps to `seedream-5.0-flash`; native `seedream-5.0` publishes only 2K/3K and was not run at 1K. Audio and 3D entries have no unlimited badge and were not run.

## Repository map

| Path | Authority |
| --- | --- |
| [`docs/POSTURE.md`](docs/POSTURE.md) | The adoption gate and the evidence vocabulary |
| [`docs/TOPOLOGY.md`](docs/TOPOLOGY.md) | Component → tool → transport map across all platforms |
| [`docs/TOOLING.md`](docs/TOOLING.md) | Selected capabilities, exact commands, rejected redundancy |
| [`docs/GENERATION.md`](docs/GENERATION.md) | AMR generation, cover composition, provenance sidecars, per-platform disclosure, substrate verdicts, known limits |
| [`docs/FALLBACKS.md`](docs/FALLBACKS.md) | The four upload surfaces, stop conditions, exit codes and the disclosure gate |
| [`docs/VERIFICATION.md`](docs/VERIFICATION.md) | Test commands, results on the reference host, sample deliverables, live-upload records |
| [`docs/PUBLISH.md`](docs/PUBLISH.md) | The end-to-end publish job, the ledger and what a rerun does |
| [`AGENTS.md`](AGENTS.md), [`improve/`](improve/) | The improvement loop, its accepted baseline and its history |
| [`docs/OST-RELEASE.md`](docs/OST-RELEASE.md) | The OST music-release runbook: discovery, covers, the Spotify package, YouTube wraps and the operator handoff |
| [`docs/platforms/`](docs/platforms/) | Platform deliverable/component/upload playbooks, each with Transferred / Processed / Public success checks |
| [`platforms/`](platforms/) | Versioned, source-backed machine-readable delivery profiles |
| [`catalog/`](catalog/) | [`tools.json`](catalog/tools.json) for 41 candidate tools with verdicts; [`generation.json`](catalog/generation.json) for AMR models, roles, limits and plan allowances |
| [`evidence/`](evidence/) | Sanitized host observations, fixture and render manifests, live upload and generation records |
| [`research/`](research/) | Raw research-lane reports behind the profiles and catalog; provenance, not authority |
| [`src/trndsttr_media/`](src/trndsttr_media/) | The package: `cli.py`, `media.py`, `platforms.py`, `music.py`, `release.py`, `generate.py`, `compose.py`, `upload.py`, `ledger.py`, `publish.py`, `clients/`, `templates/covers/` |
| [`tests/`](tests/) | Unit, CLI and subprocess integration tests plus the lavfi fixture generator |

## Development and testing

```sh
# full suite (project installed, so the subprocess CLI tests can find the package)
TMPDIR=/path/to/scratch/tmp uv run --with pytest pytest -q

# from a checkout without installing the project
PYTHONPATH=src uv run --with pytest --no-project pytest tests/test_integration.py

# real-sample checks against a local file (nothing is uploaded)
MEDIA_SAMPLE=/path/to/media uv run --with pytest pytest tests/test_integration.py -k sample

# catalog and platform-profile shape checks (unittest, no pytest needed)
PYTHONPATH=src python3 -m unittest tests/test_catalog.py tests/test_platforms.py

# synthetic fixtures from FFmpeg lavfi sources only
python tests/fixtures/generate.py --out "$TMPDIR/fixtures" [--rgb24] [--overwrite]
```

- `pytest` writes through `tmp_path`, which follows `TMPDIR`; point it at a scratch directory so nothing lands in the host `/tmp`.
- `tests/test_integration.py` runs the CLI as a subprocess. `MEDIA_CLI` (shell-split) overrides the prefix, e.g. `MEDIA_CLI=media`; the default is `<current python> -m trndsttr_media`, so the package must be installed or on `PYTHONPATH`. A missing or broken CLI fails those tests loudly instead of skipping them.
- No test contacts AMR, a platform API or the network: `test_generate.py` points `AMR_BASE_URL` at a loopback `ThreadingHTTPServer` that plays both the router and the signed asset host, and the upload tests use fake runners and fakes.
- `test_compose.py` skips its render cases when no Chromium is on `PATH`.
- Every external program is run from an argv list with `shell=False`; nothing is interpolated into a shell string.
- CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs `python scripts/improve.py gate`, which runs the whole suite and fails if any axis is worse than on `main`.

## Limitations

- Caption burn-in is verified only by frame inspection for the 2026-12-17 `media edit` run (captions, flashes and overlays in final portrait/landscape frames), not by OCR or human review; platform acceptance of a rendered file is not verified. [`docs/VERIFICATION.md`](docs/VERIFICATION.md) also still lists the reference-sample render by the CLI as pending; the parent-session render records for that sample are in [`evidence/sample-deliverables.json`](evidence/sample-deliverables.json).
- Music packaging is local: Spotify ingestion is distributor/label-only, and YouTube accepts no audio-only upload, so `media release` builds the package or the still-cover MP4 and every delivery, distributor review and processing step stays with the operator.
- `release.csv` carries `isrc` and `upc` columns; the tool issues neither code, so the operator supplies them for a real delivery.
- `X`'s `max_bytes` and `max_duration_seconds` are `null` because they follow the posting account's tier; the caller must apply that entitlement. Its `preview_image` cover field is an untested schema stub.
- TikTok's cover has no API field (frame timestamp only), and Pornhub requires a custom thumbnail to be a frame from the video or the set, so an independently generated cover is at review risk there.
- `--seed` is forwarded unchanged and not schema-checked; only some image models publish it, and a seed never certifies determinism.
- `nano-banana-3-lite` and `happywan-lite` appear in `/v1/models` (so `generate models` lists them) but not in the native catalogue; submitting either fails with `model_not_found`.
- The publish ledger is local to one machine and knows only files that went through this tool, `media ledger import` or `media ledger record`. It cannot see an upload made by hand elsewhere, and a re-encoded file counts as new.
- Loudness output is a measurement; no platform loudness target is asserted for video, and a music profile's target is applied only with `--normalize`.

## Scope and license

This project does not replace editorial judgment or grant rights to media, accounts, music or platforms. Sexual-content platform mechanics are covered only as technical upload documentation: on Pornhub the only route is the logged-in web uploader, open to verified creators, and identity, age, consent and business verification are `operator_required` — no edit to the media can satisfy them. Every Co-Performer needs government photo ID and a release or consent form; final submission and every attestation stay with the operator. This repository does not use, infer or reverse-engineer private endpoints.

MIT licensed. External tools and services retain their respective licenses and terms.
