# Generation

How `media generate` and `media compose` produce covers and clips, how their provenance reaches `media metadata` and `media upload`, and what is not proven. Facts come from [`src/trndsttr_media/clients/amr.py`](../src/trndsttr_media/clients/amr.py), [`generate.py`](../src/trndsttr_media/generate.py), [`compose.py`](../src/trndsttr_media/compose.py), the `generation` blocks in [`platforms/*.json`](../platforms/), [`catalog/generation.json`](../catalog/generation.json) and the recon in [`research/opendesign/`](../research/opendesign/). Labels follow [POSTURE.md](POSTURE.md). Accessed 2026-12-11.

Generated media is an input, not a deliverable. It enters the same `plan → render → verify` contract as any source, and a generated asset makes the synthetic-media disclosure an operator step before any live upload.

Muse Video, through Meta's API or as a clip from the Muse app, is in [MUSE.md](MUSE.md). The rest of this page is about AMR.

## Reaching AMR

| Input | Use | Evidence |
| --- | --- | --- |
| `AMR_API_KEY` | The only credential input. Sent as `Authorization: Bearer …` to the AMR origin only; never to signed storage URLs, never printed, never written to a manifest. Missing ⇒ `AMR auth_failed`. Inputs containing the key value are refused. | code |
| `AMR_BASE_URL` | Optional; default `https://amr-link.open-design.ai/v1`. HTTPS only (plain HTTP only on loopback), no credentials, no query. | code |

Two catalogues, two roles:

| Request | Answers | Used by |
| --- | --- | --- |
| `GET {AMR_BASE_URL}/models` | Every model with `architecture.input_modalities` / `output_modalities`; 67 models, 17 with image or video output on 2026-12-11 | `media generate models` (filters on output modality, drops `enabled:false`) |
| `GET {native}/models?expand=schema` | Native generation entries with `endpoints`, `input_schema`, `capabilities`, `limits`; 22 entries, 10 image and 5 video generation on 2026-12-11 | `media generate image|video` before every submit: model/kind lookup, reference-count limit, output profiles, durations, resolutions |

`{native}` is `AMR_BASE_URL` with a trailing `/v1` removed, plus `/api/v1/media`. The media routes are siblings of `/v1`; `GET /v1/media/models` returned 404 (`environment_observed`, [wire.md](../research/opendesign/wire.md)).

| Step | Route | Notes |
| --- | --- | --- |
| Image submit | `POST {native}/images/generations`, or `/images/edits` when `--ref` is given | `output:{aspect_ratio,resolution}` only when the platform target's reduced aspect has a published profile; the smallest such resolution is chosen |
| Image poll / fetch | `GET {native}/images/tasks/{task_id}` → `assets[0].url` (signed, no Authorization) or inline `b64_json` | |
| Reference upload | `POST {native}/uploads` → signed `PUT` → `POST {native}/uploads/{asset_id}/commit` (`status: ready`) | PNG, JPEG or WebP; count checked against `capabilities.max_input_images` |
| Video submit | `POST {native}/videos/tasks` | `duration` (whole seconds, must be in `capabilities.durations.values` when published), smallest published resolution, `ratio` from the platform clip target, also when references are given (a first frame does not set the output aspect: magi-2 returned 16:9 for 9:16 first frames); one reference ⇒ role `first_frame`, several ⇒ `reference` |
| Video poll / fetch | `GET {native}/videos/tasks/{task_id}` → `GET …/content` (authenticated; one redirect to storage allowed) | |

Every POST carries a fresh `Idempotency-Key` and is never retried. Polling backs off from 2 s to 10 s within a 720 s deadline. HTTP 401/403 ⇒ `auth_failed`; 402 or an error body `tier_limit_exceeded` / `insufficient_quota` / `quota_exceeded` / `insufficient_balance` ⇒ `quota_exceeded`; other 429 ⇒ `rate_limited`; unknown or disabled model ⇒ `model_not_found`. These exit 3 (stop gate) or 1; they never fall back to another model. A failure after acceptance names `provider_task_id` so the job can be traced instead of resubmitted.

## Models and roles

From [`catalog/generation.json`](../catalog/generation.json) and [synthesis.md](../research/opendesign/synthesis.md) §2.3. `environment_observed` unless stated.

