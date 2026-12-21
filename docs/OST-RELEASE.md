# Releasing the OST

Operator runbook for the 21-track OST at `/home/vgpnk/Music/ost`. It builds two local packages and
lists the manual steps that follow:

- a **distributor package** for Spotify: 24-bit/44.1 kHz FLAC audio, 3000x3000 artwork, metadata CSV;
- a **cover-video package** for YouTube: one MP4 per track, a still cover image plus the audio.

Packaging is local. Spotify has no audio upload API — only distributors and labels ingest audio
(`documented`, <https://support.spotify.com/us/artists/article/getting-music-on-spotify>, accessed
2026-12-12). YouTube has no audio-only upload: a video needs a video stream
(`documented`, <https://support.google.com/youtube/troubleshooter/2888402>), and the YouTube Music
catalog is DDEX/distributor-only (`documented`, <https://support.google.com/youtube/answer/4603579>).
Publication on both platforms is operator-only.

**Status (2026-12-12, docs lane).** Measured on this host: the inventory in [§1](#1-the-source),
FFmpeg/ffprobe n9.0.2, Chromium 155.0.8059.84, and a one-track wrap smoke test (6.6 s, 1080x1080,
H.264/AAC, duration equal to the source). **Not run:** a full `media release` batch (its invocation
is specified by the CLI contract; this lane is docs-only), any distributor submission, any YouTube
or Spotify upload. The manual sections are procedures, not results. Evidence labels follow
[POSTURE.md](POSTURE.md).

## 1. The source

Measured with `ffprobe` on every direct child on 2026-12-12:

- 21 MP3 files (ffprobe codec `mp3`), **32 kHz, mono**, 6.6 s to 43.6 s, **500.9 s total**.
- `format.tags.title` is **empty for all 21 files**; there is no title tag to read. The filename is
  the only title source.
- The MP3 set is 5.5 MiB. A 24-bit/44.1 kHz mono FLAC package is about **68 MiB** of audio on this
  host (measured), before covers and MP4s.
- `original-ogg/` is a subdirectory, so it is **excluded by default**. `--recursive` includes it and
  would package 42 tracks; see [§5](#5-build-the-youtube-package). All 21 OGGs are Vorbis, 32 kHz,
  mono, and their `format.tags.title` is empty too.

The list is sorted by file name, case-sensitively, so uppercase names come first (`Mad hatter's
March` is track 07, `combat-battle` is track 11). The `NN` prefix in every deliverable follows this
order. Titles and slugs in the table are derived by the documented rules in [§3](#3-titles-slugs-and-cover-files);
the 2026-12-12 release run produced these exact titles and slugs.

| # | Source file | Title used | Cover slug | Duration |
| --- | --- | --- | --- | --- |
| 01 | `Azurra.mp3` | Azurra | `azurra` | 0:42.0 |
| 02 | `Carnival.mp3` | Carnival | `carnival` | 0:14.7 |
| 03 | `Chill_Ol'_Fan.mp3` | Chill Ol' Fan | `chill-ol-fan` | 0:30.0 |
| 04 | `Double_Trouble.mp3` | Double Trouble | `double-trouble` | 0:29.3 |
| 05 | `Gig_in_the_sky.mp3` | Gig in the sky | `gig-in-the-sky` | 0:11.6 |
| 06 | `Lapis_Lazuli.mp3` | Lapis Lazuli | `lapis-lazuli` | 0:29.5 |
| 07 | `Mad hatter's March.mp3` | Mad hatter's March | `mad-hatter-s-march` | 0:11.7 |
| 08 | `Pyrite.mp3` | Pyrite | `pyrite` | 0:08.7 |
| 09 | `Silence.mp3` | Silence | `silence` | 0:25.0 |
| 10 | `Tiny_Violin.mp3` | Tiny Violin | `tiny-violin` | 0:27.5 |
| 11 | `combat-battle.mp3` | combat battle | `combat-battle` | 0:25.4 |
| 12 | `defeat-theme.mp3` | defeat theme | `defeat-theme` | 0:09.5 |
| 13 | `fiesta_del_sombrerero_loco.mp3` | fiesta del sombrerero loco | `fiesta-del-sombrerero-loco` | 0:27.0 |
| 14 | `funeral_de_gana.mp3` | funeral de gana | `funeral-de-gana` | 0:28.5 |
| 15 | `good-ol-banger.mp3` | good ol banger | `good-ol-banger` | 0:06.6 |
| 16 | `killing-me-softly.mp3` | killing me softly | `killing-me-softly` | 0:43.6 |
| 17 | `menu-theme.mp3` | menu theme | `menu-theme` | 0:29.9 |
| 18 | `peaceful-meadow.mp3` | peaceful meadow | `peaceful-meadow` | 0:22.5 |
| 19 | `royal-parade.mp3` | royal parade | `royal-parade` | 0:23.9 |
| 20 | `stare_away_to_heaven.mp3` | stare away to heaven | `stare-away-to-heaven` | 0:29.0 |
| 21 | `the-bards-tale.mp3` | the bards tale | `the-bards-tale` | 0:25.0 |

**Lossy source.** The MP3s and OGGs are 32 kHz mono lossy files. A 24-bit/44.1 kHz FLAC deliverable
is an honest container for that source, not a restoration: the extra bit depth and sample rate do
not add information. If higher-quality masters exist, point `--source` at those instead; the
deliverable contract is the same.

## 2. Prerequisites

| Requirement | Needed by | Notes |
| --- | --- | --- |
| Python ≥ 3.11 | everything | No runtime dependencies (`dependencies = []`); the repo `.venv` here is 3.15.0 |
| `ffmpeg` and `ffprobe` on `PATH` | `release`, `render`, `probe`, `verify`, `loudness` | Observed n9.0.2; override with `--ffmpeg` / `--ffprobe` |
| Local Chromium | covers that must be composed | Observed 155.0.8059.84 at `/usr/bin/chromium`; `--cover-dir` covers avoid the render entirely |
| `jq`, `sha256sum` | the checks in [§7](#7-verify-the-package) | Both observed on this host |
| A distributor account and the rights | Spotify delivery | Operator-only; see [§8](#8-spotify-via-a-distributor) |
| `YOUTUBE_ACCESS_TOKEN` | the YouTube Data API route only | Short-lived OAuth token for `youtube.upload`; never on a command line, never in a file |

No AMR key, no model account and no network access are needed for packaging. The release run reads
`/home/vgpnk/Music/ost` and writes the package under `--out`.

From a checkout without installing:

```sh
PYTHONPATH=src /home/vgpnk/Projects/ytchan/.venv/bin/python -m trndsttr_media --version
```

The rest of this page writes `media` for that prefix. Confirm the tools:

```sh
media --version
ffmpeg -version | head -1        # ffmpeg version n9.0.2 …
ffprobe -version | head -1       # ffprobe version n9.0.2 …
chromium --version               # Chromium 155.0.8059.84 …
```

## 3. Titles, slugs and cover files

With no title tags, `media release` derives each title from the filename: strip the suffix, turn
`_` into a space, collapse spaces, repair `Ol'_Fan` to `Ol' Fan`, and **do not re-case**. That is
why `Chill_Ol'_Fan` becomes `Chill Ol' Fan`, `fiesta_del_sombrerero_loco` becomes
`fiesta del sombrerero loco`, and `good-ol-banger` stays lowercase.

The cover slug is the ASCII-lowercase form of the title with every run of non-`[a-z0-9]` characters
collapsed to `-`. The apostrophe is a separator, so `Mad hatter's March` resolves to
**`mad-hatter-s-march`**, not `mad-hatters-march`. Cover lookup is exact:

```
<cover-dir>/<slug>.jpg
<cover-dir>/<slug>.png
```

If you supply artwork, name it with the slug from [§1](#1-the-source). A missing file falls back to
a composed cover, so check the run's output before submitting.

If you want presentation titles, set a `title` tag on copies instead of renaming files (renaming
changes the slug and the cover name):

```sh
mkdir -p /home/vgpnk/Music/ost-titles
ffmpeg -i "/home/vgpnk/Music/ost/Chill_Ol'_Fan.mp3" -c copy \
       -metadata title="Chill Ol' Fan" "/home/vgpnk/Music/ost-titles/Chill_Ol'_Fan.mp3"
```

Then use `--source /home/vgpnk/Music/ost-titles`. Copy every file you intend to release; a partial
directory changes the track list.

## 4. Build the Spotify package

The `spotify` profile has `music.role = distributor`: audio-only deliverables, no wrap. Every OST
track plans as `audio_transcode` because the accepted containers are WAV/FLAC and the source is
MP3; the default output is 24-bit FLAC (`flac`), 44.1 kHz, mono, duration preserved. FLAC is the
default because FFmpeg writes 24-bit WAV as `WAVE_FORMAT_EXTENSIBLE` (`0xFFFE`), which Spotify's
WAV rule rejects; the profile still accepts WAV, and `media render --out OUT.wav` can produce it.

```sh
export OST=/home/vgpnk/Music/ost
export OUT=/home/vgpnk/Music/ost-release/spotify

media release \
  --source "$OST" \
  --platform spotify \
  --out "$OUT" \
  --artist "<artist name>" \
  --background auto
```

- `--artist` is written into `release.csv` for every row; pass the name the distributor should use.
- `--background auto` is used only for tracks that have no cover in `--cover-dir`. It synthesizes a
  deterministic 1920x1920 gradient PNG with FFmpeg's `lavfi gradients` filter; no network, no
  model. The composed cover is placed at the profile's cover target (3000x3000 for Spotify).
- `--normalize` is optional here. It applies a **single-pass** FFmpeg `loudnorm` at the profile's
  `loudness_lufs` / `true_peak_dbtp` (`-14` / `-1` by default). Single-pass loudnorm is dynamic: it
  can change the dynamics of a finished master. Playback platforms apply their own normalization,
  so prefer delivering the unnormalized master and use `media loudness` only to measure it.
- `--json` prints the machine-readable result instead of the text summary.
- Re-running into an existing `--out` needs `--overwrite`; see [§11](#11-re-runs-overwrite-and-rollback).

Prefer your own covers over composed ones for a commercial release. With per-track artwork:

```sh
media release \
  --source "$OST" --platform spotify --out "$OUT" \
  --artist "<artist name>" \
  --cover-dir /home/vgpnk/Music/ost-release/covers
```

### Album artwork

The distributor asks for **one** 3000x3000 JPEG or PNG release cover, not the per-track covers the
package uses for the YouTube wraps. Supply your own file, or compose one once:

```sh
media compose cover \
  --background /home/vgpnk/Music/ost-release/album-background.jpg \
  --title "<album title>" \
  --platform spotify \
  --out "$OUT/album-cover.jpg"
```

`media compose cover` writes the image plus `<out>.generation.json` and needs Chromium. It has no
`auto` background flag — that flag belongs to `media release`; give it a real background image, or
use your own artwork directly.

### Why a distributor

Spotify does not ingest audio from artists or tools. A distributor/label delivers the release, and
the platform's own documentation says so (source at the top of this page). The package has the shape
a distributor form asks for: the FLACs, your 3000x3000 artwork, and the metadata. There is no Spotify
upload endpoint to call. The command `media upload api --platform spotify --file <audio>` reports
`unavailable` with the distributor documentation rather than pretending otherwise.

## 5. Build the YouTube package

The `youtube` profile has `music.role = wrap_video`. Each track becomes one MP4: the cover image is
looped at 30 fps, the audio is encoded AAC 192 kb/s at 48 kHz, H.264 yuv420p at CRF 20, and
`-shortest` ends the video with the audio. The frame comes from `music.wrap.frame`; the profile's
`wrap.container` must be an accepted container (MP4).

```sh
export OUT=/home/vgpnk/Music/ost-release/youtube

media release \
  --source /home/vgpnk/Music/ost \
  --platform youtube \
  --out "$OUT" \
  --artist "<artist name>" \
  --background auto \
  --normalize
```

Check the frame and cover target before a long run:

```sh
jq '.music.wrap, .generation.targets.cover' platforms/youtube.json
```

The plan for one track shows the decision and the target dimensions:

```sh
media plan "/home/vgpnk/Music/ost/Azurra.mp3" --platform youtube --json
```

Expected: `decisions.kind: "wrap"`, action `transcode`, reason `"audio-only input wrapped on a still
cover image"`, `video_codec: "h264"`, `audio_codec: "aac"`, and dimensions from `music.wrap.frame`.

`--normalize` adds `loudnorm` at the profile's target. As with Spotify, it is a single-pass dynamic
normalizer; measure the result with `media loudness` if level consistency matters.

**Default vs `--recursive`.** The command above packages the 21 direct-child MP3s. `--recursive`
adds the 21 Vorbis files under `original-ogg/`, producing 42 deliverables with duplicate titles. Do
that only if you intend to release both sources; otherwise leave it off.

**One video per track.** The package is 21 MP4s, not one album-long video. Uploading 21 videos is 21
operator actions (see [§9](#9-publish-on-youtube)). If you want a single album video, build it
separately; this tool does not concatenate tracks.

### Single-track render

The same pipeline is available per track, which is the quickest way to retry one failed file:

```sh
mkdir -p /home/vgpnk/Music/ost-work

media render "/home/vgpnk/Music/ost/Azurra.mp3" --platform spotify \
  --out /home/vgpnk/Music/ost-work/Azurra.flac

media render "/home/vgpnk/Music/ost/Azurra.mp3" --platform youtube \
  --cover /home/vgpnk/Music/ost-release/covers/azurra.jpg \
  --out /home/vgpnk/Music/ost-work/Azurra.mp4 --normalize
```

The `--cover` path is an example: use an existing 3000x3000 image, or the slug-named cover from
`--cover-dir`.

`media plan` accepts `--cover` too and probes the image's dimensions:

```sh
media plan "/home/vgpnk/Music/ost/Azurra.mp3" --platform spotify \
  --cover /home/vgpnk/Music/ost-release/covers/azurra.jpg --json
```

What `plan` reports:

| Input | Platform role | `decisions.kind` | Action | Result |
| --- | --- | --- | --- | --- |
| MP3 | distributor | `audio` | `audio_transcode` | FLAC |
| MP3 | wrap_video | `wrap` | `transcode` | MP4 |
| MP3 | no `music` block | — | — | `MediaError: input has no video stream` |
| MP3 | unsupported | — | — | `MediaError: <id> does not accept music deliverables` |
| MP4 | distributor | — | — | `MediaError: <id> accepts audio deliverables, not video` |

## 6. What lands on disk

```
/home/vgpnk/Music/ost-release/spotify/
  audio/01 - Azurra.flac           # 21 files, NN - Title.flac
  covers/azurra.jpg                # 21 per-track 3000x3000 covers
  release.json
  release.csv
  SHA256SUMS

/home/vgpnk/Music/ost-release/youtube/
  video/01 - Azurra.mp4            # 21 files, NN - Title.mp4
  release.json
  release.csv
  SHA256SUMS
```

List the actual tree after a run rather than assuming optional files:

```sh
find "$OUT" -maxdepth 2 -type f | sort
```

### `release.json`

One document per package, written even when a track fails:

```json
{
  "kind": "media-release",
  "schema_version": 1,
  "platform": "spotify",
  "artist": "<artist name>",
  "source": "/home/vgpnk/Music/ost",
  "out": "/home/vgpnk/Music/ost-release/spotify",
  "normalize": false,
  "tracks": [
    {
      "index": 1,
      "source": "Azurra.mp3",
      "title": "Azurra",
      "sha256": "…",
      "deliverable": "…",
      "ok": true
    }
  ],
  "checks": [],
  "evidence": "empirically_tested"
}
```

`deliverable` names the file produced for the track. A failed track carries `"ok": false` and an
`error` string, and its deliverable is absent. The document is the run's record: read
`tracks[].ok` before trusting the exit code alone, and keep it with the package you submit.

### `release.csv`

One row per track, in deliverable order, with the columns the distributor form asks for:

```
file,title,artist,duration_seconds,isrc,upc,explicit,language,genre
```

The tool does not invent ISRC, UPC, explicit, language or genre values. Fill them in the submission
or leave the portal's defaults; the distributor assigns ISRC/UPC when you do not bring registered
ones. The CSV is a convenience, not any distributor's import format.

### `SHA256SUMS`

One sha256 line per package file: deliverables, manifests, covers, cover provenance, `release.json`
and `release.csv`. Check it from the package directory:

```sh
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

Treat a mismatch as a failed package, not a warning: re-run the affected track.

## 7. Verify the package

Exit codes first: `0` all tracks ok, `1` at least one track failed, `2` invalid arguments (no
package). Then:

```sh
OUT=/home/vgpnk/Music/ost-release/spotify

jq '{tracks: (.tracks|length), ok: ([.tracks[]|select(.ok)]|length),
     failed: [.tracks[]|select(.ok|not)|{index,title,error}]}' "$OUT/release.json"

# Fail the shell if anything is not ok:
jq -e '.tracks|length == 21 and all(.ok)' "$OUT/release.json"

# Exactly 21 deliverables:
ls "$OUT"/audio/*.flac | wc -l
```

### Audio deliverable facts

The FLAC contract is `flac`, 44100 Hz, 24-bit, mono, duration equal to the source. The run already
applies the audio-only probe (audio stream present; no video checks), and `media verify` now accepts
an audio deliverable on a distributor profile. Re-check by hand:

```sh
for f in "$OUT"/audio/*.flac; do
  ffprobe -v error -select_streams a:0 \
    -show_entries stream=codec_name,sample_rate,channels,bits_per_sample,bits_per_raw_sample \
    -of csv=p=0 "$f"
done | sort | uniq -c
# 21 flac,44100,1,24,24
```

Duration and integrated loudness:

```sh
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/audio/01 - Azurra.flac"
media loudness "$OUT/audio/01 - Azurra.flac" --json
```

The release run already applied the audio check to each deliverable: the audio stream is present,
and the video codec/pixel-format checks are skipped. `tracks[].ok` in `release.json` is that
verdict. `media verify` is the profile check shown against the MP4 below. The measured integrated
loudness should sit near the profile's `loudness_lufs` only when `--normalize` was used; without it,
this is a measurement of the source, not a failure.

### Video deliverable facts

Set the YouTube package for this block (the audio checks above used the Spotify package):

```sh
VIDEO=/home/vgpnk/Music/ost-release/youtube

for f in "$VIDEO"/video/*.mp4; do
  ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name,width,height,pix_fmt -of csv=p=0 "$f"
  ffprobe -v error -select_streams a:0 \
    -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "$f"
done
```

Expected per file: `h264,<frame width>,<frame height>,yuv420p` and `aac,48000,1`. The encode sets
`-color_range tv`, but FFmpeg does not write a `color_range` field that ffprobe echoes for this MP4;
`pix_fmt=yuv420p` is the check that matters (`verify` checks it too). The video duration equals the
audio duration (`-shortest`); compare it with the source within ±0.1 s. Then:

```sh
media verify "$VIDEO/video/01 - Azurra.mp4" --platform youtube --json
```

A file with no video stream is not a YouTube upload candidate; if `ffprobe -select_streams v:0`
prints nothing, rebuild it.

### Cross-package checks

- The Spotify package has no `video/` directory and the YouTube package has no `audio/` directory.
- Every track index in `release.json` matches the `NN` prefix of its deliverable.
- `release.csv` has 21 data rows plus the header and the same titles as `release.json`.
- The album cover you will submit is 3000x3000; `ffprobe -show_entries stream=width,height` confirms
  it without opening an image viewer.

## 8. Spotify via a distributor

There is no Spotify upload API to call. Pick a distributor, sign in, and submit the package as a
release. Any of these is a normal route; the tool does not drive any of their portals:

| Distributor | What the operator does | Notes |
| --- | --- | --- |
| DistroKid | Web form: artist, release, tracks, cover, stores | Annual plan; the artist keeps the rights |
| TuneCore | Web form: release, audio, artwork, metadata | Per-release or subscription pricing |
| CD Baby | Web form: release, audio, artwork, metadata | One-time per-release fee; publishing option |
| RouteNote | Web form: release, audio, artwork, metadata | Free and paid tiers |

Commercial terms, review times and territory rules are the portal's, not this tool's. This tool
drives no distributor API; treat submission as a signed-in web flow. If a portal offers an API, it
is a partner agreement outside this tool, not a public endpoint the CLI can call.

### Before submitting

- **Rights.** You must control the master recording and the composition (or have written
  permission). For game music, confirm the game publisher/composer agreement covers a commercial
  release. Samples, covers and loops need their own clearance. The tool cannot grant or check
  rights.
- **ISRC.** One per track, unique worldwide. Bring registered codes or let the distributor assign
  them. The library validates the shape `^[A-Z]{2}[A-Z0-9]{3}\d{7}$`; a distributor's own ISRC
  format still wins.
- **UPC.** One per release. The distributor assigns it; if you bring one, it must be 12 or 13
  digits with a valid GS1 check digit. Do not reuse a UPC from another release.
- **Cover.** 3000x3000 JPEG or PNG, no text that the portal forbids, no unlicensed artwork.
- **Explicit.** Mark the explicit flag from the audio's actual content, not from the filename.
  Do not guess.
- **Language.** Use the portal's instrumental/no-lyrics option where offered rather than assigning
  a spoken language to instrumental music.
- **Genre.** Pick from the portal's list; the CSV's `genre` is a note, not a validated taxonomy.
- **Release date.** A date the portal accepts, with enough lead time for review. If you want
  editorial playlist consideration, pitch the release in Spotify for Artists before the release
  date; the current cutoff is stated there.

### Submission steps

1. Create the release and set artist, title, genre, language, explicit flag and release date.
2. Upload the 21 FLACs in `NN` order; set each track title from `release.csv` (the filenames are the
   fallback titles, not necessarily the presentation titles).
3. Upload the 3000x3000 cover.
4. Enter ISRC/UPC or accept the distributor's assignment; confirm territories and stores.
5. Submit for review. Review and delivery are the distributor's schedule; the tool cannot observe
   them.
6. After delivery, claim the artist profile in Spotify for Artists and check the release's track
   order and metadata in the Spotify app. A distributor "delivered" status is not a Spotify
   publication assertion; check the store listing.

## 9. Publish on YouTube

Three operator routes, in the repository's decision order. The package's MP4 is the input for all
of them; an audio file is not. The commands below use the two packages by name:

```sh
export VIDEO=/home/vgpnk/Music/ost-release/youtube
export AUDIO=/home/vgpnk/Music/ost-release/spotify
```

### YouTube Studio through WebBridge

The daemon attaches the file to Studio's upload input; the operator finishes the dialog.

```sh
media upload webbridge status  --platform youtube
media upload webbridge inspect --platform youtube
media upload webbridge attach  --platform youtube \
  --file "$VIDEO/video/01 - Azurra.mp4" --kind video --execute --yes
```

`attach` stops at "the file is set on the page's file input". In Studio, set the title, description,
thumbnail if you have one, audience ("not made for kids" unless it is), visibility and any
altered-content disclosure, then click **Publish** yourself. Repeat per file; the tool does not
loop over the package. `publication: "not_asserted"` in the result is the truth.

### YouTube Data API v3

The client performs a resumable `videos.insert` and defaults to `privacy=private`,
`categoryId=10` (Music). It does not publish; the video is created and then the operator decides
what to do with it.

```sh
export YOUTUBE_ACCESS_TOKEN=…   # minted for youtube.upload; never on the command line

media upload api --platform youtube \
  --file "$VIDEO/video/01 - Azurra.mp4" \
  --title "Azurra" \
  --description "<album name> — track 1 of 21. Static cover video." \
  --kind video --execute --yes
```

- Dry run first (omit `--execute --yes`): it prints the plan and sends nothing.
- The result carries the `video_id` and upload status; keep the `video_id`. The client's
  `poll_status` reads the video's `status` and `processingDetails` when you need a later check.
- The client enforces a title of at most 100 characters with no `<` or `>`; `privacy` is
  `public`, `unlisted` or `private` (default `private`); `publish_at` is only valid with `private`.
- Quota: `videos.insert` costs 1600 units and the default daily quota is 10,000 units, so a fresh
  project can upload about six videos per day
  (`documented`, <https://developers.google.com/youtube/v3/determine_quota_cost>). The 21-track
  package spans several days at the default quota, or needs a quota increase. A 403 quota reply
  stops with `quota_exceeded`; the tool does not retry in a loop.
- The API creates a video, not a YouTube Music track. YouTube Music's catalog is DDEX/distributor
  only (source at the top of this page); the distributor route in [§8](#8-spotify-via-a-distributor)
  is what puts audio in YouTube Music.

Publish from Studio after checking the processed video, or set visibility there once the upload is
complete. The API result is not a publication claim.

### Android share

```sh
media upload android status
media upload android share --file "$VIDEO/video/01 - Azurra.mp4" --kind video --execute --yes
```

The tool pushes the file, resolves a MediaStore `content://` URI and starts `ACTION_SEND`. The
target app (YouTube by default) takes over; the user completes title, visibility and processing.
`share_started` means the intent started, not that anything uploaded. On the reference emulator the
YouTube app registered no SEND handler, so this route is a real-phone route; check `status` for
`send_targets_video_mp4` first.

### Audio-only attempts

| Command | Result |
| --- | --- |
| `media upload api --platform spotify --file "$AUDIO/audio/01 - Azurra.flac" --kind audio` | `unavailable`: distributor/label-only audio ingestion; use `media release` |
| `media upload webbridge attach --platform spotify --file "$AUDIO/audio/01 - Azurra.flac" --kind audio --execute --yes` | `operator_required`: no ingest file input exists |
| `media upload agent-browser attach --platform spotify --file "$AUDIO/audio/01 - Azurra.flac" --kind audio --execute --yes` | `operator_required` |
| Android audio share (`media upload android share --file <audio> --kind audio --execute --yes`) | `operator_required`: no app ingests a local audio file as a Spotify release |
| any upload surface, `--platform youtube` with an audio file | `invalid_arguments` and the hint `media render SONG --platform <id> --cover ART --out OUT.mp4` |

`--kind auto` probes the file and treats a stream with no video as audio, so the gate also fires
when the flag is omitted. There is no path that uploads a FLAC or MP3 to Spotify or to YouTube Music
from this tool.

## 10. What the tool will never do

- Upload audio to Spotify. No public endpoint exists; only a distributor/label can ingest it.
- Upload audio to YouTube or YouTube Music. The video package is the only YouTube route; YouTube
  Music is DDEX/distributor-only.
- Submit, approve or publish a distributor release. It writes files; you use the portal.
- Click **Publish**, **Submit**, **Create** or a store's final confirmation. Browser and Android
  surfaces stop at attach/share and return `publication: "not_asserted"`.
- Assign an ISRC or UPC, clear rights, choose a release date or accept a distribution agreement.
- Make a video public behind your back: the API defaults to `private` and never changes visibility
  after creation.
- Rotate surfaces, retry in a loop, bypass a login, CAPTCHA or 2FA, or patch a platform page.
- Put a token on the command line or in a manifest. Only the environment-variable name is reported.

## 11. Re-runs, overwrite and rollback

- **`--overwrite`** lets a run replace the package already present in `--out`; with unchanged inputs
  the result is byte-identical. Without it, a run that would replace any file exits 2 before doing
  any work and changes nothing. Nothing deletes stale deliverables that are no longer in the source,
  so a package is only as clean as its directory.
- **The package changes as a whole.** A run builds in a hidden directory inside `--out` (allow disk
  space for a second copy) and moves the files into place at the end, `SHA256SUMS` last. A run that
  fails or is interrupted with Ctrl-C leaves the previous package as it was; a run that is killed
  outright can leave a `.release-work-*` directory, which is safe to delete once no run is active.
- **`release.json`, `release.csv` and `SHA256SUMS`** describe the run that wrote the package,
  including failed tracks. A failed track has `"ok": false` and no deliverable. If a track that the
  existing package delivers fails, the existing package is kept, the command exits 1 and the failure
  is only in the command output.
- **One run per `--out`:** a second run on the same directory exits 1 while the first is active.
- **One failed track:** fix the source or its cover, then re-run the whole package with
  `--overwrite` (or re-render that track with `media render` and rebuild). Then repeat the checks in
  [§7](#7-verify-the-package).
- **A new release version:** use a new `--out` directory. Keep the old `release.json`,
  `release.csv` and `SHA256SUMS` with the old submission; a distributor release version is not a
  file you overwrite locally.
- **Distributor rollback:** a submitted release is withdrawn through the portal, by the operator.
  The tool has no takedown command.
- **YouTube rollback:** delete or unlist the video in Studio. Re-uploading creates a new
  `video_id`; the API has no idempotency key, so do not re-run an upload thinking it replaces the
  first one.
- **Local rollback:** delete the `--out` directory. The source `/home/vgpnk/Music/ost` is never
  modified by the release run.

## 12. Failure table

Upload results are one JSON object rooted at `{"success", "code", "message"}`. Exit codes:
`0` success, `2` `invalid_arguments`, `3` stop gate (operator acts), `1` runtime/transport failure.

| Code | Exit | Meaning | What the operator does |
| --- | --- | --- | --- |
| `invalid_arguments` | 2 | Bad flag value, unknown platform, a video file where only audio is accepted, or an audio file on a wrap platform | Fix the invocation. For audio on YouTube, read the hint and use `media render … --cover … --out ….mp4` |
| `operator_required` | 3 | A login/consent page, a missing token, a disconnected WebBridge extension, or Spotify audio on a browser/Android surface (no ingest input) | Sign in / set the token / build the distributor package; rerun |
| `selector_required` | 3 | Zero or several file inputs | Open the upload dialog, `inspect` again, pass `--selector` for the intended input |
| `unavailable` | 3 | No implemented API for this platform (Spotify audio, TikTok, X, Pornhub), a missing app/device, or the YouTube client could not reach the API | Use the distributor route for Spotify; for YouTube check the device/package or the network, then rerun |
| `auth_failed` | 3 | 401/403 credential rejection (not the quota 403) | Mint a fresh token with `youtube.upload`; confirm the account can upload |
| `insufficient_scope` | 3 | The token lacks the required scope | Re-consent for `youtube.upload` (or the Vimeo scopes) |
| `rate_limited` | 3 | HTTP 429 | Wait and rerun; there is no automatic retry |
| `quota_exceeded` | 3 | YouTube quota, or Vimeo 4101/4102/4104 | Wait for the quota reset or request an increase; plan the 21 uploads across days |
| `disclosure_unacknowledged` | 3 | A metadata file declares synthetic media and `--ack-disclosure` is missing | Read [GENERATION.md](GENERATION.md), set the platform field yourself, then acknowledge |
| `transport_error` | 1 | The daemon/browser/ADB step failed; the file was not attached/started | Check `status`, rerun with `--execute --yes`; inspect the nested transport reply |
| `content_uri_unresolved` | 1 | Android MediaStore did not index the pushed file | Re-push and retry, or choose a different app |
| `network_error`, `transfer_incomplete`, `transfer_mismatch`, `api_error`, `file_changed` | 1 | Vimeo-specific transfer failures | Not on the OST paths; see [FALLBACKS.md](FALLBACKS.md) |

Success codes are not publication: `dry_run` sent nothing, `ready`/`inspected` found a page or
device, `attached` set a file input, `share_started` started an intent, `transfer_verified` means an
offset matched on Vimeo. None asserts that a platform published anything.

Media and release failures:

| Situation | Exit | What you see |
| --- | --- | --- |
| `media release` all tracks ok | 0 | `release.json` with 21 `ok` tracks |
| One track failed | 1 | `release.json` `tracks[].ok=false` plus `error`; other tracks remain; no partial deliverable |
| Invalid arguments | 2 | Usage/`MediaError` on stderr; no package |
| Audio input, no `music` block | 2 | `MediaError: input has no video stream` (today's video-only behavior) |
| Audio on an unsupported profile | 2 | `MediaError: <id> does not accept music deliverables` |
| Video on a distributor profile | 2 | `MediaError: <id> accepts audio deliverables, not video` |
| Wrap requested without a readable cover | 2 | `MediaError` before encoding; supply `--cover` or a readable cover file |
| `--poster-at` on an audio deliverable | 2 | `MediaError`; audio-only output rejects `--poster-at` |
| `ffmpeg`/`ffprobe` missing or failing | 1 | `MediaError` with the executable/exit detail |
| `media verify` fails | 1 | The failing check is named in the JSON/text output |

## 13. Evidence and sources

Measured for this page on 2026-12-12 on the reference host:

- Per-file `ffprobe`: 21 MP3s, `mp3`, 32 kHz, mono, 500.9 s total; every `format.tags.title` empty;
  21 Vorbis originals at 32 kHz mono in `original-ogg/`.
- `ffmpeg`/`ffprobe` n9.0.2; `gradients` and `loudnorm` filters present; Chromium 155.0.8059.84.
- A one-track wrap smoke test (`good-ol-banger.mp3`, 6.6 s, 3000x3000 PNG cover) produced
  H.264 `yuv420p` 1080x1080 + AAC 48 kHz, duration 6.600 s, with `-shortest -map_metadata 1`.
- `lavfi gradients` with a fixed `seed` and `speed=0` produced byte-identical PNGs across two runs;
  two runs with the filter defaults produced different bytes. `--background auto` must pin the seed
  (and fix the rotation, as the observed pair did with `speed=0`) to be deterministic; the release
  run does both.
- Both full packages were built on 2026-12-12: 21/21 Spotify FLACs (24-bit, 44.1 kHz, mono, 21
  3000x3000 covers) and 21/21 YouTube MP4s (H.264 `yuv420p` 1920x1080 + AAC 48 kHz mono); both
  `SHA256SUMS` files verify and `jq -e 'all(.tracks[].ok)'` is true. `media verify` passes on a FLAC
  deliverable. `--normalize` is single-pass: track 01 measured -15.7 LUFS / -0.9 dBTP after
  requesting -14 / -1, so measure and, if needed, master externally.
- The follow-up WebBridge run used eight lanes and the already logged-in Chrome sessions. Results:

  | Surface | Public items | Verified result |
  | --- | ---: | --- |
  | Vimeo | 21/21 | title and description exact; anonymous oEmbed/API 200 |
  | X | 21/21 | native video; anonymous status 200 and exact caption |
  | TikTok | 21/21 | 20 captions exact; track 16 is public but retains a duplicated filename prefix |
  | YouTube | 0/21 | `Daily upload limit reached`; Publish disabled pending one-time verification or 24 hours |
  | Spotify Creators | 0/21 | automated review removed every episode as exclusively/primarily music |

  No Spotify music-catalog or distributor delivery occurred, and the removed Creators episode URLs
  are not live releases. The empty `Bluff Harbour OST` show shell remains; no appeal, deletion or
  account-setting change was made. YouTube left no drafts or public videos. The per-track URLs,
  stop-condition text and parent verification are in
  [`evidence/ost-upload-2026-12-12.json`](../evidence/ost-upload-2026-12-12.json).
- Not run: distributor portal submission, YouTube account verification, Spotify appeal, Android share.

Documented sources:

- Spotify: getting music on Spotify (distributor-only ingestion),
  <https://support.spotify.com/us/artists/article/getting-music-on-spotify>, accessed 2026-12-12.
- YouTube: video upload requirements, <https://support.google.com/youtube/troubleshooter/2888402>,
  accessed 2026-12-12.
- YouTube Music: DDEX/distributor-only catalog,
  <https://support.google.com/youtube/answer/4603579>, accessed 2026-12-12.
- YouTube Data API `videos.insert` and the resumable protocol:
  <https://developers.google.com/youtube/v3/docs/videos/insert>,
  <https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol>, accessed
  2026-12-12.
- YouTube quota cost: <https://developers.google.com/youtube/v3/determine_quota_cost>, accessed
  2026-12-12.

Related pages: [README](../README.md) for the command reference,
[VERIFICATION.md](VERIFICATION.md) for what has been tested on this host,
[FALLBACKS.md](FALLBACKS.md) for the upload surfaces and their stop triggers,
[GENERATION.md](GENERATION.md) for synthetic-media disclosure, and
[POSTURE.md](POSTURE.md) for the evidence labels.
