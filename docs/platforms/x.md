# X

[Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [API commands](#api-commands) · [UI and fallbacks](#ui-and-fallbacks) · [Success evidence](#success-evidence) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

## Lifecycle

1. **Auth.** Use an OAuth 2.0 user token (PKCE) or OAuth 1.0a user context.
   - `POST /2/tweets` requires `tweet.read tweet.write users.read`.
   - The media endpoints' OpenAPI security lists an OAuth2 scope `media`.
   - An app that is not enrolled can fail with `client-forbidden` / `client-not-enrolled`. The xurl README's fix is to move the app to the Pay-per-use package in the Production environment.
2. **Initialize.** `POST /2/media/upload/initialize` takes a JSON body of `media_type`, `total_bytes` and `media_category=tweet_video` (`amplify_video` is for Ads). It returns `data.id`, `media_key` and `expires_after_secs` (86400).
3. **Append.** `POST /2/media/upload/{id}/append` takes multipart `segment_index` + `media`. Each segment is ≤8 MB (≤4 MB if sent as base64 JSON), with indexes 0–9999.
4. **Finalize.** `POST /2/media/upload/{id}/finalize`. If `processing_info` comes back, poll `GET /2/media/upload?command=STATUS&media_id=…` through `pending` → `in_progress` → `succeeded|failed`, honouring `check_after_secs`.
5. **Post.** `POST /2/tweets` with `media.media_ids`. Size and duration are **re-checked against the posting user**, so a finalized upload can still get `403 This user is not allowed to post a video longer than N minutes.`
6. **Success.** The Post is created (`201` + id). Public visibility follows from account state.

The command-style `command=INIT/APPEND/FINALIZE` on `POST /2/media/upload` is the **previous** protocol; `command=STATUS` survives only on the GET. Do not use v1.1 upload.

## Deliverables

| Part | Native representation | API field | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File | `media_type` `video/mp4`, `video/quicktime`, `video/webm` or `video/mp2t` | — | documented |
| Video stream | Re-encoded | — | **Must:** ≤60 fps, aspect 1:3–3:1, PAR 1:1, YUV 4:2:0, progressive, no open GOP, 32x32–1280x1024 (**conflict**). **Recommended:** H.264 High, 30/60 fps, ≥5000 kbps, 1280x720 / 720x1280 / 720x720. | documented |
| Audio stream | — | — | **Must:** AAC-LC (not HE-AAC), mono or stereo. Recommended ≥128 kbps. | documented |
| Size / duration | — | — | Default account: 0.5 s–20 min, 512 MB. Premium/verified: 0.5 s–6 h, 16 GB. Depends on the **posting user's** subscription, not the API plan. | documented |
| Post text | Text | `text` | 280 weighted characters (NFC; emoji and CJK count 2; URL counts 23). "Unless the account has X Premium"; the exact API maximum is not stated. | documented |
| Title / description / tags / category | — | none | — | unavailable |
| Cover / thumbnail | — | none in `CreatePostsRequest` | — | unavailable |
| Subtitles | SRT sidecar uploaded as media | Upload with `media_category=subtitles` (≤1 MB), then `POST /2/media/subtitles` `{id, media_category: TweetVideo|AmplifyVideo, subtitles:{id, language_code:"EN", display_name}}` | `language_code` must match `^[A-Z]{2}$` | documented |
| Chapters | — | none | — | unavailable |
| Audience / replies | Enum | `reply_settings` following, mentionedUsers, subscribers or verified; `for_super_followers_only`; `community_id`; `nullcast` | — | documented |
| Disclosures | Booleans | `made_with_ai`, `paid_partnership` | — | documented |
| Location / poll | Objects | `geo`, `poll` | — | documented |
| Privacy / schedule | — | none (follows account protection) | — | unavailable |
| Media per Post | — | `media.media_ids` | 1 video, or up to 20 photos, or 1 GIF | documented |

## API commands

The official CLI is **xurl** (`github.com/xdevplatform/xurl`). Its `xurl media upload` uses the v2 path endpoints. On this host it is *environment_observed: not on PATH* (2026-12-09). Allowed install routes are `npm install -g @xdevplatform/xurl` via fnm's npm, or `go install github.com/xdevplatform/xurl@latest`. Its `curl | bash` script is not allowed by host rules, and its `xurl mcp` subcommand is out of scope (no MCP). None of the commands below was executed. `media upload api --platform x` runs the same lifecycle with `X_USER_ACCESS_TOKEN` and has run only against a local stand-in.

```bash
xurl auth oauth2 --app my-app            # operator login (stores tokens in ~/.xurl/auth.yml)
xurl media upload OUT.mp4                # initialize/append/finalize, category auto-detected
xurl media status --wait MEDIA_ID
xurl -X POST /2/tweets -d '{"text":"caption","media":{"media_ids":["MEDIA_ID"]}}'
```

The same flow with curl and a token from the environment (`TOKEN=$(xurl token)` prints one without opening a browser):

```bash
curl -sS -X POST https://api.x.com/2/media/upload/initialize \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" -H "Content-Type: application/json" \
  -d "{\"media_type\":\"video/mp4\",\"total_bytes\":$(stat -c%s OUT.mp4),\"media_category\":\"tweet_video\"}"
split -b 8m -d OUT.mp4 seg.     # then for each seg.NN with index i:
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/append" \
  -H "Authorization: Bearer $X_USER_ACCESS_TOKEN" -F "segment_index=0" -F "media=@seg.00"
curl -sS -X POST "https://api.x.com/2/media/upload/$MEDIA_ID/finalize" -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"
curl -sS "https://api.x.com/2/media/upload?command=STATUS&media_id=$MEDIA_ID" -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"
```

## UI and fallbacks

- **Web composer** `[UNVERIFIED UI]`: no X selectors were observed. The X app is not installed on Andypip, per the parent's observation. Login and Premium entitlement are `operator_required`.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | Finalize returns 200 for the media session. `POST /2/tweets` returns 201 + `data.id`, which means the Post was accepted. |
| Processed | Media `processing_info.state=succeeded` (`pending`, `in_progress`, `succeeded`, `failed`; wait `check_after_secs` between polls). `failed` media cannot be used. |
| Public | App-only `GET /2/tweets/{id}` returns 200 and `data.attachments.media_keys` contains the uploaded `media_key` (`13_…`, which is not the `media_id`). This does not hold for `nullcast`, super-follower-only or protected accounts, which can return 200 without being publicly visible. |

```bash
curl -sS "https://api.x.com/2/media/upload?command=STATUS&media_id=$MEDIA_ID" -H "Authorization: Bearer $X_USER_ACCESS_TOKEN"
curl -sS "https://api.x.com/2/tweets/$TWEET_ID?tweet.fields=attachments&expansions=attachments.media_keys&media.fields=media_key,type" \
  -H "Authorization: Bearer $X_APP_BEARER_TOKEN"
```

Sources: https://docs.x.com/x-api/media/get-media-upload-status (processing_info.state); https://docs.x.com/x-api/posts/get-post-by-id (BearerToken security, attachments.media_keys).

## Conflicts and open items

- **Dimensions:** "must be between 32x32 and 1280x1024" sits beside "subscribed users can upload a 1080p video and get 1080p playback" and the 720x1280 portrait recommendation. 1920x1080 and 1080x1920 renders are untested. For a non-Premium account, 1280x720 / 720x1280 is the documented safe choice.
- **Subtitle format:** the media introduction says SRT only, but the initialize `media_type` enum also lists `text/vtt`. Use SRT.
- **Premium text length:** the API states 280 "unless Premium" and gives no number.
- Pricing and rate limits were not encoded.

## Music releases

X has no audio-only media object. The [media introduction](https://docs.x.com/x-api/media/introduction) names a photo, video or animated GIF; `InitializeMediaUploadRequest` has no audio `media_category` (`amplify_video`, `tweet_video`, `tweet_gif`, `tweet_image`, the `dm_*` variants, `subtitles`) and no audio `media_type` (video, image, `text/srt`, `text/vtt`, `model/*`). A track is therefore released as a **wrapped video**: one still cover plus the song's audio, uploaded like any other video. `platforms/x.json` records this in its `music` block (`role: wrap_video`, `ingestion: upload`, `accepted_containers: mp4|mov`, `audio_codecs: aac`, cover 1280x720).

```bash
media render OST/track.flac --platform x --cover cover.jpg --out out/x/01-track.mp4
media verify out/x/01-track.mp4 --platform x --json
```

- The wrap encodes H.264 + AAC-LC at 1280x720 (X's documented recommendation for an unsubscribed account), YUV 4:2:0, progressive, ≤60 fps, inside the 1:3–3:1 aspect bound. `sample_rate` is 48000 because the wrap path renders 48 kHz audio; X documents no sample rate, bit depth, loudness or true-peak target, so `bit_depth`, `loudness_lufs` and `true_peak_dbtp` are `null`.
- **Duration and size are account-dependent.** They follow the *posting user's* X Premium/verified status, not the developer API plan: default accounts 0.5 s–20 min and 512 MB; Premium/verified 0.5 s–6 h and 16 GB. `POST /2/tweets` re-checks, so a finalized upload can still fail with `403 This user is not allowed to post a video longer than N minutes.` A successful finalize is not a successful Post.
- `cover` in the `music` block is the still frame the MP4 is built from (1280x720 jpg/png), not a separate deliverable: `CreatePostsRequest` has no cover or thumbnail field, and `cover.max_bytes` is `null` because no bound is documented for an embedded frame (the 5 MB cap applies to `tweet_image`).
- Upload needs a user-context token: initialize lists `OAuth2UserToken` scope `media` or `UserToken`; an app-only bearer token can neither upload nor post. The Post text is the only text carrier (280 weighted characters); there is no per-media title, description, genre or ISRC field.

`media release --source DIR --platform x --out DIR` writes one wrapped MP4 per track under `video/`, plus `release.json`, `release.csv` and `SHA256SUMS`. None of these commands was executed by this writer; the constraints above are documented, not environment-observed.

Sources: [media introduction](https://docs.x.com/x-api/media/introduction) (media types, size and duration limits), [best practices](https://docs.x.com/x-api/media/quickstart/best-practices) (1280x720, H.264, AAC-LC), [chunked upload](https://docs.x.com/x-api/media/quickstart/media-upload-chunked) (8 MB segments, Premium-dependent limits, Post re-check), [initialize media upload](https://docs.x.com/x-api/media/initialize-media-upload) (`media_category` / `media_type` enums, `OAuth2UserToken`). Accessed 2026-12-12.

## Generated assets

Assets from `media generate` carry `<asset>.generation.json`; pass them to `media metadata --generated MANIFEST` so the output gains a `synthetic_media` section (profile key `generation`).

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | `made_with_ai` = `true` | api | documented |
| Cover image | 1080x1920 jpg/png, ≤ 5000000 bytes | `POST /2/media/metadata metadata.preview_image.media_key` | documented |
| Generated clip | 1080x1920 (9:16, `default_frame`), no single documented cap; then probe/plan/render/verify | — | documented |

- Disclosure: POST /2/tweets request body: made_with_ai (boolean) 'Disclose that the tweet contains AI-generated media.' Per Post, not per media: POST /2/media/metadata has no AI field. No help.x.com article documents a web/app toggle; the synthetic-media policy now lives in the Authenticity policy and names no label control. Source: https://docs.x.com/x-api/posts/create-post
- Cover: Formats/bytes: tweet_image 5 MB, decimal assumed as the conservative bound (JPG, PNG, GIF, WEBP; jpg/png kept). preview_image exists only as a schema stub (required media_key, no documented payload) in https://docs.x.com/x-api/media/create-media-metadata; usability untested. Dimensions are not documented for posters: [INFERENCE] matched to the clip target because Media Studio asks for the same aspect ratio as the video. Source: https://docs.x.com/x-api/media/introduction

## Sources

- https://docs.x.com/x-api/media/quickstart/media-upload-chunked: steps 1–5, previous-protocol note
- https://docs.x.com/x-api/media/introduction: size and duration limits, posting re-check
- https://docs.x.com/x-api/media/quickstart/best-practices: media categories, limits, video specifications
- https://docs.x.com/x-api/media/initialize-media-upload: `media_category` / `media_type` enums
- https://docs.x.com/x-api/media/create-media-subtitles: request schema, `language_code` pattern
- https://docs.x.com/x-api/posts/create-post: media attachments, `CreatePostsRequest`, scopes
- https://docs.x.com/fundamentals/counting-characters: weights, URLs, NFC
- https://github.com/xdevplatform/xurl: installation, auth, token, media upload
