# Platform deliverables

One page per target. Each page maps every native deliverable part: streams, container, cover, captions, chapters, metadata, audience and rights, privacy and scheduling, access and quota, and processing state. Each part names its official API field or the UI step, and gives the evidence label. All sources were accessed 2026-12-09 unless the page states otherwise. `media channels` prints what each API needs and what is still missing. The machine-readable copy for `media plan|verify|metadata` is in [`platforms/<id>.json`](../../platforms/).

| Platform | Official upload API | Public post from this CLI | Default frame (editorial) | Page |
| --- | --- | --- | --- | --- |
| YouTube | Data API v3 `videos.insert` | Possible once the operator grants OAuth. Omitted privacy defaults to **public**, so always pass `privacyStatus`. | landscape | [youtube.md](youtube.md) |
| Vimeo | API 3.4 `POST /me/videos` (tus) | Possible with upload access and the `upload`+`edit` scopes | landscape | [vimeo.md](vimeo.md) |
| TikTok | Content Posting API (Direct Post / Upload to inbox) | Direct Post is `SELF_ONLY` until audited, and a personal uploader is not an eligible audit use. Inbox draft is the honest route, and `--privacy draft` takes it. | portrait | [tiktok.md](tiktok.md) |
| X | API v2 chunked `/2/media/upload/*` + `POST /2/tweets` | Possible. Limits follow the posting user's Premium status. | portrait | [x.md](x.md) |
| Instagram Reels | Graph API resumable container + `media_publish` | Needs a professional account and Facebook Login | portrait | [instagram.md](instagram.md) |
| Facebook Reels | Graph API `/{page}/video_reels` | Pages only; 3 to 90 seconds | portrait | [facebook.md](facebook.md) |
| LinkedIn | Videos API + Posts API | As a person or a company page | landscape | [linkedin.md](linkedin.md) |
| Bluesky | `app.bsky.video.uploadVideo` + `createRecord` | App password is enough; no review | landscape | [bluesky.md](bluesky.md) |
| Mastodon | `/api/v2/media` + `/api/v1/statuses` | User token is enough; no review | landscape | [mastodon.md](mastodon.md) |
| Telegram | Bot API `sendVideo` | Bot token is enough; 50 MB | landscape | [telegram.md](telegram.md) |
| Dailymotion | API v2 upload session + create video | Private API key; token lasts 30 minutes | landscape | [dailymotion.md](dailymotion.md) |
| PeerTube | `/api/v1/videos/upload-resumable` | Account token of the instance; no review | landscape | [peertube.md](peertube.md) |
| Pornhub | **None public** | Web uploader only, for verified creators, after moderation | landscape | [pornhub.md](pornhub.md) |
| Spotify | **None for audio.** Audio reaches Spotify only through a distributor or label; there is no public audio-upload endpoint. | No. This CLI builds a distributor-ready package (WAV audio, 3000x3000 cover, metadata CSV) and stops at the package. | n/a (audio only) | [spotify.md](spotify.md) |

## Reading rules

- `documented`: an official page states it; nothing was executed. `environment_observed`: seen on this host. `parent-observed`: reported by the parent session, not run by this writer. `unavailable`: no native capability. `[UNVERIFIED UI]`: a UI route taken from help text, with no selector or flow observed here.
- Frame profiles (1920x1080, 1080x1920, 1080x1080) are rendering options. They are not platform maxima. `default_frame` is an editorial working choice.
- Numbers stated in decimal "GB" are stored in conservative decimal bytes. `null` means unknown or account-dependent. It does not mean unlimited.
- Upload receipt, processing success and public visibility are three separate states. A doc page, an open upload dialog, an HTTP 200 or a finished progress bar is not a publication.
- Fallback order when the API is not usable: Kimi WebBridge HTTP CLI → `agent-browser` CLI → an Android guest driven over `adb` (on the reference host, the Andypip emulator CLI). Login, 2FA, CAPTCHA, consent and rights declarations stay `operator_required`.

## Music releases

Music is a deliverable of its own, under the same evidence labels. A target profile may carry an optional `music` block (`role`, `ingestion`, accepted containers and codecs, sample rate, bit depth, loudness target, cover size, and for video targets a `wrap` frame and container); its `sources[].claims` use the labels in [`POSTURE.md`](../POSTURE.md#evidence-labels). A profile without that block stays video-only, and audio input to it still fails with `input has no video stream`.

- **`role: "distributor"`.** The target does not ingest audio from clients; a distributor or label delivers it. `media release` therefore writes a distributor-ready package — audio in the profile's accepted container and codec, a square cover at the profile's cover size, a metadata CSV and checksums — and claims no delivery. Spotify is this role: [spotify.md](spotify.md), <https://support.spotify.com/us/artists/article/getting-music-on-spotify>.
- **`role: "wrap_video"`.** The target ingests video files only, so an audio track is muxed onto a still square cover into a constant-frame MP4 (`media render SONG --platform <id> --cover ART --out OUT.mp4`); the upload then follows that platform's page. YouTube is this role, and YouTube Music's audio catalog is distributor-only (DDEX), <https://support.google.com/youtube/answer/4603579>.
- **Audio files are never accepted as videos.** None of the four surfaces — `api`, `webbridge`, `agent-browser`, `android` — ingests a bare audio file. `--kind auto` probes the input and refuses audio on a video target with `invalid_arguments` and the wrapped-render hint; a distributor target rejects video instead (`<id> accepts audio deliverables, not video`).
- **Publication stays operator-only.** A built package, an upload receipt, a processing success and a public post are four separate states. Distributor delivery needs the operator's distributor account, and login, 2FA, consent and rights declarations stay `operator_required` on every surface. Nothing in this repository publishes music.
- **No run is implied.** A music deliverable is `documented` or `environment_observed` at most until a page records the command and its output; `empirically_tested` appears only where that record exists.
