# Facebook Reels

Published directly with `media publish` or `media upload api --platform facebook`. Client: `Facebook` in `src/trndsttr_media/clients/meta.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `FACEBOOK_PAGE_TOKEN` | Page access token with pages_show_list, pages_read_engagement and pages_manage_posts |
| Target | `FACEBOOK_PAGE_ID` or `--target` | numeric id of the Page |
| Privacy | `--privacy` or `privacy` | `public`, `draft`; always explicit |

- Only Pages can be published to, not personal profiles. The Page token needs pages_show_list, pages_read_engagement and pages_manage_posts, from someone with the CREATE_CONTENT task.
- Meta documents 3 to 90 seconds for a Reel, 24-60 fps and at least 540x960; use `clip` in a publish job for longer sources. Third parties report longer Reels being accepted, which Meta's page does not say.
- Limit: 30 API Reels in 24 hours.

```sh
media upload api --platform facebook --file OUT.mp4 --title "Title" --privacy public \
  --synthetic-media false   # dry run: prints every request
media publish job.json --only facebook --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4 | documented |
| Size, duration | — | depends on the account or server; 90 s | documented |
| Title, description | `title`, `description` | No limit documented | documented |
| Visibility | `video_state` `PUBLISHED` or `DRAFT` | A Page post is always public | documented |
| Cover | none in this request | — | unavailable |
| Disclosure | `is_ai_generated` | — | documented |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. `status.publishing_phase` says whether the finish request arrived, so a rerun can tell.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The upload host answers `success: true`. |
| Processed | `status.video_status` is `ready`. |
| Public | `permalink_url` opens signed out. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | `is_ai_generated` = `true` | api | documented |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1080x1920 (9:16, `default_frame`) | — | editorial |

- Disclosure: Boolean of the finish request: the developer's claim that the video was created with AI. Source: https://developers.facebook.com/docs/video-api/guides/reels-publishing/

## Sources

Accessed 2026-12-22.

- https://developers.facebook.com/docs/video-api/guides/reels-publishing/: Limitations; Rate Limit; Video Specifications; Steps 1-3; Get the Upload Status; Resume an Interrupted Upload
- https://developers.facebook.com/docs/graph-api/reference/page/video_reels/: Creating: title, description, is_ai_generated, video_state