| Model | Kind | Role in this pipeline | Notes |
| --- | --- | --- | --- |
| `gpt-image-2.6-flare` | image | budget cover / source still | `empirically_tested` 1:1 1K; 16:9 and 9:16 profiles start at 2K |
| `gpt-image-2.6-sunburst`, `gpt-image-2` | image | cover, high-fidelity edit | |
| `nano-banana-2-lite` | image | budget cover, 1K multi-aspect | `empirically_tested` through `media generate image` (YouTube 3840x2160 after FFmpeg scale+crop); publishes `seed` |
| `nano-banana-2`, `nano-banana-3` | image | cover, guided edit, large format (up to 8K) | `nano-banana-2` publishes `seed`; `nano-banana-3` `empirically_tested` at 1K 1:1 |
| `seedream-5.0-flash`, `seedream-5.5` | image | seeded variation, guided edit | publish `seed`; both `empirically_tested` (`seedream-5.5` 1K 1:1; `seedream-5.0-flash` 2K by default, 1K 9:16 under `--platform tiktok`) |
| `seedream-5.0`, `seedream-5.0-pro` | image | cover / high-fidelity source | native `seedream-5.0` publishes only 2K/3K and was not run at 1K |
| `doubao-seedance-2-5-flash-261115` | video | budget clip: 4–30 s, 480p/720p | submit rejected, see limits |
| `doubao-seedance-2-5-260628` | video | clip up to 1080p, 4–30 s | |
| `wan-2.7` | video | clip 2–15 s, 720p/1080p | |
| `magi-2` | video | 4–5 s at 1080p, native audio mandatory | `empirically_tested` 1080p/5 s (1920x1080, 25 fps, 5.2 s, H.264+AAC); an earlier 4 s submit was rejected, see limits |
| `happywan` | video | multimodal multi-reference clip, 2–30 s | `empirically_tested` 480p/5 s (854x480, 24 fps, 5.04 s, H.264+AAC) |
| `nano-banana-3-lite`, `happywan-lite` | — | none | listed by `/v1/models`, absent from the native catalogue |

