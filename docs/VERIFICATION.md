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

### Status on the reference host (release re-runs, 2026-12-21)

The counts in the dated sections of this page are what ran on that date. For the current number of tests run `uv run --with pytest pytest --collect-only -q`.

| Check | Result | Label |
| --- | --- | --- |
| Whole suite `uv run --with pytest pytest -q` | 669 passed, 2 skipped (real-sample tests need `MEDIA_SAMPLE`), 323 subtests passed, 67.5 s on a loaded host | `empirically_tested` |
| `media release --platform spotify --background auto` on a 0.8 s tone, then the same command with `--overwrite` | exit 0 both times; every file has the same sha256 | `empirically_tested` |
| The same command without `--overwrite` | exit 2; every file has the same sha256 | `empirically_tested` |

## Generation stage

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

## Music releases

A music release is a different deliverable class: audio files, a square cover and one metadata row per
track. None of the targets below accepts an audio file as a music deliverable on its own.

| Target | Delivery path | Source | Label |
| --- | --- | --- | --- |
| Spotify | Distributor package: WAV/FLAC audio, 3000x3000 cover, metadata CSV | Spotify's help: distributors handle distribution, and `artists.spotify.com/providers` lists them | `documented` ([source](https://support.spotify.com/us/artists/article/getting-music-on-spotify), accessed 2026-12-12) |
| YouTube | Audio wrapped in a still-cover MP4 and uploaded as a video | "Audio files, like MP3, WAV, or PCM files, can't be uploaded to create a YouTube video." | `documented` ([source](https://support.google.com/youtube/troubleshooter/2888402), accessed 2026-12-12) |
| YouTube Music | None from this CLI | Audio-file delivery uses the label/distributor DDEX ERN feed in Studio Content Manager, ERN 3.6+ | `documented` ([source](https://support.google.com/youtube/answer/4603579), accessed 2026-12-12); `unavailable` here |

The `music` block in `platforms/<id>.json` carries that decision: `role: distributor` (spotify) emits
audio only, `role: wrap_video` (youtube) emits an MP4 whose video stream is the cover, `role:
unsupported` refuses music deliverables. A profile without the block keeps the video-only behavior
described above. `media release` builds packages; it creates no artist profile, distributor account
or publication. Machine-readable copy: [`platforms/spotify.json`](../platforms/spotify.json) and
[`platforms/youtube.json`](../platforms/youtube.json).

**No music release has been uploaded, transferred to a distributor, processed or published. The only
live uploads in this document remain the two 2026-12-09 YouTube video uploads under [Live
uploads](#live-uploads).** No `YOUTUBE_ACCESS_TOKEN` was present in the verification environment
(`environment_observed`), so the API transfer path is untested even as a dry run.

### Source material

Read-only inventory of `/home/vgpnk/Music/ost` on the reference host, 2026-12-12. The inventory is
`environment_observed`; no pipeline result is implied.

| Fact | Value |
| --- | --- |
| Direct-child audio files | 21 MP3 |
| `original-ogg/` | 21 Ogg Vorbis originals |
| MP3 stream | MPEG audio, 32 kHz, mono, 6.6 s–43.6 s |
| Ogg stream | Vorbis, 32 kHz, mono, the same 21 durations |
| Total programme | 500.9 s (8m21s) across 21 tracks |
| Tags | `format.tags` holds only `encoder: Lavf63.1.102` for MP3 and is empty for Ogg: no title, artist, album, track number or date |
| Size | 11 MB |

Every title therefore comes from `music.title_from_filename`: suffix stripped, `_` → space, space
runs collapsed, apostrophe kept on its word (`Chill_Ol'_Fan.mp3` → `Chill Ol' Fan`; `Mad hatter's
March.mp3` unchanged). No re-casing. `music.read_tags` still wins when a tag exists.

A 32 kHz mono MP3 or Ogg is neither an accepted container/codec nor 44.1 kHz/24-bit, so every track
plans as `audio_transcode`, never `audio_passthrough` (`documented` by the profile; the decision is
`pending` a run of the command below).

### Evidence tiers for music

The tiers are cumulative, and only packaging is reachable from this repository. "Green" at one tier
says nothing about the next.

| Tier | What must be observed | Music proof | Reachable here |
| --- | --- | --- | --- |
| packaged | Local deliverables and a manifest exist and pass ffprobe checks | `release.json` with every track `ok: true`, `release.csv`, `SHA256SUMS`, `media verify` per file, cover exactly 3000x3000 | yes, pending the run |
| transferred | A distributor or platform accepted the bytes | Spotify: a distributor batch/release ID in the operator's portal; nothing here performs it. YouTube: `clients.youtube.upload` returned `video_id` with `upload_status: uploaded` | no, `operator_required` |
| processed | The platform finished ingest/transcode | YouTube: `poll_status` reports `status.uploadStatus: processed` and `processingDetails.processingStatus: succeeded`. Spotify: the distributor reports delivery and the release appears in Spotify for Artists | no |
| public | An anonymous viewer can play it | Spotify release page resolves logged out; YouTube watch page plays and the video ID appears in the channel RSS feed | no |

A distributor "submitted" screen, a 200 from `videos.insert`, an open upload dialog or an attached
file proves **transferred** at most. None of them proves processed or public; those need a platform
read-back and stay `operator_required` here.

### Unit coverage

The music lanes add stdlib-only unit coverage for the `music` helpers, the audio and wrap plan
decisions, render argv, package layout and per-track failure continuation, plus the YouTube client
over an injected `connect` fake (no network, no token). Profile validation for the block extends
`tests/test_platforms.py`. On 2026-12-17 the integrated tree ran `593 passed, 2 skipped, 323 subtests
passed`; the audio-verify, YouTube disclosure-gate, timeline and edit cases are included.

### Commands the parent will run

Markers used here: `documented` is a platform fact with an official source; `pending` means the
command is specified by the frozen music contract but has not been executed; `not run` means nothing
will execute it in this pass. `media` is the CLI prefix used across this page (`PYTHONPATH=src python
-m trndsttr_media` in a checkout). Outputs go under `/fast/scratch`, never `/tmp`. `release`, `plan`,
`verify` and `render` are local: FFmpeg, ffprobe and Chromium only. The network paths in this section
are `upload` and the YouTube client.

`--background auto` synthesizes one deterministic 1920x1920 PNG from FFmpeg's `gradients` source,
with no network and no model; the host FFmpeg provides it (`environment_observed`:
`ffmpeg -f lavfi -i gradients=s=1920x1920 -frames:v 1 -f null -` exits 0).

A per-track failure leaves no partial deliverable, is recorded as `ok: false` with an error, and makes
`media release` exit 1 after the remaining tracks; invalid arguments exit 2. Packaging never contacts
a platform.

#### Spotify package

```sh
OUT=/fast/scratch/music-adapt/release
media release --source /home/vgpnk/Music/ost --platform spotify \
  --background auto --out "$OUT/spotify" --json
```

`pending`. Expected: exit 0; `audio/01 - Azurra.wav` through `audio/21 - <Title>.wav`, PCM
`pcm_s24le` at 44.1 kHz; one composed cover per track at the profile's `generation.targets.cover`
(3000x3000 for spotify); `release.json` (`kind: media-release`, `schema_version: 1`, 21 tracks,
every `ok: true`), `release.csv` with 21 data rows, and `SHA256SUMS`.

`--artist` is omitted because the OST carries no artist credit, so the CSV's `artist` column stays
empty; supplying one is the operator's metadata decision, not a value the tool may invent. ISRC and
UPC are distributor- or operator-assigned and no flag supplies them, so those cells stay empty in
this run.

```sh
jq '{kind, schema_version, tracks: (.tracks|length), failed: [.tracks[]|select(.ok|not)]}' \
  "$OUT/spotify/release.json"
head -2 "$OUT/spotify/release.csv"
(cd "$OUT/spotify" && sha256sum -c SHA256SUMS)
```

`pending`. Expected: 21 tracks and no failures; header
`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre` plus a `01 - Azurra.wav` row;
every checksum `OK`.

#### YouTube wrap

```sh
media release --source /home/vgpnk/Music/ost --platform youtube \
  --background auto --out "$OUT/youtube" --json
```

`pending`. Expected: exit 0; `video/NN - <Title>.mp4` ×21 with H.264 `yuv420p` in the square frame
named by the profile's `wrap.frame`, AAC at 48 kHz, `-shortest`, `+faststart`, the cover as the video
stream and metadata taken from the audio input. No audio-only file is produced.

`--recursive` adds `original-ogg/` and doubles the count to 42, the same programme twice with
index-prefixed names. It exercises the flag; it is not a shippable release. `pending`.

```sh
media release --source /home/vgpnk/Music/ost --platform spotify --recursive \
  --background auto --out "$OUT/spotify-recursive" --json
```

#### Plan, compose and verify

```sh
media plan /home/vgpnk/Music/ost/Azurra.mp3 --platform spotify --json
media plan /home/vgpnk/Music/ost/Azurra.mp3 --platform youtube --json
```

`pending`. Expected: spotify `kind: "audio"`, `action: "audio_transcode"`, target dimensions from
`music.cover`, no video requirement; youtube `kind: "wrap"`, `action: "transcode"`, reason
`audio-only input wrapped on a still cover image`, expected H.264 + AAC.

```sh
ffmpeg -v error -f lavfi -i "gradients=s=1920x1920" -frames:v 1 -y "$OUT/auto-background.png"
media compose cover --background "$OUT/auto-background.png" --title Azurra \
  --platform spotify --out "$OUT/cover-azurra.jpg" --json
```

`pending`. Expected: a 3000x3000 JPEG. Chromium is present at `/usr/bin/chromium`
(`environment_observed`); this page has no 3000x3000 compose result yet.

```sh
for f in "$OUT"/spotify/audio/*.wav; do media verify "$f" --platform spotify --json; done
for f in "$OUT"/youtube/video/*.mp4; do media verify "$f" --platform youtube --json; done
find "$OUT/spotify" -type f \( -name '*.jpg' -o -name '*.png' \) \
  -exec ffprobe -v error -show_entries stream=width,height -of csv=p=0 {} +
```

`pending`. Expected: every deliverable `ok: true`; an audio deliverable reports an `audio_stream`
check and no `video_stream` check; wrapped MP4s report H.264, `yuv420p`, AAC and the square
dimensions; the cover probe prints only `3000,3000` lines.

#### Single-track render

```sh
COVER=$(find "$OUT/spotify" -name '*.jpg' | head -1)
media render /home/vgpnk/Music/ost/Azurra.mp3 --platform youtube \
  --cover "$COVER" --out "$OUT/azurra.mp4" --json
media render /home/vgpnk/Music/ost/Azurra.mp3 --platform spotify \
  --normalize --out "$OUT/azurra.wav" --json
```

`pending`. Expected: a square H.264/AAC MP4 whose manifest carries `decisions.kind: "wrap"` and
`cover {name, width, height, sha256}`; and a 44.1 kHz/24-bit WAV with
`-af loudnorm=I=-14:TP=-1:LRA=11` and `normalize {lufs: -14, true_peak: -1}` in its manifest.
`--cover` is the same flag the audio guard prints as a hint; `--normalize` is optional and applies
the profile's loudness target, not a platform mandate.

#### Upload dry runs

```sh
media upload api --platform youtube --kind video \
  --file "$OUT/youtube/video/01 - Azurra.mp4" --title Azurra --json
media upload api --platform spotify --kind audio \
  --file "$OUT/spotify/audio/01 - Azurra.wav" --json
```

`pending`. Expected: the YouTube row is a dry run that reports `token_env_present` for
`YOUTUBE_ACCESS_TOKEN` and sends nothing; `--execute --yes` with a token would call `videos.insert`
(`part=snippet,status`, `categoryId` 10) and still assert no publication. The Spotify row exits 3
`unavailable` with the distributor help link, because audio ingestion is distributor/label-only.

```sh
media upload webbridge inspect --platform spotify --kind audio --json
media upload android share --platform spotify --kind audio \
  --file /home/vgpnk/Music/ost/Azurra.mp3 --json
```

`pending`. Expected: exit 3 `operator_required`; the only Spotify entry URL is
`https://artists.spotify.com/providers` (a distributor directory with no ingest input), and the
message points to `media release` for packaging.

```sh
media upload webbridge attach --platform youtube --kind audio \
  --file /home/vgpnk/Music/ost/Azurra.mp3 --json
```

`pending`. Expected: exit 2 `invalid_arguments` with the hint
`media render SONG --platform youtube --cover ART --out OUT.mp4`; nothing is attached, because the
surface accepts only video. `--kind auto` probes the file and infers `audio` when no non-cover video
stream exists, so the same guard fires without the explicit flag.

#### What the integrated run must record

| Check | Expected | Status |
| --- | --- | --- |
| Source inventory above | 21 MP3 + 21 Ogg, no title tags | observed 2026-12-12 (`environment_observed`) |
| `media release --platform spotify` | exit 0, 21 FLAC + 21 covers + `release.json`/`release.csv`/`SHA256SUMS` | observed: 21/21 ok, exit 0, 21 FLAC 24-bit/44.1 kHz/mono, 21 covers 3000x3000 |
| `media release --platform youtube` | exit 0, 21 landscape MP4 | observed: 21/21 ok, exit 0, 21 MP4 H.264 1920x1080 + AAC 48 kHz mono |
| `media release --recursive` | 42 tracks | not run (avoid duplicating the originals) |
| `media plan` audio/wrap | `audio_transcode`; `transcode` with the wrap reason | observed through the release run and manifests |
| `media verify` loops | every file `ok: true`, audio checks for FLAC | observed on a FLAC deliverable (`ok: true`, `audio_stream`, no `video_stream`) |
| Cover probe | every cover `3000,3000` | observed: 21 mjpeg 3000x3000 |
| `sha256sum -c` | every line OK | observed for both packages |
| Upload dry runs | the codes above, no bytes sent | observed: `unavailable`, `selector_required`, `operator_required` |
| Distributor transfer, processing, public release | none | not run |
| YouTube `videos.insert` with a real token | none | not run (`YOUTUBE_ACCESS_TOKEN` unset) |

### Status on the reference host (music release, 2026-12-12)

The 21-track folder `/home/vgpnk/Music/ost` was packaged twice with the merged tree:

- `media release --source /home/vgpnk/Music/ost --platform spotify --out /home/vgpnk/Music/ost-release/spotify --artist "Bluff Harbour" --background auto` → exit 0, 21/21 tracks ok. Deliverables: 21 FLAC (24-bit, 44100 Hz, mono, durations 6.6–43.6 s), 21 JPEG covers at 3000x3000, `release.json`, `release.csv`, `SHA256SUMS`; `sha256sum -c` OK; `media verify` on track 01 returns `ok: true` with the audio-only check set.
- `media release … --platform youtube --out …/youtube --normalize` → exit 0, 21/21 tracks ok. Deliverables: 21 MP4 (H.264 `yuv420p` 1920x1080, AAC 48 kHz mono), durations preserved, `release.json`, `release.csv`, `SHA256SUMS`; `sha256sum -c` OK. Track 01 measured -15.7 LUFS / -0.9 dBTP after `--normalize` requested -14 / -1; the filter is single-pass, so the target is approximate.
- Follow-up live WebBridge run: Vimeo 21/21 and X 21/21 public with exact manifest metadata under anonymous parent verification; TikTok 21/21 public, with 20/21 exact captions (track 16 retains a duplicated filename prefix). YouTube 0/21: both lanes observed `Daily upload limit reached` and a disabled Publish button. Spotify Creators 0/21 remains public: automated review removed all episodes because primarily-music content is not podcast content. No distributor/music-catalog delivery, appeal, verification bypass or deletion occurred. Full evidence: `evidence/ost-upload-2026-12-12.json`.

## Lunar timeline/edit verification (2026-12-17)

The merged `media timeline`/`media edit` stack was exercised end to end on a 563→910 s (347 s) trim of a 1060.347 s 1080x1920 portrait source, producing a local 5-platform package; slice L8 re-verified the artifacts read-only. Full record: [`evidence/lunar-spellcast-2026-12-17.json`](../evidence/lunar-spellcast-2026-12-17.json).

| Check | Result | Label |
| --- | --- | --- |
| Worktree full suite (main venv, Python 3.15.0) `TMPDIR=work/lunar-p .venv/bin/python -m pytest -q` | 593 passed, 2 skipped, 323 subtests passed, 22.00 s, exit 0 | `empirically_tested` |
| `media timeline` rerun from the raw script | exit 0; output byte-identical and JSON-equal to the stored `lunar-timeline.json` (7 cues, 2 markers, 7 chapters 00:00..05:43, trim 563→910 s) | `empirically_tested` |
| `media probe` + `media verify --platform <p>` | exit 0, `ok: true`, 0 failed checks for youtube, vimeo, tiktok, x, pornhub and the x 720x1280 fallback; all h264 `yuv420p` + AAC 48 kHz stereo, 347.0 s | `empirically_tested` |
| `sha256sum -c SHA256SUMS` and manifest cross-check | 50/50 OK; manifest.json, per-video edit manifests, cover sidecars and source sha256 match actual bytes | `empirically_tested` |
| Cover targets and provenance | 5/5 covers match profile `generation.targets.cover` dimensions/format/bytes; sidecars `synthetic: true` and sha match for youtube/vimeo/tiktok/x; Pornhub 640x360 thumb has no sidecar and matches the final frame at output t=250 s (SSIM 0.9861) | `empirically_tested` |
| Metadata | 5/5 valid JSON; titles/descriptions/tags within profile limits; 7 chapters each; `synthetic_media` field/value/surface match the profile for youtube/vimeo/tiktok/x and is `null` for pornhub | `empirically_tested` |
| Upload dry-runs | 15 reports: 11 `dry_run` + 4 `unavailable`; every report `dry_run: true`, `executed: false`; 0 live uploads or publications | `empirically_tested` |
| Audio / SFX / loudness | 11 local-synthesis WAVs (PCM s16le 48 kHz stereo) aligned with 7 cues, 2 markers and the end overlay; all 6 loudness reports and an independent tiktok rerun: -22.9 LUFS, LRA 22.4 LU, true peak -1.8 dBFS | `empirically_tested` |
| Captions / VFX frames | final portrait + landscape frames at every cue/marker/end and clean tails; 5 frames visually reviewed; captions/overlays readable inside the landscape crop; 7 flash-peak frames differ (SSIM 0.43–0.67 vs cue holds, luma +2..+19) | `empirically_tested` |
| Image generation | 2 paid `gpt-image-2.6-flare` calls via `media generate image` (tiktok 1080x1920 JPG 183,836 B task `mit_zvbcpargqp9tcy09iomqrh5d`; youtube 3840x2160 PNG 10,324,509 B task `mit_xyf7apnq9bvksslijk512d1x`), 4 locally composed covers, 1 final-frame Pornhub thumb; sidecar, target and pixel checks ok | `empirically_tested` |
| Recursive SI | colour 134.54→21.94 µs/colour (6.13×, 83.69%) and decode 3.1474→1.0664 µs/report (2.95×, 66.12%), 2 iterations each; guard/audit/scope clean; eval image 5/5 with paid passes preserved and identical results JSONL sha256 | `empirically_tested` |
| rosebutton parsing | color 43 registry / 37 parseable, font 70 rows, PNG 10 frames, palette 1870 samples 0 failures, agent tools 8/8, bridge health/clock/dictionary 200 + unauthenticated 401; independent `scripts/lunar_palette.mjs` run on an extracted final cue frame: 187 samples, 0 failures | `empirically_tested` |
| SFX / VFX reports | SFX 25/25 checks; VFX 9/9 segments (20 frames) safe-rect/clean-tail/landscape ok, 3 CLI integration runs × 14 checks ok | `empirically_tested` |
| CLI checks | `node --check scripts/lunar_palette.mjs`, `media timeline --help`, `media edit --help` exit 0 | `empirically_tested` |

Limits recorded for this run: the end-sentinel caption key `1510` starts at 347.0 s and is skipped by the strict trim (realized by the lunar-sigil overlay at 345.4–347.0 s and `mark-1510-end` SFX); no human listening or aesthetic review; no live upload, platform transcode, playback or publication; the X 1080x1920 file (716,025,555 B) exceeds the common 512 MB default post limit so a 720x1280 fallback (315,201,712 B) is also provided; the Pornhub thumbnail is a frame from the final video with no generation sidecar and Pornhub metadata `synthetic_media` is `null`; `reports/image-gen.json` retains the earlier composed Pornhub cover entry (41,469 B) superseded by the final 39,758 B frame-derived thumb; youtube/vimeo/pornhub landscape outputs are byte-identical because their profiles share one plan; parent-session `opdomp_image` returned HTTP 404 `image_task_not_found` and `opdomp_audio` SFX returned HTTP 402 `insufficient_balance` (no asset produced); the recursive-SI results are host-local microbenchmarks, not a universal claim.

### Live publish + direct-URL verification (2026-12-17)

Follow-up wave after the local package: 5 publish lanes (`lunar-publish-<platform>`) and 5 verification lanes (`lunar-verify-<platform>`), each one m_flash lead driving one Kimi WebBridge tab/session per platform, then opening the direct published URL and checking unauthenticated anonymous reachability with curl. Up to 2 nested astra-high workers were allowed per lead for blockers: Pornhub verification used 2, all other lanes 0; fixes applied: 0. Full record: [`evidence/lunar-publish-2026-12-17.json`](../evidence/lunar-publish-2026-12-17.json).

| Platform | Public URL | Disclosure readback | Anonymous HTTP status | Result |
| --- | --- | --- | --- | --- |
| YouTube | https://www.youtube.com/watch?v=Pd6ME7fgB1I | Studio AI use Yes persisted after reload; public `AI` badge + "How this was made / Made with AI / Sounds or visuals were altered or fully generated" | oEmbed/watch/mobile/embed/RSS/thumbnail 200, short URL 303 | `verified_public` (Public, 347 s, 9 chapters, 20 tags) |
| Vimeo | https://vimeo.com/1256037858 | "Includes AI-generated content" + Audio + Visuals checked; PATCH `metadata.ai_content {audio:true, visual:true}`; public "Includes AI" badge | oEmbed/page/thumbnail 200 (`player.vimeo` 401 bot protection) | `verified_public` (Public, 1920x1080, 347 s) |
| TikTok | https://www.tiktok.com/@joaov6868/video/7720113335831694598 | Studio AI toggle ON; public `ShowAIGC=true` / `aigcLabelType="1"`; visible "Creator labeled as AI-generated" | direct page/oEmbed/cover 200 (`playAddr` 403 CDN protection) | `verified_public` (Everyone, 113-char caption exact, 720x1280, 347 s) |
| X | https://x.com/veigapunk/status/2133406922275700815 | Content disclosure Made with AI checked; public "Made with AI" chip; anonymous HTML `has_ai_generated_media=true` / `UserDeclared` / `trainedAlgorithmicMedia` | status `?s=20`/oEmbed/syndication/CDN 200 | `verified_public` (Everyone, 720x1280 fallback, 347 s; auto poster) |
| Pornhub | none | not observed (no upload form) | `/upload` 301 → `/login` 200 | `operator_required` — age/legal modal untouched + `.disabledUploads` Model Program/Content Partner Program gate, 0 file inputs; deliverable ready |

Limits: X published the 720x1280 fallback (the 1080x1920 file is 716 MB > common 512 MB default) with no separate cover control; Vimeo content rating unset; TikTok public transcode is 720x1280; client-rendered AI badges were verified in logged-in DOM plus embedded public state; Pornhub eligibility requires operator action.

## Not verified

- Playback and long-term availability of the public Vimeo, TikTok and X OST posts; Pornhub has no live upload.
- Live upload, processing or publication of the 2026-12-17 lunar deliverables: YouTube, Vimeo, TikTok and X live public publication and direct-URL reachability were verified (X via its 720x1280 fallback), while Pornhub remains `operator_required` at its upload gate; platform-side long-term acceptance is not claimed.
- Any upload of a generated asset, and any AMR video generation outside the Go-Pro unlimited caps.
- Any platform's long-term acceptance of a rendered file; only the live OST outcomes listed above were observed.
- Rendering of the reference sample by the `media` CLI (pending the integrated run).
- Caption burn-in beyond the 2026-12-17 `media edit` frame inspection (no OCR or human review); the SRT fixture is checked only for validity and no caption option exists outside `media edit`.
- Any Spotify music release: the Creators podcast episodes were removed by policy and no distributor
  transfer was run.
- Any public wrapped-audio track on YouTube: the daily-upload gate prevented publication; no DDEX /
  YouTube Music delivery was run.
- Any distributor's acceptance of the generated CSV, FLACs or cover; the 3000x3000 cover was built
  and probed locally, which is not platform acceptance.
