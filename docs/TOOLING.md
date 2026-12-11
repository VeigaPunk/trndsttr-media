# Tooling

FFmpeg n9.0.2 and ffprobe are the baseline. A companion tool is listed only for a capability this FFmpeg build lacks, and it does not replace FFmpeg's general-purpose features. The machine-readable record is [`catalog/tools.json`](../catalog/tools.json). Evidence labels are defined in [`POSTURE.md`](POSTURE.md). Sources were accessed on 2026-12-09; generation-stage entries on 2026-12-11.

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

- **Loudness.** `ebur128=peak=true` reports measured integrated loudness and true peak. No platform target is implied. `loudnorm` applies a target only when the operator chooses one.
- **VMAF.** A score compares one output with one reference under one model. It does not certify upload quality and is not a platform requirement.
- **MLT vs. FFmpeg.** `melt` still encodes through libavformat. Its value is a project file that an editor can open and re-render, not better encoding.
- **OTIO.** It renders nothing. Only the built-in `otio_json`, `otioz` and `otiod` adapters are installed. Exporting `.fcpxml` fails with `NoKnownAdapterForExtensionError` until OpenTimelineIO-Plugins is installed at a matching version.
- **Shaka/Bento4/GPAC.** None of the five upload targets needs DRM or adaptive packaging. They are optional for self-hosted delivery, where FFmpeg's `cenc-aes-ctr`-only MP4 encryption and its lack of DRM signalling are the real gap.
- **Hardware encoders.** NVENC and VAAPI are FFmpeg encoders, not separate dependencies. On this host, VAAPI must target `renderD129` (AMD), because `renderD128` is the NVIDIA node and has no VA driver.
- **Whisper.** `whisper-cli` is installed, but no ggml model was found, so transcription is `unavailable` and has not been tested. Provision a model explicitly with `-m`; do not let a tool download one silently. Feed it 16 kHz mono PCM: `ffmpeg -i in.mp4 -vn -ar 16000 -ac 1 -c:a pcm_s16le in.wav`.
- **Generation stage.** AMR, Chromium, the OpenDesign daemon, Vela and opengame are judged in [GENERATION.md](GENERATION.md). Keys are needed only for `media generate`; `media compose` runs offline (Chromium host rules map every hostname to NOTFOUND).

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
