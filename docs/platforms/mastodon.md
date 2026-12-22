# Mastodon

Published directly with `media publish` or `media upload api --platform mastodon`. Client: `Mastodon` in `src/trndsttr_media/clients/social.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `MASTODON_ACCESS_TOKEN` | user token with write:media and write:statuses |
| Target | `MASTODON_INSTANCE` or `--target` | address of the account's server, e.g. https://mastodon.social |
| Privacy | `--privacy` or `privacy` | `public`, `unlisted`, `private`, `direct`; always explicit |

- Free and without app review: create a token under Preferences > Development with write:media and write:statuses.
- The default is 500 characters and 99 MB per video, but each server sets its own; the client reads /api/v2/instance and checks both before sending, so max_bytes is null here.
- Links count 23 characters. The server transcodes to H.264 at up to 1300 kbps.

```sh
media upload api --platform mastodon --file OUT.mp4 --title "Title" --privacy public   # dry run: prints every request
media publish job.json --only mastodon --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4, mov, webm | documented |
| Size, duration | — | depends on the account or server; no fixed duration | documented |
| Post text | `status` | 500 characters by default | documented |
| Alt text | `description` of the media | The title | documented |
| Visibility | `visibility` public, unlisted, private, direct | — | documented |
| Disclosure | none | — | unavailable |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. The same Idempotency-Key returns the first post for up to an hour, so a rerun is safe; after that it stops with `reconcile_required`.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | The media request returned 200 or 202 with an id. |
| Processed | The media answers 200 instead of 206. |
| Public | The status `url` opens signed out. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | no field | none | unavailable |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: No AI disclosure field was found in the API pages read; say it in the post text. Source: https://docs.joinmastodon.org/methods/media/

## Sources

Accessed 2026-12-22.

- https://docs.joinmastodon.org/methods/media/: Upload media as an attachment (async); Get media attachment
- https://docs.joinmastodon.org/methods/statuses/: Post a new status; Idempotency-Key
- https://docs.joinmastodon.org/user/posting/: Text; Links; Attachments; Post visibility
