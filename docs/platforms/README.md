# Platform deliverables

One page per target. Each page maps every native deliverable part: streams, container, cover, captions, chapters, metadata, audience and rights, privacy and scheduling, access and quota, and processing state. Each part names its official API field or the UI step, and gives the evidence label. All sources were accessed 2026-12-09. The machine-readable copy for `media plan|verify|metadata` is in [`platforms/<id>.json`](../../platforms/).

| Platform | Official upload API | Public post from this CLI | Default frame (editorial) | Page |
| --- | --- | --- | --- | --- |
| YouTube | Data API v3 `videos.insert` | Possible once the operator grants OAuth. Omitted privacy defaults to **public**, so always pass `privacyStatus`. | landscape | [youtube.md](youtube.md) |
| Vimeo | API 3.4 `POST /me/videos` (tus) | Possible with upload access and the `upload`+`edit` scopes | landscape | [vimeo.md](vimeo.md) |
| TikTok | Content Posting API (Direct Post / Upload to inbox) | Direct Post is `SELF_ONLY` until audited, and a personal uploader is not an eligible audit use. Inbox draft is the honest route. | portrait | [tiktok.md](tiktok.md) |
| X | API v2 chunked `/2/media/upload/*` + `POST /2/tweets` | Possible. Limits follow the posting user's Premium status. | portrait | [x.md](x.md) |
| Pornhub | **None public** | Web uploader only, for verified creators, after moderation | landscape | [pornhub.md](pornhub.md) |

## Reading rules

- `documented`: an official page states it; nothing was executed. `environment_observed`: seen on this host. `parent-observed`: reported by the parent session, not run by this writer. `unavailable`: no native capability. `[UNVERIFIED UI]`: a UI route taken from help text, with no selector or flow observed here.
- Frame profiles (1920x1080, 1080x1920, 1080x1080) are rendering options. They are not platform maxima. `default_frame` is an editorial working choice.
- Numbers stated in decimal "GB" are stored in conservative decimal bytes. `null` means unknown or account-dependent. It does not mean unlimited.
- Upload receipt, processing success and public visibility are three separate states. A doc page, an open upload dialog, an HTTP 200 or a finished progress bar is not a publication.
- Fallback order when the API is not usable: Kimi WebBridge HTTP CLI → `agent-browser` CLI → an Android guest driven over `adb` (on the reference host, the Andypip emulator CLI). Login, 2FA, CAPTCHA, consent and rights declarations stay `operator_required`.
