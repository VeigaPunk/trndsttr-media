# Topology

How a source file becomes a per-platform deliverable, which tool shapes each component, and which transport carries it. Facts come from [`platforms/*.json`](../platforms/), [`catalog/tools.json`](../catalog/tools.json) and the platform pages; this page connects them. Accessed 2026-12-09; generation stage 2026-12-11 ([GENERATION.md](GENERATION.md)); music release path 2026-12-12 (contract v1; platform rules are `documented`, and no release package or audio delivery was run for this page).

## Pipeline

```mermaid
flowchart LR
    GEN[media generate image/video<br/>AMR native API] -->|clip| SRC
    GEN -->|background| COMPOSE[media compose cover<br/>Chromium + FFmpeg]
    COMPOSE --> META
    GEN -.->|generation.json| META
    SRC[source media] --> PROBE[media probe<br/>ffprobe]
    PROBE --> PLAN[media plan<br/>profile + editorial choices]
    PLAN -->|passthrough / remux| RENDER[media render<br/>FFmpeg]
    PLAN -->|transcode| RENDER
    RENDER --> VERIFY[media verify<br/>ffprobe vs profile]
    VERIFY --> META[media metadata<br/>titles, tags, chapters]
    COMP[component tools<br/>poster, captions, loudness] --> META
    META --> GATE{synthetic media declared?}
    GATE -->|no, or --ack-disclosure| API{official API usable?}
    GATE -->|yes, no ack, --execute| STOP[disclosure_unacknowledged]
    API -->|yes| UPAPI[media upload api]
    API -->|no| WB[media upload webbridge]
    WB -->|blocked| AB[media upload agent-browser]
    AB -->|Android-only surface| AND[media upload android]
    UPAPI --> EV[platform-side evidence<br/>Transferred / Processed / Public]
    WB --> EV
    AB --> EV
    AND --> EV
```

Where the token of `media upload api` comes from, and where xsnap fits as source material, is in [`GATEWAY.md`](GATEWAY.md).

Every arrow after `verify` stops at the first human gate: login, 2FA, CAPTCHA, rights or audience declaration, synthetic-media disclosure, publish confirmation. Fallbacks are a decision order, not automatic retries. A generated clip is a source like any other: it goes through `probe → plan → render → verify`.

An audio-only source is not a video with a missing stream. A profile may carry an optional `music` block; without it, `media plan` keeps today's refusal. With it, the source takes the music release path below.

## Music release path

`media release` turns a folder of audio tracks into either a distributor package or a set of still-cover videos, and every upload surface reports what it can actually do with that audio. Platform rules below are `documented` (accessed 2026-12-12). Local steps are the frozen contract v1 implemented by `src/trndsttr_media/music.py`, `release.py`, `clients/youtube.py` and `upload.py`; they are marked `contract v1` where this page did not execute them. **No release package was built for this page and no platform received audio from this repository.**

The reference folder is `/home/vgpnk/Music/ost`: 21 MP3s at the top level and 21 OGG originals under `original-ogg/` (`environment_observed`, 2026-12-12). ffprobe reports 32 kHz mono for all 42 files and no title tags, so release titles come from filenames.

