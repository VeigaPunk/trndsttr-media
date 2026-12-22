# Upload surfaces and fallbacks

`media upload` has four surfaces, tried in this order by the **operator** (never automatically):
native API → Kimi WebBridge → agent-browser → Android (ADB). Every live step requires
`--execute --yes`; without them each command prints a dry-run plan and sends nothing.
Sources accessed 2026-12-09; music-release sources accessed 2026-12-12. Evidence labels follow
[POSTURE.md](POSTURE.md).

| Surface | Command | What "success" means | Evidence |
| --- | --- | --- | --- |
| Vimeo API (tus) | `media upload api --platform vimeo` | Vimeo's `Upload-Offset` (PATCH reply and a follow-up HEAD) equals the file size | `documented`; protocol `empirically_tested` against a loopback fake only; no live Vimeo upload has been run |
| YouTube Data API (resumable) | `media upload api --platform youtube` | YouTube returned a `video_id`; `upload_status` is receipt only, processing stays asynchronous | `documented` (v3 `videos.insert`); token-gated; no live YouTube upload has been run |
| Direct clients: TikTok, X, Instagram, Facebook, LinkedIn, Bluesky, Mastodon, Telegram, Dailymotion and PeerTube | `media upload api --platform …` | `published`: the platform returned the post's id. `draft_sent`: it holds a draft for the operator | `documented`; protocol `empirically_tested` against a local stand-in only; no live post has been made |
| Pornhub / Spotify API | `media upload api --platform …` | Never; prints `unavailable` with the documented reason | `unavailable` (Spotify ingestion is distributor-only) |
| WebBridge | `media upload webbridge status\|inspect\|attach` | The daemon set the file on one `input[type=file]` | `environment_observed` (status, inspect on vimeo.com); attach `empirically_tested` on a loopback page only |
| agent-browser | `media upload agent-browser status\|inspect\|attach` | agent-browser `upload` returned success | `environment_observed` (status, inspect on vimeo.com) |
| Android | `media upload android status\|share` | `am start` reported `Status: ok` for ACTION_SEND with a content URI | `environment_observed` (status; YouTube 20.10.41 on the emulator registers no SEND handler) |

Vimeo and YouTube results never claim publication. A direct client reports `publication: "accepted_by_platform"`, which
means the platform's own answer, not a signed-out check; `media ledger verify` does that where it can. Browser and Android results always carry
`publication: "not_asserted"` and a `handoff_required` instruction.

Music releases reuse that order only where the platform accepts a video: the audio is wrapped on a
still cover first (§6), and the audio file itself is never attached to a video surface. Spotify is
the exception with no fallback at all, because it has no audio upload surface: `media release` builds
the distributor package and the operator delivers it through a distributor portal.

## Output and exit codes

Every command prints one JSON object rooted at `{"success": bool, "code": str, "message": str}`.
Transport replies are nested (`daemon`, `commands`, `intent`, `requests`) and never merged into the
root, so a WebBridge `ok:true` is not an upload result.

| Exit | Codes |
| --- | --- |
| 0 | `dry_run`, `ready`, `inspected`, `attached`, `share_started`, `transfer_verified`, `upload_accepted`, `published`, `draft_sent`, `already_uploaded` |
| 2 | `invalid_arguments` |
| 3 (stop gate, operator acts) | `operator_required`, `selector_required`, `unavailable`, `auth_failed`, `insufficient_scope`, `rate_limited`, `quota_exceeded`, `disclosure_unacknowledged`, `already_handed_off`, `reconcile_required`, `still_processing`, `upload_in_progress`, `ledger_unavailable` |
| 1 | `network_error`, `transfer_incomplete`, `transfer_mismatch`, `api_error`, `media_rejected`, `transport_error`, `content_uri_unresolved`, `file_changed` |

Secrets: tokens are read from an environment variable named by `--token-env` and are never
printed; dry runs report only `token_env_present`. Vimeo tus links are capability URLs, so the
request log keeps the host only. Page URLs are reduced to hosts (they may carry session tokens).

## Stop triggers (all surfaces)

Automation stops and reports; it never rotates to another surface or retries in a loop.

- **Auth**: HTTP 401, missing token, missing scope, page redirected off the platform host (login,
  consent, 2FA) → `auth_failed` / `insufficient_scope` / `operator_required`.
- **CAPTCHA or human verification** in any page → operator completes it in the browser, then reruns.
- **Rate limit / quota**: HTTP 429 → `rate_limited`; Vimeo 4101/4102/4104 → `quota_exceeded`.
- **Policy / audience prompts** (made-for-kids, content rating, consent, rights) → operator only.
- **Ambiguous UI**: zero or several file inputs → `selector_required`; the tool never clicks
  "Create"/"Upload"/"Publish" and never patches the DOM.
- **Network**: the Vimeo PATCH gets exactly one resume (HEAD for the server offset, then PATCH the
  remainder). No other request is retried within a run. A rerun continues the open Vimeo placeholder
  or YouTube session ([PUBLISH.md](PUBLISH.md)).
