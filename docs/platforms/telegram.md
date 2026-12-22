# Telegram

Published directly with `media publish` or `media upload api --platform telegram`. Client: `Telegram` in `src/trndsttr_media/clients/social.py`.

## Setup

| Part | Where | What |
| --- | --- | --- |
| Token | `TELEGRAM_BOT_TOKEN` | bot token from @BotFather; the bot must be allowed to post in the chat |
| Target | `TELEGRAM_CHAT_ID` or `--target` | @channelname or numeric chat id |
| Privacy | `--privacy` or `privacy` | `chat`; always explicit |

- Free and without app review: make a bot with @BotFather and let it post in the channel or group.
- Bots send at most 50 MB, so use `clip` or a smaller render for long videos. Telegram clients support MPEG4; codecs are not listed.
- The caption takes 1024 characters. Who can see the post depends on the chat, so the only privacy value is `chat`.

```sh
media upload api --platform telegram --file OUT.mp4 --title "Title" --privacy chat   # dry run: prints every request
media publish job.json --only telegram --execute --yes
```

## Deliverables

| Part | API field | Bound | Evidence |
| --- | --- | --- | --- |
| Container | File | mp4 | documented |
| Size, duration | — | 50,000,000 bytes; no fixed duration | documented |
| Caption | `caption` | 1024 characters | documented |
| Size | `width`, `height`, `supports_streaming` | Read from the file | documented |
| Cover | `cover` | Not sent | documented |
| Visibility | that of the chat | — | documented |
| Disclosure | none | — | unavailable |

When title and description together exceed the text limit, only the title is posted and the result says so.

## After an interruption

An unfinished upload is not visible to anyone. A rerun continues it, or starts over when the platform dropped it. File and post travel in one request and bots cannot look messages up, so a lost answer stops with `reconcile_required`.

## Success evidence

| Tier | Official signal |
| --- | --- |
| Transferred | `sendVideo` answered `ok: true`. |
| Processed | The same answer carries the message. |
| Public | `https://t.me/CHANNEL/ID` opens, for a public channel. |

The client has run only against a local fake; no live upload has been made with it.

## Generated assets

| Item | Value | Surface | Evidence |
| --- | --- | --- | --- |
| Synthetic-media disclosure | no field | none | unavailable |
| Cover image | no custom cover from this tool | — | unavailable |
| Generated clip | 1920x1080 (16:9, `default_frame`) | — | editorial |

- Disclosure: No AI disclosure field was found in the API pages read; say it in the post text. Source: https://core.telegram.org/bots/api

## Sources

Accessed 2026-12-22.

- https://core.telegram.org/bots/api: Making requests; Sending files; sendVideo
