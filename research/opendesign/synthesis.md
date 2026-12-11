# OpenDesign / AMR generation recon synthesis

Date: 2026-12-11 (UTC). Scope: native AMR image/video generation, the OpenDesign daemon and design surfaces, opengame media/motion packages, other `nexu-io` repositories, and adoption into the existing `probe → plan → render → verify → metadata → upload` flow for YouTube, Vimeo, TikTok, X, and Pornhub.

Evidence labels are those in `docs/POSTURE.md`. “Adopt / optional / reject” is an engineering verdict, not a claim that an account is entitled or that publication succeeded.

## 1. Executive decision

1. **Adopt direct native AMR HTTP from Python stdlib for image and video generation.** Use `GET /v1/models` only for broad modality discovery and `GET /api/v1/media/models?expand=schema` for native generation endpoints and request constraints. For the default base, replace the trailing `/v1` with `/api/v1/media`; do not append media paths below `/v1`. The native image generate/edit, reference upload, task poll, and video submit/poll/content routes are official and are distinct from the daemon's AIHubMix adapters. (`documented` + `environment_observed`; [wire.md](wire.md), [catalog evidence](evidence/native-catalog-2026-12-11.json))
2. **Reject the OpenDesign daemon as a required generation substrate; make it optional interop only.** It adds Node 24, a foreground daemon, SQLite/project state, local same-origin/tool-token authorization, and a Vela subprocess. Its project task API is useful when OpenDesign is already installed, but it is not a lighter or more stable public contract than native AMR HTTP. (`documented` + `environment_observed`; [daemon.md](daemon.md))
3. **Make Vela CLI optional, not a dependency.** The CLI is capable, but the distributed package is `UNLICENSED`; the official native HTTP path avoids both a second runtime and redistribution risk. (`environment_observed`; [org-repos.md](org-repos.md), [daemon.md](daemon.md))
4. **Reject opengame as a runtime dependency for this Python CLI.** `@openmotion/multimodal-models` is a static registry/UI-option mapper, not a generation client or authoritative AMR schema. Hyperframes introduces a second HTML/GSAP/Chrome renderer. Keep only narrow ideas: read-only model research, full-decode/seek/file-identity verification, and portable creative-evidence manifests. (`documented` + `empirically_tested`; [opengame-models.md](opengame-models.md), [opengame-motion.md](opengame-motion.md))
5. **For text-heavy covers, adopt local HTML + headless Chromium, not OpenDesign `/export/image`.** OpenDesign visual export needs its desktop Electron sidecar and returns 501 in headless/container deployments. Templates/design systems are layout/token sources, not renderers. (`documented` + `empirically_tested`; [design-surfaces.md](design-surfaces.md))
6. **Keep FFmpeg/ffprobe as the only baseline render/verify contract.** Generated media is an input, not a delivery verdict. Normalize cover pixels/formats, assemble clips, burn subtitles when selected, run stream/duration/decode checks, write provenance, apply synthetic-media disclosure, then use the existing platform transports. (`documented`, repository posture)

## 2. Confirmed native AMR wire and live evidence

### 2.1 Protocol boundary

| Surface | Purpose | Evidence / verdict |
| --- | --- | --- |
| `GET https://amr-link.open-design.ai/v1/models` | 67-model broad list; 17 image/video-output ids and input/output modalities | HTTP 200 on `2026-12-11T22:22:43.978933Z`; `environment_observed` |
| `GET /api/v1/media/models?expand=schema` | Native `endpoints`, `input_schema`, `capabilities`, `limits`; 22 entries total, including 10 image + 5 video generation entries | HTTP 200 on `2026-12-11T22:23:49.491284Z`; `environment_observed`; adopt |
| `GET /v1/media/models` | Incorrect placement of native media catalog below OpenAI `/v1` | HTTP 404; `environment_observed`; reject |
| `/api/v1/media/images/generations`, `/images/edits` | Async image task submit; committed-asset-id edit inputs; poll `/images/tasks/{id}`; download signed `assets[n].url` | Official `documented`; image lifecycle `empirically_tested`; adopt |
| `/api/v1/media/uploads`, `/uploads/{id}/commit` | Reference asset create → signed PUT → commit | Official `documented`; full sequence `empirically_tested`; adopt |
| `/api/v1/media/videos/tasks` | Async video submit/poll; authenticated `/content` download | Official `documented`; two submissions tested and entitlement-rejected; adopt protocol, `operator_required` for this workspace |

