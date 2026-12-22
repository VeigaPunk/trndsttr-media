# LinkedIn

Published directly with `media publish` or `media upload api --platform linkedin`. Client: `LinkedIn` in `src/trndsttr_media/clients/social.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `LINKEDIN_ACCESS_TOKEN` | token with w_member_social (person) or w_organization_social (company page) |
| Target | `LINKEDIN_AUTHOR_URN` or `--target` | urn:li:person:ID or urn:li:organization:ID |
| Privacy | `--privacy` or `privacy` | `public`, `connections`; always explicit |

- Posts as a person (w_member_social) or as a company page (w_organization_social, for its admins). The target is the author's URN.
- Videos are MP4, 3 seconds to 30 minutes and 75 KB to 500 MB. Codecs are not listed, so they are unknown here.
- Requests carry Linkedin-Version 202611, which LinkedIn supports for at least one year. Commentary is in LinkedIn's little text format; the client escapes its reserved characters and keeps #hashtags.
- 3000 characters is the widely reported commentary limit; the Posts API page read here does not state it.

```sh
media upload api --platform linkedin --file OUT.mp4 --title "Title" --privacy public   # dry run: prints every request
media publish job.json --only linkedin --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4 | documented |
| Size, duration | — | 500,000,000 bytes; 1800 s | documented |
| Post text | `commentary` | 3000 characters (not stated by the API page) | documented |
| Video title | `content.media.title` | — | documented |
| Visibility | `visibility` `PUBLIC` or `CONNECTIONS` | — | documented |
| Cover, captions | `uploadThumbnail`, `uploadCaptions` | Not sent | documented |
| Disclosure | none found | — | unavailable |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. LinkedIn has no key that makes the post request repeatable, so a lost answer stops with `reconcile_required`.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | Every part returned an ETag and finalize answered 200. |
| Processed | Video `status` is `AVAILABLE`. |
| Public | `x-restli-id` was returned and the post opens. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | no field | none | unavailable |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: No AI disclosure field was found in the API pages read; say it in the post text. Source: https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api

## Sources

Accessed 2026-12-22.

- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api: Permissions; Video File Size Specifications; Initialize, upload, finalize; Get a Video
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api: Create Organic Posts; x-restli-id
- https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/little-text-format: Reserved characters
- https://learn.microsoft.com/en-us/linkedin/marketing/versioning: Latest version 202611; one year of support
