# MediaReconLead: eight-scout media recon handoff

Delegation was allowed, so I sent exactly **eight `scout` tasks in one batch**. I didn't name a provider or model anywhere. Routing came from `~/.omp/agent/config.yml:136`, which sets `scout: "@m_flash"` with `m_flash: amr/deepseek-v4.1-flash:max`. **Three scouts (S2, S5, S8) were moved to a fallback model** by the runtime: `commandcode/deepseek/deepseek-v4.1-flash:max` with `fallback=true`. I didn't pick that.

Nothing used MCP. The scouts wrote nothing to the repo, posted nothing, submitted no forms and installed nothing. Their scratch files are in `/fast/scratch/mediarecon/`; I deleted my own scratch folder. Evidence was collected on 2026-12-09.

## The eight scouts
Full findings, in Chinese, can be read at `agent://<id>`.

| ID | Domain | Model actually used |
|---|---|---|
| MediaReconLead.S1MoneyPrinterFFmpeg | MoneyPrinterTurbo prior art, plus where FFmpeg, libav and GStreamer fit | amr (as routed) |
| MediaReconLead.S2EncodePackage | Encoding and packaging alternatives | commandcode fallback |
| MediaReconLead.S3EditInterchange | Programmatic editing and project interchange | amr |
| MediaReconLead.S4SubsTtsQc | Subtitles, speech-to-text, alignment, TTS, loudness, posters, QC | amr |
| MediaReconLead.S5YouTubeAPI | YouTube Data API v3 | commandcode fallback |
| MediaReconLead.S6VimeoPornhub | Vimeo and Pornhub | amr |
| MediaReconLead.S7TikTokX | TikTok Content Posting API and X API v2 | amr |
| MediaReconLead.S8BrowserAdbHost | Kimi WebBridge, agent-browser, ADB, host readiness | commandcode fallback |

## Synthesis

**1. MoneyPrinterTurbo (MIT, v1.3.12).** Tier: documented, from source at commit `b70e72c`.
- **Worth copying (contract only):**
  - Six stages, each runnable on its own with `--stop-at`.
  - stdout carries one JSON line; exit codes are 0 for success, 1 for a failed task, 2 for bad arguments.
  - `--batch-file` accepts JSON or JSONL.
  - Outputs go to `tasks/<id>/` and are published atomically with `os.replace`.
  - Colour is tagged BT.709 explicitly with `scale=out_color_matrix=bt709…,setparams=…`.
  - Encoder probing with a fallback to `libx264`.
- **Not worth copying:**
  - MoviePy compositing, which encodes everything three times.
  - Subtitles drawn with PIL instead of libass.
  - No `loudnorm` loudness normalisation.
  - Posting goes through a third-party SaaS (Upload-Post), not the official YouTube API.
- **What to use instead:** one `ffmpeg -filter_complex` pass using `concat`, `overlay`, `subtitles`/`ass`, `scale`+`crop`/`pad` for 9:16, and two-pass `loudnorm`.
- **Tested here:** `loudnorm` JSON output and `ffprobe` JSON output both worked on FFmpeg n9.0.2, which is built with libass and HarfBuzz.
- **GStreamer:** its strength is live, low-latency pipelines. `gst-launch` is officially "a debugging tool" only. `ges-launch-1.0` is not installed.

**2. Encoding and packaging.**
- **Tested working:**
  - NVENC h264, hevc and av1 on the RTX 5070.
  - VAAPI h264 and hevc on the AMD 610M; av1 on VAAPI fails with exit code 218.
  - The `libvmaf` filter.
- **QSV:** unavailable, because this machine has no Intel GPU.
- **Add:**
  - `mkvtoolnix-cli` (`mkvpropedit`): edits a file's headers in place without rewriting it, which FFmpeg can't do. Tier: documented; not installed.
  - `ab-av1` (optional): searches for the CRF that hits a target VMAF score.
- **Optional:** `vspipe` (VapourSynth R80, already installed), only if we need frame-level filter scripts.
- **Leave out:**
  - Standalone x264, x265 and SVT-AV1 CLIs, because FFmpeg passes their parameters through.
  - Shaka Packager, Bento4 and GPAC. Their real niche is DRM: FFmpeg has no PSSH or cbcs support (checked with grep). A YouTube-focused pipeline doesn't need that.
- **Limit:** a non-Qualified GeForce card allows at most 8 NVENC sessions at once.

**3. Editing and interchange.**
- **MLT `melt` 7.42:** the only real candidate. Tested here: it rendered an MLT XML project headless, keyframes included. Its niche is a project file that can be serialised and re-rendered.
- **OpenTimelineIO 0.18.1:** installed, but it only has its three native adapters. Converting to FCPXML failed. It is useful only if OpenTimelineIO-Plugins is installed.
- **Remotion:** the only tool that renders DOM/CSS animation. The deciding issue is its licence: free only for individuals or companies of up to 3 people; otherwise a paid company licence.
- **Leave out:** GES, MoviePy, and LosslessCut (a GUI with no headless mode).

**4. Subtitles, speech, loudness and QC.**
- **Minimum set:**
  - `ffmpeg`/`ffprobe`.
  - `whisper-cli` 1.9.5, installed but with **no ggml model present**.
  - `ffsubsync`.
  - Piper (`python3 -m piper_tts`; the old `rhasspy/piper` repo is archived).
  - ImageMagick `magick`, for `montage` and `compare`.
- **Not needed:**
  - SoX, `ffmpeg-normalize`.
  - qcli and MediaInfo, which add only report formats such as EBUCore.
