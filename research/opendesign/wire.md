# AMR native media wire — implementation handoff

Accessed and probed 2026-12-11 UTC. Evidence labels follow `docs/POSTURE.md`.

## 1. Use the native media API, not the AIHubMix adapter wire

**Adopt direct native AMR HTTP.** The OpenAI-compatible model list and the native media API are sibling surfaces on the same origin:

- `GET https://amr-link.open-design.ai/v1/models` — 200, 67 models, including 17 image/video-output ids (`environment_observed`; [catalog evidence](evidence/native-catalog-2026-12-11.json)).
- `GET https://amr-link.open-design.ai/api/v1/media/models?expand=schema` — 200; native endpoints, per-model `input_schema`, `capabilities`, and `limits` (`environment_observed`).
- `GET /v1/media/models` — 404 (`environment_observed`). Do **not** append `media` to the OpenAI `/v1` base.
- Official native API documentation: <https://open-design.ai/help/cloud-api/> (`documented`).

For the contract default, derive the roots as follows; a configured non-default base with another shape needs its own explicit mapping rather than blind string surgery:

```python
amr_base = "https://amr-link.open-design.ai/v1"
origin = amr_base.removesuffix("/v1")
media_root = origin + "/api/v1/media"
models_url = origin + "/v1/models"
```

Send `Authorization: Bearer $AMR_API_KEY`, `Content-Type: application/json` on JSON POSTs, and a fresh unique `Idempotency-Key` for each new generation. Retry a submission whose outcome is uncertain only with the **same** key and identical body; a new task can be a new charge (`documented`, official Cloud API guide). Never put either credential in a manifest or log.

The daemon's `media-adapters/{seed,video}.ts` builders produce **AIHubMix** `/v1/images/generations` and `/v1/videos` provider wires. They are useful family documentation but are not the native AMR media protocol. Native AMR generation in this checkout instead delegates to Vela CLI in `apps/daemon/src/media/vela.ts:400-517,648-785`; installed Vela 0.1.8 and the official API confirm the native routes below (`environment_observed` + `documented`).

## 2. Images

### Generate

`POST /api/v1/media/images/generations`

```json
{
  "model": "gpt-image-2.6-flare",
  "prompt": "Minimal geometric thumbnail, no text",
  "output": {"aspect_ratio": "1:1", "resolution": "1K"},
  "quality": "low",
  "complexity": "low",
  "output_format": "png",
  "n": 1
}
```

`output` and legacy flat `size` are mutually exclusive. Prefer `output`; its aspect/resolution pair must exactly match a published generation profile. Unsupported fields or combinations return `400 invalid_request` (`documented`). All image submissions are asynchronous even though the daemon waits for them:

```text
HTTP 202
{"task_id":"mit_…","status":"queued"}

GET /api/v1/media/images/tasks/{task_id}
HTTP 200
{
  "task_id":"mit_…",
  "status":"queued|running|succeeded|failed|cancelled",
  "assets":[
    {"asset_id":"ma_…","kind":"image","mime_type":"image/png",
     "size_bytes":782132,"url":"<signed-url>"}
  ]
}
```

The queued shape, running/succeeded sequence, and succeeded asset fields were observed live. Download `assets[0].url` (or all `n` assets) without forwarding AMR Authorization to another origin. Re-query the task for a fresh signed URL after expiry (`documented` + `empirically_tested`). Probe: `gpt-image-2.6-flare`, 1:1/1K, low/low, started `2026-12-11T22:24:36.613033Z`; submit 202, five polls, signed download 200, PNG 1024×1024, 782,132 bytes, SHA-256 `15fcf54449b2c679fb2d6e8631108ad0012d0bc731d9888c0fa2a7008f343456` ([sanitized evidence](evidence/native-image-gpt-image-flare-2026-12-11.json)).

### Edit / reference images

`POST /api/v1/media/images/edits` has the same output and task lifecycle but requires:

```json
{
  "model": "seedream-5.5",
  "prompt": "Replace the background with studio white",
  "images": ["ma_committed_asset_id"],
  "output": {"aspect_ratio": "9:16", "resolution": "1.5K"},
  "output_format": "png"
}
```

`images` is a string array of **committed asset ids**, not data URLs. Published maxima: 16 for `gpt-image-2.6-*`, 14 for `nano-banana-*`, 10 for Seedream and `gpt-image-2` (`environment_observed`, expanded schema). `mask_asset_id` and `markup_asset_id` are edit-only extras on `gpt-image-2.6-*`.

Reference preparation was live-tested without another generation (`empirically_tested`; [upload evidence](evidence/native-reference-upload-2026-12-11.json)):

1. `POST /api/v1/media/uploads` with `{"mime_type":"image/png","size_bytes":782132}` → **201** `{asset_id, upload_url, upload_expires_in_seconds:300}`.
2. `PUT` raw bytes to `upload_url` with the matching `Content-Type`, without AMR Authorization → **200**.
3. `POST /api/v1/media/uploads/{asset_id}/commit` with `{}` → **200** `{asset_id,status:"ready",kind:"image",mime_type,size_bytes,url,url_expires_in_seconds:300,created_at,expires_at:null}`.

### Model-specific top-level parameters

The live expanded schema, not upstream provider-native guesses, is the authority for accepted fields (`environment_observed`). Exhaustive normalized profiles and parameter enums are in `catalog/generation.json`.