The daemon's `media-adapters/video.ts` `/videos` bodies and its OpenAI/Google/Volcengine/SenseAudio image bodies remain useful provider-family research, but **must not be substituted for native AMR**. Native image requests use `output:{aspect_ratio,resolution}` and image edit `images:["committed_asset_id"]`; native video uses `images:[{asset_id,role}]`. (`documented` + `environment_observed`; [image-wire.md](image-wire.md), [video-wire.md](video-wire.md))

### 2.2 Sanitized live probes

| UTC start | Model / operation | Sanitized result | Evidence |
| --- | --- | --- | --- |
| `2026-12-11T22:24:36.613033Z` | `gpt-image-2.6-flare`, 1:1/1K, quality low, complexity low, PNG, n=1 | Submit 202 `mit_j7bivgakxkmiouig6lp3ifua`; polls running→succeeded; signed download 200; 1024×1024 PNG, 782,132 bytes; SHA-256 `15fcf54449b2c679fb2d6e8631108ad0012d0bc731d9888c0fa2a7008f343456` | `empirically_tested`; [JSON](evidence/native-image-gpt-image-flare-2026-12-11.json) |
| `2026-12-11T22:27:10.216916Z` | Reference upload of that PNG, no new generation | Create 201 `{asset_id,upload_url,upload_expires_in_seconds:300}`; signed PUT 200 without AMR Authorization; commit 200 `status=ready`, 782,132 bytes | `empirically_tested`; [JSON](evidence/native-reference-upload-2026-12-11.json) |
| `2026-12-11T22:24:53.539818Z` | `doubao-seedance-2-5-flash-261115`, 4 s, 480p, 16:9, `generate_audio=false` | Submit HTTP 429 `tier_limit_exceeded`; no task id and no video | `empirically_tested` + `operator_required`; [JSON](evidence/native-video-seedance-flash-2026-12-11.json) |
| `2026-12-11T22:25:09.532642Z` | `magi-2`, shortest 4 s, only 1080p, 16:9 | Submit HTTP 429 `tier_limit_exceeded`; no task id and no video | `empirically_tested` + `operator_required`; [JSON](evidence/native-video-magi-2-2026-12-11.json) |

Budget used by this lane: **one completed image generation, zero completed video generations, two video submissions rejected before task creation**, plus one reference upload. No video success is claimed. The two rejected submissions also show why `tier_limit_exceeded` must stop for entitlement action rather than fan out across paid models. (`empirically_tested` + `operator_required`)

### 2.3 Model adoption notes

- **Budget image:** `gpt-image-2.6-flare` is the live-proven low-cost path; its 16:9 and 9:16 profiles start at 2K, so normalize down with FFmpeg for platform covers. (`empirically_tested` for 1:1/1K; `environment_observed` for profiles)
- **Alternate image:** `seedream-5.0-flash` for seeded/negative-prompt work, `seedream-5.5` for guided edits, `nano-banana-2-lite` for 1K multi-aspect work. Their exact accepted fields differ; use expanded schema rather than a family-wide seed/quality flag. (`environment_observed`)
- **Video:** Seedance 2.5 Flash is the budget candidate (4–30 s, 480p/720p); standard Seedance adds 1080p; Wan 2.7 covers 2–15 s; MAGI-2 is only 4–5 s at 1080p with mandatory native audio; HappyWan is the multimodal multi-reference option. (`documented` + `environment_observed`; completion not live-proven here)
- **Unavailable from the account's native catalog:** `nano-banana-3-lite` and `happywan-lite` appear in `/v1/models` but lack native schema entries. Do not infer their request bodies from related models. (`environment_observed`)
- **Schema conflicts retained:** GPT-2.6 quality prose/schema, MAGI duration default, HappyWan duration default, and a malformed Wan capability default resolution `"p"` were observed. Send explicit valid `input_schema` values and omit unneeded defaults. (`environment_observed`)
- **Seed is not universal:** only some image models publish it; none of the native video schemas inspected publish `seed`. A generic CLI option must reject unsupported forwarding rather than silently claim determinism. (`environment_observed`)

