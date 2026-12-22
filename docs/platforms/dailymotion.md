# Dailymotion

Published directly with `media publish` or `media upload api --platform dailymotion`. Client: `Dailymotion` in `src/trndsttr_media/clients/video_hosts.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `DAILYMOTION_ACCESS_TOKEN` | API v2 token with video.manage; it lasts 30 minutes |
| Target | `DAILYMOTION_PROFILE_ID` or `--target` | profile id of the channel |
| Privacy | `--privacy` or `privacy` | `public`, `private`; always explicit |

- Create a private API key in Dailymotion Studio and exchange it for a token with video.manage. The token lasts 30 minutes, so request it right before publishing.
- Standard accounts: 4 GB and 2 hours per file, 15 videos and 10 hours in 24 hours. Premium: 64 GB, no duration limit. The bounds depend on the account, so they are null here.
- The create request requires is_for_kids; the operator answers it with --made-for-kids or made_for_kids.

```sh
media upload api --platform dailymotion --file OUT.mp4 --title "Title" --privacy public \
  --synthetic-media false --made-for-kids false   # dry run: prints every request
media publish job.json --only dailymotion --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4, mov, avi, matroska, flv | documented |
| Size, duration | — | depends on the account or server; no fixed duration | documented |
| Title | `title` | 1-255 characters | documented |
| Description | `description` | 3000 characters | documented |
| Tags | `tags` | The help page lists tags for Edge accounts only | documented |
| Visibility | `visibility` public or private | password and drm_protected are not offered | documented |
| Audience | `is_for_kids` | Required | documented |
| Disclosure | `is_ai_altered` | — | documented |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. The create request has no idempotency key, so a lost answer stops with `reconcile_required`.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The upload server returned a file `url`. |
| Processed | The create request returned 201 with a video id. |
| Public | The video page opens signed out. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | `is_ai_altered` = `true` | api | documented |
| Cover image | 1920x1080 jpg/png, ≤ 5000000 bytes | — | documented |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: Boolean of the create request: whether the video content was altered with AI. Source: https://developers.dailymotion.com/reference/create-profile-video
- Cover: 640x360 to 5000x5000, up to 5 MB, landscape 16:9. Own images are for Premium Creators and Edge; this tool does not send them. Source: https://faq.dailymotion.com/hc/en-us/articles/360011342860-Customize-your-thumbnail

## Sources

Accessed 2026-12-22.

- https://developers.dailymotion.com/guides/upload/: Steps 1-4
- https://developers.dailymotion.com/reference/create-profile-video: Body Params
- https://developers.dailymotion.com/docs/authenticate: Private API key; 30 minute token
- https://faq.dailymotion.com/hc/en-us/articles/115009030568-Upload-policies-technical-specifications: Upload limits; Upload specifications
- https://faq.dailymotion.com/hc/en-us/articles/360011342860-Customize-your-thumbnail: Thumbnail specifications
