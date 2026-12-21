# Tooling

FFmpeg n9.0.2 and ffprobe are the baseline. A companion tool is listed only for a capability this FFmpeg build lacks, and it does not replace FFmpeg's general-purpose features. The machine-readable record is [`catalog/tools.json`](../catalog/tools.json). Evidence labels are defined in [`POSTURE.md`](POSTURE.md). Sources were accessed on 2026-12-09; generation-stage entries on 2026-12-11; music-stage entries on 2026-12-12.

The `adopt` and `optional` verdicts describe fit with this repository. `optional` means "use when the niche applies"; it is not a dependency. `defer` means a real niche whose deciding input could not be obtained here, such as a missing binary or a licence question that only the operator can answer. `reject` means FFmpeg or another adopted tool already covers the need, or the tool does not fit structurally (GUI-only, wrong platform, wrapper only).

## Adoption table

| Tool | Verdict | Unique niche relative to FFmpeg | Strongest evidence |
| --- | --- | --- | --- |
| FFmpeg / ffprobe n9.0.2 | adopt | Baseline: transcode, filter, mux, libass burn-in, EBU R128 measurement | empirically tested |
| lavfi sources | adopt | Deterministic fixtures with no binary media in git | empirically tested |
| libx264 (x264 0.165) | adopt | Default H.264 encoder, used through FFmpeg | empirically tested |
| libvmaf filter | adopt | Full-reference comparison of a specific pair. It is a measurement, not a quality badge | empirically tested |
| AMR native media API | adopt | Image/video generation (native async tasks, per-model schema); FFmpeg has no generator | empirically tested (image); video `operator_required` |
| Chromium 155 headless | adopt | Cover typography: wrapping, CJK fallback, fit-to-box; drawtext has none of the three | empirically tested |
| zscale | optional | zimg colorspace/transfer/HDR conversion | empirically tested |
| libplacebo | optional | Vulkan scaling, debanding, tone mapping | empirically tested |
| NVENC (h264/hevc/av1) | optional | Hardware throughput; quality parity with libx264 not measured | empirically tested |
| VAAPI h264 (AMD renderD129) | optional | Hardware encode on the iGPU; no CRF | empirically tested |
| SVT-AV1 | optional | AV1 through libsvtav1; no target requires AV1 | empirically tested |
| rav1e CLI | optional | `--film-grain-table` / `--photon-noise`, not exposed by librav1e | environment observed |
| x265 | optional | HEVC through libx265 | environment observed |
| MLT `melt` 7.42.0 | optional | Serializable multitrack MLT XML with keyframes, rendered headless | empirically tested |
| OpenTimelineIO 0.18.1 | optional | Cut-list interchange and handoff to an editor; FCP XML/AAF need plugins | empirically tested |
| GStreamer 1.28.8 | optional | Live pipelines, clocking/QoS, `dashsink`; `gst-launch` is a debugging tool | empirically tested |
| VapourSynth R80 | optional | Python frame-server script graph; no source plugin on this host | empirically tested |
| ExifTool 13.55 | optional | In-place XMP/QuickTime tag writes without a remux | empirically tested |
| ImageMagick 7.1.2 | optional | Poster typesetting, `montage` contact sheets, still compare | empirically tested |
| libvips 8.18.7 | optional | Attention smart-crop, `dzsave` tile pyramids | empirically tested |
| whisper.cpp `whisper-cli` 1.9.5 | optional | Local ASR to SRT/VTT/JSON; **model file absent** | environment observed + unavailable |
| MKVToolNix | optional | `mkvpropedit` in-place Matroska header edits | documented; not installed |
| Shaka Packager | optional | Multi-DRM (cbcs/cens), DASH+HLS, multi-audio renditions | documented; not installed |
| Bento4 | optional | `mp4dump` box tree, I-frame playlists; dual licence | documented; not installed |
| GPAC `gpac` | optional | Dual DASH/HLS CMAF from one run | documented; not installed |
| MP4Box | optional | ISOBMFF track edits, `-dash-ctx` resumable DASH | documented; not installed |
| ab-av1 | optional | VMAF-targeted CRF search loop | documented; not installed |
| MediaInfo | optional | EBUCore/PBCore/MediaTrace output | documented; not installed |
| Subtitle Edit `seconv` | optional | Subtitle OCR and format matrix | documented; not installed |
| OpenDesign daemon 0.27.4 | optional | Project workspace and task history when OpenDesign is already installed; `/export/image` rejected (501 headless) | environment observed |
| Vela CLI 0.1.8 | optional | Model list and gen/get behind a login; `UNLICENSED`, never bundled | environment observed |
| GES `ges-launch-1.0` | defer | Timeline editing on GStreamer; binary absent, so it cannot be compared with MLT | unavailable |
| Remotion | defer | CSS/React motion graphics; non-OSI licence eligibility is an operator input | documented |
| aeneas | defer | Text-to-audio forced alignment; last release 2017, build unverified | documented |
| SoX_ng | reject | Covered by lavfi, `astats`/`ebur128`, `silencedetect`, `aresample` (libsoxr) | empirically tested |
| bs1770gain | reject | Duplicates `ebur128`/`loudnorm` | not installed |
| MoviePy | reject | Library wrapper over FFmpeg; no CLI | documented |
| LosslessCut | reject | GUI remote control; same cuts from `-ss/-t -c copy` | documented |
| WhisperKit | reject | macOS/Apple Silicon only | documented |
| opengame packages | reject (runtime) | Static model registry, no client; Hyperframes is a second render contract | documented |
| MoneyPrinterTurbo | reject (runtime) | Prior art: reuse ideas, not code | documented |