```mermaid
flowchart LR
    OST["source folder<br/>/home/vgpnk/Music/ost<br/>21 MP3 + original-ogg/ 21 OGG"]
    OST --> DISC["media release --source DIR<br/>direct-child audio, sorted"]
    DISC --> PROBE["music.read_tags<br/>ffprobe format.tags"]
    PROBE --> TITLE["title = tag else<br/>title_from_filename"]
    DISC --> COVERQ{"cover supplied?"}
    COVERQ -->|"cover-dir/slug.jpg or .png"| COVER["cover image"]
    COVERQ -->|no| COMPOSE["media compose cover<br/>local Chromium"]
    BG["--background PATH or auto<br/>auto = ffmpeg lavfi gradients<br/>1920x1920 PNG"] --> COMPOSE
    COMPOSE --> COVER
    TITLE --> BUILD{"music.role"}
    COVER --> BUILD
    BUILD -->|distributor| AUDIO["audio/NN - Title.flac<br/>loudnorm only with --normalize"]
    BUILD -->|wrap_video| WRAP["video/NN - Title.mp4<br/>still cover, H.264 + AAC"]
    AUDIO --> PKG["release.json<br/>release.csv<br/>SHA256SUMS"]
    WRAP --> PKG
    PKG -->|distributor| DIST["hand the package to a distributor<br/>operator_required"]
    PKG -->|wrap_video| SURF{"upload surface"}
    SURF -->|api| YT["media upload api --platform youtube<br/>resumable videos.insert<br/>video_id + upload_status"]
    SURF -->|"webbridge or agent-browser"| WB["attach the MP4<br/>publication not_asserted"]
    SURF -->|android| AND["share the MP4<br/>publication not_asserted"]
    DIST --> OPER["operator publication<br/>privacy, processing, release"]
    YT --> OPER
    WB --> OPER
    AND --> OPER
```

### Stages

| Stage | Command / artifact | What happens | Evidence |
| --- | --- | --- | --- |
| 1. OST folder | `media release --source DIR --platform ID --out DIR` | Direct-child audio files (`.mp3 .wav .flac .ogg .m4a`) are discovered and sorted by name. Subdirectories are skipped unless `--recursive`, which adds `original-ogg/`. `--overwrite` replaces existing deliverables; `--json` emits the envelope. | `contract v1`; 21 + 21 files, 32 kHz mono, no title tags (`environment_observed`, 2026-12-12) |
| 2. Probe and tags | ffprobe `format.tags`; `music.read_tags`, `title_from_filename`, `slugify` | Tags are lowercased. Title = tag else filename with the suffix stripped, `_` turned into a space, spaces collapsed, and `Ol'_Fan` repaired to `Ol' Fan`; there is no re-casing. `slugify` keys the cover lookup, and `isrc_valid`/`upc_valid` validate CSV identifiers (ISRC pattern; UPC 12/13 digits with GS1 check digit). | `contract v1`; the reference folder has no title tags (`environment_observed`) |
| 3. Cover | `--cover-dir DIR`, or `media compose cover`; `--background PATH or auto` | Uses `<cover-dir>/<slug>.jpg` or `.png` when present. Otherwise it composes the title over the background at the platform's release cover target (3000x3000 for the Spotify distributor target). `--background auto` synthesizes a deterministic 1920x1920 PNG with FFmpeg `lavfi gradients`; no network, no model. A wrapped release scales and crops that still to `music.wrap.frame`. | `contract v1`; cover composition is `empirically_tested` at video sizes ([GENERATION.md](GENERATION.md)); the 3000x3000 music case is the verification stage |
| 4. Deliverable | `media plan` → `media render`, per track | Distributor role: `audio/NN - Title.flac` by default, `flac`, `-ar` from `music.sample_rate` (44.1 kHz in contract v1), `-map 0:a:0 -vn`, no video stream; a profile that explicitly accepts WAV may still emit WAV, but only `pcm_s16le` (`0x0001`) meets Spotify's WAV rule (see the container caveat below). `--normalize` adds `loudnorm=I=-14:TP=-1:LRA=11`. Wrap role: `video/NN - Title.mp4`, still cover looped at 30 fps, H.264 yuv420p CRF 20, AAC 192k/48 kHz, `-shortest`, `-movflags +faststart`, `-map_metadata 1`. | `contract v1`; the FFmpeg muxers are `environment_observed` on this host |
| 5. release.json + release.csv + SHA256SUMS | `release.json`, `release.csv`, `SHA256SUMS` | `release.json` is `kind: media-release`, `schema_version: 1`, with `platform`, `artist`, `source`, `out`, `normalize`, `tracks[]` (`index`, `source`, `title`, `sha256`, `deliverable`, `ok`, `error?`), `checks` and `evidence`. `release.csv` columns are `file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`. Per-track failures are recorded and the run continues; exit 0 if every track is ok, 1 if any failed, 2 for invalid arguments; a failed track leaves no partial deliverable. | `contract v1` |
| 6. Upload surface | `media upload api`, `webbridge`, `agent-browser`, `android` with `--kind auto`, `video` or `audio` | `auto` probes the file and infers audio when there is no video stream. A wrapped MP4 goes to the YouTube API (resumable `videos.insert`) or to the browser/Android handoffs. A distributor package has no ingest input: browser and Android stop with `operator_required`, and `api --platform spotify` returns `unavailable`. | `contract v1`; the YouTube API protocol is `documented`, with no live API call here |
| 7. Operator publication | — | The operator signs the distributor agreement, submits the package, sets YouTube privacy and processing, and decides release. YouTube Music's audio catalog is not reachable through this path: label and distributor partners deliver it through Studio Content Manager and the DDEX feed. | `operator_required`; `documented` |

