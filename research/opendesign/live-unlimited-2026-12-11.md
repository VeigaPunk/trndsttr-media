# Go-Pro unlimited: live runs and mapping (2026-12-11)

Appendix to [synthesis.md](synthesis.md) for the generation stage. Labels follow [POSTURE.md](../../docs/POSTURE.md). Sanitized record: [`evidence/generation-unlimited-2026-12-11.json`](../../evidence/generation-unlimited-2026-12-11.json).

## Plan authority

https://go.open-design.ai/ (accessed 2026-12-11, `documented`): Go-Pro lists 10 unlimited items, 14 d unlimited yearly / 7 d unlimited monthly. The image and video caps below were run against native AMR models; nothing else on the page was inspected or executed.

| Go-Pro cap (`documented`) | Native model | Native schema (`environment_observed`) | Live run (`empirically_tested`) |
| --- | --- | --- | --- |
| Nano Banana 3, 1K | `nano-banana-3` | 1K/2K/4K/8K | 1024x1024 PNG, 1,752,387 bytes, task `mit_pxidj1n9vvveihomhif1vazc` |
| Seedream 5.5, 1K | `seedream-5.5` | 1K/1.5K/2K | 1024x1024 PNG, 1,629,116 bytes, task `mit_k8hciwdcwh7rswtl1b2t9d4k` |
| Seedream 5.0, 1K | `seedream-5.0-flash` (see caveat) | 1K/1.5K/2K | no size requested: 2048x2048 JPEG, 734,515 bytes, task `mit_lk8a2xyicnrx7i2hjdg06382`; 1K 9:16 under `--platform tiktok`: 1080x1920 JPEG, 107,582 bytes, task `mit_yrsjy0jx2btx0qwip7jwbej7` |
| Magi-2, 1080p/5 s | `magi-2` | 1080p, 4 or 5 s | 1920x1080, 25 fps, 5.2 s, H.264+AAC, 3,907,932 bytes, task `880211909294085` |
| HappyWan, 480p/5 s | `happywan` | 480p/720p/1080p, 2-30 s | 854x480, 24 fps, 5.04 s, H.264+AAC, 2,283,739 bytes, task `d672e1c7-7a6b-40f3-87d0-b01cf5ee76e3` |

Native schema facts come from `GET /api/v1/media/models?expand=schema`; the normalized subset is in [`catalog/generation.json`](../../catalog/generation.json).

## Pipeline proof

All local, YouTube target, no upload (`empirically_tested`):

- `media compose cover` over `nano-banana-3.png` with `title-band`: `yt-cover-composed.jpg`, 3840x2160, 299,896 bytes, `synthetic: true` inherited from the background.
- `media plan` on `magi-2-5s-1080p.mp4` chose `passthrough`; `media render` produced `yt-magi-2.mp4` (3,907,576 bytes) with 11 of 11 manifest checks ok; `media verify` passed.
- `media metadata` wrote `yt-metadata.json` with `synthetic_media.declared: true`, field `status.containsSyntheticMedia`, two assets (cover, clip), 3 of 3 checks ok.

## Observed caveats

- **Seedream 5.0 1K maps ambiguously.** Native `seedream-5.0` publishes only 2K and 3K, so the page's "Seedream 5.0 1K" cannot be that entry at 1K. `seedream-5.0-flash` publishes 1K/1.5K/2K, returned 2K when no size was requested and 1K when the TikTok target constrained it. Native `seedream-5.0` was not run at 1K.
- **Earlier blocker is resolved for the capped models.** `magi-2` and `happywan` at the exact caps returned completed tasks; the earlier 4 s probes in [`evidence/generation-2026-12-11.json`](../../evidence/generation-2026-12-11.json) returned HTTP 429 `tier_limit_exceeded` before task creation. `doubao-seedance-2-5-flash-261115` (4 s 480p) has no unlimited cap and its rejection is unchanged.
- **Audio and 3D are not unlimited.** Native `elevenlabs-v3`, `elevenlabs-music-v2`, `elevenlabs-sound-v3` and `tripo-3.0` exist, but the Go-Pro page gives them no unlimited badge; they were not run.
