# YouTube

[Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [Music releases](#music-releases) · [API commands](#api-commands) · [UI and fallbacks](#ui-and-fallbacks) · [Success evidence](#success-evidence) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

## Lifecycle

1. **Access.** The operator creates a Google Cloud project and OAuth client and grants a scope. `youtube.upload` covers `videos.insert` and `thumbnails.set`. Captions need `youtube.force-ssl` or `youtubepartner`. `playlistItems.insert` needs `youtube`, `youtube.force-ssl` or `youtubepartner`. [documented]
2. **Quota.** `videos.insert` draws on its own Video Uploads bucket: 1 unit per call, with a default of 100 uploads per day and 100 per minute per project. Other methods share the general bucket. [documented, granular buckets since 2026-06-01]
3. **Upload.** A resumable session starts with `POST …/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,…`. The session URI comes back in `Location`. Send the bytes with `PUT`. A `308` with `Range` means resume is possible. Retry 500/502/503/504 with backoff. An expired session returns 404. Any chunks must be multiples of 256 KB, and chunking is discouraged. [documented]
4. **Processing.** Poll `videos.list?part=status,processingDetails` (owner-only). `status.uploadStatus` is one of `uploaded|processed|failed|rejected|deleted`, with `failureReason` and `rejectionReason`. `processingDetails.processingStatus` is one of `processing|succeeded|failed|terminated`. `fileDetails` becomes available after processing. [documented]
5. **Post-processing parts.** These follow processing: `thumbnails.set` (required order for Shorts), `captions.insert` and `playlistItems.insert`.
6. **Visibility.** **Revision history 2026-11-02:** videos from unverified API projects are no longer locked to private, which reverses the 2020-07-28 rule. If `status.privacyStatus` is omitted, the video defaults to `public`. Some creator account settings can default uploads to `private` instead. The CLI must send privacy explicitly. Public success is confirmed only by the platform's `privacyStatus` plus processing `succeeded`. [documented]

## Deliverables

| Part | Native representation | API field / endpoint | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File; YouTube re-encodes | `videos.insert` media, MIME `video/*` or `application/octet-stream` | MOV, MPEG-1/2, MP4, MPG, AVI, WMV, MPEGPS, FLV, 3GPP, WebM, DNxHR, ProRes, CineForm, HEVC | documented |
| Video stream | Re-encoded | n/a | Recommended H.264 High, progressive, closed GOP (half the frame rate), 4:2:0, VBR, native frame rate (24–60 common), BT.709 SDR; full range is converted to limited | documented (recommendation) |
| Audio stream | Re-encoded | n/a | Recommended AAC-LC or Opus, 48 kHz, stereo or stereo + 5.1 | documented (recommendation) |
| Size / duration | — | — | API: 256 GiB. Help: 256 GB or 12 h, whichever is less. 15 min unless the account is verified. | documented |
| Shorts | Classified automatically | no flag | Square/vertical and ≤3 min. Over 1 min with an active claim is blocked globally. | documented |
| Title | Text | `snippet.title` | ≤100 chars, no `<` `>`. Defaults to the `Slug` header or "unknown". | documented |
| Description | Text | `snippet.description` | ≤5000 chars, no `<` `>`. Clickable links depend on channel eligibility. | documented |
| Chapters | Timestamps in the description, starting `00:00` | `snippet.description` | — | documented |
| Tags | String list | `snippet.tags[]` | 500 total, counted with separators, +2 for quoted spaces. Long, 1-char Latin and duplicate tags are dropped silently. | documented |
| Category | ID | `snippet.categoryId` (`videoCategories.list`) | Omitted → default category | documented |
| Language | BCP-47 | `snippet.defaultLanguage`, `snippet.defaultAudioLanguage`, `localizations` | `defaultLanguage` is required when setting localizations | documented |
| Cover | JPEG/PNG bytes, separate upload | `POST …/upload/youtube/v3/thumbnails/set?videoId=` | ≤50 MiB (2 MiB Movies, ≥4 bytes). Shorts: after `processingStatus=succeeded`. | documented (50 MiB since 2026-09-14; Shorts since 2026-11-03) |
| Captions | Sidecar file per language track | `POST …/upload/youtube/v3/captions` with `snippet.videoId`, `language`, `name` (≤150 bytes), `isDraft` | ≤20 MiB and must include timing. Formats: SRT, SBV/SUB, WebVTT, TTML/DFXP, SCC, SAMI and others. | documented |
| Playlist | Separate resource | `playlistItems.insert` `snippet.playlistId`, `resourceId.videoId`, `position` | Not settable through `videos.insert` | documented |
| Privacy | Enum | `status.privacyStatus` `public|unlisted|private` | Omitted → public (2026-11-02) | documented |
| Schedule | ISO 8601 | `status.publishAt` | Needs `private` on a never-published video. A past time publishes immediately. | documented |
| Audience | Boolean | `status.selfDeclaredMadeForKids` (`madeForKids` is output only) | Omitted values are not overwritten (2026-10-15) | documented |
| Age restriction | `contentDetails.contentRating.ytRating=ytAgeRestricted` | **not writable** via `videos.insert` (writable parts are brandPartner, localizations, paidProductPlacementDetails, recordingDetails, snippet, status) | Set it in YouTube Studio | documented / `operator_required` |
| Disclosures | Booleans | `status.containsSyntheticMedia`, `paidProductPlacementDetails.hasPaidProductPlacement`, `brandPartner.channelId|channelHandle` | Paid placement **no longer defaults to false** (2026-11-16). Send `false` explicitly. | documented |
| Rights / licence | Enum | `status.license` `youtube|creativeCommon`, `status.embeddable`, `status.publicStatsViewable` | Content ID claims arrive after upload | documented |
| Notify | Query parameter | `notifySubscribers=true|false` | Default true | documented |
| Recording | ISO date | `recordingDetails.recordingDate` | Location fields are deprecated and cleared | documented |

## Music releases

YouTube does not accept an audio file as a video upload: `videos.insert` media is `video/*`, and the supported-formats list contains only video containers — no MP3, WAV, FLAC or OGG row. [documented: https://support.google.com/youtube/troubleshooter/2888402] YouTube Music's audio catalog is delivered by DDEX/distributor partners, not by a public upload, so the only public YouTube surface for an OST is a **wrapped video**: the track's audio on a static cover image, encoded as H.264 + AAC in MP4. [documented: https://support.google.com/youtube/answer/4603579]

`platforms/youtube.json` carries this in its additive `music` block: `role: wrap_video`, `accepted_containers: [mp4, mov]`, `audio_codecs: [aac]`, `sample_rate: 48000`, `cover: 3840x2160 jpg/png <= 52428800 bytes`, `wrap: {frame: landscape, container: mp4}`. A profile *without* a `music` block keeps the video-only behavior, and a distributor-role profile would instead deliver audio files only.

### Commands

```bash
# One track: audio on the still cover, optional editorial loudness normalization.
media render "$MUSIC_DIR/01 - Track.mp3" --platform youtube --cover cover.jpg --normalize --out "01 - Track.mp4"

# Whole folder: one wrapped video per track plus release.json, release.csv and SHA256SUMS.
media release --source "$MUSIC_DIR" --platform youtube --out build/ost-youtube \
  --background auto --normalize --recursive

# Inspect the decision first: kind wrap, action transcode,
# reason "audio-only input wrapped on a still cover image", H.264 + AAC 48 kHz.
media plan "$MUSIC_DIR/01 - Track.mp3" --platform youtube
```

- `media release` writes `video/NN - Title.mp4` for this profile, with `release.json` (kind `media-release`, schema_version 1), `release.csv` (`file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`) and `SHA256SUMS`. Per-track failures do not abort the batch; the command exits `1` if any track failed and `0` when all succeeded.
- `--normalize` adds `loudnorm=I=-14:TP=-1:LRA=11`. That is an **editorial** mastering target, not a documented YouTube reject bound: YouTube re-encodes and normalizes playback. Normalization is opt-in and recorded in the manifest as `normalize.{lufs,true_peak}`.
- A raw audio file on `media upload ... --kind audio` (or `--kind auto` when ffprobe finds no video stream) is refused on this platform as `invalid_arguments`, with the hint `media render SONG --platform <id> --cover ART --out OUT.mp4`.
- None of these commands was executed by this writer: the values are the documented bounds plus the designed code path. `evidence` for the profile stays `documented`, never `empirically_tested`.

### Metadata

| Field | Value for a music release | Evidence |
| --- | --- | --- |
| `snippet.categoryId` | `"10"` (Music); confirm with `videoCategories.list` for the target region | documented (https://developers.google.com/youtube/v3/docs/videoCategories/list) |
| `status.privacyStatus` | explicit `public`, `unlisted` or `private`; never omitted (omitted means public since 2026-11-02) | documented |
| `status.publishAt` | only with `privacyStatus=private` on a never-published video | documented |
| `snippet.title` | <=100 chars, no `<` `>`; the track title, e.g. `01 - Title` | documented |
| `snippet.description` | <=5000 chars, no `<` `>`; artist, album, track number, credits and rights | documented |
| `snippet.tags[]` | <=500 chars total, counted with separators | documented |
| `status.selfDeclaredMadeForKids` | explicit boolean | documented |
| `status.containsSyntheticMedia` | `false` for an operator's non-generated audio, even when the still cover is composed locally with ffmpeg; `true` only when the audio or clip is realistic synthetic content | documented (https://developers.google.com/youtube/v3/docs/videos) |
| `paidProductPlacementDetails.hasPaidProductPlacement` | send `false` explicitly; no default since 2026-11-16 | documented |

A release is one video per track: the video resource has no album, track-number or ISRC field. Album context and rights go in the title and description, and `release.csv`'s `isrc`/`upc` columns are distributor-side bookkeeping, not a YouTube field.

### Upload surfaces

Every surface is a dry-run plan unless `--execute --yes` is passed, and none of them publishes.

| Surface | Command | Stops at | Publication |
| --- | --- | --- | --- |
| API | `media upload api --platform youtube --file "01 - Track.mp4" --kind video` | resumable `videos.insert`; token read from `--token-env YOUTUBE_ACCESS_TOKEN`, never printed | upload receipt only; a video ID is not a public video |
| WebBridge | `media upload webbridge attach --platform youtube --file "01 - Track.mp4" --kind video --execute --yes` | setting the file on the upload input of an operator-attached Studio tab (`https://studio.youtube.com/`, hosts `studio.youtube.com`, `www.youtube.com`, `youtube.com`) | operator sets details and publishes |
| agent-browser | `media upload agent-browser attach --platform youtube --file "01 - Track.mp4" --kind video --execute --yes` | the upload dialog in an isolated browser profile | operator logs in and publishes |
| Android | `media upload android share --file "01 - Track.mp4" --kind video --execute --yes` | `ACTION_SEND` share to the YouTube app (default package pin), file pushed to `/sdcard/Download/trndsttr-media` | user completes details and publishes in the app |

- `--kind` accepts `auto`, `video` or `audio`; `auto` probes the file and infers audio when no video stream exists. This profile refuses audio with `invalid_arguments`, and Spotify (distributor role) refuses browser/Android audio with `operator_required` because no ingest input exists; package building there is `media release`.
- The API path needs a Google OAuth client with the `youtube.upload` scope; `clients.youtube` is imported optionally, so the rest of the CLI works without it.
- Success evidence is unchanged from [Success evidence](#success-evidence): a wrapped track is transferred when `videos.insert` returns an id with `status.uploadStatus=uploaded`, processed when `processingDetails.processingStatus=succeeded`, and public only when `status.privacyStatus=public` (with any `publishAt` passed). The 2026-12-12 WebBridge run transferred the first wrapped track into Studio, but both lanes stopped at
`Daily upload limit reached` with Publish disabled. No OST video was published and no draft remained;
one-time account verification or the platform's 24-hour wait is required.

## API commands

Each command reads its token from the environment, so no secret is ever inlined. None of them was executed by this writer.

```bash
# 1) start resumable session (metadata + explicit privacy)
curl -sS -D - -o /dev/null -X POST \
  "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails" \
  -H "Authorization: Bearer $YOUTUBE_ACCESS_TOKEN" \
  -H "Content-Type: application/json; charset=UTF-8" \
  -H "X-Upload-Content-Length: $(stat -c%s OUT.mp4)" \
  -H "X-Upload-Content-Type: video/mp4" \
  -d '{"snippet":{"title":"T","description":"00:00 Intro\n01:10 Part 2","tags":["a"],"categoryId":"22","defaultLanguage":"en"},
       "status":{"privacyStatus":"private","selfDeclaredMadeForKids":false,"containsSyntheticMedia":false,"license":"youtube"},
       "paidProductPlacementDetails":{"hasPaidProductPlacement":false}}'
# 2) PUT bytes to the Location URI
curl -sS -X PUT "$SESSION_URI" -H "Authorization: Bearer $YOUTUBE_ACCESS_TOKEN" \
  -H "Content-Type: video/mp4" --data-binary @OUT.mp4
# 3) poll processing
curl -sS "https://www.googleapis.com/youtube/v3/videos?part=status,processingDetails&id=$VIDEO_ID" \
  -H "Authorization: Bearer $YOUTUBE_ACCESS_TOKEN"
# 4) thumbnail, caption
curl -sS -X POST "https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=$VIDEO_ID" \
  -H "Authorization: Bearer $YOUTUBE_ACCESS_TOKEN" -H "Content-Type: image/jpeg" --data-binary @poster.jpg
```

`captions.insert` is a multipart upload: a JSON `snippet` part plus the file part. Use a Google API client library, or build `multipart/related` by hand. No official YouTube upload CLI was found, so the maintained route is the official client libraries.

## UI and fallbacks

- **YouTube Studio web** at `https://studio.youtube.com` → Create → Upload videos → file dialog. This is the place for age restriction, the altered-content toggle, Shorts thumbnail checks and Studio-only checks. `[UNVERIFIED UI]`: no selectors were recorded.
  - *parent-observed:* the Kimi WebBridge daemon is connected, and a YouTube Studio tab was opened for recon with no upload started.
  - *parent/lead-observed:* `agent-browser read https://www.youtube.com/upload` in an isolated profile landed on Google sign-in.
- **Android (Andypip):** *parent-observed:* `emulator-5590` runs the official YouTube app 20.10.41 and Chrome. The upload flow was not exercised.
- **Upload success** requires the video ID with `processingStatus=succeeded` and the expected `privacyStatus`, or the Studio Content row showing the same.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | `videos.insert` returns a `Video.id`, and `status.uploadStatus=uploaded` |
| Processed | `status.uploadStatus=processed` **and** `processingDetails.processingStatus=succeeded`, with no `failureReason`, `rejectionReason` or `processingFailureReason` |
| Public | `status.privacyStatus=public` and any `publishAt` has passed. A lookup with only an API key must still return the item. `unlisted` does not count as public. |

```bash
# Processed (owner OAuth; processingDetails is visible to the owner only; videos.list costs 1 unit, so do not poll every second)
curl -sS -G https://youtube.googleapis.com/youtube/v3/videos \
  --data-urlencode 'part=status,processingDetails' --data-urlencode "id=$VIDEO_ID" \
  -H "Authorization: Bearer $YOUTUBE_ACCESS_TOKEN"
# Public (API key only: proves the video is visible to anyone)
curl -sS -G https://youtube.googleapis.com/youtube/v3/videos \
  --data-urlencode 'part=status' --data-urlencode "id=$VIDEO_ID" --data-urlencode "key=$YOUTUBE_API_KEY"
```

Source: https://developers.google.com/youtube/v3/docs/videos/list (Authorization, Query parameters), together with the `status.*` and `processingDetails.*` fields above.

## Conflicts and open items

- Older tools assume the July 2020 private lock and treat a missing privacy value as private. That is now false: a missing value means public.
- Help says "256 GB"; the API says "256 GiB". `max_bytes` uses the API's GiB value.
- Custom-thumbnail feature eligibility was not re-verified.
- The caption MIME list (`text/xml`, `*/*`) is broader than the format help list. Formats beyond SRT/VTT are untested.

## Generated assets

Assets from `media generate` carry `<asset>.generation.json`; pass them to `media metadata --generated MANIFEST` so the output gains a `synthetic_media` section (profile key `generation`).

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | `status.containsSyntheticMedia` = `true` | api | documented |
| Cover image | 3840x2160 jpg/png, ≤ 52428800 bytes | `thumbnails.set` | documented |
| Generated clip | 1920x1080 (16:9, `default_frame`), ≤ 43200 s; then probe/plan/render/verify | — | documented |

- Disclosure: Boolean in the writable status part of videos.insert/videos.update; discloses realistic Altered or Synthetic (A/S) content. Echoed in write responses but not returned by videos.list, so it cannot be read back. Studio counterpart: 'AI use' under Attributes (https://support.google.com/youtube/answer/14328491); that page exempts AI-made thumbnails/titles as production assistance, so the flag matters when the clip or audio is realistic synthetic content. This pipeline sets it whenever any generated asset is used (conservative). Source: https://developers.google.com/youtube/v3/docs/videos
- Cover: Help (2026-12-11): 'resolution of 3840 x 2160 pixels for videos and 2160 x 3840 for Shorts', minimum width 640, JPG or PNG, 16:9. thumbnails.set: image/jpeg|image/png, max 50 MiB (2 MiB for Movies category). Source: https://support.google.com/youtube/answer/72431?hl=en

## Sources

- https://developers.google.com/youtube/v3/revision_history: Nov 16, Nov 3, Nov 2, Oct 15, Sep 14, Jun 1, 2026
- https://developers.google.com/youtube/v3/docs/videos/insert: method description, query parameters, scopes
- https://developers.google.com/youtube/v3/docs/videos: Video resource fields
- https://developers.google.com/youtube/v3/docs/thumbnails/set: method description, scopes
- https://developers.google.com/youtube/v3/docs/captions/insert: method description, scopes
- https://developers.google.com/youtube/v3/docs/playlistItems/insert: method description, scopes
- https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol: steps 1–4, chunks
- https://support.google.com/youtube/answer/71673?hl=en: length limit, maximum upload size
- https://support.google.com/youtube/answer/1722171?hl=en: encoding settings, color space
- https://support.google.com/youtube/troubleshooter/2888402?hl=en: supported formats
- https://support.google.com/youtube/answer/2734698?hl=en: caption formats
- https://support.google.com/youtube/answer/15424877?hl=en: three-minute Shorts
- https://support.google.com/youtube/answer/4603579: YouTube Music audio catalog delivery (DDEX/partner-only, no public track upload)
- https://developers.google.com/youtube/v3/docs/videoCategories/list: category ids (10 = Music)