### The `music` block

The block is optional and additive, beside `generation` in `platforms/<id>.json`. A profile without it keeps the video-only behavior above.

| Field | Meaning | Rule |
| --- | --- | --- |
| `role` | `distributor`, `wrap_video` or `unsupported` | `distributor` means `wrap` is null and deliverables are audio-only. `wrap_video` requires a `wrap` object whose `frame` exists in `profiles` and whose `container` is in `accepted_containers`. `unsupported` requires `ingestion: "none"`. |
| `ingestion` | `distributor`, `upload` or `none` | Reported by `plan`; `unsupported` requires `none`. |
| `accepted_containers`, `audio_codecs` | Audio passthrough gate | `audio_passthrough` only when the source's container, codec, sample rate and bit depth all match; otherwise `audio_transcode`. |
| `sample_rate`, `bit_depth` | Target audio | `-ar` and the encoder choice for distributor deliverables. |
| `loudness_lufs`, `true_peak_dbtp` | `loudnorm` targets | Used only with `--normalize`; contract v1 defaults to -14 LUFS and -1 dBTP. |
| `cover` | Distributor cover target | `width` and `height` positive even integers, `formats` non-empty, `max_bytes` null or positive. |
| `wrap` | Still-cover video target | `frame` (a `profiles` key) and `container` (an `accepted_containers` entry). |
| `notes`, `sources[]` | Provenance | Each source has `url`, `accessed`, `section` and `claims`, one of `documented`, `environment_observed`, `empirically_tested`, `unavailable`. |

Shape of the distributor block (FLAC-first after the 2026-12-12 decision):

```json
"music": {
  "role": "distributor",
  "ingestion": "distributor",
  "accepted_containers": ["flac", "wav"],
  "audio_codecs": ["flac", "pcm_s24le", "pcm_s16le"],
  "sample_rate": 44100,
  "bit_depth": 24,
  "loudness_lufs": -14,
  "true_peak_dbtp": -1,
  "cover": {"width": 3000, "height": 3000, "formats": ["jpg", "png"], "max_bytes": null},
  "wrap": null,
  "notes": ["FLAC is the default distributor deliverable; WAV only as 0x0001 PCM.", "Distributor-delivered; no direct upload surface."],
  "sources": [{"url": "https://support.spotify.com/us/artists/article/getting-music-on-spotify", "accessed": "2026-12-12", "section": "Getting music on Spotify", "claims": "documented"}]
}
```

### Audio through plan and render

| Input | `music.role` | `plan` | `render` |
| --- | --- | --- | --- |
| video | absent, `wrap_video` or `unsupported` | Unchanged: `kind: video`, `wrap: false`, `cover: null`. | Video deliverable. |
| video | `distributor` | `MediaError("<id> accepts audio deliverables, not video")`. | — |
| audio-only | absent | `MediaError("input has no video stream")`. | — |
| audio-only | `distributor` | `kind: audio`; `audio_passthrough` when container, codec, sample rate and bit depth are all accepted, else `audio_transcode`. `expected.width`, `height` and `video_codec` are null; target dimensions are `music.cover` (`--cover` on `plan` overrides them after probing the image). | FLAC by default (WAV only when the profile explicitly selects it) with `-vn`, no video stream, verified with `verify_probe(audio_only=True)`. |
| audio-only | `wrap_video` | `kind: wrap`, `action: transcode`, reason `"audio-only input wrapped on a still cover image"`; frame = `music.wrap.frame`; `expected.video_codec: h264`, `audio_codec: aac`. | Still-cover MP4. `cover_path` is required and must be a readable image; `--poster-at` is rejected for audio. |
| audio-only | `unsupported` | `MediaError("<id> does not accept music deliverables")`. | — |

