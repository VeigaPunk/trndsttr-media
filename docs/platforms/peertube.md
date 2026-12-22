# PeerTube

Published directly with `media publish` or `media upload api --platform peertube`. Client: `PeerTube` in `src/trndsttr_media/clients/video_hosts.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `PEERTUBE_ACCESS_TOKEN` | OAuth token of an account on the instance; it lasts one day |
| Target | `PEERTUBE_CHANNEL` or `--target` | instance address and numeric channel id, e.g. https://peertube.example#3 |
| Privacy | `--privacy` or `privacy` | `public`, `unlisted`, `private`, `internal`; always explicit |

- Free and without app review: any account that may upload on an instance. The token lasts one day.
- Size, quota, codecs and accepted types are set by each instance; the server refuses what it does not take.
- The target is the instance address and the numeric channel id, such as https://peertube.example#3.

```sh
media upload api --platform peertube --file OUT.mp4 --title "Title" --privacy public   # dry run: prints every request
media publish job.json --only peertube --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4, webm, ogg, avi, mov, flv, matroska | documented |
| Size, duration | — | depends on the account or server; no fixed duration | documented |
| Title | `name` | — | documented |
| Description | `description` | — | documented |
| Tags | `tags` | — | documented |
| Visibility | `privacy` 1 public, 2 unlisted, 3 private, 4 internal | password (5) is not offered | documented |
| Thumbnail | `thumbnailfile`, `previewfile` | Not sent | documented |
| Disclosure | none found | — | unavailable |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. The last chunk creates the video, so a lost answer to it stops with `reconcile_required`; earlier chunks continue.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The last chunk answered 200 with a video uuid. |
| Processed | The instance finished transcoding. |
| Public | `/w/ID` opens signed out. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | no field | none | unavailable |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: No AI disclosure field was found in the API pages read; say it in the post text. Source: https://docs.joinpeertube.org/api-rest-reference/api/video.html

## Sources

Accessed 2026-12-22.

- https://docs.joinpeertube.org/api-rest-reference/api/video.html: Upload a video; Initialize, send chunk for the resumable upload
- https://docs.joinpeertube.org/api-rest-reference.html: Authentication; Errors
