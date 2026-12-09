# Topology

How a source file becomes a per-platform deliverable, which tool shapes each component, and which transport carries it. Facts come from [`platforms/*.json`](../platforms/), [`catalog/tools.json`](../catalog/tools.json) and the platform pages; this page connects them. Accessed 2026-12-09.

## Pipeline

```mermaid
flowchart LR
    SRC[source media] --> PROBE[media probe<br/>ffprobe]
    PROBE --> PLAN[media plan<br/>profile + editorial choices]
    PLAN -->|passthrough / remux| RENDER[media render<br/>FFmpeg]
    PLAN -->|transcode| RENDER
    RENDER --> VERIFY[media verify<br/>ffprobe vs profile]
    VERIFY --> META[media metadata<br/>titles, tags, chapters]
    COMP[component tools<br/>poster, captions, loudness] --> META
    META --> API{official API usable?}
    API -->|yes| UPAPI[media upload api]
    API -->|no| WB[media upload webbridge]
    WB -->|blocked| AB[media upload agent-browser]
    AB -->|Android-only surface| AND[media upload android]
    UPAPI --> EV[platform-side evidence<br/>Transferred / Processed / Public]
    WB --> EV
    AB --> EV
    AND --> EV
```

Every arrow after `verify` stops at the first human gate: login, 2FA, CAPTCHA, rights or audience declaration, publish confirmation. Fallbacks are a decision order, not automatic retries.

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
| Privacy at upload | `privacyStatus` (omitted ⇒ public) | `privacy.view` | `privacy_level` from `creator_info` (unaudited: `SELF_ONLY`) | post audience settings | Public / Unlisted / Private |
| Official upload API | yes (resumable) | yes (tus) | yes, audit-gated; inbox draft is the honest route | yes (chunked v2) | **none** |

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

Rejected for this contract, with reasons in [TOOLING.md](TOOLING.md): MoviePy, LosslessCut, WhisperKit, bs1770gain, SoX, aeneas (deferred), and MoneyPrinterTurbo as a runtime.

## Transport by platform

| Platform | Official API | Kimi WebBridge | agent-browser | Android (Andypip/ADB) |
| --- | --- | --- | --- | --- |
| YouTube | documented resumable `curl` flow (not implemented in this CLI) | **live upload done** 2026-12-09, Unlisted ([record](../evidence/youtube-upload-2026-12-09.json)) | not tried | YouTube 20.10.41 on the emulator does not accept a shared video |
| Vimeo | `media upload api --platform vimeo` (tus), tested against a local fake server only | one file input found on the upload page | one file input found on the upload page | app not installed |
| TikTok | documented `curl` flow; Direct Post unaudited = `SELF_ONLY` | not tried | not tried | app not installed; share handoff only, no post ID |
| X | documented `curl` flow; official CLI `xurl` (not installed) | not tried | not tried | app not installed |
| Pornhub | none | not tried | not tried | not applicable |

"Found" means the page was read and the control located without attaching or posting. The only live upload so far is the YouTube one. Full commands and stop conditions: [FALLBACKS.md](FALLBACKS.md).