`build_render_args(plan, input, output, muxer, cover_path=..., normalize=...)` keeps the original four positional arguments. The render manifest gains `decisions.kind`, a `cover` block (`name`, `width`, `height`, `sha256`) when a still is used, and a `normalize` block (`lufs`, `true_peak`) when `--normalize` ran. `verify_probe(..., audio_only=True)` replaces the `video_stream` check with an `audio_stream` presence check and skips video codec and pixel-format checks. `render` also accepts `--cover` and `--normalize`; `plan` accepts `--cover`.

### Spotify and YouTube diverge

| Question | Spotify | YouTube |
| --- | --- | --- |
| Profile | `role: distributor`, `ingestion: distributor`, `wrap: null` | `role: wrap_video`, `ingestion: upload`, `wrap: {frame, container: "mp4"}` |
| Why this path | Spotify does not accept audio uploads directly; distributors handle distribution and royalties. | Audio files cannot be uploaded to create a YouTube video; a video stream is required. |
| `media release` artifact | Audio-only package: `audio/NN - Title.flac` by default, a 3000x3000 cover, `release.json`, `release.csv`, `SHA256SUMS`. | `video/NN - Title.mp4`: the still cover looped at `music.wrap.frame`, H.264 and AAC, faststart. |
| Upload | No public audio API and no web ingest input. Browser and Android stop with `operator_required`; `api` returns `unavailable`; the operator hands the package to a distributor. | `media upload api --platform youtube` (resumable `videos.insert`, token from `YOUTUBE_ACCESS_TOKEN` or `--token-env`) or the webbridge, agent-browser and Android handoffs. |
| What success means | Distributor acceptance and the distributor's platform-side release; both are outside this repository. | `video_id` plus `upload_status` (upload receipt). Processing and publication are separate and operator-controlled. |
| YouTube Music | — | A wrapped MP4 is a YouTube video, not a YouTube Music release. The audio catalog is delivered by label and distributor partners through Studio Content Manager and the DDEX feed (ERN 3.6+). |

**Container caveat and the FLAC default (Spotify).** Spotify's audio page prefers FLAC and accepts WAV only as `WAVE_FORMAT_PCM` (format code `0x0001`), explicitly not `WAVE_FORMAT_EXTENSIBLE` (`0xFFFE`). On this host, FFmpeg n9.0.2 writes `0xFFFE` for `pcm_s24le` and `0x0001` for `pcm_s16le` (`environment_observed`, header check). Because the distributor-role default is 24-bit, the package therefore uses FLAC (`audio/NN - Title.flac`), which is Spotify's stated preference and avoids the container flag entirely. A profile that explicitly accepts WAV may still emit WAV, but only `pcm_s16le` (`0x0001`) meets Spotify's WAV rule; a 24-bit WAV needs the distributor's own requirement checked first. `--normalize` stays opt-in because Spotify asks for the native master rather than a re-processed one; the distributor's spec remains authoritative over the profile defaults.

### Upload surfaces

| Surface | Wrapped MP4 | Audio-only package | What the result asserts |
| --- | --- | --- | --- |
| `api` (YouTube) | Resumable `videos.insert` through `clients.youtube`, 8 MiB chunks, `308` resume; `categoryId` defaults to 10 for music. | On a wrap platform, `invalid_arguments` with the hint `media render SONG --platform <id> --cover ART --out OUT.mp4`. | `video_id` and `upload_status`; upload receipt only. 401/403 map to `auth_failed` or `quota_exceeded`. |
| `api` (Spotify) | — | `unavailable`: distributor and label ingestion only, with the official docs URL. | Nothing is sent. |
| `webbridge` | Attaches the MP4 to one file input. | `operator_required` on Spotify; `invalid_arguments` on YouTube, Vimeo, TikTok and X. | Attachment only; `publication: "not_asserted"` and `handoff_required`. |
| `agent-browser` | Same as WebBridge, in an isolated signed-out session. | Same as WebBridge. | Attachment only; `publication: "not_asserted"`. |
| `android` | `ACTION_SEND` share with a MediaStore content URI. | `operator_required` on Spotify; `invalid_arguments` on wrap platforms. | Share started; `publication: "not_asserted"`. |