- **Synthetic media**: a `--metadata-file` that declares synthetic media, with `--execute` but
  without `--ack-disclosure` → `disclosure_unacknowledged` before any transport step.
- **Audio file**: a wrap platform refuses it with `invalid_arguments` and the render hint; a
  distributor-only platform never reaches a file input (`operator_required`). An audio file is never
  attached to a video surface and never silently transcoded (§6).

## Synthetic-media disclosure gate

Every surface accepts `--metadata-file FILE` and `--ack-disclosure`. Only the file's
`synthetic_media` section is read; `media metadata --generated` writes it
([GENERATION.md](GENERATION.md#provenance-sidecar)). The section is re-checked against the
platform profile's `generation.disclosure` (field, value, value type and surface must match), so a
hand-edited declaration is refused with `invalid_arguments`. The metadata file's `platform` must
equal `--platform`.

| Case | Result |
| --- | --- |
| No `--metadata-file`, or `synthetic_media` null / `declared: false` | No gate |
| Declared, dry run | Normal dry run; result carries `synthetic_media` and the message asks for `--ack-disclosure` |
| Declared, `--execute --yes`, no `--ack-disclosure` | `disclosure_unacknowledged`, exit 3; nothing is sent |
| Declared, `--execute --yes --ack-disclosure` | Transport step runs; result carries `synthetic_media` with `acknowledged: true`, `evidence: operator_required` and the operator step |

`--ack-disclosure` records that the operator will set the control. **On
Vimeo and in browsers it sets no platform field;** direct clients with an AI field send it.

| Surface | Platform profile used | What happens to the disclosure field |
| --- | --- | --- |
| `api --platform vimeo` | vimeo (web surface) | Not sent: the documented API has no write for it. Operator ticks "Includes AI-generated content that appears real" in video settings. |
| `api --platform youtube` | youtube (api surface) | `status.containsSyntheticMedia` is the documented writable field; the client's metadata defaults it to `false`, so the operator confirms YouTube Studio's "AI use" control before publishing. |
| `api --platform tiktok\|x\|instagram\|facebook\|dailymotion` | that platform (api surface) | `--synthetic-media true\|false` is required and sent (`is_aigc`, `made_with_ai`, `is_ai_generated`, `is_ai_altered`). A declaration acknowledged with `--ack-disclosure` counts as `true`. A TikTok draft has no such field; set it in the app. |
| `api` on the other direct platforms | that platform (no field) | No field was found; the result warns so the operator says it in the post text. |
| `api --platform pornhub` | pornhub (web surface) | `unavailable`; operator self-declares in the upload form. |
| `webbridge` / `agent-browser` | `--platform` | Only the file is attached. The operator sets the control in the page (YouTube Studio "AI use", Vimeo Content checkbox, Pornhub form; X has no documented toggle, so disclose in the post text). |
| `android share` | youtube when `--package` is the YouTube default; otherwise the metadata file's own platform | Share intent only; the operator sets the control in the app (TikTok: More options → AI-generated content). |

The per-platform field table is in [GENERATION.md](GENERATION.md#disclosure-by-platform).

## 1. Vimeo API (implemented)

Source: <https://developer.vimeo.com/api/upload/videos> ("Using the resumable approach",
"Setting video metadata", "Handling errors"); token check: "Verify an OAuth 2 access token" in
<https://developer.vimeo.com/api/reference/authentication-extras>.

Gates (`documented`): an API app with **upload access** granted by Vimeo; Vimeo Free accounts need
an approved developer app; an access token with **`upload` and `edit`** scopes; max 300 GB / 24 h
per file; quota by plan (Free: 500 MB/week, 10 uploads/day).

```bash
export VIMEO_ACCESS_TOKEN=…            # never pass the token on the command line
media upload api --platform vimeo --file out.mp4 --title "Title" --privacy nobody             # dry run
media upload api --platform vimeo --file out.mp4 --title "Title" --privacy nobody \
  --check-status --execute --yes
```

Steps the command performs:

1. `GET https://api.vimeo.com/oauth/verify` — stop with `insufficient_scope` (before any placeholder
   is created) if the returned `scope` lacks `upload` or `edit`; if the reply has no `scope` field the
   upload proceeds with a `warnings` entry.
2. `POST https://api.vimeo.com/me/videos`, headers `Authorization: bearer …`,
   `Content-Type: application/json`, `Accept: application/vnd.vimeo.*+json;version=3.4`, body
   `{"upload":{"approach":"tus","size":BYTES},"name":…,"description":…,"privacy":{"view":…}}`.
   The reply must contain `upload.approach == "tus"`, a `/videos/…` `uri` and an https
   `upload.upload_link` on a `vimeo.com` host.
3. `PATCH {upload_link}` with `Tus-Resumable: 1.0.0`, `Upload-Offset: 0`,
   `Content-Type: application/offset+octet-stream` and an exact `Content-Length`; the file is
   streamed in 1 MiB blocks via `http.client` (never loaded into memory). No `Authorization`
   header is sent to the tus link.
4. `HEAD {upload_link}` with `Tus-Resumable: 1.0.0`; `Upload-Offset` and `Upload-Length` must both
   equal the file size. Only then is `video_uri` reported (`code: transfer_verified`).
5. Optional `--check-status`: one `GET https://api.vimeo.com{uri}?fields=uri,link,status,upload.status,upload.approach,transcode.status`.
   Transcoding is asynchronous; `in_progress` is a normal answer, not a failure.

Privacy (`--privacy`, required with `--execute`): `anybody`, `contacts`, `disable`, `nobody`,
`password`, `unlisted`, `users` — the exact `privacy.view` list in Table 5 of the upload guide.
Vimeo notes some values need extra parameters; `password` needs a `"password"` key in
`--metadata-json`. Which values a given account may use depends on its plan [INFERENCE]; any API
rejection is reported with the sanitized `error_code` and `invalid_parameters`.
`--metadata-json` accepts only `name`, `description`, `privacy{view,embed,download}`, `password`.

On failure after step 2 the output includes `placeholder_uri`: Vimeo keeps the placeholder, and
rerunning the same command sends the missing bytes into it.

Equivalent curl (for operators; `documented`):

```bash
curl -sS -X POST https://api.vimeo.com/me/videos \
  -H "Authorization: bearer $VIMEO_ACCESS_TOKEN" -H "Content-Type: application/json" \
  -H "Accept: application/vnd.vimeo.*+json;version=3.4" \
  -d "{\"upload\":{\"approach\":\"tus\",\"size\":$(stat -c%s out.mp4)},\"name\":\"Title\",\"privacy\":{\"view\":\"nobody\"}}"
curl -sS -D - -o /dev/null -X PATCH "$UPLOAD_LINK" -H "Tus-Resumable: 1.0.0" \
  -H "Upload-Offset: 0" -H "Content-Type: application/offset+octet-stream" --data-binary @out.mp4
curl -sS -I "$UPLOAD_LINK" -H "Tus-Resumable: 1.0.0" -H "Accept: application/vnd.vimeo.*+json;version=3.4"
```

Official tus clients exist (PyVimeo, `@vimeo/vimeo`); this package uses stdlib only.

## 2. Native API curl lifecycles

TikTok and X have clients in `src/trndsttr_media/clients/`; the recipes stay as the protocol reference. `media channels` shows what every direct platform needs. The
recipes below are `documented`, not executed here; run them only with your own approved
credentials. Tokens come from your own OAuth client; client secrets never belong in this repository.

The YouTube recipe stays here as the protocol reference; `media upload api --platform youtube` now
drives it through a token-gated stdlib client (8 MiB chunks, 308 resume, `video_id` and
`upload_status` back). It has not been run against Google from this host.

### YouTube Data API v3 — resumable upload

Sources: <https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol>,
<https://developers.google.com/youtube/v3/docs/videos/insert>.
Gates: OAuth scope `https://www.googleapis.com/auth/youtube.upload` (or `youtube`,
`youtube.force-ssl`, `youtubepartner`); max 256 GiB; MIME `video/*` or `application/octet-stream`;
upload quota bucket: 1 unit per call, default 100 uploads/day and 100/minute per project.
**Always send `status.privacyStatus`** — when omitted it defaults to `public`; the built-in client
therefore always sends one (`private` when the caller passes none).

```bash
SIZE=$(stat -c%s out.mp4)
curl -sS -D headers.txt -o /dev/null -X POST \
  "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status" \
  -H "Authorization: Bearer $YT_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -H "X-Upload-Content-Length: $SIZE" -H "X-Upload-Content-Type: video/mp4" \
  -d '{"snippet":{"title":"Title","categoryId":"22"},"status":{"privacyStatus":"private"}}'
SESSION=$(awk 'tolower($1)=="location:"{print $2}' headers.txt | tr -d '\r')
curl -sS -X PUT "$SESSION" -H "Authorization: Bearer $YT_TOKEN" \
  -H "Content-Type: video/mp4" -H "Content-Length: $SIZE" --data-binary @out.mp4
# interrupted? ask for the committed range:
curl -sS -D - -o /dev/null -X PUT "$SESSION" -H "Authorization: Bearer $YT_TOKEN" \
  -H "Content-Length: 0" -H "Content-Range: bytes */$SIZE"
# 308 Resume Incomplete + "Range: bytes=0-N" -> PUT bytes N+1.. with "Content-Range: bytes N+1-LAST/SIZE"
```

Chunked PUTs must be multiples of 256 KiB except the last. A 200/201 with a video resource is
upload receipt, not processing completion; check `status.uploadStatus` / `processingDetails`.
The Node `googleapis` client has no resumable upload; Python `google-api-python-client`
(`MediaFileUpload(..., resumable=True)`) does.

### TikTok Content Posting API — direct post

Sources: <https://developers.tiktok.com/doc/content-posting-api-get-started>,
<https://developers.tiktok.com/doc/content-posting-api-reference-direct-post>,
<https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide>.
Gates: app approved for **`video.publish`** (direct) or `video.upload` (inbox draft); the user
authorized that scope; **content from unaudited clients is restricted to private viewing**
(`SELF_ONLY`) until TikTok audits the client; `video/init` is limited to 6 requests/minute per
token. There is no default privacy: `privacy_level` must be one of the `privacy_level_options`
returned by `creator_info/query`. No official SDK exists for this API.

```bash
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/creator_info/query/ \
  -H "Authorization: Bearer $TT_TOKEN" -H "Content-Type: application/json; charset=UTF-8"
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/video/init/ \
  -H "Authorization: Bearer $TT_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d '{"post_info":{"title":"Title","privacy_level":"SELF_ONLY"},
       "source_info":{"source":"FILE_UPLOAD","video_size":SIZE,"chunk_size":SIZE,"total_chunk_count":1}}'
# -> data.publish_id, data.upload_url
curl -sS -X PUT "$UPLOAD_URL" -H "Content-Type: video/mp4" \
  -H "Content-Range: bytes 0-$((SIZE-1))/$SIZE" --data-binary @out.mp4
curl -sS -X POST https://open.tiktokapis.com/v2/post/publish/status/fetch/ \
  -H "Authorization: Bearer $TT_TOKEN" -H "Content-Type: application/json; charset=UTF-8" \
  -d '{"publish_id":"PUBLISH_ID"}'
```

Chunk rules: each chunk 5–64 MB, the final chunk may be up to 128 MB; files under 5 MB go whole
(`chunk_size == video_size`); `total_chunk_count = floor(video_size / chunk_size)`; chunks are
sequential. Errors `scope_not_authorized` and `rate_limit_exceeded` (429) are stop triggers.

### X API v2 — chunked media upload, then post

Sources: <https://docs.x.com/x-api/media/quickstart/media-upload-chunked>,
<https://github.com/xdevplatform/xurl>. Gates: user-context token with media write and
`tweet.write` scopes; upload limits depend on the posting account's tier. The legacy
`command=INIT/APPEND/FINALIZE` form is deprecated.

```bash
curl -sS -X POST https://api.x.com/2/media/upload/initialize \
  -H "Authorization: Bearer $X_USER_TOKEN" -H "Content-Type: application/json" \
  -d '{"media_type":"video/mp4","total_bytes":SIZE,"media_category":"tweet_video"}'      # -> data.id
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/append" \
  -H "Authorization: Bearer $X_USER_TOKEN" -F segment_index=0 -F media=@chunk0             # each segment ≤ 8 MB
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/finalize" -H "Authorization: Bearer $X_USER_TOKEN"
curl -sS "https://api.x.com/2/media/upload?command=STATUS&media_id=$MEDIA_ID" -H "Authorization: Bearer $X_USER_TOKEN"
curl -sS -X POST https://api.x.com/2/tweets -H "Authorization: Bearer $X_USER_TOKEN" \
  -H "Content-Type: application/json" -d '{"text":"…","media":{"media_ids":["MEDIA_ID"]}}'
```

The official direct CLI is `xurl` (not installed on this host): `xurl media upload out.mp4` then
`xurl media status --wait MEDIA_ID`. Posting (`/2/tweets`) publishes publicly; only run it on
explicit operator instruction.

### Pornhub

No public upload API was found in official documentation (`unavailable`). Uploads go through the
signed-in web uploader, whose exact route is not verified here: browser surfaces require
`--entry-url https://www.pornhub.com/…` supplied by the operator. Content-owner verification and
performer consent are operator-only gates.

## 3. Kimi WebBridge (user's real browser)

Direct HTTP to the local daemon (`GET /status`, `POST /command`, default `http://127.0.0.1:10086`,
`--daemon-url` loopback only). All commands use one fixed session (`--session`, default
`trndsttr-media`), so the tool's tabs land in one tab group. Tabs the user already has open are
never attached or navigated.

```bash
media upload webbridge status  --platform vimeo            # GET /status + list_tabs; no navigation
media upload webbridge inspect --platform vimeo            # find_tab, else navigate(newTab) + snapshot + read-only probe
media upload webbridge attach  --platform vimeo --file out.mp4                    # dry run
media upload webbridge attach  --platform vimeo --file out.mp4 --execute --yes    # upload(selector, files)
```

Entry URLs (`--entry-url` may override with https on the same platform hosts only):
YouTube `https://studio.youtube.com/`, Vimeo `https://vimeo.com/upload`, TikTok
`https://www.tiktok.com/tiktokstudio/upload`, X `https://x.com/compose/post`, Pornhub none
(operator-supplied).

Selector rule: the accessibility `snapshot` does **not** list hidden file inputs (observed on
vimeo.com: only a "Select files" button appears), so `inspect`/`attach` run one read-only
`evaluate` that lists `input[type=file]` elements (id, name, accept, multiple) without changing the
page. Exactly one → selector `input[type=file]`; zero or several → `selector_required`. An explicit
`--selector` must match exactly one file input. `wait` is not used for this: WebBridge `wait`
reports a hidden input as `timedOut` even when `selectorMatches` is 1.

Attach success = daemon `upload` returned `fileCount: 1`. The output also reports what the input
holds afterwards (`input_after_attach`); many uploaders consume and clear the input on change, so
an empty input is reported, not treated as failure. Some pages (e.g. YouTube Studio) only create
the input after a "Create → Upload videos" click; the tool does not click — the operator opens the
dialog and reruns `inspect`. When done, the operator closes the tab group
(`{"action":"close_session","session":"trndsttr-media"}`).

Observed (2026-12-09, `environment_observed`): `status` → `code: ready`, daemon v2.0.36, extension
connected; `inspect --platform vimeo` → one input (`accept: video/*,.mkv,.m2ts`, React-generated id
`file-input-_r_0_`, so the id is not used as a selector) on the logged-out page
`vimeo.com/video-uploader`. Attach was exercised only on a loopback test page
(`fileCount: 1`, page `File` name and size matched), never on a platform.

## 4. agent-browser (isolated browser)

argv-only subprocess calls with `--session trndsttr-media-<platform> --json`. No `--profile`,
`--auto-connect`, `--cdp`, `--state` or `--restore` is ever passed, so no existing browser
cookies or saved credentials are read; the session starts signed out.

```bash
media upload agent-browser status  --platform vimeo                         # --version + HTTP `read` of the entry URL
media upload agent-browser inspect --platform vimeo --executable-path /usr/bin/chromium
media upload agent-browser inspect --platform youtube --headed --executable-path /usr/bin/chromium
#   -> sign in manually in that window, then inspect again
media upload agent-browser attach  --platform vimeo --file out.mp4 --execute --yes --executable-path /usr/bin/chromium
agent-browser --session trndsttr-media-vimeo close                          # end the session
```

agent-browser 0.38.2 on this host has no bundled Chrome for Testing; `--executable-path
/usr/bin/chromium` was observed to work. The login lives only in the running session daemon
(idle timeout 1 h by default) and is not persisted by this tool. Selector rule as for WebBridge,
using `get count input[type=file]`.

Observed (`environment_observed`): `status` → `agent-browser 0.38.2`, entry read 3706 chars
starting `# Upload your videos to Vimeo`; `inspect --platform vimeo` → `file_input_count: 1`.

## 5. Android (ADB share handoff)

```bash
media upload android status                                         # adb devices, sdk, pm path, SEND handlers, andypip status
media upload android share --file out.mp4                           # dry run
media upload android share --file out.mp4 --execute --yes           # pinned to --package (default com.google.android.youtube)
media upload android share --file out.mp4 --any-app --execute --yes # Android shows its resolver
```

`--device` is required when more than one device is ready; nothing assumes an emulator name.
Before pushing, the command checks that the target package is installed and registers an
`ACTION_SEND` activity for the file's MIME type; otherwise it stops with `unavailable` and pushes
nothing. Live share: `adb push` to `/sdcard/Download/trndsttr-media/<sanitized name>` (size checked
with `stat`), `MEDIA_SCANNER_SCAN_FILE` broadcast, `content query` on
`content://media/external/video/media` for the `_id` (one re-query after 2 s), then
`am start -W -a android.intent.action.SEND -t <mime> --eu android.intent.extra.STREAM content://media/external/video/media/<id> --grant-read-uri-permission [-p <package>]`.
A `file://` URI is never sent; if MediaStore does not index the file the command stops with
`content_uri_unresolved`. Remote arguments are `shlex`-quoted because `adb shell` joins them into
one remote shell line. Andypip (`--andypip PATH`, else `andypip` on PATH) is only queried for
`status`; it is optional.

Success is `share_started` with `handoff_required`: the user picks/confirms the app, signs in,
fills details, sets privacy and confirms processing. [INFERENCE] Whether the receiving app reads
the MediaStore URI granted from the shell user has not been tested.

Observed (`environment_observed`, emulator-5590, Android SDK 36): `status` → YouTube 20.10.41
installed but `package_accepts_send: false`; video/mp4 SEND handlers are Maps, Bluetooth and
Nearby Share only. `share --file … ` therefore stops with `unavailable` before pushing. Andypip
was not on PATH (`andypip.available: false`); its `status` exists at the operator's own path.

## 6. Music releases: packaged audio, wrapped video, no audio upload

Sources: Spotify "Getting your music on Spotify"
<https://support.spotify.com/us/artists/article/getting-music-on-spotify>; YouTube "Upload audio
files" <https://support.google.com/youtube/troubleshooter/2888402>; YouTube Music catalog delivery
<https://support.google.com/youtube/answer/4603579>; YouTube Data API v3
<https://developers.google.com/youtube/v3/docs/videos/insert>. Accessed 2026-12-12.

Two documented facts shape this section. Spotify's help states that music reaches Spotify through a
distributor or label; there is no public audio upload API and no page where an artist file becomes
a track. YouTube's help states that audio files cannot be uploaded as videos, and YouTube Music's
catalog is delivered by partners/distributors (DDEX), not through an upload page. The tool therefore
never attaches an audio file to a video surface. It either wraps the audio into a still-cover MP4
(`role: wrap_video`) or writes a distributor package (`role: distributor`). The profile's `music`
block decides; a profile without it keeps the video-only behaviour of §1–§5.

Labels: every platform claim below is `documented`; the package layout is what `media release`
writes. **No `media release` build and no music upload was run for this page**, so §6 adds no
`empirically_tested` or `environment_observed` result of its own.

| `music.role` | Platforms here | Deliverable | Ingestion |
| --- | --- | --- | --- |
| `distributor` | spotify | `audio/` + 3000x3000 cover + metadata CSV | distributor/label portal only |
| `wrap_video` | youtube, vimeo, tiktok, x | `video/` MP4: still cover + AAC | the video surfaces of §1–§5 |
| `unsupported` | pornhub | none | none |

### 6.1 `media release` — build the package once

```bash
media release --source ~/Music/ost --platform spotify --out work/ost/spotify --artist "…" \
  --cover-dir work/ost/covers --json
media release --source ~/Music/ost --platform youtube --out work/ost/youtube --artist "…" \
  --background auto --json
```

- **Source.** Direct-child audio files (`.mp3`, `.wav`, `.flac`, `.ogg`, `.m4a`) sorted by name;
  subdirectories are skipped unless `--recursive`. The OST folder is 21 MP3s plus the same
  recordings under `original-ogg/`, so `--recursive` yields two tracks per title and duplicate
  deliverable names: run one source folder per release. `--overwrite` permits replacing files
  already in `--out`.
- **Title.** The embedded title tag when present, else the filename with its suffix dropped, `_`
  turned into a space, space runs collapsed, and `Ol'_Fan` repaired to `Ol' Fan`. No re-casing. These
  MP3s carry no title tags, so the filename is the title.
- **Cover.** `<cover-dir>/<slug>.jpg`, falling back to `<slug>.png`, when supplied; otherwise a cover
  is composed at the platform's `generation.targets.cover` size — 3000x3000 for the Spotify profile.
  `--background PATH` is the image behind the composition; `--background auto` synthesizes a
  deterministic 1920x1920 PNG with the local ffmpeg `lavfi gradients` source, no network and no
  model.
- **Normalize.** `--normalize` adds `loudnorm=I=<loudness_lufs>:TP=<true_peak_dbtp>:LRA=11` to the
  audio deliverable and to a wrapped MP4's AAC track. The filter is single-pass; measure the result
  instead of assuming the target was hit exactly.
- **Codec.** A distributor renders to the profile's audio contract: `flac` → `flac` (the default,
  24-bit), `wav` → `pcm_s24le`, at the profile's `music.sample_rate` (44100) and `music.bit_depth`
  (24); a wrap renders MP4 (H.264/AAC) on the profile's `music.wrap.frame`. The 24-bit WAV path is
  kept for profiles that accept it; FFmpeg writes it as `WAVE_FORMAT_EXTENSIBLE`, which Spotify's
  WAV rule rejects, so the Spotify package uses FLAC.

| Output | Contents |
| --- | --- |
| `audio/NN - Title.flac` | distributor deliverable, one per track (FLAC default; WAV only where accepted) |
| `video/NN - Title.mp4` | wrap deliverable: still cover, `-shortest`, faststart |
| `release.json` | `kind: "media-release"`, `schema_version: 1`, `platform`, `artist`, `source`, `out`, `normalize`, `tracks[{index, source, title, sha256, deliverable, ok, error?}]`, `checks`, `evidence` |
| `release.csv` | `file,title,artist,duration_seconds,isrc,upc,explicit,language,genre`, for the distributor's form |
| `SHA256SUMS` | one line per deliverable |

Exit: `0` all tracks ok, `1` at least one track failed (the run continues and `tracks[].error` holds
the message; no partial deliverable is kept), `2` invalid arguments. `isrc` and `upc` are empty
unless you fill them: the distributor assigns codes, or `music.isrc_valid`
(`^[A-Z]{2}[A-Z0-9]{3}\d{7}$`) and `music.upc_valid` (12/13 digits incl. GS1 check digit) validate
codes pasted into the CSV by hand. A distributor track is probed as audio — audio stream present,
video checks skipped; a wrap track is probed as an H.264/AAC MP4.

A single file can be wrapped without a release:
`media render SONG --platform youtube --cover ART.jpg --out OUT.mp4`; `media plan SONG --platform
youtube --cover ART.jpg` previews the same plan.

### 6.2 YouTube — wrapped MP4 through four surfaces

```bash
export YOUTUBE_ACCESS_TOKEN=…            # never on the command line
media upload api --platform youtube --file "work/ost/youtube/video/01 - Title.mp4" --title "Title"
media upload api --platform youtube --file "work/ost/youtube/video/01 - Title.mp4" --title "Title" \
  --execute --yes
```

- **API (token-gated).** The token comes from `--token-env` (default `YOUTUBE_ACCESS_TOKEN`) and is
  never printed or logged; a dry run reports only `token_env_present`. Missing token →
  `operator_required`, exit 3. The client opens a resumable session at
  `POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status`,
  then `PUT`s the file in 8 MiB chunks; a `308 Resume Incomplete` resumes from the server's reported
  offset; a 2xx JSON reply yields `video_id`, and the result reports `upload_status`.
- **Metadata validation.** Title ≤100 characters with no `<` or `>`; privacy `public`, `unlisted` or
  `private` (always sent — YouTube defaults an omitted privacy to public); `publish_at` only with
  `private`; `category_id` default `10` (Music); made-for-kids and synthetic-media flags default
  false. Any other value stops with `invalid_arguments`, exit 2.
- **Failures.** 401 → `auth_failed`; 403 → `quota_exceeded` (quota exhaustion, API not enabled, or a
  forbidden reply); `OSError`/`HTTPException` → `unavailable`. No request is retried.
- **Processing.** `upload_status` is upload receipt. A later `poll_status` `GET` (`part=status,
  processingDetails`) reports `uploadStatus` and processing details; `in_progress` is a normal
  answer. No surface here asserts publication.
- **YouTube Music.** This is a video on youtube.com, not a YouTube Music track; the audio catalog
  stays distributor/DDEX-only.

| Step | Command | Stops at | Codes |
| --- | --- | --- | --- |
| API | `media upload api --platform youtube --file …mp4 --title …` | `video_id` + `upload_status` (receipt) | 0 `dry_run`; 3 `operator_required`, `auth_failed`, `quota_exceeded`, `unavailable`; 2 `invalid_arguments` |
| WebBridge | `media upload webbridge inspect\|attach --platform youtube --file …mp4` | `attached` (daemon set one `input[type=file]`) | 0 `inspected`/`attached`; 3 `selector_required`, `operator_required`; 1 `transport_error` |
| agent-browser | `media upload agent-browser inspect\|attach --platform youtube --file …mp4` | `attached`; the session is signed out until the operator signs in | same as WebBridge |
| Android | `media upload android share --file …mp4 [--any-app]` | `share_started` (YouTube app receives a `content://` URI) | 3 `unavailable`, `operator_required`; 1 `content_uri_unresolved` |

YouTube Studio only creates the file input after "Create → Upload videos"; the tool does not click,
so the operator opens that dialog and reruns `inspect`. After `attached` the operator sets title,
description, audience, AI-use and visibility, then publishes — the tool never clicks publish. The
Android note of §5 carries over (a wrapped MP4 is still `video/mp4`): YouTube 20.10.41 on the
emulator registers no `ACTION_SEND` handler, so `share` stops with `unavailable` before pushing
unless another app is chosen with `--any-app`. Passing an audio file to `api`, `attach` or `share`
on YouTube stops with `invalid_arguments` and the hint
`media render SONG --platform youtube --cover ART --out OUT.mp4`.

### 6.3 Spotify — package + distributor portal, no upload fallback

```bash
media upload api --platform spotify --file "work/ost/spotify/audio/01 - Title.flac"    # unavailable
media upload webbridge inspect --platform spotify                        # providers page; selector_required
media upload webbridge attach --platform spotify \
  --file "work/ost/spotify/audio/01 - Title.flac" --execute --yes                      # operator_required
media upload android share --file "work/ost/spotify/audio/01 - Title.flac"             # operator_required
```

- **API.** `unavailable`, exit 3: ingestion is distributor/label-only and there is no audio upload
  endpoint. The reason and <https://support.spotify.com/us/artists/article/getting-music-on-spotify>
  are printed.
- **WebBridge.** The entry URL is `https://artists.spotify.com/providers`, which lists the artist's
  providers — the distributor's entry point. `inspect` opens it and reports the page; a distributor
  portal has no audio `input[type=file]` this tool could use (`[INFERENCE]` from Spotify's
  distribution model), so the probe has nothing to select and ends at `selector_required`. `attach`
  with an audio file stops earlier with `operator_required` and sends nothing; there is no file to
  set.
- **agent-browser.** Same entry URL and same stop: `operator_required` for an audio file, nothing
  attached.
- **Android.** No installed app ingests an audio file for distribution → `operator_required`,
  nothing pushed.
- **Operator step.** Build the package (§6.1), sign in to the distributor's portal (the providers
  page links it, or use the distributor's own dashboard), create the release, upload the FLACs and the
  3000x3000 cover, paste the `release.csv` fields, enter ISRC/UPC from the distributor, and submit
  for review. Availability on Spotify then follows the distributor's delivery, which this tool
  cannot observe or assert.

### 6.4 Vimeo — wrapped MP4, existing tus API

```bash
media release --source ~/Music/ost --platform vimeo --out work/ost/vimeo --artist "…" --background auto
media upload api --platform vimeo --file "work/ost/vimeo/video/01 - Title.mp4" --title "Title" \
  --privacy nobody --check-status
```

The `wrap_video` profile turns each track into an MP4 on the profile's `music.wrap.frame`, with the
cover as its only picture. `media upload api --platform vimeo` then follows §1 unchanged: scope
check, placeholder, tus `PATCH`, follow-up `HEAD`; `transfer_verified` means `Upload-Offset` equals
the file size, transcoding stays asynchronous, and `--check-status` reports `in_progress` as normal.
Publication is never asserted; on failure after the placeholder exists, `placeholder_uri` is
reported for the operator to resume or delete. After `transfer_verified` the clip exists in the
account and the operator owns the remaining Vimeo settings and visibility — the receipt is not a
publication. WebBridge and agent-browser stop at `attached`, and Android at `share_started`. An
audio file stops with `invalid_arguments` and the render hint.

### 6.5 TikTok — inbox draft, not a direct post

`media upload api --platform tiktok --file …mp4` returns `unavailable`: direct post needs an app
approved for `video.publish`, content from unaudited clients is restricted to `SELF_ONLY`, and a
personal uploader is not an eligible audit use; the API's inbox-draft endpoint (`video.upload`)
requires the same app approval and is documented in §2, not driven here.

The honest route is the wrapped MP4 through the browser uploader:

```bash
media upload webbridge attach --platform tiktok --file "work/ost/tiktok/video/01 - Title.mp4" \
  --execute --yes
```

The result stops at `attached`. The operator finishes the post in TikTok Studio and can leave it as a
draft there ([UNVERIFIED UI]); neither surface creates or confirms a draft, and the tool never
publishes. Login, 2FA and any rights/music confirmation stay `operator_required`. An audio file
stops with `invalid_arguments` and the render hint.

### 6.6 X — documented API (not driven), browser attach

`media upload api --platform x` returns `unavailable`: the v2 chunked upload plus `POST /2/tweets`
needs a user-context token with media write and `tweet.write`, and the `xurl` CLI is not installed;
the curl lifecycles are in §2. The wrapped MP4 attaches on `https://x.com/compose/post` through
WebBridge or agent-browser and stops at `attached`; the operator writes the post and clicks Post. On
Android, `share --file …mp4` hands the file to whichever app registers `video/mp4` and reports
`share_started`; the emulator of §5 had only Maps, Bluetooth and Nearby Share, so check `status`
first. X has no documented AI toggle, so disclose in the post text (see the disclosure table above).
An audio file stops with `invalid_arguments` and the render hint.

### 6.7 Pornhub — unsupported for music

`music.role` is `unsupported` with `ingestion: "none"`: `media plan` fails with "pornhub does not
accept music deliverables", and `media release --platform pornhub` stops upfront with exit 2 before
touching the output directory — no `release.json`, no package files. `media upload api --platform
pornhub` returns `unavailable` (exit 3). An audio file on the browser surfaces (`attach`) or on
`android share` stops with `invalid_arguments`, exit 2: there is no audio ingest input to set and
the share target is a video app, so nothing is attached, pushed or sent. `inspect` on the browser
surfaces still needs an operator-supplied `--entry-url` — the profile has no official upload route —
and otherwise stops with `operator_required`; login, verification and performer consent stay
`operator_required`. An album is not a Pornhub deliverable and there is no operator upload step to
hand off: the honest answer is no deliverable, not a browser or Android handoff. The video fallbacks
of §1–§5 are unchanged for video files.

### 6.8 Music codes at a glance

| Code | Exit | Where | Stop means |
| --- | --- | --- | --- |
| `invalid_arguments` | 2 | audio on youtube/vimeo/tiktok/x (all surfaces) and on pornhub browser/Android; a video file on spotify (`media plan`/`render`); title/privacy/publish_at violations; bad `--kind` | render or release a wrapped MP4 first (`media render SONG --platform <id> --cover ART --out OUT.mp4`) |
| `operator_required` | 3 | spotify browser/Android; missing `YOUTUBE_ACCESS_TOKEN`; pornhub browser with no `--entry-url`; login/2FA/CAPTCHA/consent | operator completes the account, portal or page step |
| `unavailable` | 3 | api on tiktok/x/pornhub/spotify; YouTube transport exception | no implemented or working API path; use the documented route |
| `auth_failed` | 3 | YouTube API 401 | token invalid or expired; re-consent |
| `quota_exceeded` | 3 | YouTube API 403 | upload quota exhausted, API not enabled, or forbidden |
| `selector_required` | 3 | WebBridge/agent-browser `inspect` | zero or several file inputs; operator opens the dialog or passes `--selector` |
| `transfer_verified` | 0 | Vimeo tus | upload offset equals file size; transcode asynchronous |
| `attached` / `share_started` | 0 | browser / Android | file placed or share intent started; publication never asserted |

`--kind` defaults to `auto`, which probes the file and infers audio when there is no video stream;
pass `--kind audio` to get the refusal explicitly. Audio on a wrap platform never triggers a silent
transcode — it stops with the render hint. Audio on Spotify never reaches a browser file input; the
package is the deliverable. Nothing in §6 publishes: `media release` writes files, the video surfaces
stop at attach, share or upload receipt, and Spotify publication happens inside a distributor's
system.
