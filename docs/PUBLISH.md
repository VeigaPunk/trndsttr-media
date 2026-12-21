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
    "youtube": {"privacy": "private"},
    "vimeo": {"privacy": "nobody"},
    "tiktok": {"title": "Caption"},
    "x": {"title": "Post text", "clip": "0:60"}
  }
}
```

Paths resolve beside the job file. The whole file is validated before any work starts, and an unknown key is an error.

| Key | Where | Meaning |
| --- | --- | --- |
| `source` | job | The file to publish |
| `out` | job | Output folder; default `<job name>.out` |
| `title`, `description`, `tags`, `chapters`, `generated`, `cover`, `frame`, `fit`, `clip`, `normalize` | job or platform | Same meaning as the flags of `media metadata` and `media render`; the platform value wins |
| `surface` | platform | `api` (default for youtube and vimeo), `webbridge` (default for the rest), `agent-browser`, or `none` to only build the package |
| `account` | platform | Label of the channel, when one file goes to several |
| `privacy`, `category_id`, `synthetic_media` | platform, `api` only | Same as `media upload api`. YouTube needs `synthetic_media`, or a declaration through `generated` acknowledged with `--ack-disclosure` |
| `entry_url`, `selector` | platform, browser surfaces | Same as `media upload webbridge` |

Each platform gets `<source>.<platform>.mp4` with its manifest, `<source>.<platform>.metadata.json`, and a line in `publish.json`. The exit code is 1 if a platform failed, else 2 if its settings are invalid, else 3 if one waits for the operator, else 0.

## What "idempotent" covers

**Encodes.** A manifest stores a `recipe`: the hash of the FFmpeg arguments, the source and cover hashes, and the FFmpeg version. A deliverable with the same recipe is kept. Another platform that needs the same recipe gets a copy, which goes through that platform's checks. An outdated deliverable is replaced. A file you edited by hand is never replaced. `media render --reuse` applies the same rule to a single file.

**Uploads.** The publish ledger has one entry per platform, account and sha256 of the file. Every live `media upload` step consults it, not only `media publish`.

| Earlier outcome | Next live run |
| --- | --- |
| Platform acknowledged all bytes, or a URL is on record | `already_uploaded`, exit 0; nothing is sent |
| API upload was interrupted | Continues in the same YouTube session or Vimeo placeholder |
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

`verify` proves that a link opens, not that a video is listed: an unlisted video answers the same way. X can refuse a public post there, so a refusal from X is reported as `unknown`.

## Evidence

The API paths, interruptions and handoffs are `empirically_tested` against local servers that play the platforms (`tests/test_ledger.py`, `tests/test_publish.py`). No live upload has been run through `media publish`. YouTube's resume behaviour follows its [resumable upload guide](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) (`documented`, accessed 2026-12-21).