`--kind auto` probes the file and infers audio when there is no video stream; `video` and `audio` force the check. The YouTube client reads the token from the named environment variable (`YOUTUBE_ACCESS_TOKEN` by default) and never prints it. `build_metadata` caps the title at 100 characters, rejects `<` and `>`, accepts only `public`, `unlisted` or `private`, and allows `publish_at` only with `private`.

### Operator gate

Package building and upload are separate. `media release` is local and contacts no platform. `media upload` never asserts publication: browser and Android results carry `publication: "not_asserted"` and `handoff_required`, and the YouTube API returns only upload receipt.

- **Spotify.** A distributor relationship is the ingest. The operator signs it, hands over the package, and the distributor controls platform delivery. There is no Spotify upload input to automate, so browser and Android stop with `operator_required`.
- **YouTube.** The operator supplies an OAuth token with upload scope, sets privacy explicitly (an omitted `privacyStatus` defaults to public), and watches processing and release.
- **YouTube Music.** No self-serve audio upload exists. The catalog is delivered by label and distributor partners through Studio Content Manager and the DDEX feed, so a wrapped MP4 must not be described as a YouTube Music release.
- **Rights and source quality.** The reference sources are 32 kHz mono lossy files; a 44.1 kHz/24-bit target is an upsample, not recovered detail. Rights, ISRC/UPC metadata and the distributor's technical acceptance remain operator decisions.

Example invocations (dry runs; nothing is published):

```sh
# local distributor package, no network
media release --source /home/vgpnk/Music/ost --platform spotify \
  --artist NAME --background auto --out out/ost-spotify --json

# wrapped video set from the same folder, originals included
media release --source /home/vgpnk/Music/ost --platform youtube --recursive \
  --artist NAME --background auto --out out/ost-youtube --json

# upload dry run; the token comes from YOUTUBE_ACCESS_TOKEN and is never printed
media upload api --platform youtube --file "out/ost-youtube/video/01 - Title.mp4" --kind auto
```

### Evidence and sources

| Claim | Label |
| --- | --- |
| Folder shape (21 MP3 + 21 OGG), 32 kHz mono, no title tags | `environment_observed` (ffprobe, 2026-12-12) |
| FFmpeg 24-bit WAV header `0xFFFE`; 16-bit `0x0001` | `environment_observed` (FFmpeg n9.0.2) |
| Spotify distributor-only delivery, audio and cover requirements | `documented` |
| YouTube audio-only upload prohibition; YouTube Music partner/DDEX delivery | `documented` |
| Distributor-role deliverable defaults to FLAC (`audio/NN - Title.flac`) | contract v1 decision, 2026-12-12; reason: Spotify's FLAC preference (`documented`) and the FFmpeg header check (`environment_observed`) |
| Local release path, profile validation, plan/render decisions, YouTube client, `--kind` gate | contract v1; not run for this page |
| Distributor acceptance, YouTube publication, YouTube Music release | `operator_required`; none attempted |

Sources (`documented`, accessed 2026-12-12):

- Spotify, "Getting music on Spotify" — distributors handle distribution; preferred distributors are listed at <https://artists.spotify.com/providers>: <https://support.spotify.com/us/artists/article/getting-music-on-spotify>
- Spotify, "Audio file formats for Spotify" — FLAC preferred, WAV accepted with the `0x0001` PCM requirement, 44.1 kHz or higher, 24-bit native, stereo: <https://support.spotify.com/us/artists/article/audio-file-formats>
- Spotify, "Cover art requirements" — 1:1, 640–10000 px, PNG/JPG/TIFF lossless: <https://support.spotify.com/us/artists/article/cover-art-requirements>
- YouTube Help, "Supported YouTube file formats" — audio files cannot be uploaded to create a YouTube video: <https://support.google.com/youtube/troubleshooter/2888402>
- YouTube Help, "Video and audio formatting specifications" — label and distributor partners, Studio Content Manager, DDEX feed 3.6+ / ERN: <https://support.google.com/youtube/answer/4603579>

