# Pornhub

[Access verdict](#access-verdict) · [Lifecycle](#lifecycle) · [Deliverables](#deliverables) · [UI and fallbacks](#ui-and-fallbacks) · [Conflicts and open items](#conflicts-and-open-items) · [Sources](#sources)

This page documents upload mechanics only.

## Access verdict

- **No public official upload API was found.** The status is `unavailable`. This repository does not use, infer or reverse-engineer private endpoints, and unofficial GitHub wrappers are rejected.
- The only route is the logged-in **web uploader**, open only to verified creators. Identity, age, consent and business verification are `operator_required`; no edit to the media can satisfy them.

## Lifecycle

1. **Verified creator.**
   - Model Program: third-party age and identity verification plus human review.
   - Content Partner Program: business document verification, an 18 U.S.C. §2257 records attestation and audits.
2. **Co-performers.** Before upload, every performer needs government photo ID **and** consent documentation (for example a signed release). A verified-model Collaborator tag can replace this.
3. **Upload.** Use the web uploader, by file or by URL, then fill in the metadata.
4. **Moderation.** It runs in this order:
   - title and tags are scanned against a banned-word list;
   - automated CSAM and non-consensual-content tool and hash scans;
   - human review (audio that cannot be understood is rejected);
   - a check of the performer documentation.
5. **Publication.** Approved content is typically published **within 24 hours**. It cannot go live before moderation is complete. Missing documentation blocks approval until it is supplied. Violations are removed and fingerprinted, and the uploader may be banned or reported.

## Deliverables

Specifications come from the official Pornhub Playbook (2025) PDF on the Pornhub CDN. They are partner recommendations unless stated otherwise, and none was verified by an upload.

| Part | Native representation | Field (web UI) | Documented bound | Evidence |
| --- | --- | --- | --- | --- |
| Container | File | file dialog or URL | AVI, WMV, MP4, MPG, MOV | documented |
| Video stream | Transcoded | — | Codec not stated. Optimal 30–60 fps; bitrate ≥1500 kb/s (8000 recommended); 16:9; 1080p recommended, 4K optimum. Shorties are 9:16. VR has separate specs. | documented |
| Audio stream | — | — | Codec not stated. Audio must be in sync and understandable to moderators. | documented |
| Size / duration | — | — | ≤10GB; maximum duration not stated (≥5 min requested for homepage feature) | documented |
| Title | Text | title | ≤65 characters; banned-word scan | documented |
| Description | — | — | not documented | unavailable |
| Categories | Picklist | categories | ≤8; 60 FPS, HD and pornstar categories are added automatically; Virtual Reality unlocks VR settings | documented |
| Tags | Words | tags | ≤16 | documented |
| Performer tags | Picklist | pornstar tags | ≤4 | documented |
| Cover | Generated frame or custom image | thumbnail picker or custom upload | Overlays ≤1/3; no borders or deceptive UI; actions must appear in the video | documented |
| Chapters | Automatic Action Tags on the player bar | not user-editable | — | documented |
| Subtitles | — | — | not documented | unavailable |
| Visibility | Setting | visibility on the upload page | values not documented | documented (exists) |
| Schedule | Date/time | "When will this be published" | Tiers videos must be scheduled within the quarter | documented |
| Network share | Toggle | "share to network" (YouPorn, Redtube) | — | documented |
| Consent / age | Documents | verification flows | every performer | documented / `operator_required` |

## UI and fallbacks

- **Web** `[UNVERIFIED UI]`: log in → the play-button icon next to the search bar → drag and drop, or **Select videos to upload**, or upload via URL → choose video type, visibility and metadata while the progress bar fills. No selectors were observed. Browser automation, whether WebBridge or agent-browser, may at most fill operator-reviewed fields in the operator's own session. Final submission and every attestation stay with the operator.
- **Android:** no official upload app was found; Andypip is not applicable.
- **Success** means the platform shows the video as published after moderation. Upload completion is not success.

## Conflicts and open items

- The Playbook is a 2025 partner marketing PDF, not a technical API specification. Re-confirm the limits on the live uploader.
- Whether a private partner integration exists is unknown and out of scope.

## Sources

- https://help.pornhub.lifestyle/hc/en-us/articles/34927506861843-Verification-Upload-and-Content-Moderation-Process: Steps 1–3, step-by-step approval (April 2026)
- https://bs.phncdn.com/misc/Pornhub_Playbook_2025_1.pdf: sections 1.3, 1.6, 2.1–2.8