## Notes on specific verdicts

- **Loudness.** `ebur128=peak=true` reports measured integrated loudness and true peak. No platform target is implied. `loudnorm` applies a target only when the operator chooses one. A platform profile's `music` block may publish that target as `music.loudness_lufs` / `music.true_peak_dbtp`; `--normalize` applies it, and it remains a packaging target, not a platform certification. The render path runs `loudnorm` once, so measure the written file with `media loudness` or `ebur128` instead of assuming the target was reached.
- **VMAF.** A score compares one output with one reference under one model. It does not certify upload quality and is not a platform requirement.
- **MLT vs. FFmpeg.** `melt` still encodes through libavformat. Its value is a project file that an editor can open and re-render, not better encoding.
- **OTIO.** It renders nothing. Only the built-in `otio_json`, `otioz` and `otiod` adapters are installed. Exporting `.fcpxml` fails with `NoKnownAdapterForExtensionError` until OpenTimelineIO-Plugins is installed at a matching version.
- **Shaka/Bento4/GPAC.** None of the five upload targets needs DRM or adaptive packaging. They are optional for self-hosted delivery, where FFmpeg's `cenc-aes-ctr`-only MP4 encryption and its lack of DRM signalling are the real gap.
- **Hardware encoders.** NVENC and VAAPI are FFmpeg encoders, not separate dependencies. On this host, VAAPI must target `renderD129` (AMD), because `renderD128` is the NVIDIA node and has no VA driver.
- **Whisper.** `whisper-cli` is installed, but no ggml model was found, so transcription is `unavailable` and has not been tested. Provision a model explicitly with `-m`; do not let a tool download one silently. Feed it 16 kHz mono PCM: `ffmpeg -i in.mp4 -vn -ar 16000 -ac 1 -c:a pcm_s16le in.wav`.
- **Generation stage.** AMR, Chromium, the OpenDesign daemon, Vela and opengame are judged in [GENERATION.md](GENERATION.md). Keys are needed only for `media generate`; `media compose` runs offline (Chromium host rules map every hostname to NOTFOUND).
- **Music stage.** Packaging a music release needs no AMR key and no network. Chromium is used only to compose a cover, and FFmpeg does the audio and the wrap. See [Music releases](#music-releases).

## Music releases

A music release is a second deliverable class: audio files, a square cover and release metadata. A platform opts in with the optional `music` block on its profile; a profile without that block keeps the existing video-only behavior. The code paths are [`media.py`](../src/trndsttr_media/media.py), `music.py`, `release.py` and [`clients/youtube.py`](../src/trndsttr_media/clients/youtube.py). Sources were accessed on 2026-12-12. Nothing in this section was executed as a music release by this writer: the command lines are the contracted interfaces and the checks they name, not observed results. Labels are therefore `documented` and `environment_observed` only; no music path is `empirically_tested` here.

No new runtime dependency is introduced. Every path is Python 3.11+ standard library plus the FFmpeg and Chromium already adopted above. `media release`, `media plan`, `media render`, `media verify`, `media loudness` and `media compose cover` make no network call and need no `AMR_API_KEY`: AMR is only `media generate`, and a release uses the operator's audio plus a local cover. The YouTube API path needs `YOUTUBE_ACCESS_TOKEN` in the environment; the token is never printed and never written to a manifest or to `release.json`.

### Platform roles

| Platform | `music.role` | `music.ingestion` | Package built here | Documented constraint |
| --- | --- | --- | --- | --- |
| Spotify | `distributor` | `distributor` | `audio/NN - Title.flac`, 3000x3000 JPEG/PNG cover, `release.csv` | **Distributor-only.** Spotify has no public audio upload API; distributors and labels ingest audio. FLAC is the default because FFmpeg writes 24-bit WAV as `WAVE_FORMAT_EXTENSIBLE`, which Spotify's WAV rule rejects. `documented`, [source](https://support.spotify.com/us/artists/article/getting-music-on-spotify), accessed 2026-12-12. |
| YouTube | `wrap_video` | `upload` | `video/NN - Title.mp4`: the audio track over a still cover | **Wrap required.** YouTube accepts video files, not audio files; an audio-only file is not a valid YouTube upload. `documented`, [source](https://support.google.com/youtube/troubleshooter/2888402), accessed 2026-12-12. YouTube Music's audio catalogue is DDEX/distributor-only: [source](https://support.google.com/youtube/answer/4603579). |

The repository's upload surfaces never turn either package into a claimed publication. Spotify audio has no ingest input to drive, so browser and Android surfaces stop at `operator_required` and the deliverable is the package from `media release`. The YouTube package may go through the documented `videos.insert` API, but processing stays asynchronous and publication stays operator-confirmed.

Rules enforced from the contract: `role: distributor` has `wrap: null` and audio-only deliverables; `role: wrap_video` has a `wrap` object whose `frame` names an existing `profiles` entry and whose `container` is in `accepted_containers`; `role: unsupported` sets `ingestion: "none"` and is refused. `cover.width` and `cover.height` are positive even integers and `cover.formats` is non-empty. A video input on a `distributor` profile is refused with `<id> accepts audio deliverables, not video`; a `role: unsupported` profile is refused with `<id> does not accept music deliverables`; an audio input on a profile without a `music` block keeps the existing `input has no video stream` error.

### FFmpeg components

All of these are in the adopted FFmpeg build; none is a separate dependency. The host checks in [Probe and verify commands](#probe-and-verify-commands) list them.

| Component | Kind | Music use | Evidence |
| --- | --- | --- | --- |
| `loudnorm` | audio filter | `-af loudnorm=I=<music.loudness_lufs>:TP=<music.true_peak_dbtp>:LRA=11` when `--normalize` is given | `environment_observed`: `loudnorm A->A` in `ffmpeg -filters`, 2026-12-12 |
| `gradients` | lavfi source | deterministic `--background auto` still (1920x1920 PNG) for cover composition; no network, no model | `environment_observed`: `.S gradients \|->V` |
| `scale`, `pad` | video filters | wrap: `scale=out_range=tv` plus the profile frame's contain/pad geometry | `environment_observed`: both listed |
| `libx264` | encoder | wrap video: `-c:v libx264 -pix_fmt yuv420p -color_range tv -crf 20 -preset medium` | `environment_observed`: encoder listed |
| `aac` | encoder | wrap audio: `-c:a aac -b:a 192k -ar 48000` | `environment_observed`: encoder listed |
| `pcm_s24le` | encoder | WAV deliverable when the track is transcoded | `environment_observed`: encoder listed |
| `flac` | encoder | FLAC deliverable | `environment_observed`: encoder listed |
| `wav`, `flac`, `mp4` | muxers | `wav`/`flac` for distributable audio, `mp4` for the wrap | `environment_observed`: all three listed |

`pcm_s16le` is accepted for the passthrough decision and is present in the same build; a `pcm_s16le` WAV whose codec, container, sample rate and bit depth all match the profile is copied rather than re-encoded. A transcode to WAV writes `pcm_s24le`; a transcode to FLAC writes `flac`.

### Files each command writes

| Command | Reads | Writes |
| --- | --- | --- |
| `media probe SONG --json` | the audio file | stdout only; no file |
| `media plan SONG --platform ID [--cover ART] --json` | the file and the profile | stdout only; no file |
| `media render SONG --platform ID --out OUT.wav\|OUT.flac\|OUT.mp4 [--cover ART] [--normalize]` | the file, the profile; the cover for a wrap | `OUT`, and `OUT.manifest.json` only on success. A failed verification leaves neither the deliverable nor a manifest. |
| `media verify OUT --platform ID --json` | `OUT` and the profile | stdout only; no file. An audio-only input on a `distributor` profile runs the audio-only check set (`audio_stream`, container, codec, size, duration); `media render` runs the same set before writing an audio manifest. |
| `media loudness OUT --json` | `OUT` | stdout only; no file |
| `media compose cover --background BG --title T --platform ID --out COVER.jpg` | `BG`, the template and headless Chromium | `COVER` plus `COVER.generation.json`; size is the profile's `generation.targets.cover`, 3000x3000 for Spotify |
| `media release --source DIR --platform ID --out DIR [--artist NAME] [--background PATH\|auto] [--cover-dir DIR] [--normalize] [--recursive] [--overwrite] [--json] [--ffmpeg PATH] [--ffprobe PATH]` | the audio tree, the profile, `--cover-dir` or Chromium | `audio/NN - Title.flac` (`distributor`; WAV only where the profile accepts it) or `video/NN - Title.mp4` (`wrap_video`), plus `covers/<slug>.jpg` (and `.generation.json` for a composed cover) on the distributor route, `release.json`, `release.csv` and `SHA256SUMS` in `DIR` |
| `media upload api\|webbridge\|agent-browser\|android … --kind audio` | the deliverable | stdout JSON only; no local file and no publication |

`media release` discovers direct-child audio files (`.mp3`, `.wav`, `.flac`, `.ogg`, `.m4a`) sorted by name; `--recursive` adds subdirectories such as `original-ogg/`. The title comes from the format tag when present, otherwise from the filename (suffix dropped, `_` and `-` to spaces, spaces collapsed, `Ol'_Fan` to `Ol' Fan`, no re-casing); the cover is `<cover-dir>/<slug>.jpg|png`, otherwise composed at the platform cover target from `--background`, and `--background auto` synthesises a deterministic 1920x1920 PNG through `lavfi gradients` with no network or model. `--normalize` inserts `loudnorm` on the audio deliverable or the wrapped AAC track. A distributor profile writes `audio/NN - Title.flac` (WAV only where the profile accepts it); a wrap profile writes `video/NN - Title.mp4` with the cover. `media render --out OUT.flac` produces the lossless audio variant through the same plan and verification path. `media plan --cover ART` probes the image and overrides the profile's `music.cover` dimensions as the target. On a `wrap_video` profile the frame still comes from `music.wrap.frame`, and `media render --cover ART` names the still image the wrap uses.

`release.json` is written with every package, with `kind: "media-release"`, `schema_version: 1`, `platform`, `artist`, `source`, `out`, `normalize`, `tracks[]` (`index`, `source`, `title`, `sha256`, `deliverable`, `ok`, and `error` on failure), `checks` and `evidence`. `release.csv` carries the columns `file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`. `SHA256SUMS` covers every other file in the package. One failed track is recorded and the run continues; no partial deliverable is kept for it, and the exit code is 1 when any track failed, 0 when all succeeded, 2 for invalid arguments. A re-run needs `--overwrite`, otherwise it exits 2 and changes nothing; an existing package is replaced only by a complete new one ([OST-RELEASE.md §11](OST-RELEASE.md#11-re-runs-overwrite-and-rollback)).

### Upload surfaces for audio

`--kind {auto,video,audio}` exists on `api`, `webbridge`, `agent-browser` and `android`. `auto` probes the file and infers `audio` when there is no video stream; an explicit `--kind` wins.

| Surface | Audio behaviour |
| --- | --- |
| `api --platform youtube --file OUT.mp4` (the wrap) | Token-gated resumable `videos.insert` through `clients/youtube.py` (stdlib `http.client`): POST the session, PUT 8 MiB chunks, resume on `308`. The token comes from `YOUTUBE_ACCESS_TOKEN` or `--token-env` and is never logged. Returns `video_id` and `upload_status`; `poll_status` reads `status`/`processingDetails`. `categoryId` defaults to `10` (Music); `snippet.title` is capped at 100 characters with no `<`/`>`, privacy is one of `public\|unlisted\|private`, and `publishAt` is only valid with `private`. 401/403 map to `auth_failed`/`quota_exceeded`; transport failures map to `unavailable`. |
| `api` on `youtube`, `vimeo`, `tiktok` or `x` with `--kind audio` | `invalid_arguments` with the hint `media render SONG --platform <id> --cover ART --out OUT.mp4`: those surfaces take video files. |
| `api --platform spotify` with `--kind audio` | `unavailable`: Spotify audio ingestion is distributor/label-only, with the support page as the upstream doc. |
| `webbridge`, `agent-browser`, `android` with `--kind audio` on Spotify | `operator_required`: no audio ingest input exists on the page or in the app. Build the package with `media release`. |
| `webbridge`, `agent-browser`, `android` on the wrap platforms | Unchanged video attach/share; the operator reviews and publishes. No surface claims publication. |

For the browser surfaces the Spotify entry URL is `https://artists.spotify.com/providers`, and `artists.spotify.com` is the only allowed host for it.

### Probe and verify commands

Host prerequisites, executed on this host on 2026-12-12 (`environment_observed`):

```sh
ffmpeg -hide_banner -version                    # ffmpeg version n9.0.2
ffmpeg -hide_banner -filters | rg 'loudnorm|gradients'
#  .. loudnorm          A->A       EBU R128 loudness normalization
#  .S gradients         |->V       Draw a gradients.
ffmpeg -hide_banner -encoders | rg 'libx264 | aac | flac |pcm_s24le |pcm_s16le '
ffmpeg -hide_banner -muxers | rg '^  E  (wav|flac|mp4) '
chromium --version                              # Chromium 155.0.8059.84 Arch Linux
```

The music commands below are the contracted command shapes; this writer did not run them, so each line states the check it is meant to satisfy (`documented`). None of them contacts a network.

```sh
SONG=path/to/song.mp3
COVER=path/to/cover.jpg
OUT=path/to/deliverable
MUSIC_DIR=~/Music/ost
RELEASE_DIR=path/to/release

# 1. What the source actually is: container, audio stream, no video stream.
media probe "$SONG" --json
ffprobe -v error -show_entries stream=codec_type,codec_name,sample_rate,channels \
  -of json "$SONG"

# 2. Plan is local and writes nothing. Spotify: kind "audio" and cover target 3000x3000.
media plan "$SONG" --platform spotify --json
# YouTube: kind "wrap", action "transcode", reason
# "audio-only input wrapped on a still cover image".
media plan "$SONG" --platform youtube --cover "$COVER" --json

# 3. Distributor render. A zero exit and the manifest are the audio-only check set
# (audio_stream/audio_codec/container); then measure and decode what was written.
media render "$SONG" --platform spotify --out "$OUT.flac" --normalize
test -f "$OUT.flac.manifest.json"
ffmpeg -hide_banner -nostats -i "$OUT.flac" -af ebur128=peak=true -f null -
media loudness "$OUT.flac" --json

# 4. Wrap render, then video verification plus a full decode.
media render "$SONG" --platform youtube --cover "$COVER" --out "$OUT.mp4"
media verify "$OUT.mp4" --platform youtube --json
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt \
  -of default=nw=1 "$OUT.mp4"
ffmpeg -v error -i "$OUT.mp4" -f null -

# 5. A release package and its own integrity record.
media release --source "$MUSIC_DIR" --platform spotify --out "$RELEASE_DIR" \
  --artist "Artist" --background auto --normalize
(cd "$RELEASE_DIR" && sha256sum -c SHA256SUMS)
```

Expected assertions:

| Check | Expected |
| --- | --- |
| `media probe` | One audio stream with codec, `sample_rate` and channels; no video stream; `format.container` names the source container. |
| `media plan --platform spotify` | `decisions.kind` is `audio`; action is `audio_passthrough` or `audio_transcode`; `decisions.target` is the profile cover size, 3000x3000 on Spotify. |
| `media plan --platform youtube --cover` | `decisions.kind` is `wrap`; action is `transcode`; `expected.video_codec` is `h264` and `expected.audio_codec` is `aac`. |
| `media render … --out OUT.flac` | Exit 0 and `OUT.flac.manifest.json` written; `decisions.kind` is `audio`; the checks include `audio_stream` and no `video_stream`; `audio_codec` is in the profile list; `normalize` is recorded when applied. |
| `media verify OUT.mp4 --platform youtube` | `ok: true`; h264, yuv420p, aac, `mp4` accepted. |
| `ffmpeg -v error -i OUT -f null -` | Exit 0: the whole file decodes, not just its header. |
| `media loudness OUT.flac` | Measured integrated loudness and true peak; compare with the profile target after `--normalize` rather than assuming it (the filter is single-pass). |
| `sha256sum -c SHA256SUMS` | Every deliverable in the release directory matches. |

The YouTube `videos.insert` API path is the only music API call that sends bytes off the host, and it is opt-in through `--execute --yes` with a token. Nothing above turns a `200`, a session URI or a `video_id` into a publication claim; `poll_status` reports processing, and the operator still confirms visibility.

## MoneyPrinterTurbo prior art

Sources: [`docs/video-projects.md`](https://github.com/harry0703/MoneyPrinterTurbo/blob/main/docs/video-projects.md), [`app/services/upload_post.py`](https://github.com/harry0703/MoneyPrinterTurbo/blob/main/app/services/upload_post.py) and [`requirements.txt`](https://github.com/harry0703/MoneyPrinterTurbo/blob/main/requirements.txt). The project is MIT licensed.

**Adopt as ideas:**
- a local JSON manifest;
- immutable revision snapshots;
- artifact reuse only when dependencies and SHA-256 both match;
- atomic file replacement;
- fail-closed handling of damaged snapshots;
- bounded per-command deadlines;
- a project CLI that "makes no API calls and does not publish videos".

**Do not adopt:**
- Publishing through the third-party Upload-Post service (`API_BASE = "https://api.upload-post.com"`). It adds a vendor, a key and remote state to the critical path.
- Its defaults: YouTube privacy `public`, and `containsSyntheticMedia` always sent as `true`.
- The MoviePy 2.2.1 compositor, which is redundant with FFmpeg filtergraphs.
- `edge_tts` 7.3.1 as default narration. [INFERENCE] It is an unofficial client of a Microsoft web service, so stability is not guaranteed.

## Reproduce the empirical checks

Run these in a disposable scratch directory. Every command and result below was observed on 2026-12-09. Earlier commands create the files that later commands use.

```sh
ffmpeg -hide_banner -y -f lavfi -i testsrc2=size=320x240:rate=24:duration=2 -f lavfi -i sine=frequency=1000:duration=2 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest src.mp4
printf '1\n00:00:00,200 --> 00:00:01,500\nHello catalog\n' > t.srt
ffmpeg -hide_banner -y -i src.mp4 -vf subtitles=t.srt -c:v libx264 -pix_fmt yuv420p -c:a copy sub.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 sub.mp4           # 2.000000
ffmpeg -hide_banner -nostats -i src.mp4 -af ebur128=peak=true -f null -       # I: -21.1 LUFS, Peak: -16.5 dBFS
ffmpeg -hide_banner -nostats -i sub.mp4 -i src.mp4 -lavfi libvmaf -f null -   # VMAF score: 96.171503
ffmpeg -hide_banner -h filter=whisper                                         # Unknown filter 'whisper'.
ffmpeg -hide_banner -h muxer=mp4 | grep encryption_scheme                     # none, cenc-aes-ctr
ffmpeg -hide_banner -y -i src.mp4 -vf zscale=w=160:h=120 -c:v libx264 zs.mp4                # exit 0, 160x120
ffmpeg -hide_banner -y -i src.mp4 -vf libplacebo=w=160:h=120 -c:v libx264 pl.mp4            # exit 0, width 160
ffmpeg -hide_banner -y -f lavfi -i testsrc2=size=320x240:rate=24 -frames:v 24 -c:v h264_nvenc nv.mp4   # exit 0, h264
ffmpeg -hide_banner -y -init_hw_device vaapi=va:/dev/dri/renderD129 -filter_hw_device va -f lavfi -i testsrc2=size=320x240:rate=24 -frames:v 24 -vf format=nv12,hwupload -c:v h264_vaapi va.mp4   # exit 0, h264
ffmpeg -hide_banner -y -i src.mp4 -c:v libsvtav1 -preset 12 -an av1.mkv                      # exit 0, av1
rav1e --help | grep -E 'photon|grain'          # --photon-noise, --film-grain-table
melt -quiet proj.mlt -consumer avformat:melt.mp4 vcodec=libx264 acodec=aac                   # exit 0, 48 frames, 1.92 s
melt -quiet src.mp4 src.mp4 -mix 12 -mixer luma -consumer xml:rt.mlt                         # exit 0, 4 structural tags
otioconvert -i t.otio -o t.otioz && otiocat t.otioz                                          # exit 0, one Clip
otioconvert -i t.otio -o t.fcpxml                                                            # NoKnownAdapterForExtensionError, exit 1
ffmpeg -hide_banner -y -i src.mp4 -vn -ar 16000 -ac 1 -c:a pcm_s16le a16.wav
whisper-cli -f a16.wav -osrt                    # error: model file not found 'models/ggml-base.en.bin', exit 3
gst-launch-1.0 -q videotestsrc num-buffers=24 ! x264enc ! mp4mux ! filesink location=gst.mp4   # exit 0, h264
gst-inspect-1.0 ges                             # No such element or plugin 'ges'
vspipe -c y4m b.vpy - | ffmpeg -hide_banner -y -f yuv4mpegpipe -i - -c:v libx264 vs.mp4      # exit 0, 24 frames
cp src.mp4 xmp.mp4 && exiftool -overwrite_original -XMP-dc:Title='catalog probe' xmp.mp4     # exit 0, read back, duration 2.0
ffmpeg -hide_banner -y -ss 1 -i src.mp4 -frames:v 1 f1.png
magick montage f1.png f1.png -geometry 160x120+2+2 sheet.png                                 # exit 0, 328x124
magick compare -metric SSIM f1.png f1.png null:                                              # 0 (0)
vips thumbnail f1.png thumb.png 100 --height 100 --crop attention                            # exit 0, 100x100
vips dzsave f1.png tiles                                                                     # exit 0, tiles.dzi
sox -n -r 48000 -c 1 tone.wav synth 1 sine 1000 vol 0.5 && sox tone.wav -n stat              # length 1.0 s, max 0.5
```

`proj.mlt` is a single-track MLT XML document that wraps `src.mp4` (frames 0–47). It contains a `brightness` filter keyframed `level=0=0;24=1;47=0`. `t.otio` is a one-clip timeline written with the `opentimelineio` Python API. `b.vpy` is `vs.core.std.BlankClip(width=320,height=240,length=24,format=vs.YUV420P8).set_output()`.

Not installed and not run: `mkvpropedit`, `packager`, `mp4dump`, `gpac`, `MP4Box`, `ab-av1`, `mediainfo`, `bs1770gain`, `seconv`, `aeneas_execute_task`, `losslesscut`, `ges-launch-1.0`, `whisperkit-cli`. Their catalog entries are `documented` or `unavailable` only.

Run `python3 -m unittest tests/test_catalog.py` to check the catalog.
