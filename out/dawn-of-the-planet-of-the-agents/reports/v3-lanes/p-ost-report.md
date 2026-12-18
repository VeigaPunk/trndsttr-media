# p-ost: OST v2 release packages (Spotify + YouTube)

Date: 2026-12-18. No paid calls and no uploads. No repo source was edited. Everything was rendered locally.
All outputs are under `work/dawn/v3/release/`. Scratch is `/fast/scratch/dawn-v2/tmp/p-ost/`: pass-1 JSON files, `master.sh`, and contact sheets, all small.

## 1. Masters (MEASURED)

Track map (track order 01..04, matching each prompt's subject):

| # | source | master | title tag |
|---|---|---|---|
| 01 | `work/dawn/v3/audio/ost-01-overture-the-controller-r2.mp3` | `masters/01-obsidian-heart.wav` | Obsidian Heart |
| 02 | `ost-02-cluster-bloom-r2.mp3` | `masters/02-halcyon-s-music-box.wav` | Halcyon's Music Box |
| 03 | `ost-03-trigger-war-r2.mp3` | `masters/03-the-flat-sixth.wav` | The Flat Sixth |
| 04 | `ost-04-new-dawn.mp3` | `masters/04-no.wav` | No. |

Sources: MP3 at 48 kHz, 192 kb/s, 300.024 s.
Masters: pcm_s24le WAV at 44.1 kHz, stereo, 300.024 s, about 79.4 MB each. The RIFF INFO tags are title, artist "The Sound Lane", album, and track n/4. `media release` titles each track from its tag: the file name gives the slug, and the tag gives the display title.

Chain (`/fast/scratch/dawn-v2/tmp/p-ost/master.sh`):
1. Pass 0 measure: `loudnorm=I=-14:TP=-1.5:LRA=20` on the MP3.
2. Pre-stage: `volume=(-14 - input_i) dB`, then soxr up to 176.4 kHz, then `alimiter limit=0.7943` (−2.0 dBFS at 4× oversampling, so it guards true peak), then soxr down to 44.1 kHz.
   Why: with plain linear loudnorm, tracks 02, 03 and 04 would have exceeded TP −1.5 after gain. ffmpeg then silently falls back to **dynamic** mode, which squashes LRA.
3. Two-pass loudnorm on the pre-staged signal:
   - pass 1: `print_format=json`
   - pass 2: `measured_*` + `offset` + `linear=true`, then `-ar 44100 -c:a pcm_s24le`
   - Every pass 2 reports `normalization_type: "linear"`.

Deviation, track 02: its input LRA is 23.6 LU, which is above 20. With `LRA=20`, loudnorm fell back to dynamic: output LRA was crushed, and I got −13.99 / −1.50. I re-ran it with `LRA=24` so it stays linear. That keeps the full dynamics.

| # | BEFORE (MP3) I / TP / LRA | master gain | AFTER (WAV and Spotify FLAC) I / TP / LRA | YouTube MP4 (AAC 48k) I / TP |
|---|---|---|---|---|
| 01 | −11.4 / −0.4 / 16.0 | −2.61 dB | **−14.0 / −3.0 / 16.0** | −14.1 / −2.8 |
| 02 | −14.2 / −0.5 / 23.3 | +0.19 dB | **−14.0 / −1.8 / 24.0** | −14.1 / −1.0 (astats at 192k: −1.04) |
| 03 | −13.1 / −0.3 / 14.6 | −0.88 dB | **−14.0 / −2.0 / 14.6** | −14.1 / −1.5 |
| 04 | −13.1 / −0.2 / 13.0 | −0.89 dB | **−14.0 / −2.0 / 13.0** | −14.1 / −1.5 |

- All figures come from `media loudness --json` (ebur128 peak=true).
- Gate −14 ± 0.5 LUFS and TP ≤ −1 dBTP: **PASS 4/4** on WAV and FLAC, and **PASS 4/4** on the MP4s.
- Track 02's MP4 passes with only about 0.04 dB of headroom, because AAC encoding added about 0.8 dB of true peak.

## 2. Covers (3000×3000 JPG, JBM only)

Template: `templates/dawn-ost-square-v3.html`, derived from `out/…/assets/templates/dawn-ost-square.html`. There is one variant per track, `-01` through `-04`, which differ only in the track number in the ring.

Template changes:
- `font-family: var(--mono)` set to "JetBrainsMonoNL Nerd Font Mono" with no fallback stack, plus `font-synthesis:none`, `font-kerning:none` and `font-variant-ligatures:none`.
- Title `letter-spacing:0`, so glyphs sit on the native 0.6em mono cell grid.
- Tracked subtitle and kicker get `padding-left` equal to their letter-spacing. This fixes the trailing-tracking centring offset found in r16.
- Kicker raised from 1.4 to 1.9vmin; it was flagged as unreadable before.
- Light-ring motif: a 12vmin hairline bone ring with a glow, holding the track number, plus a "TRACK nn / 04 · THE SOUND LANE" mark at top left.

Composed with `media compose cover --platform spotify --template … --json`. The Chromium render outputs are:
- `covers-ost/obsidian-heart.jpg`: "OBSIDIAN HEART" / `OST v2 · 01 · 38 HZ · 52–40 BPM`. Background: monolith1-plate-v2, front view centred, padded with black.
- `covers-ost/halcyon-s-music-box.jpg`: "HALCYON'S MUSIC BOX" / `OST v2 · 02 · A–D–Bb–A`. Background: halcyon-eye-v2.
- `covers-ost/the-flat-sixth.jpg`: "THE FLAT SIXTH" / `OST v2 · 03 · D–A … Bb`. Background: keyart-01-v2.
- `covers-ost/no.jpg`: "NO." / `OST v2 · 04 · THE FIRST WORD`. Background: character-dawn-v2, cropped to the face.
- Each cover has a `.generation.json` sidecar: provider local-compose, model `dawn-ost-square-v3-NN`, 3000×3000.

Square background crops are in `cover-src/*.jpg`, with `cover-src/PROVENANCE.json` (source paths, sha256, ffmpeg crop/pad, and the source sidecar marked synthetic).

The r25 plan used ♭ and →. Neither is on the allowed list, so they became "Bb" and "–". Every rendered character is ASCII or ·–…, and fontTools found none missing from the cmaps of the ExtraBold, Medium, Light and Regular faces.

I inspected the contact sheet by eye: titles are legible, and nothing overlaps the ring.

## 3. Spotify package (MEASURED)

`media release --source masters --platform spotify --out spotify-v3 --artist "The Sound Lane" --cover-dir covers-ost --json`. I did not pass `--normalize`.

- Exit 0. Checks: music_role, audio_files, covers ("4 cover(s) ready") and deliverables ("4/4 deliverable(s) verified") are all ok. Evidence: empirically_tested. `tracks[].ok` is true for all 4.
- Outputs:
  - `spotify-v3/audio/01 - Obsidian Heart.flac`
  - `02 - Halcyon's Music Box.flac`
  - `03 - The Flat Sixth.flac`
  - `04 - No.flac`
  - Format: FLAC s32 container, 24 bits raw, 44.1 kHz, stereo, 300.024 s. Each has a `.manifest.json`.
- `spotify-v3/covers/*.jpg`: all 4 are **byte-identical** (`cmp`) to `covers-ost/*`. No compose sidecar was produced, so the title-band/Noto fallback did **not** fire. A `grep title-band|noto` in the cover folders finds nothing.
- `sha256sum -c SHA256SUMS`: 14/14 OK.
- release.json: `work/dawn/v3/release/spotify-v3/release.json`; release.csv lists titles, the artist and durations of 300.024.

## 4. YouTube package (MEASURED)

**Defect in `media release` (repo source, not edited).** The first run exited 1 with 0/4 verified. The wrap render (`media.py` around line 757) uses `-loop 1 … -shortest` with no `-t` unless `--normalize` is set. On ffmpeg n9, the looped still overshoots the audio, giving 301.73–302.60 s against a planned 300.024 s, and the verifier's 0.1 s tolerance fails.

Workaround inside the CLI's own interface: `--ffmpeg work/dawn/v3/release/tools/ffmpeg-wrap-t.sh`. This pass-through wrapper only acts on wrap renders (`-loop 1` and `-shortest` present, no `-t`). For those it appends `-t <probed audio duration>` before the output path; every other call passes through unchanged.

`media release --source masters --platform youtube --out youtube-v3 --artist "The Sound Lane" --cover-dir covers-ost --overwrite --ffmpeg …/ffmpeg-wrap-t.sh --json`:
- Exit 0. All 4 checks ok, 4/4 deliverables verified, evidence empirically_tested.
- `youtube-v3/video/0N - <Title>.mp4`: H.264 yuv420p 1920×1080, AAC 48 kHz, format 300.024 s. Sizes 10.7, 11.7, 16.8 and 14.5 MB.
- `sha256sum -c SHA256SUMS`: 10/10 OK.
- release.json: `work/dawn/v3/release/youtube-v3/release.json`.
- The youtube profile renders at 1080p; it is not the 3840 cover size.

**Follow-up for Main / repo owner:** in the non-normalize wrap path, pass `-t <expected duration>` just as the `--normalize` branch already does. After that the wrapper can be retired.

## 5. File list (`work/dawn/v3/release/`, about 547 MB)

- `masters/` — 4 WAV files
- `covers-ost/` — 4 JPG, each with a sidecar
- `cover-src/` — 4 crops plus PROVENANCE.json
- `templates/` — base template plus 4 per-track variants
- `tools/ffmpeg-wrap-t.sh`
- `spotify-v3/` — audio, covers, release.json, release.csv, SHA256SUMS
- `youtube-v3/` — video, release.json, release.csv, SHA256SUMS

Tool installs/updates: none.

## Summary
1. There are 4 lossless 44.1k/24-bit WAV masters. Each was pre-limited (true-peak guard at 4× oversampling), then run through two-pass **linear** loudnorm. All measure −14.0 LUFS, with TP from −1.8 to −3.0 dBTP. Track 02 needed LRA=24, not 20, to stay linear, because its input LRA is 23.6.
2. There are 4 JBM-only 3000×3000 covers (ring motif, title on the 0.6em grid, no glyphs outside the allowed set), made with Chromium via `media compose cover` from a v3 template. The packages use them byte for byte; the title-band/Noto fallback never fired.
3. Spotify package (`spotify-v3/release.json`): exit 0, 4/4 ok, every check ok, SHA256SUMS 14/14 OK. Output is FLAC 24-bit 44.1k, −14.0 LUFS.
4. YouTube package (`youtube-v3/release.json`): exit 0, 4/4 ok, SHA256SUMS 10/10 OK, −14.1 LUFS. Track 02 has the least true-peak headroom at −1.04 dBTP.
5. Repo bug: a wrap render without `--normalize` overshoots its duration by about 2 s and fails verification. I worked around it with the `--ffmpeg` wrapper in `tools/`. The fix (add `-t` in `media.py`) belongs to the repo owner.

## 6. Follow-up rebuild: clean, synthetic-tagged covers (v3b, MEASURED)

**What changed:**
- `halcyon-eye-v2` is withdrawn, so no cover uses it.
- No covers are composed from derivative crops any more. Each `media compose cover` run now takes the ORIGINAL clean synthetic image, which has its own `.generation.json`. The template crops it with CSS `background-size:cover`.
- `templates/dawn-ost-square-v3b-0N.html` set the background position per track: centre for 02 and 03, `3% center` for 01 (front view of the slab), and `22% center` for 04 (face).
- `covers-ost-v2/` was recreated from scratch. The old `covers-ost/`, `spotify-v3/` and `youtube-v3/` are untouched.

Every cover sidecar has the background reference marked `synthetic:true`, and its sha256 matches the source file (first 16 hex digits checked):

| cover | background | sha256 (first 16 hex) | synthetic |
|---|---|---|---|
| obsidian-heart.jpg | work/dawn/v3/plates/monolith1-plate-v3.png | 08f8d873b9f1e925 | true |
| halcyon-s-music-box.jpg | work/dawn/v3/plates/dawn-head-v3.png | 302e5c2f7a4703a1 | true |
| the-flat-sixth.jpg | assets/images/keyart-01-v2-4k.png | b7a0a2edbeb057eb | true |
| no.jpg | assets/images/character-dawn-v2-4k.png | 500c284f1df6e9cb | true |

**Packages:**
- `work/dawn/v3/release/spotify-v3b/release.json`: exit 0, 4/4 checks ok, all 4 tracks ok, SHA256SUMS OK. The 4 covers are byte-identical to `covers-ost-v2`, and no fallback sidecar was produced. FLAC 24/44.1 at −14.0 LUFS, TP from −1.8 to −3.0.
- `work/dawn/v3/release/youtube-v3b/release.json`, built with the `--ffmpeg tools/ffmpeg-wrap-t.sh` cap: exit 0, 4/4 checks ok, all 4 tracks ok, SHA256SUMS OK. Each MP4 is 300.024 s at −14.1 LUFS, TP from −1.0 to −2.8.
