# TikTok

[Access verdict](#access-verdict) · [Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [Music releases](#music-releases) · [API commands](#api-commands) · [UI and fallbacks](#ui-and-fallbacks) · [Success evidence](#success-evidence) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

## Access verdict

- **Direct Post works technically before audit, but only privately.** All content from an unaudited client is `SELF_ONLY`. At most 5 users may post per 24 h, and their accounts must be private at posting time; a public account fails at init with `403 unaudited_client_can_only_post_to_private_accounts`. To make content public later, the owner switches the account to public and then sets each post to "Everyone". [documented]
- **The audit would likely reject this tool's purpose.** The content-sharing guidelines (updated 2026-11-30) list two uses as not acceptable:
  - "A utility tool to help upload contents to the account(s) you or your team manages"
  - clients limited to internal or private use

  So the technical possibility of Direct Post is **not** permission to post publicly. Public Direct Post from this CLI is `unavailable`. [documented]
- **`client_secret` must not be embedded in open-source projects.** This public repository reads only tokens the operator supplies through the environment. [documented]
- **Honest automated route: Upload to inbox** (scope `video.upload`). The video arrives as an inbox draft, and the creator finishes and publishes it in the TikTok app (`operator_required`). [documented]

## Lifecycle

| Stage | Direct Post (`video.publish`) | Upload to inbox (`video.upload`) |
| --- | --- | --- |
| Creator info | `POST /v2/post/publish/creator_info/query/` (mandatory before rendering; 20/min). Returns `privacy_level_options`, `comment/duet/stitch_disabled`, `max_video_post_duration_sec`, cap errors. | n/a |
| Init | `POST /v2/post/publish/video/init/` with `post_info` + `source_info` (6/min) | `POST /v2/post/publish/inbox/video/init/` with `source_info` only (6/min); ≤5 pending shares per 24 h |
| Transfer | `PUT upload_url`; `upload_url` is valid 1 h; `206` per chunk, `201` when complete | same |
| Status | `POST /v2/post/publish/status/fetch/` (30/min): `PROCESSING_UPLOAD` / `PROCESSING_DOWNLOAD` → `PUBLISH_COMPLETE` or `FAILED` + `fail_reason` | `SEND_TO_USER_INBOX` → `PUBLISH_COMPLETE` once the user posts |
| Public | Public posts pass moderation first (usually about 1 min, sometimes hours). `publicaly_available_post_id` appears only then. Webhook `post.publish.publicly_available`. | same, after the user posts |

Other platform caps: about 15 Direct Posts per day per creator, shared across all clients; an active-creator cap per client; `spam_risk_too_many_posts`. Processing time is roughly 30 s for 512 MB and over 2 min for 4 GB.

## Deliverables

| Part | Native representation | API field | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File | `Content-Type` `video/mp4`, `video/quicktime` or `video/webm` | MP4 (recommended), WebM, MOV | documented |
| Video stream | Re-encoded | — | H.264 (recommended), H.265, VP8, VP9; 23–60 fps; 360–4096 px per side | documented |
| Audio stream | — | — | **not documented** | unavailable |
| Size / duration | — | `video_size`, `chunk_size`, `total_chunk_count` | ≤4GB. API sends ≤10 min. Creator limit is `max_video_post_duration_sec` (3, 5 or 10 min). | documented |
| Length that earns | — | — | Creator Rewards pay only over 60 s; shorter posts publish with a warning. [Longer cut](../PUBLISH.md#a-longer-cut-for-tiktok) | documented |
| Chunks | Byte ranges | `Content-Range` | 5–64 MB each, final ≤128 MB; 1–1000 chunks in order; `total_chunk_count = floor(video_size / chunk_size)`; <5 MB sent whole; >64 MB must be chunked | documented |
| Pull | Verified URL | `source=PULL_FROM_URL`, `video_url` | Domain or URL prefix verified in the app; https; no 3xx; 1 h timeout; best-effort `/v2/post/publish/cancel/` | documented |
| Caption (title) | Text with #hashtags and @mentions | `post_info.title` | ≤2200 UTF-16 runes | documented |
| Description / tags / category | — | none (hashtags live inside the caption) | — | unavailable |
| Cover | **Frame time, not image bytes** | `post_info.video_cover_timestamp_ms` | Invalid or unset → first frame | documented |
| Subtitles / chapters | — | none | — | unavailable |
| Privacy | Enum | `post_info.privacy_level` (required, must be one of `privacy_level_options`; the UX must have no default) | `PUBLIC_TO_EVERYONE`, `MUTUAL_FOLLOW_FRIENDS`, `FOLLOWER_OF_CREATOR`, `SELF_ONLY` | documented |
| Interactions | Booleans | `disable_comment`, `disable_duet`, `disable_stitch` (UX: unchecked by default; greyed when disabled) | — | documented |
| Commercial disclosure | Booleans | `brand_content_toggle` (required), `brand_organic_toggle`; branded content cannot be `SELF_ONLY` | — | documented |
| AI label | Boolean | `is_aigc` | — | documented |
| Consent / rights | UX declaration | "By posting, you agree to TikTok's Music Usage Confirmation" (+ Branded Content Policy) | must appear before publish | documented / `operator_required` |
| Watermark | — | — | Clients must not add logos, watermarks or promo text | documented |
| Schedule | — | none | — | unavailable |

## Surface limits

Each surface has its own limits, so do not validate one surface against another's numbers. `platforms/tiktok.json` keeps the API values at top level and all three in `surfaces`.

| Surface | Containers | Max size | Max duration | Frame | Other |
| --- | --- | --- | --- | --- | --- |
| API (Content Posting) | MP4, MOV, WebM | 4GB | 10 min, or `max_video_post_duration_sec` if lower | each side 360–4096 px | H.264/H.265/VP8/VP9, 23–60 fps |
| Web, TikTok Studio Upload | MP4, WebM | less than 10 GB | 30 min | "720x1280 resolution or higher" | caption, cover image, who can watch, Duet/Stitch/stickers/Stories, comments, copyright check |
| App upload | not stated | not stated | 60 min (10 min when recorded in-app) | not stated | a selected sound can bound length |

The 1920x1080 supplied sample fits the API surface as-is. For the web surface, render portrait 1080x1920: the page's 720x1280 minimum states no orientation, and a landscape upload is untested.

## Music releases

**TikTok accepts no audio-only file.** The Content Posting API prerequisites ask for "a valid video" (local file or a verified URL) or "a valid photo" (URL only); there is no audio media type, so a track is delivered as a portrait MP4 with one still cover baked in. `platforms/tiktok.json` records this as `music.role: "wrap_video"`, `music.ingestion: "upload"` and `music.wrap: {"frame": "portrait", "container": "mp4"}`. The two API sources below were accessed 2026-12-12; nothing in this section was run. [documented]

**Package the folder.** `media release` writes one MP4 per track plus the package files:

```bash
media release --source /home/vgpnk/Music/ost --platform tiktok \
  --out out/ost-tiktok --background auto --normalize
# out/ost-tiktok/video/01 - Azurra.mp4, ...; release.json, release.csv, SHA256SUMS
```

- Each deliverable is 1080x1920 H.264 (`yuv420p`, limited range, CRF 20) with AAC 192 kbit/s at 48 kHz, `-shortest`, `+faststart`; the still cover is frame 0. [documented for the video-shape fields; the render settings are this catalog's choices]
- `--normalize` applies `loudnorm=I=-14:TP=-1:LRA=11`, and the manifest records `normalize: {lufs, true_peak}`. TikTok documents no loudness target: −14 LUFS / −1 dBTP is a working choice, not a platform rule. [unavailable for a platform target]
- Covers come from `--cover-dir` (`<slug>.jpg|png`, e.g. `Chill_Ol'_Fan` → `chill-ol-fan`) or are composed at the `music.cover` 1080x1920 target from `--background`; `auto` synthesizes a deterministic PNG locally with ffmpeg `lavfi gradients` (no network, no AI). The API itself takes no cover image bytes (see below).
- The scan covers direct children only by default. `--recursive` also enters subdirectories, so on a folder that holds both the MP3s and `original-ogg/` every title is packaged twice; pass it only for a source layout without duplicates. [documented for the flag; the duplicate consequence follows from the same title rule]

**Wrap one track by hand:**

```bash
media render "/home/vgpnk/Music/ost/Chill_Ol'_Fan.mp3" --platform tiktok \
  --cover out/covers/chill-ol-fan.jpg --out out/tiktok/chill-ol-fan.mp4
```

`media plan … --cover ART` prints the same decision (`kind: "wrap"`, action `transcode`, reason "audio-only input wrapped on a still cover image") with the cover's dimensions. A raw track needs no `--poster-at`; cover selection is the wrap image.

**Privacy and consent caveats (identical to the video path, not relaxed by music):**

- Direct Post from an unaudited client is `SELF_ONLY`; at most 5 users per 24 h and those accounts must be private, and a public account fails at init with `403 unaudited_client_can_only_post_to_private_accounts`. [documented]
- Audit eligibility excludes utility uploaders, so public Direct Post from this CLI is `unavailable`. Building a music package does not change that verdict; the package can still be posted privately or by hand. [documented]
- **Upload to inbox** (`video.upload`) is the honest automated route: the wrapped MP4 arrives as a draft with no `post_info`, and the creator sets caption, cover frame and privacy, picks the sound and accepts TikTok's **Music Usage Confirmation** consent in the app. That consent and any rights declaration remain `operator_required`; the CLI never accepts them on the operator's behalf. [documented / `operator_required`]
- Direct Post's `brand_content_toggle` and `brand_organic_toggle` are required; branded content cannot be `SELF_ONLY`. Direct Post also selects the cover by frame time (`video_cover_timestamp_ms`, default first frame), which is why the wrap bakes the still into frame 0. [documented]

**Publishing gate (unchanged):**

- Raw audio is refused before any transport step. `media upload … --kind audio` (or `--kind auto` on a file with no video stream) on `tiktok` returns `invalid_arguments` with the hint `media render SONG --platform tiktok --cover ART --out OUT.mp4`. [documented as the command contract]
- A wrapped MP4 then follows the ordinary video gate: same surfaces, same operator token/consent requirements, same evidence rules. `media upload api --platform tiktok --privacy draft` sends it to the inbox; the Studio/inbox/Android routes stay `operator_required`. A draft becomes a post only when the operator finishes it in the app. [documented / `unavailable`]

## API commands

`media upload api --platform tiktok` runs this lifecycle with `TIKTOK_ACCESS_TOKEN`: `--privacy draft` uses the inbox, any other documented level uses Direct Post, which stays restricted as described above. It has run only against a local stand-in. The raw requests:

```bash
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/creator_info/query/ \
  -H "Authorization: Bearer $TIKTOK_ACCESS_TOKEN" -H "Content-Type: application/json; charset=UTF-8"
SIZE=$(stat -c%s OUT.mp4)   # < 64 MB example: one whole chunk
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/inbox/video/init/ \
  -H "Authorization: Bearer $TIKTOK_ACCESS_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d "{\"source_info\":{\"source\":\"FILE_UPLOAD\",\"video_size\":$SIZE,\"chunk_size\":$SIZE,\"total_chunk_count\":1}}"
curl -sS -X PUT "$UPLOAD_URL" -H "Content-Type: video/mp4" -H "Content-Length: $SIZE" \
  -H "Content-Range: bytes 0-$((SIZE-1))/$SIZE" --data-binary @OUT.mp4
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/status/fetch/ \
  -H "Authorization: Bearer $TIKTOK_ACCESS_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d "{\"publish_id\":\"$PUBLISH_ID\"}"
```

For Direct Post, the init body adds `post_info` (`title`, `privacy_level` chosen by the user, `disable_*`, `video_cover_timestamp_ms`, `brand_content_toggle`, `brand_organic_toggle`, `is_aigc`). There is no official TikTok CLI.

## UI and fallbacks

- **Web, TikTok Studio** (documented route, selectors `[UNVERIFIED UI]`): log in at `https://www.tiktok.com` → **Upload** at the top → file → caption, cover, who can watch, interactions, copyright check → post. Whoever posts in the browser is the operator; that is `operator_required`.
- **Android**: per the parent's observation, the TikTok app is **not** installed on Andypip `emulator-5590`. Installing it, logging in and consenting are `operator_required`.
- An inbox draft is completed in the TikTok app's editing flow, where caption, cover, sounds and privacy are set. Success is `PUBLISH_COMPLETE` (or the webhook), and public visibility needs `publicly_available`.

## Success evidence

| Tier | Official signal (`/v2/post/publish/status/fetch/`) |
| --- | --- |
| Transferred | `uploaded_bytes` equals the file size (`downloaded_bytes` for pull uploads). The status moves past `PROCESSING_UPLOAD` / `PROCESSING_DOWNLOAD`. |
| Processed | `status=PUBLISH_COMPLETE`. For an inbox draft this means the creator posted it in the app. `FAILED` comes with a `fail_reason`. |
| Public | `publicaly_available_post_id` (official spelling) is non-empty, which happens only after public viewership passes moderation; or the webhook `post.publish.publicly_available`. `PUBLISH_COMPLETE` alone is **not** public. |

```bash
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/status/fetch/ \
  -H "Authorization: Bearer $TIKTOK_ACCESS_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d "{\"publish_id\":\"$PUBLISH_ID\"}"
```

## Conflicts and open items

- The Direct Post reference example sets `MUTUAL_FOLLOW_FRIENDS` and `video_cover_timestamp_ms`, but unaudited clients can only use `SELF_ONLY`.
- "4GB" is not specified as decimal or binary. `max_bytes` uses 4,000,000,000.
- Audio codec requirements are undocumented.
- **Web limits disagree.** Help Center Upload section: MP4/WebM, under 10 GB, 30 min. Creator Academy "Reaching your content goals with TikTok Studio Web" (updated 2026-08-18): up to 60 min, 1080p/2K/4K, up to 30 GB. The catalog stores the smaller Help Center values; read the upload control's errors at runtime. https://www.tiktok.com/creator-academy/article/tool-web-creation-intro
- **Web scheduling window disagrees.** Creator Academy: up to 30 days ahead. TikTok for Business Video Scheduler: 15 minutes to 10 days, desktop scheduling for Business accounts. A scheduled post cannot be edited (video, caption or time); delete and re-upload instead.
- **Web privacy carries over.** A new web post inherits the previous post's "Who can watch" setting (Help Center "Making a post", web browser section). Set it explicitly on every post; never assume a default.

## Generated assets

Assets from `media generate` carry `<asset>.generation.json`; pass them to `media metadata --generated MANIFEST` so the output gains a `synthetic_media` section (profile key `generation`).

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | `post_info.is_aigc` = `true` | api | documented |
| Cover image | 1080x1920 jpg, size unknown | web/app only | documented |
| Generated clip | 1080x1920 (9:16, `default_frame`), ≤ 600 s; then probe/plan/render/verify | — | documented |

- Disclosure: Direct Post init body, bool, not required: 'Set to true if the video is AI generated content. If set, the video will be labelled with Creator labeled as AI-generated tag'. Upload-to-inbox init has no post_info, so on that path (and in the app) the creator must turn on More options > AI-generated content (https://www.tiktok.com/support/faq_detail?id=7636670084747893268, app-only; no web Studio toggle documented). Source: https://developers.tiktok.com/doc/content-posting-api-reference-direct-post
- Cover: Creator Academy: 'Use a 9x16 aspect ratio and a 1080x1920 pixel resolution'. Custom cover upload is web/app only (TikTok Studio 'Upload your own cover', https://www.tiktok.com/creator-academy/article/tool-web-creation-intro); the Content Posting API only takes video_cover_timestamp_ms, hence api_field null. Cover file formats and size are undocumented: jpg is [INFERENCE] from the photo-post image rule (WebP/JPEG); max_bytes unknown (null). Source: https://www.tiktok.com/creator-academy/article/video-covers-thumbnails

## Sources

- https://developers.tiktok.com/doc/content-sharing-guidelines: Direct Post developer guidelines, intended use, required UX, technical considerations, watermark (updated 2026-11-30)
- https://developers.tiktok.com/doc/content-posting-api-reference-direct-post: initialize posting request fields, response (updated 2026-11-25)
- https://developers.tiktok.com/doc/content-posting-api-reference-upload-video: inbox init, error codes, send video
- https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide: chunk restrictions, pull from URL, video restrictions
- https://developers.tiktok.com/doc/content-posting-api-reference-query-creator-info: request/response, error codes
- https://developers.tiktok.com/doc/content-posting-api-reference-get-video-status: status overview, fetch, webhooks, fail reasons
- https://developers.tiktok.com/doc/content-posting-api-get-started: Content Posting API prerequisites (video or photo only), photo-post example, unaudited-content privacy note (updated 2026-11-26; music source accessed 2026-12-12)
- https://www.tiktok.com/support/faq_detail?id=7581820704895703564: Features in TikTok Studio, web Upload
- https://www.tiktok.com/support/faq_detail?id=7581821547946580492: Video length
- https://newsroom.tiktok.com/introducing-the-new-creator-rewards-program?lang=en: Creator Rewards Program, videos over a minute (accessed 2026-12-28)
