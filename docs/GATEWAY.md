# The gateway and xsnap in this pipeline

Two sibling projects sit beside `media`. Neither changes the contract in [`POSTURE.md`](POSTURE.md): this package still speaks to platforms over their documented HTTPS APIs, wraps no MCP server and gains no runtime dependency.

| Project | What it is | Its part here |
| --- | --- | --- |
| [Allience Frontier Gateway](https://github.com/VeigaPunk/ds4cc-marketplace/tree/main/allience-frontier-gateway) (`afg`) | A Cloudflare Worker that the operator runs. It holds the operator's own developer apps, signs in to Google, X, Instagram and TikTok, and renews the tokens | Hands `media` a fresh token for each upload, over plain HTTPS |
| [xsnap](https://xsnap.app) | A frozen, public snapshot of the operator's X posts | Read-only source material for scripts, captions and metadata |

The gateway also has an MCP door for chat agents. This package does not use it.

## Why the gateway

`media upload api` reads each platform's token from the environment ([`PUBLISH.md`](PUBLISH.md), "Direct publishing"). Those tokens are short-lived: about an hour on YouTube, two on X, a day on TikTok. This package neither signs in nor renews one, so until now the operator fetched a token by hand before every run. The gateway keeps the refresh tokens and gives out a current access token on request.

## The seam: a token helper

`TRNDSTTR_MEDIA_TOKEN_HELPER` names a command in the manner of a git credential helper. When a token or target variable is not in the environment, `media` runs `HELPER NAME` once and takes the single line it prints as the value (`src/trndsttr_media/helper.py`).

```sh
install -m 755 afg-token ~/.local/bin/afg-token     # from the gateway's bin/; Python standard library only
afg-token --save https://<your gateway>             # asks for a key created in the gateway's panel
export TRNDSTTR_MEDIA_TOKEN_HELPER=afg-token

media channels                                      # youtube, x and tiktok report "from_token_helper"
media publish job.json                              # dry run
media publish job.json --execute --yes              # upload
```

Rules of the helper:

- A variable that is set in the environment wins, and the helper is not asked for it.
- It is asked only for the variables that `media channels` lists, not for a custom `--token-env` name.
- Its answer is never printed, logged, written to a manifest or kept after the run.
- A helper that fails, times out after 60 seconds or prints nothing leaves the variable unset. The command then stops as it does today (`operator_required` or `unavailable`, exit 3), and `media channels` shows the helper's reason under `token_helper`.
- A dry run asks the helper too, so that it plans the same surface as the live run. The helper is the operator's own command; no platform is contacted.
- A token is fetched once per run. If it expires in a very long run, the platform answers `auth_failed`; run the same command again and it continues with a new token.

Without the variable nothing changes. Any other program that follows `HELPER NAME` works; `afg-token --run -- media …` is the alternative that needs no helper variable.

## Stage by stage

| Stage | Command | Gateway | xsnap |
| --- | --- | --- | --- |
| Script and metadata | `media metadata`, `media timeline` | Optional: an agent reads briefs from Gmail or Drive through the gateway's MCP door and hands the text to the operator | `searchPosts`, `getStats`: what the operator already said, and what readers liked |
| Generate and compose | `media generate`, `media compose cover` | No part. `AMR_API_KEY` stays in the environment | `searchPosts` with `media=photo`: the operator's own images |
| Timeline and captions | `media timeline`, `media edit` | No part | `getThread`: a thread as an outline |
| Probe, plan, render, verify, loudness | `media probe`, `plan`, `render`, `verify`, `loudness` | No part. These need no key and no network | No part |
| Before posting to X | `media publish` (dry run) | No part | `searchPosts` with the text as a quoted phrase, to warn about a repeat |
| Disclosure gate | `--ack-disclosure`, `synthetic_media` | No part. The gateway's own `post` tool asks the same question and sets the same fields (`made_with_ai`, `status.containsSyntheticMedia`, `is_ai_generated`) | No part |
| Upload: API | `media upload api`, `media publish --execute --yes` | **Token helper**: `YOUTUBE_ACCESS_TOKEN`, `X_USER_ACCESS_TOKEN`, `TIKTOK_ACCESS_TOKEN` | No part |
| Upload: WebBridge, agent-browser, ADB | `media upload webbridge` and the others | No part. These use the operator's signed-in browser or phone | No part |
| Ledger | `media ledger` | `afg-token --ledger DIR`, then `media ledger import DIR/*.json`: posts the gateway made itself | No part |
| Evidence | `media ledger verify`, `evidence/` | No part | No part. A snapshot is frozen: a post missing from it is not proof that it was never posted, and it cannot verify a new upload. `snapshot.capturedAt` gives its age |

What the gateway's tokens cover:

| Platform | Variable | From the gateway | Note |
| --- | --- | --- | --- |
| YouTube | `YOUTUBE_ACCESS_TOKEN` | Yes | Scope `youtube.upload` |
| X | `X_USER_ACCESS_TOKEN` | Yes | Scopes `tweet.write`, `media.write` |
| TikTok | `TIKTOK_ACCESS_TOKEN` | Yes, for `"privacy": "draft"` | The gateway asks for `video.upload` only; a public post needs `video.publish` and TikTok's audit |
| Instagram | `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | No | This client sends Reels through Facebook Login (`graph.facebook.com`, `rupload.facebook.com`). The gateway signs in with Instagram Login, whose token those hosts do not take. Keep setting this one by hand |
| Vimeo, Facebook, LinkedIn, Bluesky, Mastodon, Telegram, Dailymotion, PeerTube | their own | No | The gateway has no account for them yet |

## One record of what is out

Both sides can post, so they share the record. The ledger identifies a post by platform, account and the SHA-256 of the file. The gateway reports that hash for a post of a single Google Drive file, because Drive supplies it.

```sh
afg-token --ledger out/afg-evidence
media ledger import out/afg-evidence/*.json
```

After that, `media publish --execute --yes` answers `already_uploaded` for a file that the gateway already posted to the same platform. The other direction is not covered: the gateway does not read this ledger, so do not post from the gateway a file that `media` already published. TikTok drafts carry no link and are not exported.

## Which one posts

Use `media` when a source has to be rendered, checked and described for each platform, on a computer with FFmpeg. Use the gateway's `post` tool for a file that is already final, or from a chat on a phone. The gateway does not render, probe or verify media.

## xsnap as source material

xsnap answers plain `GET` requests with JSON and needs no key, so a script can read it without MCP and without a dependency. Its description is at `https://xsnap.app/api/openapi.json`, and the operations in the table above (`findSnapshots`, `getProfile`, `searchPosts`, `getPost`, `getThread`, `getStats`) are defined there. It plays no part in upload, ledger or evidence.

## Evidence

- The token helper is `empirically_tested` against local helper scripts (`tests/test_helper.py`): precedence of the environment, one call per variable, refusal, a helper that cannot start or hangs, and no value in any output.
- The import of gateway posts into the ledger is `empirically_tested` with a document of the gateway's shape (`tests/test_helper.py`).
- The gateway's handout of tokens is tested in its own repository against a local gateway with no account connected. No token of a real account has been handed to `media`, and no upload has been run with one: that needs the operator's deployed gateway and connected accounts.
- The xsnap operations are `documented` from the xsnap pull request that adds them ([VeigaPunk/xsnap#30](https://github.com/VeigaPunk/xsnap/pull/30)). They are not deployed at the time of writing (2026-12-27), so `https://xsnap.app/api/openapi.json` may still answer 404.
