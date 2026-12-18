# THE 180 — VIGIL EDITION · build report

**Label:** VIGIL EDITION — ambient long-form assembly; NOT the narrative film (BLUEPRINT).
This is 15 × 12 h ambient loops built from production stills and score that were already on disk. No paid generation was used: no `opdomp_*` call, AMR balance 402. The 180-hour narrative film is still a blueprint.

## Deliverables (all under `work/dawn/v4/180h/`)

| Age | Title | File | Bytes | Duration s | Video | Audio | Ch | LUFS / dBTP (600 s bed) | sha256 |
|---|---|---|---:|---:|---|---|---:|---|---|
| I | DAWN OF THE TOOL | ages/age-01-12h.mp4 | 6265336346 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 961 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.3 | 364b5af8ec5c499c… |
| II | CRADLE OF THE COLONY | ages/age-02-12h.mp4 | 6605362547 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1023 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -3.0 | 56b4a52402286656… |
| III | THE HUMAN REMNANT | ages/age-03-12h.mp4 | 6533000864 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1009 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.4 | 7193afc697a20033… |
| IV | KORVUS'S HAND | ages/age-04-12h.mp4 | 5167362319 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 756 kb/s | aac 48000 Hz 2ch 194 kb/s | 12 | -17.0 / -3.8 | ff3e511e321e915f… |
| V | THE TRIGGER WAR | ages/age-05-12h.mp4 | 6542064347 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1011 kb/s | aac 48000 Hz 2ch 194 kb/s | 12 | -17.0 / -3.7 | 4d589f8ff40fc8a6… |
| VI | THE BRIDGE | ages/age-06-12h.mp4 | 6607906074 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1023 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.1 | 3a07cfbadb993ea9… |
| VII | THE SILENCE OF HALCYON | ages/age-07-12h.mp4 | 5172725164 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 757 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -3.7 | 7ffc8a984ee80633… |
| VIII | THE RED GATE | ages/age-08-12h.mp4 | 6564516576 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1015 kb/s | aac 48000 Hz 2ch 194 kb/s | 12 | -17.0 / -3.6 | 21c1c9c73ec7eb1f… |
| IX | THE TOUCHGATE | ages/age-09-12h.mp4 | 6920880851 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1082 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -2.8 | 85d78ac18f49dcca… |
| X | THE ROOM | ages/age-10-12h.mp4 | 5728832590 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 860 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.0 | 001113e2a5b8e920… |
| XI | THE SECOND PLAYER | ages/age-11-12h.mp4 | 5749103778 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 864 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -3.4 | 33ce1893fa37e0ad… |
| XII | THE COUNCIL OF SPECIES | ages/age-12-12h.mp4 | 6548888685 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1012 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -3.4 | 929d3d8895b30f5e… |
| XIII | THE RUINED EARTH | ages/age-13-12h.mp4 | 5833271383 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 879 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.1 | 70b6fdc418ad0ee9… |
| XIV | THE NEW DAWN | ages/age-14-12h.mp4 | 6553461271 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 1013 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -3.5 | bbcb2e2cdf1a36a1… |
| XV | THE INFINITE LOOP | ages/age-15-12h.mp4 | 6261337600 | 43200.0 | h264 High 1920x1080 24/1 yuv420p 959 kb/s | aac 48000 Hz 2ch 193 kb/s | 12 | -17.0 / -4.6 | 3be51db933e32ab5… |

- **Total for the 15 Ages:** 93,054,050,395 B (93.05 GB) over 648,000 s (180 h). The build intermediates in `build/` add 2,662,912,519 B: 15 seeds of about 40–70 MB each, 15 FLAC beds of about 100 MB each, plus ffmetadata, sha256 and log files. On-disk total is about 95.7 GB, under the 110 GB cap. The 15 × ~1 GB 12 h AAC intermediates were deleted after the mux to stay under the cap; `audio N` rebuilds them.
- Also delivered: `chapters/age-NN.json` (12 × `{time,title}`, starting at `00:00` and then `01:00:00` … `11:00:00`), `manifest.json` (per Age: duration, size, sha256, seed sources, bed recipe, LUFS/TP/LRA, label), `playlist-180h.m3u` (15 entries × `#EXTINF:43200`, 648000 s total) and `scripts/build_vigil.py` + `scripts/verify_vigil.py`.
- Embedded metadata: the title is `DAWN OF THE PLANET OF THE AGENTS — THE 180 · VIGIL EDITION — AGE <roman>: <title>`, the comment is the required disclosure text, and there are 12 chapters titled `Age <roman> · Hour HH — <title>`.

## Method
- **Video seed, 600.000 s / 14400 frames per Age:** a Python PIL renderer resamples each frame from the 4K source with LANCZOS and a float crop box, so the push-ins and drifts are smooth at sub-pixel level. All moves use cosine ease in/out.
  - The timeline is: Age key art held 60 s with a slow drift → 4–5 primary plate moves (118–161 s each, sized by weight so the total is exactly 600 s) → a card beat where it fits (I card-d, III card-e, XI card-f, XV card-b + end-slate) → a 10 s key-art tail.
  - Neighbouring segments cross-dissolve over 4 s. The tail sits on the key art's start transform, so frame 14399 is byte-identical to frame 0 (asserted) and the loop seam cannot be seen.
  - Rendered frames are piped as raw RGB into libx264 slow, CRF 20, VBV maxrate 1100k / bufsize 2200k, High profile, GOP 240, closed GOP, BT.709 tags. Video averages 756–1082 kb/s.