The normalized 17-model list, profiles, limits, roles, sources, conflicts, and surface verdicts are in [`catalog/generation.json`](../../catalog/generation.json). (`environment_observed` + linked `empirically_tested` entries)

## 3. Substrate comparison

| Candidate | What it actually provides | Cost / blocker | Verdict |
| --- | --- | --- | --- |
| **Direct native AMR HTTP** | Official model schemas, idempotent async tasks, uploads, image/video assets; stdlib `urllib` is sufficient | Account entitlement and paid generation; signed URL handling; polling/deadline logic | **adopt** (`documented` + image/upload `empirically_tested`) |
| **OpenDesign daemon HTTP** | Project creation, `/api/projects/:id/media/generate`, 25 s wait loop, task history, `/raw/` files, static/account catalogs | Node 24 + foreground service + SQLite + project records + same-origin/tool grants + Vela login; no daemon-level idempotency key | **optional** if already installed; **reject** as required substrate (`documented` + local requests `empirically_tested`) |
| **Vela CLI** | Media model list and image/video gen/get commands | Native binary, version drift, login profile, `UNLICENSED`; no redistribution without separate rights | **optional**, not bundled (`environment_observed`) |
| **opengame `multimodal-models`** | 738 registry endpoints, 213 detailed schemas, validation/UI-option helpers | Static 2026-11-23 snapshot; no generate/submit/poll/download; OpenDesign entries derive from UI options and drift 10 persisted vs 13 generator | **reject runtime / optional read-only research** (`environment_observed` + local assertions `empirically_tested`) |
| **opengame Hyperframes / inline-video** | HTML/GSAP composition, Chrome rendering, game trailer helpers, Codex inline playback | Node/npm/Chrome/native downloads and a second plan/render/verify contract; inline 8/16 MiB rules are Codex-specific | **reject baseline; optional external authoring only** (`documented`) |
| **OpenDesign design templates + local Chromium** | HTML/PPT/poster layout references and deterministic local screenshots | Template-specific licenses; CJK font/overflow checks required | **adopt local renderer; optional licensed layouts** (`empirically_tested`) |
| **OpenDesign `/export/image`** | PNG/JPEG export inside the desktop product | Desktop Electron sidecar; 501 in headless/container; DPR-dependent output; project/DB/token coupling | **reject for headless CLI** (`documented`) |

Headless daemon startup, when interop is intentionally needed, is documented in [daemon.md](daemon.md): build `apps/daemon/dist/cli.js`, set a writable `OD_DATA_DIR`, bind `127.0.0.1`, and run the foreground process under an external supervisor. Non-loopback deployment requires `OD_API_TOKEN` and origin/TLS controls. This is an operational interop path, not a reason to install the daemon for generation. (`documented`)

Licensing: open-design and opengame code are Apache-2.0; `html-ppt` carries MIT; image-templates are CC-BY-4.0; Vela CLI is `UNLICENSED`. All 152 inspected design-system manifests lacked a `license` field and some carry third-party brand identities, so brand/template reuse is `operator_required`. Cloud service terms and generated-content rights are separate from code licenses and also require operator/legal confirmation. (`documented` + `environment_observed`)

## 4. Stage × platform adoption matrix

“AMR understanding” below means an appropriate `/v1/models` text-output model whose **current** `architecture.input_modalities` includes the asset being reviewed (Gemini/Kimi/MiMo/Qwen/GLM/Muse families were observed). It is optional QA/drafting assistance, never a replacement for ffprobe, timestamp validation, rights review, or platform-side status checks. (`environment_observed` + engineering verdict)

### 4.1 YouTube — adopt full generation-to-native-API flow

