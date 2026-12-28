# Publishing one source to every platform

`media publish JOB.json` renders, describes and uploads one source for each platform in the job. It is built to be repeated: finished work is skipped, an interrupted upload continues, and one platform never holds back another. When something stops, fix it and run the same command again.

```sh
media ledger import evidence/*.json      # once per machine: remember what is already published
media publish job.json                   # dry run: renders and writes metadata, sends nothing
media publish job.json --execute --yes   # upload; add --ack-disclosure when the job declares synthetic media
```

## The job file

```json
{
  "kind": "media-publish-job",
  "schema_version": 1,
  "source": "master.mp4",
  "title": "Title",
  "description": "Text",
  "tags": ["one", "two"],
  "generated": ["cover.jpg.generation.json"],
  "platforms": {
    "youtube": {"privacy": "private", "synthetic_media": false},
    "vimeo": {"privacy": "nobody"},
    "tiktok": {"title": "Caption", "source": "master-tiktok.mp4"},
    "x": {"title": "Post text", "clip": "0:60"},
    "instagram": {"privacy": "public", "synthetic_media": false},
    "bluesky": {"privacy": "public"},
    "telegram": {"privacy": "chat", "target": "@channel"}
  }
}
```

Paths resolve beside the job file. The whole file is validated before any work starts, and an unknown key is an error.

| Key | Where | Meaning |
| --- | --- | --- |
| `source` | job | The file to publish |
| `source` | platform | Another cut for this platform alone. It does not inherit the job's `clip` and `chapters`, whose times belong to the shared cut |
| `out` | job | Output folder; default `<job name>.out` |
| `title`, `description`, `tags`, `chapters`, `generated`, `cover`, `frame`, `fit`, `clip`, `normalize` | job or platform | Same meaning as the flags of `media metadata` and `media render`; the platform value wins |
| `surface` | platform | `api` (default wherever an API exists; tiktok and x switch to it once their token is set or an `api` key is given), `webbridge` (otherwise), `agent-browser`, or `none` to only build the package |
| `account` | platform | Label of the channel, when one file goes to several |
| `privacy`, `category_id`, `synthetic_media`, `made_for_kids`, `target`, `token_env` | platform, `api` only | Same as `media upload api`. YouTube, TikTok, X, Instagram, Facebook and Dailymotion need `synthetic_media`, or a declaration through `generated` acknowledged with `--ack-disclosure` |
| `entry_url`, `selector` | platform, browser surfaces | Same as `media upload webbridge` |

Each platform gets `<source>.<platform>.mp4` with its manifest, `<source>.<platform>.metadata.json`, and a line in `publish.json`. The exit code is 1 if a platform failed, else 2 if its settings are invalid, else 3 if one waits for the operator, else 0.

## Open on gameplay

