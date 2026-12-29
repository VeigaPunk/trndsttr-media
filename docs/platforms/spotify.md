# Spotify

[Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [API commands](#api-commands) · [UI and fallbacks](#ui-and-fallbacks) · [Success evidence](#success-evidence) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

Spotify is a **distributor-only** target. Spotify has no public audio upload API and no artist-facing audio uploader: a release reaches the catalog when a distributor (or the artist's label) delivers it. This CLI therefore builds a distributor-ready package — audio masters, a 1:1 cover and a metadata CSV — and stops there. It cannot submit to Spotify, and nothing on this page is a publication.

## Lifecycle

1. **Access.** No Spotify account or OAuth scope grants audio ingestion. The Web API's only upload scope is `ugc-image-upload`, whose only endpoint is "Add Custom Playlist Cover Image"; there is no audio, release or delivery scope or endpoint. [documented — Web API scopes]
2. **Distributor.** The operator picks a distributor from Spotify's Provider Directory ("a list of our preferred and recommended providers"). "Distributors handle music distribution and pay streaming royalties"; a signed artist's label likely already delivers. Distributor onboarding, fees, terms and rights declarations are `operator_required`. [documented]
3. **Package.** `media release` builds the deliverable from a source folder: one FLAC per track at the profile target (FLAC is the default; 24-bit WAV is avoided because FFmpeg writes it as `WAVE_FORMAT_EXTENSIBLE`, which this profile's WAV rule rejects), a 3000x3000 JPG/PNG cover, `release.csv` for the distributor's metadata form, `release.json` and `SHA256SUMS`. Everything in this step is local and offline. [documented for the rules; the 21-track OST build was run on 2026-12-12]
4. **Delivery.** The operator uploads the package through the distributor's own portal. The distributor performs QC, encodes metadata to the delivery spec (DDEX/XML or its own pipeline), and delivers to Spotify. Spotify needs 5 business days to get new music live. [documented]
5. **Status.** Labels and distributors with a direct Spotify licence or Merlin Network membership read delivery status, start/end dates, territory rights and pre-release artist/album/track URIs in Spotify for Music Providers. Ordinary artists rely on the distributor's dashboard and Spotify for Artists. [documented]
6. **Release date.** Availability is set per territory and the live date is a distributor field; a live date at least 7 days out is recommended for playlist pitching. [documented]
7. **Playback.** Spotify normalizes playback to -14 dB LUFS (ITU 1770) and applies loudness normalization to both compressed and lossless playback. The master is not rewritten. [documented]

## Deliverables

| Part | Native representation | Where it is set | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Audio container | FLAC or WAV file, one per track | Distributor package | FLAC "strongly preferred"; WAV accepted if it meets the same requirements | documented |
| WAV structure | RIFF/WAVE PCM | Inside the WAV file | Format code `0x0001` (`WAVE_FORMAT_PCM`), **not** `0xFFFE` (`WAVE_FORMAT_EXTENSIBLE`); valid `fmt`/`data` subchunks; only audio data after the data subchunk; full tracks only, sample clips refused | documented |
| Sample rate | Integer Hz | Audio file + distributor metadata | 44.1 kHz or higher; do not downsample before delivery; delivered files above 44.1 kHz are capped internally at 44.1 kHz for lossless | documented |
| Bit depth | 16 or 24 bit | Audio file + distributor metadata | 24-bit when it is the native master; 16-bit only when no higher-depth master exists | documented |
| Channels | Stereo (2-channel) | Audio file | Mono and multichannel masters are not accepted as the delivery master | documented |
| Loudness | Integrated LUFS | Mastering target | Target -14 dB integrated LUFS; playback is normalized to -14 LUFS (ITU 1770), album-wide | documented |
| True peak | dBTP | Mastering target | Keep True Peak below -1 dBTP, and below -2 dBTP when the master is louder than -14 LUFS | documented |
| Cover art | 1:1 image | Distributor package | 1:1, 640–10000 px wide and tall, sRGB, 24 bits per pixel, TIFF/PNG/JPG with lossless encoding, no upscaling, no embedded colour profile or orientation metadata. This pipeline targets **3000x3000** (a distributor convention inside that range, not a Spotify-documented exact size) and emits JPG/PNG. | documented (bounds) / convention (3000) |
| Title | Text | Distributor metadata | Set by the label or distributor; Spotify displays exactly what is delivered. No artist-facing character limit is documented, so `metadata.title_max_chars` is null. | documented (ownership) / unknown (limit) |
| Artist | Text | Distributor metadata | All contributing artists; one name per field; consistent spelling; no SEO terms such as "Christmas Hits" | documented |
| Explicit | Flag | Distributor metadata | Mark explicit tracks explicit; Spotify adds the E icon and it must not be put in the title | documented |
| Release date | Date | Distributor metadata | Spotify needs 5 business days to go live; a live date 7+ days out is recommended for pitching | documented |
| Territories | Country list or worldwide | Distributor metadata | Per-country availability or worldwide | documented |
| ISRC / UPC | Identifiers | Distributor metadata | Spotify issues neither here; the distributor/label supplies them (**[INFERENCE]** — no Spotify page read here states who assigns them). `release.csv` carries the columns. | unknown |
| AI credits | Per-role flags | Distributor portal (beta) | Only certain distributors support AI credits; mobile listeners only; not a track-level label | documented |
| Video | MP4 and others | Spotify for Artists, **not** this pipeline | Video & Visuals → Upload Video: landscape 16:9, >30 s, <20 min, <50 GB, ≥1920x1080. Video-only; it cannot deliver an audio track. | documented / not an audio deliverable |
| Captions, chapters, playlists, privacy, tags, description, category | — | none | No field exists on the audio path | unavailable |

## API commands

There is no Spotify API for this. The commands below build and verify the distributor package; **none was executed by this writer**, and the distributor upload is an operator step.

```bash
# 1) build the whole release package (distributor role -> audio/NN - Title.flac)
media release --source /home/vgpnk/Music/ost --platform spotify \
  --artist "ARTIST NAME" --out dist/ost-spotify --cover-dir covers --normalize

# 2) one track: inspect the plan (no video stream is expected), then render
media plan "/home/vgpnk/Music/ost/01 Song.mp3" --platform spotify --cover covers/01-song.png
media render "/home/vgpnk/Music/ost/01 Song.mp3" --platform spotify \
  --out "dist/ost-spotify/audio/01 - Song.flac" --cover covers/01-song.png --normalize

# 3) verify the deliverable (audio-only checks: no video stream required)
media verify "dist/ost-spotify/audio/01 - Song.flac" --platform spotify --json

# 4) prove the local package is intact
sha256sum -c dist/ost-spotify/SHA256SUMS
```

What the package contains:

```text
dist/ost-spotify/
  audio/01 - Song.flac       # FLAC 24-bit, 44100 Hz, mono or stereo, loudnorm when --normalize
  audio/02 - Other.flac
  covers/01-song.jpg         # 3000x3000, one per track
  release.json               # kind=media-release, schema_version=1, platform=spotify, tracks[], checks, evidence
  release.csv                # file,title,artist,duration_seconds,isrc,upc,explicit,language,genre
  SHA256SUMS                 # sha256 of every other package file
```

`media upload` surfaces are honest here: `media upload --platform spotify --kind audio …` returns `operator_required` because no Spotify ingest input exists — the deliverable is `media release`, not an upload. Browser, `agent-browser` and Android surfaces have the same answer.

Operator steps (all `operator_required`, none automated by this CLI):

1. Choose a distributor from https://artists.spotify.com/providers and read its own audio/artwork spec — it may be stricter than Spotify's.
2. Create the release in the distributor portal; upload the files from `audio/` and the cover; copy the metadata from `release.csv`.
3. Confirm or let the distributor assign ISRC/UPC, and register the explicit flag, language and genre.
4. Set the live date at least 5 business days out (7+ days if pitching) and choose territories.
5. Submit and record the distributor's release/upload ID.
6. Read status back from the distributor dashboard, or from Spotify for Music Providers when the operator has a direct licence or Merlin membership.
7. After the release date, check the public track page and artist profile (see Success evidence).

## UI and fallbacks

- **Distributor portal (web).** The only real ingestion path. Login, 2FA, tax/rights declarations and the upload form are `operator_required`. `[UNVERIFIED UI]`: no selectors were recorded; each distributor's flow differs.
- **Spotify for Artists** at `https://artists.spotify.com`. Shows the artist profile, release/audience data, and — under Video & Visuals → Upload Video — the *video* uploader. It is **not** an audio uploader: a track cannot be delivered from here. `[UNVERIFIED UI]` for this host.
- **Spotify for Music Providers.** Status console for direct-licence labels and Merlin members only; not reachable for an independent artist and not an ingestion API.
- **Android (Andypip).** The Spotify app cannot deliver music to the catalog; there is no mobile fallback. `[documented: no mobile ingestion path exists]`
- Fallback order when the operator's distributor has no usable portal: another Provider Directory distributor → the artist's label → nothing. There is no CLI or API fallback, and this repo's `webbridge`/`agent-browser`/`android` surfaces must return `operator_required` for Spotify audio rather than pretend to upload.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The distributor portal shows the release with its upload/delivery ID in a received/QC state, and locally `sha256sum -c dist/ost-spotify/SHA256SUMS` passes with every `release.json` track `ok: true`. A local package plus a distributor receipt is still not delivery to Spotify. |
| Processed | The distributor reports the release as delivered/accepted, or — with a direct licence or Merlin membership — Spotify for Music Providers shows the release with its status, start/end dates, territory rights and artist/album/track URIs. Encoding errors appear under "Past deliveries". |
| Public | The live date has passed and the track page (`https://open.spotify.com/track/<id>`, or the release/album URI) is reachable and playable by a logged-in listener in a delivered territory, and the release appears on the artist's public profile. Playback loudness is the delivered master adjusted to -14 LUFS, not the master's own level. |

```bash
# Local package integrity (proves what was built, not what Spotify has)
sha256sum -c dist/ost-spotify/SHA256SUMS
# Local audio structure of one deliverable
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,bits_per_raw_sample \
  -of json "dist/ost-spotify/audio/01 - Song.flac"
```

An HTTP 200 on an `open.spotify.com` page, a distributor "upload complete" toast, or a green progress bar is not public success: geographic availability, account state and release date all gate playback.

## Live Creators attempt (2026-12-12)

A WebBridge run created a separate `Bluff Harbour OST` show and published 21 audio episodes through
Spotify for Creators. Spotify's automated review then removed every episode with the stated reason:
"Content that appears to be exclusively or primarily music is automatically taken down." The show has
no public episodes. This was podcast ingestion, not a distributor delivery or a music-catalog release;
it is not a workaround for the required distributor path. No appeal or re-upload was attempted.

## Conflicts and open items

- **3000x3000 is not Spotify's number.** Spotify documents a range (640–10000 px, 1:1, sRGB, 24 bpp, TIFF/PNG/JPG lossless). 3000x3000 comes from distributor conventions and is kept as the pipeline target because distributors commonly require it; the profile notes say so, and `generation.targets.cover.evidence` is labelled for the documented bounds only.
- **Fixed 44100 Hz vs "44.1 kHz or higher".** The frozen profile target is 44100, so a native 48/96 kHz master is re-sampled by the pipeline, while Spotify asks for the native rate and does its own downsampling. Destination is the same 44.1 kHz ceiling for lossless, but the extra conversion is avoidable — a 44.1 kHz/24-bit source takes `audio_passthrough` instead.
- **Fixed 24-bit vs native 16-bit masters.** Spotify accepts 16-bit when it is the only master; the 24-bit target re-encodes such a track upward (no quality gain, no quality loss). The alternative is delivering the 16-bit master outside this pipeline.
- **Cover formats.** Spotify also accepts TIFF; this profile and `compose` emit JPG/PNG only, so a TIFF is out of scope.
- **Loudness is playback-side and album-wide.** Delivering a -14 LUFS/-1 dBTP master is a mastering target, not a guarantee: Spotify normalizes the album together and Premium listeners can pick Loud (-11) / Normal (-14) / Quiet (-19).
- **No byte or duration limit is documented** for masters, so `max_bytes` and `max_duration_seconds` are null (unknown), not unlimited. Duration is measured locally for `release.csv`.
- **The CLI cannot submit and cannot read Spotify status.** There is no endpoint, no credential and no receipt; `upload.py` must answer `operator_required` for Spotify audio.
- **Spotify for Artists video upload is a trap for audio releases.** It is landscape 16:9 video-only, limited by country and artist eligibility; routing an OST MP3 there cannot produce a catalog track.
- **Limits that are null** (`metadata.title_max_chars`, `description_max_chars`, `tags_max_chars`) exist because Spotify publishes no artist-facing limits; the distributor's form may impose its own.

## Generated assets

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | none — no Spotify-side field; `generation.disclosure` is `surface: "none"`, `field: null`, `value: null` | none | unavailable |
| Cover image | 3000x3000 jpg/png (Spotify bounds 640–10000 px, 1:1, sRGB, 24 bpp) | distributor package | documented (bounds) |
| Generated clip | 3000x3000, aspect 1:1, `max_seconds: null` — the audio profile has no video deliverable; Spotify's only video surface is landscape 16:9 and video-only | — | unavailable |

- Disclosure: no Spotify field exists for audio. AI credits are added "through your distributor when you upload your music" (beta, only certain distributors, per-role, mobile-only). `surface: "none"` means the operator's distributor may collect the disclosure; nothing is sent to Spotify by this CLI. Source: https://support.spotify.com/us/artists/article/ai-credits
- Cover: Spotify's rule is 1:1, 640–10000 px, sRGB, 24 bits per pixel, TIFF/PNG/JPG lossless, no upscaling, no embedded colour profile or orientation metadata; 3000x3000 is the distributor-convention target used here. Source: https://support.spotify.com/us/artists/article/cover-art-requirements

## Sources

- https://support.spotify.com/us/artists/article/getting-music-on-spotify: work with a distributor; distributors handle distribution and royalties
- https://artists.spotify.com/providers: Provider Directory, preferred and recommended providers, artist and label distributors
- https://support.spotify.com/us/artists/article/uploading-videos: Spotify for Artists video upload (16:9, >30 s, <20 min, <50 GB, ≥1920x1080); labels/distributors remain the primary delivery path
- https://support.spotify.com/us/artists/article/audio-file-formats: FLAC preferred, WAV accepted; 44.1 kHz+, 24-bit native, stereo; WAV format-code rules; 44.1 kHz/24-bit internal cap
- https://support.spotify.com/us/artists/article/loudness-normalization: -14 LUFS ITU 1770 playback normalization; mastering tips -14 LUFS / -1 dBTP (-2 dBTP when louder)
- https://support.spotify.com/us/artists/article/cover-art-requirements: 640–10000 px, 1:1, sRGB, 24 bits per pixel, TIFF/PNG/JPG lossless
- https://support.spotify.com/us/artists/article/ai-credits: AI credits via the distributor (beta, certain distributors, per-role, mobile only)
- https://support.spotify.com/us/artists/article/metadata-formatting-guidelines: metadata set by label/distributor; artist roles; live date; country availability; explicit tags
- https://support.spotify.com/us/artists/article/checking-music-status-on-spotify: Spotify for Music Providers — status, rights, URIs for direct-licence labels and Merlin members
- https://support.spotify.com/us/artists/article/music-not-live-on-release-day: 5 business days to go live; delivery/encoding checks
- https://developer.spotify.com/documentation/web-api/concepts/scopes: only upload scope is ugc-image-upload ("Add Custom Playlist Cover Image"); no audio scope
