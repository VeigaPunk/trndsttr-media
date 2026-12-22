# Instagram Reels

Published directly with `media publish` or `media upload api --platform instagram`. Client: `Instagram` in `src/trndsttr_media/clients/meta.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `INSTAGRAM_ACCESS_TOKEN` | Facebook Login token with instagram_basic, instagram_content_publish and pages_read_engagement |
| Target | `INSTAGRAM_USER_ID` or `--target` | numeric id of the Instagram professional account |
| Privacy | `--privacy` or `privacy` | `public`; always explicit |

- Needs an Instagram professional account linked to a Facebook Page and an app with Facebook Login for Business. The resumable upload of a local file is documented only for that login; the Instagram Login variant fetches media from a public URL.
- Reels take 3 seconds to 15 minutes, at most 1920 columns, 23-60 fps and 300 MB. The caption is the only text field: 2200 characters, 30 hashtags, 20 mentions.
- Limits: 100 API posts in 24 hours and 400 containers in 24 hours. An unpublished container expires after 24 hours and is never visible.

```sh
media upload api --platform instagram --file OUT.mp4 --title "Title" --privacy public \
  --synthetic-media false   # dry run: prints every request
media publish job.json --only instagram --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4, mov | documented |
| Size, duration | — | 300,000,000 bytes; 900 s | documented |
| Caption | `caption` | 2200 characters, 30 hashtags, 20 mentions | documented |
| Cover | `cover_url`, `thumb_offset` | `cover_url` must be public; not sent | documented |
| Privacy | none; follows the account | — | unavailable |
| Disclosure | `is_ai_generated` | — | documented |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. The container's `status_code` says `PUBLISHED` when the post exists, so a rerun can tell.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The upload host answers `success: true`. |
| Processed | Container `status_code` is `FINISHED`. |
| Public | `media_publish` returned a media id and `permalink` opens signed out. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | `is_ai_generated` = `true` | api | documented |
| Cover image | 1080x1920 jpg, ≤ 8000000 bytes | `cover_url` | documented |
| Generated clip | 1080x1920 (9:16, `default_frame`) | — | editorial |

- Disclosure: Boolean of the media container request: a self-disclosure of AI usage. Source: https://developers.facebook.com/docs/instagram-platform/content-publishing/
- Cover: JPEG up to 8 MB, 9:16 recommended. cover_url must be a public address, so this tool cannot send a local cover; the platform uses the first frame. Source: https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media

## Sources

Accessed 2026-12-22.

- https://developers.facebook.com/docs/instagram-platform/content-publishing/: Requirements; Resumable Upload Session; Publish the container; AI Content; Container publishing status; Rate Limit
- https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media: Reel Specifications; Resumable upload session; caption (2200 characters, 30 hashtags, 20 mentions)