- **Problems:** aeneas has stalled; upstream Coqui is dead; WhisperX speaker separation needs a Hugging Face token. **None of the speech-to-text or TTS tools was run end to end.**

**5. YouTube.** Tier: documented. I re-fetched the four most surprising claims myself and they match the live pages.
- **The 2020 rule forcing unverified projects to upload as private was reversed on 2026-11-02.** An audit is now needed only to raise quota.
- `thumbnails.set` now accepts up to **50 MiB** (2 MiB for Movies category videos).
- `videos.insert` costs **1 unit from a separate Video Uploads bucket**, capped at 100 per day and 100 per minute.
- Other costs: `thumbnails.set` 50 units, `captions.insert` 400, `videos.update` 50.
- Scopes: `captions.insert` needs `youtube.force-ssl` or `youtubepartner`.
- `videos.update` **clears description, tags, `embeddable` and `license` if they are omitted**, so read the full resource, modify it, then write it back.
- `publishAt` requires the video to be private.
- Chapters: the first must be 00:00, at least 3, each at least 10 seconds.
- Shorts: up to 180 seconds, square or taller. **The API has no Shorts flag.**
- Resumable uploads: a session URI from the `Location` header, 308 with `Range` to resume, 404 means start over.
- Description limit is 5,000 *characters*, not bytes.

**6. Vimeo and Pornhub.**
- **Vimeo:**
  - Upload by tus: `POST /me/videos` with `upload.approach=tus`, then `PATCH upload_link` with `Tus-Resumable: 1.0.0` and `Upload-Offset`, then `HEAD` to check progress.
  - Needs scopes `upload` and `edit`.
  - **Upload access is off by default.** Paid plans are approved automatically; free accounts get a manual review of up to 5 business days.
  - Limits: 300 GB and 24 hours per file.
  - Poll `transcode.status`.
  - Captions must be WebVTT.
  - **Chapters can't be uploaded through the API.**
  - Contradictions in the docs: POST returns 200 vs 201; webhooks don't exist vs are listed.
- **Pornhub: there is no official upload API.** Tier: unavailable. `developer.pornhub.com` doesn't resolve and `api.pornhub.com` returns "Not Found".
  - The only public official surface is read-only: `/webmasters/search`, `/categories` and `/tags` (JSON, observed working here), plus the embed database ZIP and RSS feeds.
  - Uploading is web UI only.
  - The tool can at most prepare the files and metadata; a person has to publish.

**7. TikTok and X.** Tier: documented.
- **TikTok:**
  - Call `creator_info/query` before every post.
  - Direct post uses `video/init` with scope `video.publish`. The inbox route uses `inbox/video/init` with scope `video.upload`.
  - Chunks must be 5–64 MB, the last up to 128 MB, at most 1,000, uploaded in order.
  - `PUT` with `Content-Range`; 206 means more to send, 201 means done.
  - The upload URL is valid for 1 hour.
  - Poll `status/fetch`, limited to 30 per minute.
  - **Unaudited apps can only post SELF_ONLY, to at most 5 users per 24 hours, and the accounts must be private.**
  - The UX guidelines forbid a default privacy setting.
  - **The guidelines say explicitly that "a utility tool to help upload contents to the account(s) you or your team manages" is not acceptable. That is a direct compliance risk for our tool's positioning.**
- **X:**
  - Uploading uses the v2 `initialize` → `append` → `finalize` → STATUS endpoints. v1.1 chunked upload was shut down on 2025-06-09.
  - Chunks up to 8 MB.
  - Scope `media` replaces `media.write`; also `tweet.write` and `offline.access`.
  - The 140-second limit is for **direct messages**. Posted videos can be 20 minutes, or longer with Premium.
  - Open conflicts: 512 MB vs 8 GB, and a 1280×1024 maximum that conflicts with vertical video.
  - Pay-per-use pricing; the price of write requests is unknown.

**8. Host readiness.** Tier: environment-observed.
- **Kimi WebBridge:** daemon v2.0.36 on `127.0.0.1:10086`. `GET /status` returns 200 with the extension connected. There is no `/health` endpoint.
- **agent-browser:** 0.38.2 installed through fnm; the latest is 0.45.0. Chrome for Testing hasn't been downloaded, so use `--executable-path /usr/bin/chromium` (155).
- **ADB:** 37.0.0; `emulator-5590` is online (Android 16, 540×960).
- **Also installed:** the Android CLI and scrcpy 5.0.1.
- **No CDP debugging port is open.**
- **"Andypip" doesn't exist.** Tier: unavailable; PyPI and npm return 404 and GitHub shows nothing relevant.
- **Correction:** S8 said TikTok and YouTube have "no official publish API". That is wrong; S5 and S7 contradict it.

## Gaps
- **No upload or post was tested on any platform**, since no credentials were used. Every posting claim is at most documented.
- Not installed or not run: GES, MoviePy, Remotion, LosslessCut, Shaka, Bento4, MKVToolNix, ab-av1, Piper, ffsubsync, and the whisper models.
- Unresolved contradictions in vendor docs: X size and duration limits, Vimeo 200 vs 201 and webhooks, YouTube `captions.insert` 20 MiB vs 100 MB.
- Unknown:
  - How long YouTube and Vimeo resumable upload sessions stay valid.
  - TikTok's overall app quota.
  - X's write pricing.
  - Platform loudness targets.
  - How Vimeo's API tiers map onto its 2026 plan names.