## Deliverable components by platform

| Component | YouTube | Vimeo | TikTok | X | Pornhub |
| --- | --- | --- | --- | --- | --- |
| Containers | mp4 mov mpeg mpg mpegps avi wmv flv 3gp webm | mp4 mov | mp4 mov webm (API) | mp4 mov webm mpegts | avi wmv mp4 mpg mov |
| Max size / duration | 256 GiB / 12 h | 300 GB / 24 h | API 4 GB / 10 min (`creator_info` governs); web 10 GB / 30 min | depends on the poster's Premium tier | 10 GB conservative (newer page: 50 GB); min 11 MB |
| Default frame (editorial) | landscape | landscape | portrait | portrait | landscape |
| Title limit | 100 | 128 | 2200 (caption) | 280 weighted | 65 conservative (newer page: 100) |
| Cover | `thumbnails.set` JPEG/PNG ≤50 MB | picture resource or frame time | frame timestamp only (`video_cover_timestamp_ms`) | no API field found | custom 640x360 or auto pick |
| Captions | `captions.insert` (needs `youtube.force-ssl`) | WebVTT text track | no API field | SRT via `/2/media/subtitles` | no creator upload |
| Chapters | description timestamps starting `00:00` | chapters resource, ≤80 (not live-tested) | none | none | action tags (automatic) |
| Audience / rights | `selfDeclaredMadeForKids`, `containsSyntheticMedia`, paid placement (no default) | content rating, license | commercial disclosure, AIGC flag, music confirmation | — | verified creator, performer ID + release |
| Synthetic-media disclosure | `status.containsSyntheticMedia=true` (API); Studio "AI use" | web only: "Includes AI-generated content that appears real" | `post_info.is_aigc=true` (Direct Post); app toggle for inbox | `made_with_ai=true` per post | upload-form self-declaration (web) |
| Generated cover target | 3840x2160 jpg/png ≤50 MiB | 1920x1080 jpg/png | 1080x1920 jpg (web/app only) | 1080x1920 jpg/png ≤5 MB (`preview_image` untested) | 640x360, must be a frame of the video or set |
| Generated clip target | 1920x1080 16:9 | 1920x1080 16:9 | 1080x1920 9:16, ≤600 s | 1080x1920 9:16 | 1920x1080 16:9 |
| Privacy at upload | `privacyStatus` (omitted ⇒ public) | `privacy.view` | `privacy_level` from `creator_info` (unaudited: `SELF_ONLY`) | post audience settings | Public / Unlisted / Private |
| Official upload API | yes (resumable) | yes (tus) | yes, audit-gated; inbox draft is the honest route | yes (chunked v2) | **none** |

