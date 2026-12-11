# Upload surfaces and fallbacks

`media upload` has four surfaces, tried in this order by the **operator** (never automatically):
native API → Kimi WebBridge → agent-browser → Android (ADB). Every live step requires
`--execute --yes`; without them each command prints a dry-run plan and sends nothing.
Sources accessed 2026-12-09. Evidence labels follow [POSTURE.md](POSTURE.md).

| Surface | Command | What "success" means | Evidence |
| --- | --- | --- | --- |
| Vimeo API (tus) | `media upload api --platform vimeo` | Vimeo's `Upload-Offset` (PATCH reply and a follow-up HEAD) equals the file size | `documented`; protocol `empirically_tested` against a loopback fake only; no live Vimeo upload has been run |
| YouTube / TikTok / X / Pornhub API | `media upload api --platform …` | Never; prints `unavailable` with upstream docs | `unavailable` (curl recipes below) |
| WebBridge | `media upload webbridge status\|inspect\|attach` | The daemon set the file on one `input[type=file]` | `environment_observed` (status, inspect on vimeo.com); attach `empirically_tested` on a loopback page only |
| agent-browser | `media upload agent-browser status\|inspect\|attach` | agent-browser `upload` returned success | `environment_observed` (status, inspect on vimeo.com) |
| Android | `media upload android status\|share` | `am start` reported `Status: ok` for ACTION_SEND with a content URI | `environment_observed` (status; YouTube 20.10.41 on the emulator registers no SEND handler) |

No surface reports a published video. Browser and Android results always carry
`publication: "not_asserted"` and a `handoff_required` instruction.

## Output and exit codes

Every command prints one JSON object rooted at `{"success": bool, "code": str, "message": str}`.
Transport replies are nested (`daemon`, `commands`, `intent`, `requests`) and never merged into the
root, so a WebBridge `ok:true` is not an upload result.

| Exit | Codes |
| --- | --- |
| 0 | `dry_run`, `ready`, `inspected`, `attached`, `share_started`, `transfer_verified` |
| 2 | `invalid_arguments` |
| 3 (stop gate, operator acts) | `operator_required`, `selector_required`, `unavailable`, `auth_failed`, `insufficient_scope`, `rate_limited`, `quota_exceeded`, `disclosure_unacknowledged` |
| 1 | `network_error`, `transfer_incomplete`, `transfer_mismatch`, `api_error`, `transport_error`, `content_uri_unresolved`, `file_changed` |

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
  remainder). No other request is retried.
- **Synthetic media**: a `--metadata-file` that declares synthetic media, with `--execute` but
  without `--ack-disclosure` → `disclosure_unacknowledged` before any transport step.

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

`--ack-disclosure` records that the operator will set the control. **It sets no platform field on
any surface.**

| Surface | Platform profile used | What happens to the disclosure field |
| --- | --- | --- |
| `api --platform vimeo` | vimeo (web surface) | Not sent: the documented API has no write for it. Operator ticks "Includes AI-generated content that appears real" in video settings. |
| `api --platform youtube\|tiktok\|x` | that platform (api surface) | The result shows `planned_api_payload` (`{"status":{"containsSyntheticMedia":true}}`, `{"post_info":{"is_aigc":true}}`, `{"made_with_ai":true}`); the command itself returns `unavailable`, so nothing is sent. |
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

On failure after step 2 the output includes `placeholder_uri`: Vimeo keeps the placeholder, which
the operator resumes or deletes in the account.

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

## 2. Native APIs not driven by this tool (curl lifecycles)

`media upload api --platform youtube|tiktok|x|pornhub` returns `unavailable` with these links. The
recipes below are `documented`, not executed here; run them only with your own approved
credentials. Tokens come from your own OAuth client; client secrets never belong in this repository.

### YouTube Data API v3 — resumable upload

Sources: <https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol>,
<https://developers.google.com/youtube/v3/docs/videos/insert>.
Gates: OAuth scope `https://www.googleapis.com/auth/youtube.upload` (or `youtube`,
`youtube.force-ssl`, `youtubepartner`); max 256 GiB; MIME `video/*` or `application/octet-stream`;
upload quota bucket: 1 unit per call, default 100 uploads/day and 100/minute per project.
**Always send `status.privacyStatus`** — when omitted it defaults to `public`.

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