Go-Pro allowances (`documented`, https://go.open-design.ai/, accessed 2026-12-11; 10 unlimited, 14 d unlimited yearly / 7 d unlimited monthly) cover Nano Banana 3 at 1K, Seedream 5.5 at 1K, Seedream 5.0 at 1K, Magi-2 at 1080p/5 s and HappyWan at 480p/5 s. Native audio and 3D entries (`elevenlabs-v3`, `elevenlabs-music-v2`, `elevenlabs-sound-v3`, `tripo-3.0`) have no unlimited badge and were not run. Mapping and caveats: [live-unlimited-2026-12-11.md](../research/opendesign/live-unlimited-2026-12-11.md).

Text-output models in `/v1/models` (Gemini, Kimi, MiMo, Qwen, GLM, Muse families) are optional for research, metadata drafts and caption/visual QA. They never replace ffprobe, timing checks, rights review or platform-side status.

## End-to-end flow

```mermaid
flowchart LR
    GI[media generate image<br/>AMR native] --> CC[media compose cover<br/>local Chromium + FFmpeg]
    GV[media generate video<br/>AMR native] --> PL[media plan]
    PL --> RE[media render<br/>FFmpeg]
    RE --> VE[media verify]
    VE --> MD[media metadata --generated]
    GV -. sidecar .-> MD
    CC -. sidecar .-> MD
    MD --> UP[media upload ... --metadata-file]
    UP --> GATE{--ack-disclosure?}
    GATE -->|no, --execute| STOP[disclosure_unacknowledged<br/>exit 3]
    GATE -->|yes| TR[transport step<br/>operator sets the platform control]
```

Every command below exists in `--help`; nothing uploads without `--execute --yes`.

```sh
export AMR_API_KEY=…   # only media generate reads it; never on the command line
media generate models --kind image
media generate image --model nano-banana-2-lite --platform youtube \
  --prompt "Paper-cut landscape, no text" --out work/bg.jpg            # + work/bg.jpg.generation.json
media compose cover --background work/bg.jpg --title "Pipeline 2.0" \
  --subtitle "trndsttr-media" --template title-band --platform youtube --out work/cover.jpg
media generate video --model doubao-seedance-2-5-flash-261115 --platform youtube \
  --duration 5 --prompt "Slow geometric shapes, no text" --out work/clip.mp4
media plan work/clip.mp4 --platform youtube --json
media render work/clip.mp4 --platform youtube --out out/youtube.mp4
media verify out/youtube.mp4 --platform youtube --json
media metadata out/youtube.mp4 --platform youtube --title "Pipeline 2.0" \
  --generated work/clip.mp4.generation.json --generated work/cover.jpg.generation.json \
  --out out/youtube.metadata.json
media upload webbridge attach --platform youtube --file out/youtube.mp4 \
  --metadata-file out/youtube.metadata.json --ack-disclosure --execute --yes
```

- `generate image`: `--role` accepts only `cover`. Output must be `.png`, `.jpg` or `.jpeg` and in the target's `formats`. With `--platform`, the result is scaled and center-cropped by FFmpeg to `generation.targets.cover` exactly and checked against `max_bytes`; without it, the provider image is kept and only transcoded if the suffix needs another codec.
- `generate video`: the raw provider clip is kept; delivery geometry and codecs belong to `media render`. `--duration` must be a whole number accepted by the model.
- `compose cover`: needs no key. The cover size is the platform's `generation.targets.cover`. Templates: `title-band` (default) and `lower-third` in `src/trndsttr_media/templates/covers/`, or an `.html` path. The page runs under a CSP with no scripts, fonts or network; Chromium maps every hostname to `NOTFOUND`. A screenshot of the wrong size (DPR drift) fails. `synthetic` is inherited from the background's sidecar when its sha256 matches, else `false`.
- Both commands refuse to overwrite an asset or sidecar, and leave no partial file on failure.
- Vimeo uses `media upload api --platform vimeo … --metadata-file … --ack-disclosure --execute --yes`; other transports are in [FALLBACKS.md](FALLBACKS.md#synthetic-media-disclosure-gate).

## Provenance sidecar

Every asset is written with `<asset>.generation.json` beside it (`schema_version: 1`, written atomically).

| Field | `media generate` | `media compose cover` |
| --- | --- | --- |
| `kind` | `image` or `video` | `image` |
| `role` | `cover` or `clip` | `cover` |
| `platform` | `--platform` id or `null` | platform id |
| `provider` | `amr`, `muse`, or `muse-app` for an imported clip | `local-compose` |
| `model` | AMR model id | template name |
| `request.prompt`, `negative_prompt` | prompt, `null` | `null`, `null` |
| `request.width`, `height` | target size or `null` | cover size |
| `request.duration_seconds` | `--duration` (video) or `null` | `null` |
| `request.seed` | `--seed` or `null` | `null` |
| `request.title`, `subtitle` | — | as given |
| `request.references[]` | `{name, sha256}` per `--ref` | background `{name, sha256, role, synthetic, provider, model}` and template `{name, sha256, role}` |
| `provider_task_id` | AMR task id, or `null` for synchronous results | `null` |
| `output` | `{name, sha256, bytes, width, height, duration_seconds, postprocess[]}` | same; `postprocess` records the Chromium version, the background sha256 and the FFmpeg step |
| `synthetic` | `true` | inherited from the background |
| `started_at`, `finished_at` | UTC | UTC |
| `evidence` | `empirically_tested` | `empirically_tested` |

Names are basenames. Prompts and titles are public provenance by design; keys, signed URLs and host paths never enter the file.

`media metadata --generated MANIFEST` (repeatable) reads these files. Any manifest with `synthetic: true` adds a `synthetic_media` section (`declared`, `field`, `value`, `surface`, `assets[{role, model, sha256}]`, `operator_required`) from the platform's `generation.disclosure`, and a `synthetic_media` check. A platform without a disclosure block is an error, not a silent omission.

## Disclosure by platform

From `generation.disclosure` in each profile (all `documented`). The upload gate records the step; API clients that have the field send it.

| Platform | Field | Value | Surface | Operator step reported by `media upload` |
| --- | --- | --- | --- | --- |
| YouTube | `status.containsSyntheticMedia` | `true` | api | Studio → Attributes → "AI use" = Yes. The Data API upload sends it when `--synthetic-media true` is passed; browser handoffs leave the Studio control to the operator. It cannot be read back via `videos.list`. |
| Vimeo | "Includes AI-generated content that appears real" | `true` | web | Video settings → Content: tick it, then Audio and/or Visuals. The API exposes `metadata.ai_content` read-only; no documented write. |
| TikTok | `post_info.is_aigc` | `true` | api | App: More options → AI-generated content. Sent by a direct post; upload-to-inbox has no `post_info`. |
| X | `made_with_ai` | `true` | api | Per post, in `POST /2/tweets`; no documented UI toggle, so disclose in the post text on browser surfaces. Sent by the API client. |
| Instagram, Facebook | `is_ai_generated` | `true` | api | Sent by the API client. |
| Dailymotion | `is_ai_altered` | `true` | api | Sent by the API client. |
| LinkedIn, Bluesky, Mastodon, Telegram, PeerTube | none found | — | none | Say it in the post text. |
| Pornhub | AI-generated content self-declaration (upload form) | "fully or partially AI-generated" | web | Select it in the upload form; the exact label is unpublished. No public API. |

The YouTube profile applies the flag whenever any generated asset is used, which is stricter than Google's exemption for AI-made thumbnails.

## Substrate verdicts

| Candidate | Verdict | Reason | Evidence |
| --- | --- | --- | --- |
| Native AMR HTTP from Python stdlib | **adopt** | Official schemas, async tasks, uploads; no extra runtime | image, reference upload and video `empirically_tested` (video at the Go-Pro unlimited caps); other video `operator_required` |
| OpenDesign daemon (0.27.4) | **optional** | Useful only if already installed; adds Node 24, a foreground daemon, SQLite project state and local authorization | `documented` + `environment_observed` ([daemon.md](../research/opendesign/daemon.md)) |
| Vela CLI | **optional**, never bundled | Same jobs behind a login; package is `UNLICENSED` | `environment_observed` |
| opengame `@openmotion/multimodal-models`, Hyperframes, inline-video | **reject** as runtime | Static registry with no client; Hyperframes is a second HTML/GSAP/Chrome render contract. Kept: read-only model research, full-decode/seek verification idea | `documented` ([opengame-models.md](../research/opendesign/opengame-models.md), [opengame-motion.md](../research/opendesign/opengame-motion.md)) |
| OpenDesign `/export/image` | **reject** | Needs the desktop Electron sidecar; 501 in headless/container deployments | `documented` ([design-surfaces.md](../research/opendesign/design-surfaces.md)) |
| Local headless Chromium (155) | **adopt** for cover typography | See the drawtext gate below; FFmpeg still normalizes the screenshot | `empirically_tested` |

**Drawtext gate** (FFmpeg n9.0.2 with freetype, harfbuzz, fribidi and fontconfig; Chromium 155.0.8059.84; 3840x2160 generated background; `empirically_tested`):

- *Wrapping: absent.* A 79-character Latin title at 180 px stays one line 7,496 px wide; 48.96 % of its ink falls off-frame. `ffmpeg -h filter=drawtext` lists no wrap, fit or ellipsis option, and a literal `\n` in `text=` is not a line break. Chromium wrapped the same string to three centred lines inside the frame.
- *CJK fallback: absent.* With DejaVu Sans, six CJK characters render as one identical `.notdef` bitmap; Noto Sans CJK SC gives six distinct glyphs. Drawtext loads one face with no fallback chain.
- *Fit-to-box: manual only.* `text_align=C` centres lines you break yourself; nothing autoscales, and `fix_bounds=1` only shifts clipped text. Chromium does wrap, centre and fit from CSS in one pass.

Licensing: OpenDesign and opengame code are Apache-2.0; image templates CC-BY-4.0; `html-ppt` MIT; the 152 inspected design-system manifests have no `license` field. The two bundled cover templates are this repository's own.

## Known limits

- **Video tier limits.** `magi-2` at 1080p/5 s and `happywan` at 480p/5 s completed at the Go-Pro unlimited caps and went through the YouTube `compose cover → plan → render → verify → metadata` path (`empirically_tested`). `doubao-seedance-2-5-flash-261115` (4 s 480p) and an earlier `magi-2` 4 s 1080p submit returned HTTP 429 `tier_limit_exceeded` before a task was created (`operator_required`); the client maps this to `quota_exceeded` and stops. Video submit, poll and download are otherwise tested only against fakes.
- **Seedream 5.0 1K mapping.** The Go-Pro page badges "Seedream 5.0 1K", but native `seedream-5.0` publishes only 2K/3K. `seedream-5.0-flash` is the 1K-capable native variant: it returned 2K (2048x2048) when no size was requested and 1K 9:16 under `--platform tiktok`. Native `seedream-5.0` was not run at 1K.
- **Missing native entries.** `nano-banana-3-lite` and `happywan-lite` appear in `/v1/models` (so `generate models` lists them) but not in the native catalogue; submitting either fails with `model_not_found`. Do not infer their bodies from related models.
- **Schema conflicts.** GPT-2.6 quality enum/default, MAGI-2 duration default (5 vs 4), HappyWan duration default (−1 vs 5) and a malformed `wan-2.7` capability default resolution `"p"` disagree between prose, `input_schema` and `capabilities`. The client sends explicit duration and resolution values and never forwards defaults.
- **Seed is not universal.** Only some image models publish `seed`; none of the inspected video schemas do. `--seed` is forwarded unchanged and the CLI does not check the schema for it, so an unsupported seed is left to the provider to reject ([INFERENCE]: an HTTP 400 `invalid_request`, per the documented image errors; not tested). A seed never certifies determinism.
- **Licensing and terms: `operator_required`.** Code licences do not cover AMR service terms, generated-content rights, brand reuse from design systems, or Vela redistribution.
- **Cover slots differ.** TikTok's API takes only `video_cover_timestamp_ms`; X's `preview_image` is an untested schema stub; Pornhub requires a frame from the video or set, so an independent generated cover risks review rejection.
- **No upload of a generated asset has been made.** The disclosure gate is tested offline only.

Live records: [`evidence/generation-2026-12-11.json`](../evidence/generation-2026-12-11.json), [`evidence/generation-unlimited-2026-12-11.json`](../evidence/generation-unlimited-2026-12-11.json), [live-unlimited-2026-12-11.md](../research/opendesign/live-unlimited-2026-12-11.md). Verification counts: [VERIFICATION.md](VERIFICATION.md#generation-stage).