The first frame of every cut, wide and vertical, is the game being played or the product being used. The six game showcases of 2026-12-28 each held a menu screen for the first 3 to 4 seconds, and the two most-watched Reels lost most of their viewers in the first 3 (the channel's Metricool figures; a small sample).

- Start in the middle of the action, on the busiest or clearest moment in the footage. A slow first level is as easy to leave as a menu.
- No title card, logo animation, menu or fade from black at the start. The game's name and the first caption lie over the footage, and the logo and download line go on the end card.
- Start the game's own sound with the first frame.
- `media publish` compares the motion of the first 3 seconds with the footage after them. When they move less than half as much, the platform's entry in `publish.json` carries a warning. The video still publishes. The check measures motion only, so an animated title card passes it: look at the first frame yourself.
- To rescue a finished cut that starts on a menu, skip it with `clip`, such as `"clip": "8:34"`. Clipping also shifts `chapters`, so set those for the new start.

On the published files the check flags all 12 game cuts, whose openings moved 0.01 to 0.36 times as much as the rest (`empirically_tested`, 2026-12-28). It does not flag the Usage Bar cuts, which open on an animated title.

## A longer cut for TikTok

TikTok's Creator Rewards Program pays only for original videos [over a minute long](https://newsroom.tiktok.com/introducing-the-new-creator-rewards-program?lang=en) (`documented`, accessed 2026-12-28). So the default for TikTok is its own vertical cut of 65 to 90 seconds, given as `platforms.tiktok.source`. Instagram and YouTube Shorts keep the short vertical cut. The range is a working choice; only the minute is TikTok's rule.

- Fill the time with more material: another level, feature or step. Do not loop, slow down or freeze a short cut to reach the minute, because the program pays for original, high-quality content.
- Film and edit the TikTok cut together with the others, while the raw footage is at hand.
- A TikTok deliverable of 60 seconds or less still publishes. Its entry in `publish.json` and `media plan` carry a warning, so a short one is a decision and not an accident.
- A new cut is a new file for the ledger. Swapping `source` after the short cut is live makes a second post.

If one vertical cut must serve every platform, up to three minutes still counts as a [YouTube Short](https://support.google.com/youtube/answer/15424877?hl=en) (`documented`, accessed 2026-12-28), but one over a minute is blocked there while it has an active copyright claim. Facebook Reels stop at 90 seconds.

`media showcase` makes these cuts from one set of recordings: see [SHOWCASE.md](SHOWCASE.md).

## Direct publishing

Renders run one after another, because platforms share them. Then every API upload runs at the same time, so a job takes as long as its slowest platform. Browser handoffs share one window and take turns.

`media channels` prints, for each platform, the token and target variables, the privacy values, the text limit and what this shell still lacks. It never prints a value.

These tokens are short-lived, and nothing here renews one. Set `TRNDSTTR_MEDIA_TOKEN_HELPER` to a command that prints a current token, and a variable that the environment lacks is asked of it once per run. `media channels` then shows `from_token_helper`, or the helper's reason under `token_helper`. The operator's gateway is such a helper: [`GATEWAY.md`](GATEWAY.md).

| Platform | Token | Where to post | Before the first post |
| --- | --- | --- | --- |
| YouTube | `YOUTUBE_ACCESS_TOKEN` | the token's channel | OAuth client with `youtube.upload` |
| Vimeo | `VIMEO_ACCESS_TOKEN` | the token's account | upload access on the app |
| TikTok | `TIKTOK_ACCESS_TOKEN` | the token's account | developer app; public posts need TikTok's audit, `draft` does not |
| X | `X_USER_ACCESS_TOKEN` | the token's account | developer app with API access |
| Instagram | `INSTAGRAM_ACCESS_TOKEN` | `INSTAGRAM_USER_ID` | professional account linked to a Page |
| Facebook | `FACEBOOK_PAGE_TOKEN` | `FACEBOOK_PAGE_ID` | a Page; Reels of 3 to 90 seconds |
| LinkedIn | `LINKEDIN_ACCESS_TOKEN` | `LINKEDIN_AUTHOR_URN` | developer app with a posting scope |
| Bluesky | `BLUESKY_APP_PASSWORD` | `BLUESKY_HANDLE` | app password, verified email |
| Mastodon | `MASTODON_ACCESS_TOKEN` | `MASTODON_INSTANCE` | token from the server's settings |
| Telegram | `TELEGRAM_BOT_TOKEN` | `TELEGRAM_CHAT_ID` | bot that may post in the channel; 50 MB |
| Dailymotion | `DAILYMOTION_ACCESS_TOKEN` | `DAILYMOTION_PROFILE_ID` | private API key; the token lasts 30 minutes |
| PeerTube | `PEERTUBE_ACCESS_TOKEN` | `PEERTUBE_CHANNEL` | account on an instance; the token lasts a day |

Limits and sources are on each page in [`platforms/`](platforms/README.md). Pornhub and Spotify have no upload API. Threads is left out because its API fetches videos from a public URL and cannot take a local file.

Every client has two steps. `upload` moves the bytes; nothing is visible yet, so it may continue or start over. `publish` is the single request that creates the post. The ledger is written before each step. If the answer to `publish` is lost, the next run asks TikTok, Instagram, Facebook, Bluesky or Mastodon what happened. X, LinkedIn, Telegram, Dailymotion and PeerTube offer no safe way to ask, so the run stops with `reconcile_required` instead of risking a second post.

One `account` label stands for one `target`. For a second page or chat, give each its own label.

## What "idempotent" covers

**Encodes.** A manifest stores a `recipe`: the hash of the FFmpeg arguments, the source and cover hashes, and the FFmpeg version. A deliverable with the same recipe is kept. Another platform that needs the same recipe gets a copy, which goes through that platform's checks. An outdated deliverable is replaced. A file you edited by hand is never replaced. `media render --reuse` applies the same rule to a single file.

**Uploads.** The publish ledger has one entry per platform, account and sha256 of the file. Every live `media upload` step consults it, not only `media publish`.

| Earlier outcome | Next live run |
| --- | --- |
| Platform acknowledged all bytes, or a URL is on record | `already_uploaded`, exit 0; nothing is sent |
| API upload was interrupted | Continues in the same YouTube session or Vimeo placeholder |
| A direct upload was interrupted, or the platform is still processing (`still_processing`, exit 3) | Continues; starts over if the text changed or the session expired |
| A direct post request got no answer | Asks the platform where it can, else `reconcile_required` |
| A TikTok or Facebook draft was sent (`draft_sent`) | `already_handed_off`, exit 3; finish it there, then `media ledger record` |
| File was handed to a browser or app | `already_handed_off`, exit 3; finish it there, then `media ledger record` |
| Vimeo never answered the create request, or the session expired | `reconcile_required`, exit 3; look in the account first |
| Platform refused with a 4xx | No entry; the run starts normally |
| Another process is sending the same file | `upload_in_progress`, exit 3 |

`--again` sends a second copy on purpose. A re-encode changes the hash, so it counts as a new file.

## The ledger

It is one JSON file in `$TRNDSTTR_MEDIA_STATE`, else `$XDG_STATE_HOME/trndsttr-media`, else `~/.local/state/trndsttr-media`. It is readable only by you, because an open upload session can be used without a token. No command prints session links, and `*.media-state.json` is ignored by git.

```sh
media ledger list [--platform ID]
media ledger record --platform x --file out.mp4 --url https://x.com/NAME/status/ID
media ledger forget --platform x --file out.mp4
media ledger verify                      # signed-out oEmbed check that recorded URLs open
```

`import` reads only evidence that ties a file hash to a permalink. The 2026-12-12 OST wave has URLs but no deliverable hashes, so those posts are not protected until you run `media ledger record` for each file.

`verify` covers YouTube, Vimeo, TikTok, X and Bluesky and skips the rest. It proves that a link opens, not that a video is listed: an unlisted video answers the same way. X can refuse a public post there, so a refusal from X is reported as `unknown`.

## Evidence

The API paths, interruptions and handoffs are `empirically_tested` against local servers that play the platforms (`tests/test_ledger.py`, `tests/test_publish.py`, `tests/test_direct.py`). Those servers answer in the documented shapes; a real platform may still differ. No live upload has been run through `media publish`. YouTube's resume behaviour follows its [resumable upload guide](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) (`documented`, accessed 2026-12-21).