| Family | Models | Accepted generation parameters beyond `model`, `prompt`, `size`/`output` |
| --- | --- | --- |
| GPT Image | `gpt-image-2` | `quality=high|low|medium` (schema default `low`), `output_format=jpeg|png` |
| GPT Image 2.6 | `gpt-image-2.6-flare`, `gpt-image-2.6-sunburst` | `quality`, `output_format=png|jpeg|webp|gif`, `background`, `complexity`, `moderation`, `n=1..10`; GIF-only `frame_count=2..16`, `frame_duration_ms=20..2000`; edits add mask/markup |
| Nano Banana | `nano-banana-2`, `nano-banana-2-lite`, `nano-banana-3` | v2: `seed`, `thinking_level`; full v2 adds `web_search`, `image_search`, `temperature`, `top_p`; v3 adds `output_format=png|jpeg|svg`, `background`, `thinking_level=minimal|medium|high`, `web_search`, `image_search` |
| Seedream | `seedream-5.0`, `5.0-flash`, `5.0-pro`, `5.5` | all accept `output_format`; flash adds `seed`, `negative_prompt`, `optimize_prompt`, `watermark`; pro adds `prompt_optimization_mode`; 5.5 adds `background`, `seed`, `optimize_prompt`, `watermark` |

`nano-banana-3-lite` appears in `/v1/models` but not the account's native media catalog; no native endpoint/schema was observed for it. Do not infer it from v3 (`environment_observed`).

## 3. Videos

Submit `POST /api/v1/media/videos/tasks`; poll `GET /api/v1/media/videos/tasks/{task_id}`; after `status:"succeeded"`, download `GET /api/v1/media/videos/tasks/{task_id}/content` with the same-workspace Bearer key (`documented`). Submission is specified as HTTP 202 `{task_id,status}`; terminal states are `succeeded`, `failed`, `cancelled`.

Common body:

```json
{
  "model": "doubao-seedance-2-5-260628",
  "prompt": "Slowly pan across a quiet mountain lake",
  "images": [{"asset_id": "ma_committed_asset_id", "role": "first_frame"}],
  "duration": 5,
  "resolution": "720p",
  "ratio": "16:9"
}
```

`images` uses committed ids and role objects, not image-edit's string array. When a first/last frame controls the shape, omit `ratio` or use `"adaptive"` where published (`environment_observed`).

| Model | Duration (s) | Resolution | Ratio | Inputs / extras from expanded schema |
| --- | --- | --- | --- | --- |
| `doubao-seedance-2-5-260628` | integer 4–30 | `480p`, `720p`, `1080p` | `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `21:9`, `adaptive` | max 1 image (`first_frame`, `reference`); videos, audios, `omni_reference_task_type`, `generate_audio` |
| `doubao-seedance-2-5-flash-261115` | integer 4–30 | `480p`, `720p` | same as above | same as above |
| `happywan` | `2..30` plus `-1` sentinel | `480p`, `720p`, `1080p` | `adaptive`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` | max 5 images incl. `last_frame`, max 1 video + 1 audio; `omni_reference_task_type`, `generate_audio`, `watermark` |
| `magi-2` | `4`, `5` | `1080p` only | `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `21:9` | max 5 images incl. `last_frame`; `generate_audio` accepts only `true` |
| `wan-2.7` | integer 2–15 | `720p`, `1080p` | `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `adaptive` | max 1 image (`first_frame`, `reference`) |

`happywan-lite` is listed by `/v1/models` but absent from the account's native media catalog; its native wire is therefore `unavailable` here, not a reason to reuse the AIHubMix `happyhorse` body (`environment_observed`).

None of the native video schemas above publishes `seed`; do not forward the generic CLI seed flag or claim deterministic video generation. Image `seed` is likewise model-specific (Nano Banana v2/v2-lite and Seedream Flash/5.5 only in this catalog) (`environment_observed`).

Two budget-limited submissions were rejected before creating a task: Seedance Flash 4s/480p at `2026-12-11T22:24:53.539818Z` and MAGI-2 4s/1080p at `2026-12-11T22:25:09.532642Z`, both HTTP **429** `{"error":"tier_limit_exceeded"}` (`empirically_tested`; [Seedance](evidence/native-video-seedance-flash-2026-12-11.json), [MAGI](evidence/native-video-magi-2-2026-12-11.json)). Thus submit/poll/download is `documented`, but a completed native video task is **not** claimed. Entitlement requires `operator_required`; do not automatically resubmit across paid models.

## 4. Errors and schema conflicts

- Live: HTTP 429 `tier_limit_exceeded` for both video submissions; stop for plan/entitlement action (`empirically_tested` + `operator_required`).
- Official: HTTP 400 `invalid_request` for invalid image fields/combinations; MAGI-2 concurrency returns HTTP 429 `{"error":"video_concurrency_limit_exceeded"}` (`documented`). These are distinct from entitlement.
- Daemon Vela failures may carry `{error:{code,message,retryable,subject}}`; `safety_rejection` is stable, with subject `prompt|input_image|output_image` (`apps/daemon/src/media/vela.ts:519-644`, `environment_observed`). Do not convert every 429 into a safety or balance error.
- Official prose and live schema disagree in places: GPT-2.6 quality options/defaults, MAGI duration default, HappyWan duration default. Preserve this conflict; use explicit valid values from the current `input_schema` and omit unneeded defaults. The catalog records both where relevant rather than silently resolving it.
- `wan-2.7` returned a malformed-looking capability default resolution `"p"` while its `input_schema` correctly allows `720p|1080p` (`environment_observed`). Treat that capability default as unusable; do not send it.

## 5. Client boundary

Use Python stdlib `urllib`; stream downloads; cap JSON response sizes; poll with a total deadline; retain `task_id` before polling so a timeout can resume rather than duplicate a paid submission. Only send Authorization to the AMR origin. Generated files still enter the existing local `probe → plan → render → verify` flow; the HTTP 202 response is task acceptance, never a verified asset.