This table is video deliverables. An audio release uses the `music` block and the [music release path](#music-release-path); it has no video stream unless the profile wraps it.

Details, conflicts and sources are on each [platform page](platforms/).

## Component → tool

FFmpeg/ffprobe n9.0.2 is the baseline; companions are listed only where the catalog found a capability FFmpeg lacks.

| Component | Baseline (FFmpeg) | Companion with a distinct capability | Catalog verdict |
| --- | --- | --- | --- |
| Remux, trim, scale, pad/crop, encode | `media render` (`-c copy`, libx264, scale+pad/crop) | — | adopt |
| Hardware throughput | `h264_nvenc`, `h264_vaapi` (both encoded on this host) | — | optional (inside FFmpeg) |
| AV1 film grain | `libsvtav1`, `librav1e` | `rav1e` CLI: `--film-grain-table`, `--photon-noise` | optional |
| Loudness | `ebur128`, `loudnorm` (`media loudness`) | — | adopt |
| Quality measurement | `libvmaf` filter | `ab-av1` CRF search by target VMAF | adopt / optional |
| Burned-in subtitles | `subtitles`/`ass` (libass) | — | adopt |
| Speech to text | none in this build (`whisper` filter not compiled) | `whisper-cli` (model file still needed) | optional |
| Subtitle formats, image-sub OCR | `mov_text`, `subrip`, `webvtt` | Subtitle Edit `seconv`: 380+ formats, PGS/VobSub OCR | optional (not installed) |
| Poster / cover stills | frame grab | ImageMagick (HEIC in, ICC, wrapped captions); libvips `smartcrop attention` | optional |
| Container metadata in place | rewrite only | exiftool (MP4 tags, still privacy); `mkvpropedit` (MKV) | optional |
| Timeline / project interchange | filter graphs | MLT `melt` (serialisable projects); OpenTimelineIO (EDL/FCP/AAF with plugins) | optional |
| MP4 box surgery / audit | — | Bento4, MP4Box | optional |
| Adaptive streaming, DRM | single-key CENC only | Shaka Packager, gpac | optional (no upload target needs it) |
| Generated cover background | — (no generator) | AMR native image task, `media generate image`; FFmpeg scale+crop to the cover target | adopt (`empirically_tested`) |
| Generated clip | — (no generator) | AMR native video task, `media generate video`; then `media render` | adopt protocol; completion `operator_required` (HTTP 429 `tier_limit_exceeded`) |
| Cover typography | `drawtext`: no wrapping, no CJK fallback, no fit-to-box | headless Chromium, `media compose cover` (HTML template, DPR 1, offline) | adopt (`empirically_tested`) |
| Synthetic-media disclosure | — | `media metadata --generated` declares it; `media upload … --metadata-file --ack-disclosure` gates `--execute` | adopt; the platform control stays an operator step |
| Audio identity and release metadata | ffprobe `format.tags`; `music.read_tags`, `title_from_filename`, `slugify`, `isrc_valid`, `upc_valid` | — | adopt (contract v1) |
| Audio deliverable and still-cover wrap | `flac`/`wav` muxers, `flac`/`pcm_s24le`, `loudnorm`, `-loop 1` + libx264 + AAC | — | adopt (contract v1; the real OST build is the verification stage) |

Rejected for this contract, with reasons in [TOOLING.md](TOOLING.md): MoviePy, LosslessCut, WhisperKit, bs1770gain, SoX, aeneas (deferred), MoneyPrinterTurbo and opengame packages as a runtime, and OpenDesign `/export/image` ([GENERATION.md](GENERATION.md#substrate-verdicts)).

## Transport by platform

| Platform | Official API | Kimi WebBridge | agent-browser | Android (Andypip/ADB) |
| --- | --- | --- | --- | --- |
| YouTube | `media upload api --platform youtube` (resumable `videos.insert` through `clients.youtube`, token-gated; no live API upload) | **live upload done** 2026-12-09, Unlisted ([record](../evidence/youtube-upload-2026-12-09.json)) | not tried | YouTube 20.10.41 on the emulator does not accept a shared video |
| Vimeo | `media upload api --platform vimeo` (tus), tested against a local fake server only | one file input found on the upload page | one file input found on the upload page | app not installed |
| TikTok | documented `curl` flow; Direct Post unaudited = `SELF_ONLY` | not tried | not tried | app not installed; share handoff only, no post ID |
| X | documented `curl` flow; official CLI `xurl` (not installed) | not tried | not tried | app not installed |
| Pornhub | none | not tried | not tried | not applicable |
| Spotify (music package) | none — distributor and label ingestion only (`unavailable`) | `operator_required` (no ingest input exists) | `operator_required` (no ingest input exists) | `operator_required` (no ingest input exists) |

"Found" means the page was read and the control located without attaching or posting. The only live upload so far is the YouTube video one; no music package or audio asset has been uploaded or delivered. Full commands and stop conditions: [FALLBACKS.md](FALLBACKS.md).
