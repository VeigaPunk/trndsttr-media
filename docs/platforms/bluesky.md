# Bluesky

Published directly with `media publish` or `media upload api --platform bluesky`. Client: `Bluesky` in `src/trndsttr_media/clients/social.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `BLUESKY_APP_PASSWORD` | app password from Settings > Privacy and security > App passwords |
| Target | `BLUESKY_HANDLE` or `--target` | handle or DID of a Bluesky-hosted account, e.g. name.bsky.social |
| Privacy | `--privacy` or `privacy` | `public`; always explicit |

- Free and without app review: an app password is enough. The account needs a verified email address and has a daily video quota, which the client reads before sending.
- The app allows 10 minutes and 300 MB; the video lexicon accepts video/mp4 up to 300,000,000 bytes. Codecs are not listed, so they are unknown here.
- A post holds 300 graphemes. The client counts code points, which is never fewer, and turns http(s) links into clickable facets.
- Works for accounts hosted by Bluesky. Self-hosted servers sign in elsewhere and are not supported.

```sh
media upload api --platform bluesky --file OUT.mp4 --title "Title" --privacy public   # dry run: prints every request
media publish job.json --only bluesky --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4 | documented |
| Size, duration | — | 300,000,000 bytes; 600 s | documented |
| Post text | `text` | 300 graphemes | documented |
| Alt text | `embed.alt` | The title | documented |
| Aspect ratio | `embed.aspectRatio` | Read from the file | documented |
| Visibility | none; posts are public | — | unavailable |
| Disclosure | none found | — | unavailable |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. The client chooses the record key before posting, so a rerun looks the record up and can tell.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | `uploadVideo` returned a job id. |
| Processed | `getJobStatus` returned the blob. |
| Public | The post opens signed out; `media ledger verify` asks the oEmbed endpoint. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | no field | none | unavailable |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: No AI disclosure field was found in the API pages read; say it in the post text. Source: https://docs.bsky.app/docs/tutorials/video

## Sources

Accessed 2026-12-22.

- https://docs.bsky.app/docs/tutorials/video: Recommended method; Aspect Ratios
- https://docs.bsky.app/docs/advanced-guides/oembed: oEmbed Endpoint
- https://github.com/bluesky-social/social-app/blob/main/src/lib/constants.ts: VIDEO_MAX_DURATION_MS (10 minutes), VIDEO_MAX_SIZE_MB (300)