| Stage | AMR / OpenDesign surface and verdict | Platform constraint / disclosure | Evidence |
| --- | --- | --- | --- |
| source | **Adopt** native Seedance/MAGI clip generation; FFmpeg assembly; optional AMR understanding for research | Local file resumable `videos.insert`; 256 GiB / 12 h, account default may be 15 min | `documented`; video entitlement `operator_required` |
| cover/thumbnail | **Adopt** GPT Flare 16:9 or 9:16 @2K; **adopt** local Chromium for exact typography; FFmpeg normalize | `thumbnails.set`, JPEG/PNG ≤50 MiB (Movies 2 MiB); recommended 3840×2160 or Shorts 2160×3840, minimum dimension 640; Shorts after processing succeeds | `documented` |
| clip/B-roll | **Adopt** Seedance 16:9/9:16; MAGI for short 1080p+audio; concatenate rather than pretending one 4–30 s job is a long-form video | Square/vertical ≤3 min can become Shorts automatically; H.264/AAC delivery profile | `documented` |
| captions/subtitle QA | **Optional** AMR understanding for transcript/QA; external ASR/human timing remains required | `captions.insert`, timed SRT/WebVTT/etc., ≤20 MiB, needs `youtube.force-ssl` or `youtubepartner` | `documented` |
| metadata | **Optional** AMR text drafting with hard validators; **adopt** `status.containsSyntheticMedia=true` for applicable generated assets | title 100, description 5000, tags total 500; privacy explicit; disclosure echoed in write response but not `videos.list` | `documented` |
| verify/QA | **Adopt** local ffprobe/decode; **optional** video-understanding review; native status checks | `uploadStatus`, `processingDetails.processingStatus`, `privacyStatus`; HTTP 201 is upload receipt, not public playback | `documented` |

### 4.2 Vimeo — adopt media generation/API; disclosure is operator-required

| Stage | AMR / OpenDesign surface and verdict | Platform constraint / disclosure | Evidence |
| --- | --- | --- | --- |
| source | **Adopt** native clip generation and local tus upload; optional research model | tus/post/pull, 300 GB / 24 h; app upload access/scopes required | `documented` + `operator_required` |
| cover/thumbnail | **Adopt** GPT Flare or local HTML cover at video dimensions; FFmpeg JPEG/PNG normalization | Picture create→PUT→activate; API JPEG/PNG; byte limit `unavailable`; UI recommends same dimensions as video | `documented` |
| clip/B-roll | **Adopt** Seedance/MAGI/Wan then FFmpeg | MP4/MOV preferred; arbitrary aspect supported; H.264 ≤4K / H.265 ≤8K guidance | `documented` |
| captions/subtitle QA | **Optional** AMR understanding; external timed WebVTT required | WebVTT only, text-track upload+activate; byte limit `unavailable` | `documented` |
| metadata | **Optional** AMR text draft; **operator_required** Web disclosure checkbox Audio/Visuals | name 128, description 5000; no documented API AI field found; UI “Includes AI-generated content that appears real” | `documented` + `unavailable` for API field |
| verify/QA | **Adopt** local checks and native upload/transcode state; optional visual QA | `upload.status=complete`, `transcode.status=complete` + `status=available`, `privacy.view=anybody` | `documented` |

### 4.3 TikTok — adopt generation for inbox draft/private posting; public publication remains gated

| Stage | AMR / OpenDesign surface and verdict | Platform constraint / disclosure | Evidence |
| --- | --- | --- | --- |
| source | **Adopt** 9:16 native generation and local `FILE_UPLOAD`; optional URL pull only with verified hosting | API ≤4 GB / 10 min; 360–4096 px per side, 23–60 fps; unaudited Direct Post is `SELF_ONLY` | `documented` + `operator_required` |
| cover/thumbnail | **Reject custom-cover API assumption**; generated cover only optional for operator Web/App | API exposes only `video_cover_timestamp_ms`; Web image specs are `unavailable` | `documented` + `unavailable` |
| clip/B-roll | **Adopt** Seedance 9:16; FFmpeg scale/profile validation | MP4/MOV/WebM API path; Web has different 30 min/<10 GB guidance | `documented` |
| captions/subtitle QA | **Optional** understanding QA; **reject** native caption-upload assumption | No Direct Post subtitle/chapter field | `unavailable` |
| metadata | **Optional** caption/hashtag draft; **adopt** `post_info.is_aigc=true` | caption/title ≤2200 UTF-16; privacy and brand toggles; true yields “Creator labeled as AI-generated” | `documented` |
| verify/QA | **Adopt** local checks + status fetch; operator completes inbox/publication | `PUBLISH_COMPLETE` is not itself public visibility; check `publicaly_available_post_id`/webhook where applicable | `documented` |

### 4.4 X — adopt short generated clips + text; no cover deliverable

