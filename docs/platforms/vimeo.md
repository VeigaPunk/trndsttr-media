# Vimeo

[Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [Music releases](#music-releases) · [API commands](#api-commands) · [UI and fallbacks](#ui-and-fallbacks) · [Success evidence](#success-evidence) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

## Lifecycle

1. **Access.** You need an API app with upload access granted. Vimeo Free subscribers must also request API upload access through a support ticket. The token needs the `upload` and `edit` scopes. [documented]
2. **Create.** `POST https://api.vimeo.com/me/videos` with `upload.approach=tus` and `upload.size` creates a video placeholder. The placeholder persists even if no bytes ever arrive, so create it only when the file is ready. Metadata can be sent in this same body. [documented]
3. **Transfer.** Send a tus `PATCH` to `upload.upload_link` with headers `Tus-Resumable: 1.0.0`, `Upload-Offset` and `Content-Type: application/offset+octet-stream`. A `409` means the offset was wrong. For libraries, 128–512 MB chunks are suggested. Verify with `HEAD`: the upload is complete when `Upload-Length` equals `Upload-Offset`. [documented]
   - Alternatives: `post` approach, a one-time HTML form that redirects to `?video_uri=/videos/{id}`.
   - Alternatives: `pull` approach, a direct, URL-encoded file URL. Redirects only to the same host; presigned URLs need ≥6 h of validity; ≤16384 chars.
4. **Processing.** `GET /videos/{id}`. A `status` of `uploading_error` or `transcoding_error` signals failure. Optimization can lag after the upload completes. [documented; the exact success enum was not read]
5. **Post-upload parts.** Thumbnail, text tracks, tags, credits, showcases, chapters (see the conflict below). Replace the source file with `POST /videos/{id}/versions`; this keeps the URL and settings. [documented]

## Deliverables

| Part | Native representation | API field / endpoint | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File; Vimeo transcodes | tus/post/pull | MP4 and MOV preferred; many accepted. An unsupported file fails with **Invalid File**. | documented |
| Video stream | Transcoded | n/a | H.264 High (≤4K), H.265 (≤8K), ProRes 422 HQ. Constant native frame rate (>60 fps is reduced). Square pixels. Progressive. 10-bit+ recommended. BT.709/BT.2020. HDR only as PQ or HLG. 1080p 10–20 Mbps VBR. | documented (recommendation) |
| Audio stream | Transcoded | n/a | AAC-LC, 320 kb/s, 48 kHz; other sample rates are converted to 48 kHz | documented (recommendation) |
| Size / duration | — | — | API maximum 300 GB; help advises <200 GB; ≤24 h | documented |
| Title | Text | `name` | ≤128 chars. Defaults to "Untitled", or the file name for pull uploads. | documented |
| Description | Text | `description` | ≤5000 chars | documented |
| Tags | List | Reference "Add a list of tags to a video" (path not read) | — | documented (method exists) |
| Folder / showcase | Container | Showcases methods; folder dropdown on the upload page | — | documented |
| Cover | JPEG/PNG bytes, or a frame time | `POST {pictures_uri}`, then `PUT {link}`, then `PATCH active=true`; or `POST /videos/{id}/pictures {"time":s,"active":true}` | one active thumbnail | documented |
| Captions / subtitles | WebVTT sidecar per language | `POST {texttracks_uri}` `{type,language,name}`, then `PUT {link}`, then `PATCH active=true` | `type` is one of subtitles, captions, descriptions, metadata; one active per language; 400 Invalid Caption File | documented |
| Chapters | Timecode (s) + title ≤50 chars, ≤80 per video | `POST /videos/{video_id}/chapters` `{title,timecode}` (upload scope); separate from text-track `type=chapters` | — | documented, not live-tested |
| Credits | User credits | Credits methods | — | documented (methods exist) |
| Privacy | Enum | `privacy.view` anybody, unlisted, nobody, password (+`password` ≤32), disable, team; `contacts` and `users` deprecated | Some values are unavailable on Free | documented |
| Embed / download / comments | Settings | `privacy.embed` public/private/whitelist, `privacy.download` (not on Free), `privacy.comments`, `privacy.add`, `embed.*` | — | documented |
| Content rating | Array | `content_rating` (values from `/contentratings`) | — | documented |
| Licence | CC enum | `license` by, by-nc, by-nc-nd, by-nc-sa, by-nd, by-sa, cc0 | — | documented |
| Language | Code | `locale`; text-track `language` | `/languages?filter=texttracks` | documented |
| Review | Boolean | `review_page.active`, `hide_from_vimeo` | — | documented |
| Schedule | — | no publish-at field in "Edit a video" | — | unavailable |

## Music releases

Vimeo's documented upload surface takes video files: the help article lists MP4 and MOV as preferred and shows an **Invalid File** error for unsupported formats, and the API guide's resumable steps upload a video file. No audio-only ingest is documented, so a music release is built as a still-cover MP4 and then sent through the ordinary tus lifecycle. [documented]

The `music` block in `platforms/vimeo.json` encodes this: `role=wrap_video`, `ingestion=upload`, wrap frame `landscape` into an `mp4`, cover 1920x1080 jpg/png, AAC at 48 kHz, and null loudness and true-peak targets because Vimeo publishes none for this route. `accepted_containers` stays the preferred MP4/MOV list rather than a claim about what is rejected.

1. **Wrap.** Put the song on a 1920x1080 landscape still. `media render` builds it from the profile's wrap block: H.264 `yuv420p` limited range, CRF 20, AAC 192 kb/s at 48 kHz, `-shortest`, `+faststart`.
   ```bash
   media render /path/to/SONG.flac --platform vimeo --cover /path/to/cover-1920x1080.jpg --out OUT.mp4
   ```
   A readable JPEG or PNG cover is required; `--poster-at` is refused for audio-only input. `--normalize` adds `loudnorm` when the operator wants a loudness target, but that is a choice, not a Vimeo rule. `media release --source DIR --platform vimeo --out OUT` produces the same wrap as `video/NN - Title.mp4`, with `release.json`, `release.csv` and `SHA256SUMS`.
2. **Create the video.** The same `POST /me/videos` as any upload:
   ```bash
   H=(-H "Authorization: bearer $VIMEO_ACCESS_TOKEN" -H "Accept: application/vnd.vimeo.*+json;version=3.4")
   SIZE=$(stat -c%s OUT.mp4)
   curl -sS -X POST https://api.vimeo.com/me/videos "${H[@]}" -H "Content-Type: application/json" \
     -d "{\"upload\":{\"approach\":\"tus\",\"size\":\"$SIZE\"},\"name\":\"T\",\"privacy\":{\"view\":\"nobody\"}}"
   ```
3. **Transfer.** `PATCH` the MP4 to `upload.upload_link` with `Tus-Resumable: 1.0.0`, `Upload-Offset: 0` and `Content-Type: application/offset+octet-stream`; then `HEAD` until `Upload-Offset` equals `Upload-Length`. A `409` means the offset was wrong.
4. **Thumbnail.** The cover image is a separate picture resource: `GET /videos/{id}?fields=metadata.connections.pictures.uri`, `POST {pictures_uri}`, `PUT {link}` with `Content-Type: image/jpeg` or `image/png`, then `PATCH {pictures_uri}` with `{"active": true}`. Frame 0 of the wrap is not the active thumbnail.
5. **Verify.** `GET /videos/{id}` must show `upload.status=complete`, `transcode.status=complete` and `status=available`. Bytes received is not a playable release.

**What the API confirms.** The wrapped MP4 goes through the same upload endpoints as any video; the audio becomes an AAC stream at 48 kHz; the picture resource accepts JPEG and PNG for the thumbnail. The video representation (`status`, `upload.status`, `transcode.status`, `privacy.view`) is the evidence that a transfer became something playable and reachable.

**What the API does not confirm.** There is no music-release object, no audio-only ingest, no published loudness or true-peak target, and no publication claim in this repository. None of the commands above was executed by this writer, and no wrapped audio release has been uploaded from this repo.

## API commands

The token comes from the environment. None of these commands was executed by this writer.

```bash
H=(-H "Authorization: bearer $VIMEO_ACCESS_TOKEN" -H "Accept: application/vnd.vimeo.*+json;version=3.4")
SIZE=$(stat -c%s OUT.mp4)
curl -sS -X POST https://api.vimeo.com/me/videos "${H[@]}" -H "Content-Type: application/json" \
  -d "{\"upload\":{\"approach\":\"tus\",\"size\":\"$SIZE\"},\"name\":\"T\",\"description\":\"D\",\"privacy\":{\"view\":\"nobody\"}}"
# -> uri, upload.upload_link (verify upload.approach == "tus")
curl -sS -X PATCH "$UPLOAD_LINK" -H "Tus-Resumable: 1.0.0" -H "Upload-Offset: 0" \
  -H "Content-Type: application/offset+octet-stream" --data-binary @OUT.mp4
curl -sS -I "$UPLOAD_LINK" -H "Tus-Resumable: 1.0.0" -H "Accept: application/vnd.vimeo.*+json;version=3.4"
curl -sS "https://api.vimeo.com/videos/$VIDEO_ID?fields=status,metadata.connections.texttracks.uri,metadata.connections.pictures.uri" "${H[@]}"
```

Official SDKs exist for PHP, Python and Node.js. There is no official Vimeo CLI.

## UI and fallbacks

- **Web** `[UNVERIFIED UI]`: New → Upload (`https://vimeo.com/upload`). The privacy indicator at the top right opens the Privacy panel. Team and Folder dropdowns sit below **Choose files**. Choose files or drag and drop; the upload then starts automatically and leads to the video settings page, where details, tags, thumbnail, captions and chapters are edited. Library: `https://vimeo.com/manage/videos`.
  - *research-lane observation (anonymous HTTP, not run by this writer):* `/upload` returns 308 to `/video-uploader`, titled "Join Vimeo". `/upload/videos` returns 302 to `/join`. `/manage/videos` returns 302 to `/log_in`.
- **Android** `[UNVERIFIED UI]`: package `com.vimeo.android.videoapp` (Android 8+). New Video → Upload a video → trim → Done → title/description/folder/privacy → Upload. Not installed on Andypip, per the parent's observation.
- **Success** means the video is listed in the Library, or `GET /videos/{id}` with no error status. The end of a progress bar does not count.

## Success evidence

| Tier | Official signal (Video response reference) |
| --- | --- |
| Transferred | `upload.status=complete`, or tus `HEAD` showing `Upload-Offset == Upload-Length` |
| Processed | `transcode.status=complete` ("Transcoding is complete. The video is available.") **and** `status=available`. `transcode.status` may also be `in_progress` or `error`, or null. |
| Public | `privacy.view=anybody`, which the Vimeo front end shows as Public. `unlisted` means reachable by link, not public. |

```bash
curl -sS -G "https://api.vimeo.com/videos/$VIDEO_ID" \
  -H "Authorization: bearer $VIMEO_ACCESS_TOKEN" -H "Accept: application/vnd.vimeo.*+json;version=3.4" \
  --data-urlencode 'fields=uri,link,status,upload.status,transcode.status,privacy.view'
```

Source: https://developer.vimeo.com/api/reference/response/video (`upload.status`, `transcode.status`, `status`, `privacy.view`).

## Conflicts and open items

- **Chapters:** the text-track guide says chapters "can't currently" be added via the API. That refers to text tracks of type `chapters`; the reference documents a separate chapters resource, `POST /videos/{video_id}/chapters` (`{title, timecode}`, upload scope), and the help center caps it at 80 chapters, 50-character titles, one per second, shown only in Vimeo's player and embeds. Unverified until a disposable live test.
- **Storage quotas:** the upload-guide table (Free 500 MB/week, 5 GB total, 10/day) may be outdated next to current help plans. This is a research-lane claim that I did not reopen. Quotas are not media rules.
- Rate limits were not encoded.

## Generated assets

Assets from `media generate` carry `<asset>.generation.json`; pass them to `media metadata --generated MANIFEST` so the output gains a `synthetic_media` section (profile key `generation`).

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | `Includes AI-generated content that appears real` = `true` | web | documented |
| Cover image | 1920x1080 jpg/png, size unknown | `POST /videos/{video_id}/pictures -> PUT {link} -> PATCH active=true` | documented |
| Generated clip | 1920x1080 (16:9, `default_frame`), ≤ 86400 s; then probe/plan/render/verify | — | documented |

- Disclosure: Web video settings > Content: tick 'Includes AI-generated content that appears real', then Audio and/or Visuals. The API exposes the result only read-only as metadata.ai_content.{audio,visual,audio_auto,visual_auto} (https://developer.vimeo.com/api/reference/response/video); the Edit a video (PATCH /videos/{id}) body has no AI field, so there is no documented API write. Content made with Vimeo's own AI tools is auto-labelled. Source: https://help.vimeo.com/hc/en-us/articles/40699250643345-How-to-label-my-videos-to-indicate-they-contain-AI-generated-or-AI-enhanced-content
- Cover: Help: 'we recommend uploading an image with the exact dimensions of your video', so the cover matches the 1920x1080 landscape clip. API upload (https://developer.vimeo.com/api/upload/thumbnails) takes Content-Type image/jpeg or image/png. No maximum thumbnail size is documented (null). Source: https://help.vimeo.com/hc/en-us/articles/12426471350289-How-do-I-change-the-thumbnail-image-for-my-video

## Sources

- https://developer.vimeo.com/api/upload/videos: before you begin, resumable/pull approaches, metadata, replacing source, errors
- https://developer.vimeo.com/api/upload/texttracks: kinds (chapters note), upload steps 1–4, errors
- https://developer.vimeo.com/api/upload/thumbnails: upload steps 1–4, creating a thumbnail
- https://developer.vimeo.com/api/reference/videos#edit_video: Edit a video body, method index
- https://developer.vimeo.com/api/reference/videos#create_chapter: Add a chapter to a video
- https://help.vimeo.com/hc/en-us/articles/12426043233169-Video-and-audio-compression-guidelines: quickstart, video, color, audio
- https://help.vimeo.com/hc/en-us/articles/12426058107409-About-preparing-video-file-for-upload: acceptable formats, upload methods
- https://help.vimeo.com/hc/en-us/articles/18774922216721-How-to-upload-a-video-to-Vimeo: before uploading, upload from computer
