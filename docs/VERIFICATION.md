# Verification

This page lists what has been checked on the reference host, how to repeat each check, and what has not been checked. Labels follow [POSTURE.md](POSTURE.md). Structured records: [`evidence/host.json`](../evidence/host.json) (host tools and the reference sample) and [`evidence/fixtures.json`](../evidence/fixtures.json) (synthetic fixture manifest).

**The only live uploads are the two YouTube uploads under [Live uploads](#live-uploads).** Nothing else below establishes that a platform accepts a file.

## Scratch location

Tests and the fixture generator never write to the host `/tmp` on their own. pytest's `tmp_path` follows `TMPDIR`, so point it at a scratch directory:

```sh
export TMPDIR=/fast/scratch/<assignment>/tmp   # any writable scratch directory
mkdir -p "$TMPDIR"
```

## Synthetic fixtures

`tests/fixtures/generate.py` is a stdlib-only script that drives the host FFmpeg. The fixtures come only from FFmpeg's `lavfi` test sources; no recorded media is used or published.

```sh
python tests/fixtures/generate.py --out "$TMPDIR/fixtures" [--rgb24] [--overwrite]
```

| File | Content |
| --- | --- |
| `fixture-landscape.mp4` | `testsrc2=size=160x90:rate=30:duration=1` H.264 yuv420p + `sine` 1000 Hz AAC-LC 48 kHz stereo, 1.0 s |
| `fixture-captions.srt` | Two SubRip cues, 0–0.5 s and 0.5–1.0 s |
| `fixture-rgb24.mov` (`--rgb24`) | `testsrc` 64x36 PNG rgb24, no audio; a source that has to be transcoded, not stream-copied |
| `fixtures.json` | FFmpeg version line, exact argv, sha256, byte size and ffprobe facts per file; basenames only |

`--out` is required and has no default. An existing target is refused unless `--overwrite` is given. A target that is a symlink or not a regular file is always refused. Each file is written to a hidden `.partial` sibling and then renamed into place.

Output is bit-exact for a given FFmpeg/libx264 build (`+bitexact`, `-threads 1`, `-map_metadata -1`). Two runs on the reference host produced identical sha256 values for every file. Hashes in `evidence/fixtures.json` describe that build; tests compare each run against its own manifest and never against the committed hashes.

Generation takes about 0.2 s on the reference host.

## Integration tests

`tests/test_integration.py` runs the CLI as a subprocess; it never imports the package.

- Command prefix: `MEDIA_CLI` (shell-split), e.g. `MEDIA_CLI=media`. If unset, the prefix is `<current python> -m trndsttr_media`, so the package must be installed or on `PYTHONPATH`.
- Before the first CLI assertion, the tests require `<prefix> --help` to exit 0. A missing or broken CLI makes the CLI tests **fail**; it never skips them and never lets a "must exit nonzero" test pass vacuously.
- Fixture self-checks (manifest hashes, stream facts, refusal to overwrite) do not depend on the CLI.

| Test | Asserts |
| --- | --- |
| `test_probe_json` | `probe --json` reports h264 160x90 and aac with a 1.0 s duration. The output is expected to keep ffprobe's `streams[]`/`format` shape. |
| `test_plan_is_local_only` | `plan --clip 0.25:0.5 --json` succeeds, echoes the clip, and emits no remote-result keys (`video_id`, `uploaded`, `published`, …) |
| `test_plan_rejects_invalid` | Nonzero exit for clip `-1:0.5`, `0:0`, `0.25`, fit `squash`, frame `diagonal` |
| `test_plan_rejects_unknown_platform` | Nonzero exit for an unknown platform ID |
| `test_render_manifest_and_overwrite` | `render` creates the nested output directory; stdout and `OUT.manifest.json` have `kind: media-render`, `schema_version: 1`, argv as a list, input/output sha256 that match the files, `decisions.{frame,fit,clip}`, `evidence: empirically_tested`; output keeps the one AAC track and adds none; a second render without `--overwrite` fails and leaves the file unchanged |
| `test_render_portrait_contain` | `--frame portrait --fit contain` produces 1080x1920 in under 30 s; `verify --platform youtube` exits 0 |
| `test_render_clip_duration` | `--clip 0.25:0.5` produces 0.5 s ±0.1 s |
| `test_render_rgb24_is_transcoded` | An rgb24 PNG source is not stream-copied and comes out as h264 yuv420p |
| `test_loudness_json` | `loudness --json` returns JSON with an integrated-loudness field |
| `test_sample_youtube_remux` | Opt-in (see below). A compatible 1920x1080 h264 yuv420p source is stream-copied (`-c:v copy` or equivalent in the manifest argv) in under 60 s; dimensions, audio track count and duration (±0.2 s) are preserved |
| `test_sample_portrait_clip` | Opt-in. `--frame portrait --fit contain --clip 0:2` gives 1080x1920 at 2.0 s ±0.2 s |

Run everything except the opt-in sample checks:

```sh
PYTHONPATH=src uv run --with pytest --no-project pytest tests/test_integration.py
```

Run the real-sample checks against a local file (nothing is uploaded; the source is only read):

```sh
MEDIA_SAMPLE=/path/to/HM5EiroYW1MYwYj9.mp4 \
  uv run --with pytest pytest tests/test_integration.py -k sample
```

Run tests with the project installed (`uv run --with pytest pytest`, no `--no-project`): the integration tests start the CLI as a subprocess, so `PYTHONPATH` in pytest alone does not reach it.

### Status on the reference host (integrated tree, 2026-12-09)

| Check | Result | Label |
| --- | --- | --- |
| Whole suite `uv run --with pytest pytest -q` | 146 passed, 2 skipped (real-sample tests need `MEDIA_SAMPLE`), 215 subtests passed, 4.9 s | `empirically_tested` |
| Real-sample tests `MEDIA_SAMPLE=… -k sample` | 2 passed | `empirically_tested` |
| Fixture generation, two runs, sha256 identical | passed | `empirically_tested` |

### Status on the reference host (generation stage merged, 2026-12-11)

| Check | Result | Label |
| --- | --- | --- |
| Whole suite `PYTHONPATH=src uv run --with pytest --no-project pytest -q` | 278 passed, 2 skipped (real-sample tests need `MEDIA_SAMPLE`), 255 subtests passed, 9.7 s | `empirically_tested` |
| Catalog `python3 -m unittest tests/test_catalog.py` | 16 tests OK (41 catalog entries) | `empirically_tested` |

## Generation stage

Collected tests per file (280 total): `test_media.py` 75, `test_upload.py` 66, `test_cli.py` 42, `test_generate.py` 30, `test_integration.py` 19, `test_platforms.py` 18, `test_catalog.py` 16, `test_compose.py` 14.

- `tests/test_generate.py` sends every HTTP request to a loopback `ThreadingHTTPServer` that plays both the AMR router and the signed asset host (`AMR_BASE_URL` points at it). It covers model filtering, HTTP failure → code mapping, missing key, poll timeout, failed tasks, cover normalization, the key never reaching storage URLs, references and seed in the sidecar, video poll/download/redirect, unsupported durations refused before any request, no overwrite, and no partial output. No test calls the real AMR.
- `tests/test_compose.py` runs the title wrapper and the template escaping without a browser; the render tests are marked `skipif` when no Chromium is on `PATH` (Chromium 155 was present here, so they ran).
- The disclosure gate is covered in `tests/test_upload.py`, `tests/test_media.py` and `tests/test_cli.py` with offline fakes.

### Live AMR evidence (2026-12-11)

Records: [`evidence/generation-2026-12-11.json`](../evidence/generation-2026-12-11.json) (22:22–22:49 probes) and [`evidence/generation-unlimited-2026-12-11.json`](../evidence/generation-unlimited-2026-12-11.json) (23:31–23:35 Go-Pro unlimited runs); raw recon in [`research/opendesign/evidence/`](../research/opendesign/evidence/); appendix [live-unlimited-2026-12-11.md](../research/opendesign/live-unlimited-2026-12-11.md). The key came from the `AMR_API_KEY` environment variable and is not in any record.

| UTC | Request | Result | Label |
| --- | --- | --- | --- |
| 22:22:43 | `GET /v1/models` | 200; 67 models, 17 with image/video output | `environment_observed` |
| 22:23:49 | `GET /api/v1/media/models?expand=schema` | 200; 22 entries, 10 image and 5 video generation | `environment_observed` |
| 22:24:36 | `gpt-image-2.6-flare` image, 1:1 1K (native probe) | 202, task `mit_j7bivgakxkmiouig6lp3ifua` succeeded; 1024x1024 PNG, 782,132 bytes | `empirically_tested` |
| 22:24:53 | `doubao-seedance-2-5-flash-261115` video, 4 s 480p | 429 `tier_limit_exceeded`; no task, no video | `empirically_tested` + `operator_required` |
| 22:25:09 | `magi-2` video, 4 s 1080p | 429 `tier_limit_exceeded`; no task, no video | `empirically_tested` + `operator_required` |
| 22:27:10 | Reference upload of the PNG above | create 201, signed PUT 200, commit 200 `ready` | `empirically_tested` |
| 22:38:12 | `media generate image --model nano-banana-2-lite --platform youtube` | task `mit_nu35ujgjkwbrs6qm9ll9lg4z`; 3840x2160 JPEG after FFmpeg scale+crop, 159,171 bytes | `empirically_tested` |
| 22:49:08 | `media compose cover --template title-band --platform youtube` over that image | 3840x2160 JPEG, 259,987 bytes, `synthetic: true` inherited | `empirically_tested` |
| 22:49:10 | `media compose cover --template lower-third --platform tiktok` | 1080x1920 JPEG, 84,083 bytes | `empirically_tested` |
| 23:31:25 | `media generate image`, `nano-banana-3`, no platform | task `mit_pxidj1n9vvveihomhif1vazc`; 1024x1024 PNG, 1,752,387 bytes | `empirically_tested` |
| 23:31:25 | `media generate image`, `seedream-5.5`, no platform | task `mit_k8hciwdcwh7rswtl1b2t9d4k`; 1024x1024 PNG, 1,629,116 bytes | `empirically_tested` |
| 23:31:25 | `media generate image`, `seedream-5.0-flash`, no platform and no size | task `mit_lk8a2xyicnrx7i2hjdg06382`; 2048x2048 JPEG, 734,515 bytes (native default 2K) | `empirically_tested` |
| 23:31:25 | `media generate video`, `magi-2`, YouTube target, 5 s 1080p | task `880211909294085`; 1920x1080, 25 fps, 5.2 s, H.264+AAC, 3,907,932 bytes | `empirically_tested` |
| 23:31:25 | `media generate video`, `happywan`, YouTube target, 5 s 480p | task `d672e1c7-7a6b-40f3-87d0-b01cf5ee76e3`; 854x480, 24 fps, 5.04 s, H.264+AAC, 2,283,739 bytes | `empirically_tested` |
| 23:34:33 | YouTube path over those assets: `compose cover`, `plan`, `render`, `verify`, `metadata` | `yt-cover-composed.jpg` 3840x2160, 299,896 bytes, `synthetic: true` inherited; `plan` passthrough; `yt-magi-2.mp4` 3,907,576 bytes, 11/11 manifest checks ok, `verify` passed; `yt-metadata.json` `status.containsSyntheticMedia=true`, 2 assets, 3/3 checks ok | `empirically_tested` |
| 23:35:08 | `media generate image`, `seedream-5.0-flash`, `--platform tiktok` (1K 9:16) | task `mit_yrsjy0jx2btx0qwip7jwbej7`; 1080x1920 JPEG after FFmpeg scale+crop, 107,582 bytes | `empirically_tested` |

Six image generations and two video generations completed. Native `seedream-5.0` was not run at 1K; native audio and 3D models (`elevenlabs-v3`, `elevenlabs-music-v2`, `elevenlabs-sound-v3`, `tripo-3.0`) have no unlimited badge and were not run. No generated asset was uploaded.

### Sample deliverables (default editorial choices)

`media plan` against each profile, then `media render` and `media verify` where a deliverable file is produced. Record: [`evidence/sample-deliverables.json`](../evidence/sample-deliverables.json).

| Platform | Plan | Output | Bytes | Render | `verify` |
| --- | --- | --- | --- | --- | --- |
| YouTube | passthrough (remux, faststart) | 1920x1080 h264/aac | 123,985,667 | <2 s | pass, all checks evaluated |
| Vimeo | passthrough | source as-is | 123,967,673 | none | plan only |
| Pornhub | passthrough | source as-is | 123,967,673 | none | plan only; codec and duration checks skipped (undocumented) |
| TikTok | transcode to portrait 1080x1920, `fit=contain` | h264 yuv420p/aac | 89,297,164 | 15.8 s | pass; audio codec skipped (undocumented) |
| TikTok (API, landscape) | source already accepted | 1920x1080 | 123,967,673 | none | pass |
| X | transcode to portrait 1080x1920, `fit=contain` | h264 yuv420p/aac | 89,297,164 | 15.9 s | pass; size and duration skipped (depend on the poster's Premium tier) |

Loudness after the portrait transcode: −15.7 LUFS integrated, 5.9 LU range, −1.4 dBTP (source −15.6 / 5.9 / −1.5). Measurement only; no platform loudness target is asserted.

Portrait `contain` keeps the whole 16:9 frame with black bars; it was checked by eye on a frame at 30 s. `--fit cover` fills the frame by center-cropping instead. Which one to ship is an editorial decision, not a platform requirement.

### Live uploads

A successful upload means the platform-side Processed and Public tiers in each platform doc, not a local render, an HTTP 200, an opened upload page or an attached file. Observed reachability without posting is recorded in [`FALLBACKS.md`](FALLBACKS.md).

| Date | Platform | Surface | Result | Record |
| --- | --- | --- | --- | --- |
| 2026-12-09 | YouTube | Kimi WebBridge, Studio upload dialog | Public (switched from Unlisted), in the channel RSS feed: https://youtu.be/RBD5lHL7S9M | [`evidence/youtube-upload-2026-12-09.json`](../evidence/youtube-upload-2026-12-09.json) |
| 2026-12-09 | YouTube | Kimi WebBridge, Studio upload dialog | Public (switched from Unlisted), listed on the channel page and RSS feed: https://youtu.be/dwbhFFT08D8 | [`evidence/youtube-upload-2026-12-09b.json`](../evidence/youtube-upload-2026-12-09b.json) |

Studio notes from that run: the upload dialog did not appear in the WebBridge ARIA snapshot (use `evaluate` or a screenshot to confirm it), and `@name` in the title or description becomes a YouTube channel mention, so credit external creators without the `@`.

Vimeo, Pornhub, TikTok and X: no live upload yet.

## Reference sample

Local file, referenced by basename only and not stored in the repository: `HM5EiroYW1MYwYj9.mp4`, sha256 `f252989549bc930f36e0d713c0e407f8dccc040eeeea1ebd0ec39768dd764493`, 123,967,673 bytes.

| Fact | Value | Source |
| --- | --- | --- |
| Container duration | 141.568 s | ffprobe |
| Overall bit rate | 7,005,406 bit/s (about 7.0 Mbit/s) | ffprobe `format.bit_rate` |
| Video | H.264 High, 1920x1080, yuv420p, 30/1 fps | ffprobe |
| Audio | AAC-LC, 48 kHz, stereo | ffprobe |
| Integrated loudness | −15.6 LUFS | FFmpeg `ebur128=peak=true` |
| Loudness range | 5.9 LU | same |
| True peak | −1.5 dBFS | same |

The parent and the verification writer measured these independently with the commands listed in `evidence/host.json` and got the same values (`empirically_tested` for the measurement only). The loudness numbers are measurements; no platform loudness target is implied.

## Host tools

Versions were read from the tools; presence only, unless stated. Details are in `evidence/host.json`.

| Tool | Observed | Label |
| --- | --- | --- |
| FFmpeg / ffprobe | n9.0.2; libx264, libx264rgb, aac, png encoders | `environment_observed` |
| agent-browser | 0.38.2 (`--version`) | `environment_observed` |
| Kimi WebBridge | 2.0.36; daemon started and extension connected (parent) | `environment_observed` |
| MLT `melt` | 7.42.0 | `environment_observed` |
| OpenTimelineIO `otioconvert`/`otiotool` | help output only | `environment_observed` |
| `whisper-cli` | help output only | `environment_observed` |
| adb | one emulator in state `device` | `environment_observed` |
| Andypip | v20.10.41, 540x960; no platform apps installed (parent) | `environment_observed` |

## Browser and Android probes (parent observations)

- **WebBridge:** the parent opened YouTube Studio through the WebBridge HTTP CLI. One click toward the upload control left the accessibility tree unchanged. No upload dialog or file selector was observed, and nothing was uploaded. No other platform was opened through WebBridge.
- **agent-browser:** version only. No platform flow was driven.
- **Android:** a Share (`ACTION_SEND`) intent naming a nonexistent file was dispatched as a demonstration. Getting through the activity resolver does not show delivery. No file was transferred, and no receiving app was shown to read the URI. Android documents that content URIs need a read-permission grant; that grant was not verified. No Pornhub app was installed on the emulator.
- All automation used direct CLIs and HTTP endpoints (WebBridge HTTP, `agent-browser` shell, `adb`). No MCP server was involved.

## Not verified

- Any upload, publication, processing status or playback on Vimeo, Pornhub, TikTok or X.
- Any upload of a generated asset, and any AMR video generation outside the Go-Pro unlimited caps.
- Any platform's acceptance of a rendered file.
- Rendering of the reference sample by the `media` CLI (pending the integrated run).
- Caption burn-in. The SRT fixture is checked only for validity; the CLI v1 contract has no caption option.