| Stage | AMR / OpenDesign surface and verdict | Platform constraint / disclosure | Evidence |
| --- | --- | --- | --- |
| source | **Adopt** native generation then v2 initialize/append/finalize | Append ≤8 MB/segment; no URL pull; posting-user Premium status governs caps | `documented` |
| cover/thumbnail | **Reject** generated “X cover” as a deliverable | No cover/thumbnail field in Create Post | `unavailable` |
| clip/B-roll | **Adopt** Seedance 16:9/9:16/1:1 then conservative FFmpeg output | Default 20 min/512 MB; Premium 6 h/16 GB; aspect 1:3–3:1; use 1280×720 or 720×1280 because dimension guidance conflicts | `documented` + conflict `unavailable` |
| captions/subtitle QA | **Optional** understanding QA; external timed SRT | SRT only, ≤1 MiB, `/2/media/subtitles`, uppercase two-letter language code | `documented` |
| metadata | **Optional** 280-weighted-character text draft; **adopt** `made_with_ai=true` | No title/description/tag fields; official schema says “Disclose that the tweet contains AI-generated media” | `documented` |
| verify/QA | **Adopt** local checks + media processing + post readback; optional visual QA | `processing_info.state=succeeded`, then post 201/id; media upload alone is not publication | `documented` |

### 4.5 Pornhub — adopt asset preparation only; reject API/publication automation

| Stage | AMR / OpenDesign surface and verdict | Platform constraint / disclosure | Evidence |
| --- | --- | --- | --- |
| source | **Adopt** local generation/assembly; **reject** invented upload API; operator Web file picker | No public official upload API; verified creator and rights/consent/age checks required | `unavailable` + `operator_required` |
| cover/thumbnail | **Adopt** 16:9 GPT/local-HTML master then exact FFmpeg 640×360 | Custom Web thumbnail 640×360; text/logo/watermark ≤1/3, no border/fake UI; format/byte limits `unavailable` | `documented` |
| clip/B-roll | **Adopt** 16:9 Seedance/MAGI then H.264 assembly; **operator_required** content review | 16:9, 1080p recommended, minimum 11 MB; 10 GB vs 50 GB source conflict; duration limit `unavailable` | `documented` + conflict |
| captions/subtitle QA | **Optional** understanding QA only; **reject** creator-caption-upload assumption | No creator subtitle upload found; Closed Captioning is curated | `unavailable` |
| metadata | **Optional** text draft with mandatory human review; **operator_required** textual disclosure | Title 65 conservative vs 100 conflict; tags/categories have source conflicts; no native AI-disclosure field | `documented` + `unavailable` |
| verify/QA | **Adopt** local ffprobe/decode and operator UI checks; no API status invention | Upload notification → Video Manager processing → review/public page; HTTP 200 is not public success | `documented` + `operator_required` |

## 5. What opengame contributes

- `@openmotion/multimodal-models`: optional offline comparison data only. Recheck confirmed `generatedAt=2026-11-23T12:30:54.579Z`, 738 endpoints / 241 canonical models / 213 detailed schemas, and 10 persisted OpenDesign entries. It has no generation client and excludes text-output understanding by design. (`environment_observed` + lead `jq` check)
- `motion-package`: optional creative brief and SHA-256 file-inventory ideas, not a timeline or renderer. Lead reran `check` (exit 0, `files:12`) and the example `plan.mjs` (exit 0, `status:plan-only`, `audio:silent`). (`empirically_tested`)
- Hyperframes/game trailer/inline-video: reject as core dependencies. They require HTML/GSAP/Chrome or host-specific state and do not fit the existing platform plan/render contract. (`documented`)
- Audio: opengame documents native `/audio/speech`, `/audio/music`, and `/audio/sound-effects`; the native catalog observed here also contains audio entries absent from `/v1/models`. Treat audio as a separate, optional, cost/rights-approved workstream—not a silent addition to the current image/video CLI scope. (`documented` + `environment_observed`)
- Verification: selectively adopt full decode, first/middle/last seek, and unchanged-file/hash assertions into a future optional deep verify. Do not copy Hyperframes' hard-coded MP4/H.264/AAC profile or its job model. (`documented`; implementation outside this recon lane)

## 6. Other `nexu-io` repositories

The official GitHub API enumeration was independently rechecked: page 1 = 26, page 2 = 0, search `total_count=26`. The full one-line-per-repository table and verdicts are in [org-repos.md](org-repos.md). (`environment_observed`, 2026-12-11)