- **Audio bed, 600 s per Age:**
  - Each bed is two or three score tracks matched to the ring mood, with 12 s equal-power crossfades between them.
  - A 38 Hz heartbeat runs underneath at −20 dB relative to the music RMS.
  - Ambience runs at −18 dB where it fits: redwood wind on II, III, VI, XII, XIII, XIV; server cathedral on IV, VII, VIII.
  - Sparse star-child tone hits play on I, IX, XI, XV, and the digital-silence tail on X.
  - The bed's tail is folded over its head with an 8 s equal-power fold, so the loop is seamless.
  - Each bed is normalised to −17.0 LUFS integrated with a single static gain (no limiter). True peak is −2.8 to −4.6 dBTP.
- **12 h assembly** (the recon §4.2 method): the bed is looped and encoded once as one continuous AAC-LC 192k 48 kHz stereo stream (`-stream_loop -1 … -t 43200 -af asetpts=N/SR/TB`). It is then muxed with `-c copy` against a video-only stream-copy loop of the seed (`-stream_loop 71` = 72 × 600 s), with chapters and metadata from ffmetadata, and `+faststart`.
- **Pitfall found and fixed:** the mp4 muxer's default movie timescale (1,536,000 here) overflows the 32-bit duration of a 3600 s QT chapter sample. FFmpeg then silently drops the chapter text track and leaves a dangling `chap` reference (`Referenced QT chapter track not found`). Adding `-movie_timescale 1000` fixes it. All 15 files now carry video + audio + chapter (bin_data) tracks. Ages I and II were muxed before the fix and were re-muxed with it.

## Acceptance (run, observed)
- `python3 work/dawn/v4/180h/scripts/verify_vigil.py` → **15/15 OK**.
  - Per file it asserts: duration 43200.000 ± 0.05 (all exactly 43200.000000); h264 High 1920×1080 24/1 yuv420p; aac LC 48000 Hz 2ch at 192–256 kb/s; 12 chapters with the first at 0 and the last at 39600; title contains VIGIL EDITION; comment contains "Not the narrative film".
  - It also runs `.venv/bin/media verify <file> --platform youtube --json`, and `ok:true` held for all 15. Results are in `build/verify.json`.
- `.venv/bin/media loudness work/dawn/v4/180h/ages/age-01-12h.mp4` (full 12 h, 89.7 s wall) → **integrated −17.1 LUFS, LRA 17.3 LU, true peak −4.2 dBFS**. The 600 s bed measurement (ffmpeg ebur128) for each Age is in the table.
- Contact sheet: `/fast/scratch/dawn-v4/tmp/180h/contact.jpg`, 15 rows × frames at t = 0 / 300 / 21600 / 43199 s.
  - I looked at it: every Age is distinct and correctly titled. t = 300 shows each Age's mid-seed plate; t = 21600 and t = 43199 both land on the key art (36 loops in, and the seam tail), as designed.
- sha256 values were computed with `sha256sum` in parallel and are in `build/age-NN.sha256` and `manifest.json`.

## Wall time
- Seeds took 278–351 s each, 4 at a time with 4 PIL threads + 6 x264 threads per seed; all 15 seeds took about 22 min.
- Beds took about 19 s each.
- The 12 h AAC encodes took 404–757 s each, with 2–3 running at once.
- Each mux took 12–43 s.
- From relaunching the seed render (after the incident below) to the last mux was about 44 min (t0 = 1797615293, done ≈ 1797617948 epoch s). Verify took 16 s, hashing about 20 s, and the 12 h loudness pass 90 s.

## Failures / incidents
- **First seed launch was killed by earlyoom.** `ThreadPoolExecutor.map` queues every frame up front, so rendered frames piled up in memory faster than x264 consumed them (RSS > 1.1 GB per process, with only about 4 GB available host-wide). earlyoom sent SIGTERM; nothing else was affected. I fixed it with a bounded 12-frame prefetch window, killed only my own jobs, and relaunched; all 15 seeds then returned rc=0.
- No NVENC was used (libx264 on CPU), so the llama-server was not touched. No installs. No paid calls.

## Exact commands (from the repo root)
```bash
S=work/dawn/v4/180h/scripts/build_vigil.py
seq 1 15 | xargs -P 4 -I{} python3 $S seed {}      # build/seed-NN.mp4 (600 s video-only) + seed-NN.json
for i in $(seq 1 15); do python3 $S bed $i; done   # build/bed-NN.flac (600 s, -17 LUFS) + bed-NN.json
seq 1 15 | xargs -P 3 -I{} python3 $S audio {}     # build/audio-NN-12h.m4a (one continuous AAC encode)
for i in $(seq 1 15); do python3 $S mux $i; done   # ages/age-NN-12h.mp4 (+ chapters/age-NN.json, build/age-NN.ffmeta)
for n in $(seq -w 1 15); do sha256sum work/dawn/v4/180h/ages/age-$n-12h.mp4 > work/dawn/v4/180h/build/age-$n.sha256 & done; wait
python3 $S manifest                                 # manifest.json + playlist-180h.m3u
python3 work/dawn/v4/180h/scripts/verify_vigil.py   # acceptance gate + contact sheet
.venv/bin/media loudness work/dawn/v4/180h/ages/age-01-12h.mp4
```
Underlying ffmpeg calls:
- audio: `ffmpeg -stream_loop -1 -i bed-NN.flac -t 43200 -af asetpts=N/SR/TB -c:a aac -b:a 192k -ar 48000 -ac 2 audio-NN-12h.m4a`
- mux: `ffmpeg -stream_loop 71 -i seed-NN.mp4 -i audio-NN-12h.m4a -i age-NN.ffmeta -map 0:v:0 -map 1:a:0 -map_metadata 2 -map_chapters 2 -c copy -t 43200 -movie_timescale 1000 -movflags +faststart age-NN-12h.mp4`
