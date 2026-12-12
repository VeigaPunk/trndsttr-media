# Pornhub

[Access verdict](#access-verdict) · [Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [Documented conflicts](#documented-conflicts) · [Success evidence](#success-evidence) · [UI and fallbacks](#ui-and-fallbacks) · [Music releases](#music-releases) · [Open items](#open-items) · [Sources](#sources)

This page documents upload mechanics only. Help-center articles were read on 2026-12-09 through the public Zendesk Help Center JSON API (`help.pornhub.com/api/v2/help_center/en-us/articles/{id}.json`). Their `updated_at` dates are given below.

## Access verdict

- **No public official upload API was found.** The status is `unavailable`. This repository does not use, infer or reverse-engineer private endpoints, and unofficial GitHub wrappers are rejected.
- The only route is the logged-in **web uploader**, open only to verified creators. Identity, age, consent and business verification are `operator_required`; no edit to the media can satisfy them.

## Lifecycle

1. **Verified creator.**
   - Model Program: third-party age and identity verification plus human review.
   - Content Partner Program: business document verification, an 18 U.S.C. §2257 records attestation and audits.
2. **Performers.** You can tag up to **7** Collaborators or Co-Performers. Every Co-Performer needs government photo ID **and** a release or consent form; a Collaborator must have an accepted, verified collaboration.
3. **Upload.** Select or drag the file. Size runs from a **minimum of 11MB** to a maximum of 10GB or 50GB (see the conflicts). Fill in the metadata, then submit. The uploader shows "your video has been uploaded successfully".
4. **Moderation.** It runs in this order:
   - title and tags are scanned against a banned-word list;
   - automated CSAM and non-consensual-content tool scans;
   - human review (audio that cannot be understood is rejected);
   - a check of the performer documentation.

   Compliant content is typically published **within 24 hours**, and nothing goes live before moderation is complete.
5. **Conversion.** It takes 24–48 h, SD before HD. You are notified when thumbnails are ready.
6. **Edits.**
   - Title and description can be changed any time in Video Manager → Edit → Settings.
   - Tags **cannot** be edited once submitted; email Model Support to correct them.
   - Thumbnail and privacy are changed in Video Manager.

## Deliverables

| Part | Native representation | Field (web UI) | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File | file dialog or drag and drop | AVI, WMV, MP4, MPG, MOV | documented |
| Video stream | Transcoded | — | Codec not stated. Optimal 30–60 fps; ≥1500 kb/s (8000 recommended); 16:9; 1080p recommended, 4K optimum | documented |
| Audio stream | — | — | Codec not stated. Must be in sync and understandable to moderators. | documented |
| Size | — | — | min 11MB; max **10GB vs 50GB** (conflict) | documented |
| Duration | — | — | maximum not stated | unavailable |
| Title | Text | title | **65 vs 100** characters (conflict); banned-word scan | documented |
| Description | Text | Video Manager → Edit → Settings | length not documented | documented (field exists) |
| Categories | Picklist | categories | **4 vs 8** (conflict); 60 FPS, HD and pornstar categories added automatically; Virtual Reality unlocks VR settings | documented |
| Tags | Words | tags | min 2, max 16; **immutable after submit** | documented |
| Pornstar tags | Picklist | pornstar tags | ≤4 | documented |
| Performers | Collaborator / Co-Performer tags | "Who is in this video?" | ≤7; each with ID + release, or a verified Collaborator | documented / `operator_required` |
| Cover | Generated frames or a custom image | thumbnail picker; custom upload | Custom must be **640x360px**; overlays ≤1/3; no borders or deceptive UI; reviewed separately, approval may take 24–48 h after go-live | documented |
| Chapters | Action Tags on the player bar | system-generated | no editable chapter field | documented |
| Captions / subtitles | — | — | no creator caption upload; Closed Captioning is a platform-curated category | unavailable |
| Visibility | Enum | visibility at upload; Video Manager dropdown | **Public** (free-to-view), **Unlisted** (direct link), **Private** | documented |
| Schedule | Date, time and time zone | "When will this be published" → Schedule Date | ≥12 h and ≤3 months after upload; Tiers counts the upload quarter | documented |
| Shorties | Vertical | toggle "Publish to Shorties Only" | 9:16 | documented |
| URL upload | — | — | named only in Playbook §2.1; no protocol, auth, size or timeout documented | unavailable |
| Network share | Toggle / export setting | "share to network" (YouPorn, Redtube) | — | documented |

## Documented conflicts

The catalog does not pick one value. It stores the conservative value, and the operator reads the live uploader at runtime.

| Item | Value A | Value B | Catalog value |
| --- | --- | --- | --- |
| Title length | 65 (Playbook §2.2; How to Format Videos, updated 2026-11-28) | 100 (Video Titles, updated 2026-12-06) | `title_max_chars: 65` |
| Categories | 4 (Video Categories, updated 2026-12-08) | 8 (How To Upload Videos, updated 2026-12-07; Playbook §2.3) | use ≤4 (in notes) |
| Max file size | 10GB (How To Upload Videos, 2026-12-07; Playbook §1.6) | 50GB (Video Specs, updated 2026-12-09) | `max_bytes: 10000000000` |

## Success evidence

| Tier | Official signal | How to observe |
| --- | --- | --- |
| Transferred | The "your video has been uploaded successfully" notification on the upload page | The browser session stays on the upload page until it appears. No API exists. |
| Processed | The video is listed in Video Manager (`https://www.pornhub.com/video/manage`) and conversion has finished (24–48 h; SD then HD) | Logged-in UI read |
| Public | Visibility is **Public** and, after moderation, the public page `https://www.pornhub.com/view_video.php?viewkey=<key>` is live or the video appears in the channel's public list | Logged-in Visibility read plus a logged-out page read. An Unlisted video also has a reachable URL, so an HTTP 200 alone is **not** public success. |

## UI and fallbacks

- **Web** `[UNVERIFIED UI]`: log in, then open `https://www.pornhub.com/upload`. A research lane observed that it redirects to `/login` when logged out (301). Then drag and drop or **Select videos to upload**, and set visibility and metadata while the progress bar runs. No selectors were observed. Kimi WebBridge or agent-browser may at most fill fields the operator has reviewed, in the operator's own session. Final submission and every attestation stay with the operator.
- **Android:** no official upload app was found; Andypip is not applicable.

## Music releases

**Unsupported.** No audio-only or music-release ingest is documented on this platform: every route is the verified-creator **video** uploader (AVI, WMV, MP4, MPG, MOV; minimum 11MB). The profile's `music` block therefore declares `role: unsupported` and `ingestion: none`, with empty container and codec lists and no cover, loudness, bit-depth or wrap target.

- A music release has no upload target here. `media plan` and `media release` stop with `pornhub does not accept music deliverables`; this repository builds no package for Pornhub.
- Musical content could only arrive as an ordinary video upload (a still-cover video), which is a **video** deliverable under [Deliverables](#deliverables), not a music release.
- Upload stays `operator_required`: it happens in the operator's own logged-in, verified-creator session. Verification (identity, age, consent, business), performer documentation and human moderation cannot be satisfied by any media file.

## Open items

- The live uploader's limits (65 vs 100, 4 vs 8, 10GB vs 50GB) and its error messages have not been observed.
- Thumbnail image format and byte limit are undocumented; only the 640x360px size is given.
- Category editability after submit is undocumented. Only tags are explicitly immutable.

## Generated assets

Assets from `media generate` carry `<asset>.generation.json`; pass them to `media metadata --generated MANIFEST` so the output gains a `synthetic_media` section (profile key `generation`).

| Item | Value | Surface | Evidence |
|---|---|---|---|
| Synthetic-media disclosure | `AI-generated content self-declaration (upload form)` = `"fully or partially AI-generated"` | web | documented |
| Cover image | 640x360 (format unknown), size unknown | web/app only | documented |
| Generated clip | 1920x1080 (16:9, `default_frame`), no single documented cap; then probe/plan/render/verify | — | documented |

- Disclosure: Aylo's DSA risk assessment (April 2026, 7.1.2.20): 'When uploading AI-generated content, users are required to self-declare that the content is fully or partially AI-generated'; a disclosure then shows below the video, and accounts that only upload AI content must carry an 'AI' badge. The exact upload-form label and option values are not published (the help center's only AI article is the title-suggestion tool), so field/value paraphrase the official wording; read the live label in the logged-in uploader. No public API. Source: https://ei.phncdn.com/static/misc/legal/Risk_Assessment_for_Pornhub_April_2026_1784563392.pdf
- Cover: 'The image size must be 640x360px.' Formats and byte limit are undocumented (empty list / null: not enforced). How To Upload Videos (https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos) requires the custom thumbnail to be 'a frame from the video or a photo taken from the set during production', so a cover generated independently of the clip is at review risk; take it from a frame of the generated clip. Thumbnails are reviewed separately (24-48 h). Source: https://help.pornhub.com/hc/en-us/articles/4419860087955-How-to-Add-a-Custom-Thumbnail

## Sources

- https://help.pornhub.lifestyle/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process: Steps 1–3, step-by-step approval (April 2026)
- https://bs.phncdn.com/misc/Pornhub_Playbook_2025_1.pdf: §1.6, §2.1–2.8
- https://help.pornhub.com/hc/en-us/articles/4419870696083-How-To-Upload-Videos: visibility, Shorties, categories, scheduling, conversion, success notification, Video Specs (2026-12-07)
- https://help.pornhub.com/hc/en-us/articles/4419855545619-Video-Titles: 100 characters (2026-12-06)
- https://help.pornhub.com/hc/en-us/articles/4419863257747-How-to-Format-Videos: 65 characters, 16 tags (2026-11-28)
- https://help.pornhub.com/hc/en-us/articles/4419866204819-Video-Categories: up to four (2026-12-08)
- https://help.pornhub.com/hc/en-us/articles/54901851883283-Adding-Tags-to-Your-Videos: 2–16 tags, not editable (2026-11-22)
- https://help.pornhub.com/hc/en-us/articles/4419860087955-How-to-Add-a-Custom-Thumbnail: 640x360px rules (2026-12-06)
- https://help.pornhub.com/hc/en-us/articles/32742657804563-How-do-I-tag-a-Collaborator: up to 7 (2026-10-03)
- https://help.pornhub.com/hc/en-us/articles/4419883865875-How-do-I-change-the-privacy-settings-on-my-video: Private (2026-11-14)
- https://help.pornhub.com/hc/en-us/articles/26163716355731-Can-I-Do-Batch-Uploads-and-Scheduled-Releases: quarter scheduling (2026-10-29)
- https://help.pornhub.com/hc/en-us/articles/4419859542419-Video-Specs: 50GB (2026-12-09)
- https://help.pornhub.com/hc/en-us/articles/19695173119251-What-are-Shorties: "Publish to Shorties Only" (2026-12-08)
- https://help.pornhub.com/hc/en-us/articles/4419869864211-Accessibility: Closed Captioning (2026-12-09)