| Repository | Relevance verdict |
| --- | --- |
| `open-design` | **adopt as source/protocol evidence**, not as a required daemon; native daemon media routes, model catalogs, design/export implementation, Apache-2.0 |
| `openmotion` | **optional reference** for gateway/export verification; default Cloud MCP and manual MP4 upload do not fit our transport |
| `html-video` | **optional** HTML→MP4 adapter reference for a separate authoring case |
| `opengame` | **optional reference** for media gateway/creative packaging; its publishing adapters target games, not our five video platforms |
| `motion-anything` | **optional** motion recipes/export ideas; no AMR router or video-platform publisher |
| `od-platform` | **optional/unstable** experimental contracts only |
| `open-design-agent-plugins` | **optional evidence** for AMR/Vela login flow; reject its MCP chain for this CLI |
| `awesome-nano-banana-3-prompts` | **optional prompt reference**, subject to its `NOASSERTION` license review |
| Other 18 public repositories | **reject for this generation slice** (UI, marketing, contribution tooling, IM, games/slides/entertainment, or archived projects) |
| `nexu-io/vela` | Source `unavailable`/404 publicly; npm Vela binary is `UNLICENSED`; private access or redistribution is `operator_required` |

No public repository implementing publishing to YouTube, Vimeo, TikTok, X, or Pornhub was found in this enumeration. Keep the existing native API → WebBridge → agent-browser → Android fallback sequence. (`documented` enumeration + `unavailable` for a reusable publisher)

## 7. Implementation guardrails for the Backend/Pipeline leads

1. Fetch expanded schema at runtime/cache briefly; validate exact model fields/profiles before paid submission. Do not maintain a universal quality/seed/parameter mapper. (`environment_observed`)
2. Persist `task_id` immediately after 202 and reuse the same idempotency key only for an uncertain identical submission. Never blind-retry a paid POST. (`documented`)
3. Stream downloads; never forward Authorization to a cross-origin signed URL; cap JSON bodies; keep signed URLs and credentials out of logs/manifests. (`empirically_tested` + security boundary)
4. Treat 202/queued/running as acceptance only. Assert terminal state, non-empty output, media signature/ffprobe, then run the existing plan/render/verify flow. (`documented` + image `empirically_tested`)
5. Record model, prompt/request subset, reference SHA-256, output SHA-256/dimensions/duration, UTC start/finish, task id, and `synthetic:true` in `<asset>.generation.json`. (fixed contract)
6. Apply disclosure per asset use: YouTube `status.containsSyntheticMedia`, TikTok `post_info.is_aigc`, X `made_with_ai`; Vimeo Web Audio/Visuals; Pornhub operator text/review. Absence of an API field is not a failure to invent around. (`documented` + `operator_required` where applicable)
7. Do not introduce a second render backend. Hyperframes output, if explicitly authored elsewhere, is merely another source video for `probe → plan → render → verify`. (adoption verdict based on `documented` source)
8. Keep deep visual/semantic QA optional and labeled. AMR understanding can flag content issues but cannot prove codec, duration, file integrity, disclosure readback, processing, or public availability. (`environment_observed` + `unavailable` for deterministic verification)

## 8. Report index

- [wire.md](wire.md) — English native request/response handoff for Backend.
- [image-wire.md](image-wire.md) / [video-wire.md](video-wire.md) — provider-family and native-wire details, including AIHubMix distinctions.
- [daemon.md](daemon.md) — headless startup, authorization, local task API, licensing, substrate verdict.
- [design-surfaces.md](design-surfaces.md) — templates/design systems/artifacts/plugins and HTML→PNG findings.
- [opengame-models.md](opengame-models.md) / [opengame-motion.md](opengame-motion.md) — registry, motion, trailer, inline video, music/voice/SFX, verification.
- [org-repos.md](org-repos.md) — complete 26-repository public enumeration and verdicts.
- [platform-matrix.md](platform-matrix.md) — official platform constraints, disclosures, conflicts, and source URLs.
- [evidence/](evidence/) — sanitized native catalog, image, upload, and failed-video probe records.
- [`catalog/generation.json`](../../catalog/generation.json) — normalized model and surface catalog.
