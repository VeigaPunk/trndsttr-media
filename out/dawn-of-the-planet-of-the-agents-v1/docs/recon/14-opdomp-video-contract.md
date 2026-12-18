# Lane 14 — opdomp video contract (deep read + live dry-run evidence)

**Scope**: `opdomp_video` implementation contract for production planning of "DAWN OF THE PLANET OF THE AGENTS".
**Plugin root** (`P`): `/home/vgpnk/.omp/plugins/node_modules/opdomp/`
**Repo cwd**: `/home/vgpnk/Projects/ytchan` (no `.omp/plugin-overrides.json`; `media --version` → `media 0.1.0`, exit 0)
**Method**: read `P/src/tools/video.ts`, `P/src/jobs.ts`, `P/src/state.ts`, `P/src/amr/{client,schema,assets,sidecar,transport,errors,polling,types,auth}.ts`, `P/src/results.ts`, `P/src/settings.ts`, `P/docs/{USAGE,MODELS,CATALOG,SURFACES,ARCHITECTURE}.md`, `P/CONTRACT.md`, `P/README.md`, `P/package.json`, tests; live `opdomp_models` (entitled catalog) and `opdomp_video {dryRun:true}` (free, zero writes/POSTs). No paid calls, no repo edits, no uploads.
**Evidence grade legend**: `MEASURED` = command/tool call + observed result; `SOURCE` = file:line; `INFERENCE` = derived, not directly observed.

---

## 0. Executive answer (production-critical)

1. **Every non-dryRun `opdomp_video` call = exactly one paid POST** (`POST /api/v1/media/videos/tasks`), after free preflight (schema, path containment, reference modality/size, no-overwrite). `dryRun:true` is read-approval and free: returns exact route/body/upload placeholders, does no upload/POST/file/state/job. `SOURCE P/src/tools/video.ts:162-200`, `MEASURED` dry runs below.
2. **Async path returns immediately with receipt** `{jobId, providerTaskId, status:"queued", kind:"video", model}` if host `ctx.startAsyncJob` exists (`SOURCE video.ts:243-253`, `jobs.ts:275-342`; test `P/test/extension/surface.test.ts:463-512`). Background job polls and downloads; its **final output is a JSON string** `{jobId,providerTaskId,kind,model,status:"succeeded",path,sidecar,bytes,durationSeconds?,note?}` (`SOURCE jobs.ts:302-312`), surfaced by host as `async-result` notice (`SOURCE README.md:476`). **Inline fallback** (no `startAsyncJob`, or it throws synchronously) blocks the tool call until poll+download completes and returns `MediaPathDetails {mediaPath,kind,model,taskId,sidecar,bytes,sha256,mime,durationSeconds?,note?}` with a note `Ran inline because ctx.startAsyncJob ...` (`SOURCE jobs.ts:345-377`, `results.ts:353-387`; test `surface.test.ts:514-533`).
3. **One task id persisted immediately after 202** in the session branch as `io.opdomp.media.state` `{providerTaskId, kind:"video", model, status:"queued", startedAt}` and restored on `session_start` (`SOURCE video.ts:217-219`, `state.ts:111-185`). **But background job handles do NOT survive session restart**; there is **no native video download-by-taskId tool** (only `opdomp_status` poll and `opdomp_asset lastFrame`). If the job dies before download, the paid video is not recoverable via opdomp tools. `SOURCE P/README.md:621`, `jobs.ts` (in-memory maps), `client.ts` (download only inside job), grep `videos/tasks` hits. `INFERENCE` (consequence).
4. **No overwrite support**: existing `out` OR `<out>.generation.json` → free `AMR asset_error: refusing to overwrite an existing file` at preflight **before catalog read/upload/POST** (`SOURCE client.ts:93`, `assets.ts:9-27`). Sidecar writer also refuses existing target via `absent` + hard link (`sidecar.ts:94-131`).
5. **No dedupe across calls**: `Idempotency-Key` is a fresh random UUID per POST (`SOURCE transport.ts:112`), no local cache by request hash. Within one call, `submittedError` prevents host credential-rotation replay of the paid POST (`SOURCE client.ts:60,83-113`). Duplicate paid submissions are avoided only by operator/workflow discipline (deterministic `out`, pre-check, status re-query, never re-call after receipt).
6. **Entitlement stop gate**: HTTP 429 bodyCode `tier_limit_exceeded` → `quota_exceeded` (non-retryable; excluded from auth rotation) → stop, keep task id if any, no key rotation / model fan-out / resubmit. `video_concurrency_limit_exceeded` (429) → `rate_limited` [video_concurrency_limit_exceeded], non-retryable on submit; follow `Retry-After`, do not immediately resubmit (`SOURCE errors.ts:45-58`, `auth.ts:42-44`, `P/docs/MODELS.md:153-180, 300-315`).
7. **Live catalog now has 9 entitled video models**, not the 5 in stale `docs/MODELS.md` table: adds `happywan-prime`, `kling-4.5-preview`, `wan3.0-video`, `wan3.0-video-prime`. Live `opdomp_models` is authoritative (`MEASURED`; docs `MODELS.md:6,129-143` stale).
8. **For 4 parallel hero shots**: 4 parallel `opdomp_video` calls with distinct explicit `out` under the workspace (e.g. `work/dawn/shots/hero1.mp4`…`hero4.mp4`), after free `dryRun:true` on each; collect 4 receipts; readiness = background job completion JSON (`status:"succeeded"`, `path`, `sidecar`) AND both files exist on disk (`stat`); never call `opdomp_video` again for the same shot while/when a task exists — use `opdomp_status` (free) by `jobId` or `providerTaskId` (`remote:false` for local-only). Exact sequence §12.

---

## 1. Parameter surface and wire mapping (`opdomp_video`)

`SOURCE P/src/tools/video.ts:53-107,116-160`, `P/docs/USAGE.md:338-387`; verified by dry runs (`MEASURED`).

| Param | Wire behavior | Evidence |
| --- | --- | --- |
| `model?` | top-level `model`; falls back to setting `videoModel`; **no default** (error `No video model: pass model, set ...`) | `SOURCE video.ts:116-120`; `MEASURED` dryRun without model → `No video model: pass model, set the opdomp videoModel setting, or run opdomp_models.` |
| `prompt` (req) | top-level `prompt`; non-empty; checked against `limits.max_prompt_length` if published (live video rows publish none) | `SOURCE schema.ts:363-366` |
| `durationSeconds?` | top-level `duration` (integer; enum from model schema) | `MEASURED` body `"duration":5` |
| `aspectRatio?` | top-level **`ratio`** (not `aspect_ratio`) | `MEASURED` body `"ratio":"16:9"` |
| `resolution?` | top-level `resolution` | `MEASURED` |
| `references?` | `images[]` objects `{role, asset_id}`; strings default role `reference`; `{file,role}` role checked against model `images[].role` enum; local files become `$upload:<n>` and uploaded; `ma_*` pass through | `SOURCE schema.ts:286-340`, `video.ts:87-94,162-172`; `MEASURED` both ma_ and local dry runs |
| `videoReferences?` | `videos[] = [{asset_id}]`, no role; local must sniff `video/mp4`/`video/quicktime`; max from `min(caps.max_input_videos, schema videos.maxItems)` | `SOURCE schema.ts:294-337` |
| `audioReferences?` | `audios[] = [{asset_id}]`, no role; local must sniff `audio/wav`/`audio/mpeg` (WAV RIFF or MP3 ID3/frame sync; **no flac/ogg/aac**) | `SOURCE assets.ts:75-95`, `schema.ts:334-340` |
| `generateAudio?` | top-level `generate_audio`; refused free if model schema doesn't publish it; must satisfy enum (magi-2 only `true`) | `MEASURED` refusals for wan-2.7 and magi-2 false |
| `omniReferenceTaskType?` | top-level `omni_reference_task_type`; enum auto/reference/edit/extend on models that publish it | `MEASURED` dryRun |
| `watermark?` | top-level `watermark` on models that publish it (`happywan`, `happywan-prime`, `kling-4.5-preview`, `wan3.0-*`); refused otherwise | `MEASURED` wan-2.7 refusal `model does not publish watermark` |
| `seed?` | top-level `seed`; **no live video model publishes `seed`** → always free refusal currently | `SOURCE schema.ts:384`; `MEASURED` `model does not publish seed` |
| `options?` | extra top-level snake_case provider properties; named-param collisions refused (`options.generate_audio conflicts with the named parameter for generate_audio`); `options.images`/`options.output` refused (`use references and image output options`); unpromoted property e.g. `return_last_frame` refused unless published (`model does not publish return_last_frame`) | `SOURCE video.ts:121-134`, `schema.ts:288`; `MEASURED` all three |
| `dryRun?` | read-approval; `client.validate` one catalog GET; no upload/POST/file/state/job | `SOURCE video.ts:186-200`, `context.ts:36-39`; `MEASURED` |
| `out?` | workspace-contained MP4 path; default `out/opdomp/video-<epochMs>-<uuid8>.mp4` (outputDir setting default `out/opdomp`). Must be inside workspace even for dryRun; not written on dryRun | `SOURCE video.ts:139`, `context.ts` resolveOutputPath; `MEASURED` `/fast/scratch/...` → `AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/x.mp4" resolves outside the workspace "/home/vgpnk/Projects/ytchan"`; `out/recon-tmp` absent after dry runs |

**Preflight order (paid call)** `SOURCE client.ts:79-113`:
1. `checkSecret(JSON.stringify(req), key)` (refuse active key in request).
2. `preflightOutput(out)` — containment + `absent(out)` + `absent(out+".generation.json")` (zero network if existing file).
3. Catalog GET `/models?expand=schema&include_audio=true` (free); `prepare()` validates model enabled, prompt, route `/videos/tasks`, full schema (published props + `matches` incl. if/then, enums, maxItems, oneOf), then `preflightUploads` (modality + allowed MIME + max bytes per `limits.by_modality`).
4. `prepareOutput(out)` — preflight again + `mkdir -p` parent.
5. Sequential upload of each local reference slot (`POST /uploads` → signed PUT without auth → `POST /uploads/{id}/commit` requiring `status:"ready"`).
6. `applyUploads` substitutes `asset_id`s; **single** `POST /videos/tasks` with `Idempotency-Key: <random uuid>`; expects JSON `task_id` matching `/^[a-zA-Z0-9_-]{1,180}$/`.
7. `state.record(queued)`; `startOrRun` job.

**Provenance guard pre-submit** (`assertRequestProvenance`, `SOURCE sidecar.ts:52-91`, `video.ts:155`): checks model, prompt, out basename, reference basenames against `SECRET_KEY` names and `SECRET_VALUE` regex `bearer <x>`, `op://`, `sk-[A-Za-z0-9_-]{16,}`, `https?://...?...` (URL with query string). A prompt containing a URL query string is refused free: `MEASURED` prompt `look at https://example.com/ref?token=abc and push in` → `AMR invalid_arguments: unsafe provenance field`. Practical: keep prompts/reference filenames free of `?` URLs, `op://`, `sk-…`, `bearer …`.

---

## 2. Job receipt vs inline path

- **Async mode** triggered whenever `typeof ctx.startAsyncJob === "function"` (video never sets `preferInline`). `ctx.startAsyncJob(label, fn, {intent})` is called **after** submit+state record; returns `jobId` synchronously; `startOrRun` returns `{mode:"async", jobId, providerTaskId, status}` → tool returns `AsyncJobReceiptDetails {jobId, providerTaskId, status, kind:"video", model}` as JSON text + details (`SOURCE video.ts:243-253`, `jobs.ts:275-342`; test `surface.test.ts:463-512` asserts receipt jobId `job-1`, providerTaskId `mvt_vid_1`, status `queued`, state entry keys only `[kind, model, providerTaskId, startedAt, status]`).
- **Background job function** (`jobs.ts:281-331`): registers `TrackedJob` in memory (`#byJobId`, `#jobIdByTask`), reports `task=<id> queued`, runs `pollAndDownload`, returns JSON string `{jobId, providerTaskId, kind, model, status:"succeeded", path, sidecar, bytes, durationSeconds?, note?}`. Progress notes: `task=<id> queued`, `task=<id> status=<s> poll=<n>`, `task=<id> retrying after <code> (<f>/3)`, `task=<id> downloading`. No secrets/URLs in progress (`test surface.test.ts:482-508`).
- **Inline mode** when `ctx.startAsyncJob` absent → poll+download inline; `MediaPathDetails` with `mediaPath=asset.path`, `taskId=providerTaskId`, `sidecar` (path or `null`), `bytes`, `sha256`, `mime`, `durationSeconds?`, `note: "Ran inline because ctx.startAsyncJob is unavailable in this session."` (+ sidecar note). If `startAsyncJob` throws **synchronously**, same inline fallback with note `Ran inline because ctx.startAsyncJob failed (<reason>).` (no resubmit; task already created) `SOURCE jobs.ts:344-377`.
- **Dry-run details** `VideoDryRunDetails {dryRun:true, model, kind:"video", route, body, uploads}`; `route` returned is model-relative `/videos/tasks` (client base already ends `/api/v1/media`) (`SOURCE client.ts:215, schema.ts:371-372`; `MEASURED`).

---

## 3. Polling, backoff, retries, timeout, status mapping

- Settings defaults (`package.json#omp.settings`, `settings.ts`): `pollIntervalMs=2000` (schema 250–30000; capped at 10s before backoff), `requestTimeoutMs=30000` (1000–120000 per HTTP request), `maxPollMs=1800000` (1000–86400000; job/generation deadline), `outputDir="out/opdomp"`, `allowOutsideWorkspace=false` (user-level only) (`SOURCE`; `MEASURED` jq `.omp`).
- Poll loop (`pollAndDownload`, `jobs.ts:143-268`):
  - Loop `while (true)`: poll `GET /videos/tasks/{id}` (free); deadline `start + maxPollMs`.
  - Success poll resets `failures=0`, increments `pollCount`; tracked `lastProgress = poll=<n> status=<s>`; calls progress callback.
  - `status === "succeeded"` → download `GET /videos/tasks/{id}/content` (Authorization on AMR origin; manual redirect; at most one redirect to signed URL drops Authorization; `SOURCE client.ts:186-215`, `transport.ts:133-160`), save atomically via temp file + `link(temp,out)` (never replaces existing; max 256 MiB; content-length match; MIME must be `video/*`; `ffprobe` duration probe 10s timeout, optional) (`assets.ts:262-325`), state `succeeded` + `path`, write sidecar (failure keeps asset + `sidecar:null` + note), return.
  - Terminal `failed`/`canceled`/`expired` → state updated to that status; throws plain `Error` (`<status>: <error>` or `task <id> <status>`).
  - Otherwise (queued/running/**unknown**) → if past deadline throw `Polling timed out after <maxPollMs>ms for task <id>`; else sleep `pollDelayMs(pollIntervalMs, pollCount-1)`.
  - Backoff: `pollDelayMs` = `min(clamp(interval,1,10000) * 2^attempt, 10000)`; attempt clamped 0..20; NaN→2000, <=0→1; tests confirm `[2000,4000,8000,10000,10000,10000]` for interval 2000 (`SOURCE polling.ts:4-26`, `test/amr/polling.test.ts:5-12`; `MEASURED` test file read). So with default settings first waits are 2s, 4s, 8s, then 10s until 30 min deadline (~180 polls).
  - **Transient poll error** (`error instanceof AmrError && retryable===true`): transport marks GET network/timeout failures retryable; `httpError` marks non-submit `rate_limited` (429) and `api_error` for 5xx retryable (`SOURCE transport.ts:82-88`, `errors.ts:45-58`). Retry up to `MAX_POLL_RETRIES=3` consecutive failures (1 initial + 3 retries = 4 consecutive failures throws); each retry waits `pollDelayMs(interval, failures)` → 4s, 8s, 10s; deadline checked before sleep and before throw (`SOURCE jobs.ts:176-195`, `polling.ts:4,8`). Auth/quota (`tier_limit_exceeded`) are not retryable → immediate stop.
  - **Unknown status caveat**: `client.pollTask` maps unrecognized status to `"unknown"` (`client.ts:124`), and `jobs.ts` has no `unknown` branch → it will loop/poll until `maxPollMs` timeout rather than fail fast (contrast image `awaitImage` which throws `unrecognized task status`, `client.ts:166`). `SOURCE` + `INFERENCE`.
  - **Async catch overwrites terminal status**: on any non-abort error inside the background job, job catch sets `tracked.status="failed"`, `state.updateStatus(providerTaskId,{status:"failed"})` (`jobs.ts:320-326`). Thus provider terminal `canceled`/`expired` or poll timeout/retry exhaustion ends persisted state as `"failed"` (error message preserves original text). Inline mode leaves the status from `pollAndDownload` (terminal status, or last queued/running on timeout/retry exhaustion). `SOURCE` + `INFERENCE`.
  - **Job progress uses `pollCount-1`** for normal sleep and `pollCount` increments after poll: first normal sleep = `pollDelayMs(interval, 0)` = interval (2s). Transient error path uses `failures` (first retry 4s). `SOURCE`.
- Poll request path for video: `GET /videos/tasks/{id}`; on `succeeded`, `pollTask` synthesizes one asset `{contentUrl: <base>/videos/tasks/{id}/content, mime:"video/mp4"}` and **ignores provider `assets[]`** (`SOURCE client.ts:119-138`, `P/docs/MODELS.md:321-326`: video completion body never captured). Status states map: queued/pending/submitted→queued, running/processing/in_progress→running, succeeded, failed/error→failed, cancelled/canceled→canceled, expired; otherwise unknown (`client.ts:14-18`).
- `state` entries allowlist-only: `{providerTaskId, kind, model, status, startedAt, path?, localCanceled?}`; no keys/URLs; `record` appends via host `appendEntry`; `updateStatus` records again; `markLocalCanceled` keeps last remote status + `localCanceled:true`; restore scans session branch entries at `session_start` (`SOURCE state.ts:41-185`).
- Cancel: video has **no remote cancel**; `opdomp_cancel` cancels local async job only; `remoteCancelSupported:false`, message "Remote AMR task cancellation is not supported; remote work may continue."; state `localCanceled:true`, status unchanged; remote task keeps running (`SOURCE jobs.ts:370-403`, `status.ts:116-142`, `P/README.md:624`). `MEASURED` only via source/tests.

---

## 4. `opdomp_status` semantics (free read, `approval:"read"`)

- Input `{id, kind?, model?, remote?}`; `id` = local job id OR provider task id (`status.ts:31-58`). Resolves tracked job (in-session) → providerTaskId; stateEntry from `runtime.state.get(providerTaskId)`; kind = opts.kind ?? tracked.kind ?? stateEntry.kind; localJob from `ctx.getAsyncJobSnapshot()` running/recent matched by `jobId`; if `remote !== false` and kind known → `client.pollTask` (free GET; for 3D/world extras poll) and **persists changed status** via `state.updateStatus`; returns `{id, providerTaskId, kind, stateEntry, localJob, remote, note?}`; `remote` is sanitized `{id, status, assetCount, error?}` (for succeeded video `assetCount=1`; signed URLs stripped); if no kind, `remote:null` with note `no media kind is known for this id; pass kind ...`.
- `MEASURED`: `opdomp_status {id:"bogus-id", remote:false}` → `{"id":"bogus-id","providerTaskId":"bogus-id","kind":null,"stateEntry":null,"localJob":null,"remote":null}` (no note because remote:false; exit 0).
- **Does not download**. After session restart, tracked job map is empty so `localJob:null`, but stateEntry restores kind/model/status/providerTaskId and `opdomp_status` re-polls remote instead of resubmitting (`SOURCE P/README.md:621`, `state.ts:157-184`, `status.ts:36-80`). No tool resumes a lost download job (`INFERENCE` from full tool inventory: `opdomp_video` has no taskId mode; `opdomp_asset` only `info`/`download(assetId)`/`lastFrame(taskId)`).

---

## 5. Reference uploads (`opdomp_upload` vs local files)

- **Local paths**: resolved workspace-contained regular file; magic-byte sniff (PNG/JPEG/WebP/GIF/BMP; MP4/QuickTime via `ftyp` brand; WAV RIFF/WAVE; MP3 ID3/frame sync). SVG is NOT sniffable via `referenceMime` → refused as unsupported reference media even though upload tool docs mention image/video/audio. Modality must match slot (`references`→image, `videoReferences`→video, `audioReferences`→audio); MIME must be in slot modality's `allowed_mime_types` and size ≤ `max_file_bytes` from `limits.by_modality` (or row limits). `SOURCE assets.ts:67-138`, `schema.ts:286-340`.
- **DryRun** shows placeholders + absolute upload list: `MEASURED` happywan with local png (`first_frame`) + `ma_existing_ref` + `ma_vid` + local wav → body `images:[{role:"first_frame",asset_id:"$upload:0"},{role:"reference",asset_id:"ma_existing_ref"}]`, `audios:[{asset_id:"$upload:1"}]`, `uploads:["/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/images/png-youtube-cover.png","/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/sfx/mix/mix-test-10s.wav"]`; exit 0.
- **Uploads happen only in paid submit**, in slot order, sequentially; failure mid-way leaves previously committed `ma_` assets orphaned but **no video task / no charge** (`INFERENCE` from `client.ts:99-108`). Same local file referenced twice gets **two upload slots** (`MEASURED`: duplicate png → `$upload:0` and `$upload:1`, uploads array lists it twice).
- **`opdomp_upload {file}`** (`approval:"write"`, not generation): `client.uploadReference` → `POST /uploads` → signed PUT (no Authorization) → `POST /uploads/{id}/commit` requiring `status:"ready"` and matching `asset_id`; returns `{assetId,file,name}`; no generation sidecar. Use returned `ma_*` id in `references`/`videoReferences`/`audioReferences` (or `images`) to avoid re-uploading per call and to make references reusable across shots; `ma_` ids skip modality sniff/size check locally (`assertReferenceModality` returns early for `ma_`), so validate those before upload. `SOURCE upload.ts:1-39`, `client.ts:58-76`, `assets.ts:111-115`.
- **Sidecar reference recording**: local refs get basename + real sha256; `ma_` ids get basename + empty sha256 `""`; combines imageFiles + videoReferences + audioReferences in that order; role info is NOT stored in `request.references` (only wire `request.parameters` has nothing about images either; roles live only in the wire body, not manifest request — `INFERENCE` from `jobs.ts:147-155`, `video.ts:203-211`, `results.ts:104-138`). Note `manifestRequest` records only `aspect_ratio, resolution, duration, generate_audio` + `extra` (omni/watermark/options) — **not** `images[]/videos[]/audios[]` roles or asset ids, and not `ratio` (it stores `aspect_ratio` as requested by `video.ts:205`).

---

## 6. Live model matrix (entitled catalog via `opdomp_models`, MEASURED)

`opdomp_models {kind:"video"}` returned 9 rows (all endpoints `/api/v1/media/videos/tasks`, `/tasks/{taskId}`, `/content`; all async). Per-model `opdomp_models {model:<id>}` results:

| Model id | Duration (enum/default) | Resolutions (default) | Ratios | Image roles (maxItems) | video/audio refs | Special params | Extra notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `doubao-seedance-2-5-260628` | 4–30 int, default 5 | 480p/720p/1080p (caps default 720p) | 16:9,4:3,1:1,3:4,9:16,21:9,adaptive | `first_frame`,`reference`; max 1 | `videos[]`, `audios[]` published (cardinality unpublished) | `omni_reference_task_type` auto/reference/edit/extend; `generate_audio` bool | ratio must be omitted or `adaptive` when first_frame/last_frame present (schema if/then; `MEASURED` 16:9+first_frame → schema refusal; adaptive or omitted passes); no watermark/seed; image mimes webp/jpeg/png; video 200 MiB, audio 15 MiB |
| `doubao-seedance-2-5-flash-261115` | 4–30, default 5 | 480p/720p only | same 7 | same (`first_frame`,`reference`; max 1) | same | same | same schema as standard except resolutions |
| `happywan` | live schema enum 5,2,3,4,6,7,8,9,10 default 5 (docs older said 2–30/-1) | 480p/720p/1080p (caps default 480p) | adaptive,21:9,16:9,4:3,1:1,3:4,9:16 | `first_frame`,`last_frame`,`reference`; schema maxItems 50; caps max_input_images 50, max_total_inputs 70 | videos maxItems 10, audios maxItems 10 (docs older said ≤1 each / total 5) | omni_reference_task_type; generate_audio; watermark | `supports_watermark=true`, `allow_standalone_last_frame=false` (capability; dryRun still accepts lone `last_frame` — schema doesn't enforce capability, server may reject; avoid standalone last_frame); image mimes add bmp; `concurrency_slot_ttl_seconds=1800`; video 200 MiB, audio 15 MiB |
| `happywan-prime` | enum 5,-1,2..45; schema default -1; caps default 5 | 480p/720p/1080p | same 7 | same roles; maxItems 5; total inputs 5 | videos 1, audios 1 | same | same image mimes, watermark, allow_standalone_last_frame false |
| `kling-4.5-preview` | 3–45 int default 10 | 1080p/480p (schema default 1080p) | 16:9,9:16,1:1,21:9,4:3,3:4,adaptive | **`role` required**, enum `first_frame`,`last_frame`; maxItems 2 | none | `watermark` only (no generate_audio, no omni) | `frame_inputs_only=true`; image mimes jpeg/png only, max 30 MiB; plain string ref defaults `reference` → refused (`MEASURED`: `model does not publish image role reference`); two-role dryRun passes |
| `magi-2` | enum 5,4,6,7,8,9,10 default 5 (caps default 4) | 1080p only | 16:9,4:3,1:1,3:4,9:16,21:9 (no adaptive) | `first_frame`,`last_frame`,`reference`; maxItems 10 | none | `generate_audio` enum `[true]` default `true` — cannot be false | image mimes webp/jpeg/png; no watermark/omni; `MEASURED`: generateAudio false → schema refusal; true passes |
| `wan-2.7` | 2–15 default 5 | 720p/1080p (caps default 720p) | 16:9,9:16,1:1,4:3,3:4,adaptive | `first_frame`,`reference`; max 1 | none | none (`generate_audio` refused; watermark refused) | ratio adaptive when first_frame present (schema description; conditionalRequired); image mimes webp/jpeg/png |
| `wan3.0-video` | 2–10 default 5 | 480p/720p/1080p | adaptive,21:9,16:9,4:3,1:1,3:4,9:16 | `first_frame`,`last_frame`,`reference`; maxItems 5 | videos 1, audios 1 | omni; generate_audio; watermark | total inputs 5; image mimes add bmp; video 200 MiB, audio 15 MiB; watermark supported |
| `wan3.0-video-prime` | enum 5,-1,2..30 default -1 (caps default 5) | 480p/720p/1080p | same 7 | same roles; maxItems 5 | videos 1, audios 1 | omni; generate_audio; watermark | same limits as wan3.0-video |

- Models without `by_modality` (`kling-4.5-preview`, `magi-2`, `wan-2.7`) publish only row-level `limits` (≤30 MiB, image MIME whitelist). `doubao-*`, `happywan*`, `wan3.0-*` publish `by_modality`: image 30 MiB (31457280), video 200 MiB (209715200; mp4/quicktime), audio 15 MiB (15728640; wav/mpeg). `MEASURED` via `opdomp_models`.
- `seed` is unpublished on all 9 (`MEASURED` earlier `model does not publish seed`). `return_last_frame` unpublished on happywan (`MEASURED` refusal); the tool description warns it is "public OpenAPI only; documented, not live-verified" (`video.ts:98-102`).
- **Docs drift**: `docs/MODELS.md:6,129-143` lists only 5 video models and different happywan limits/durations; `README.md:385` lists 5; live entitled catalog returns 9 including `happywan-prime`, `kling-4.5-preview`, `wan3.0-video`, `wan3.0-video-prime`. Treat live `opdomp_models` as authority (`MEASURED`).

---

## 7. `generateAudio`, `options`, refs nuances

- `generateAudio` is optional bool; omitted → not sent (model defaults apply, e.g. magi-2 defaults true; Seedance/HappyWan/Wan3 default unknown/unspecified). For models that don't publish `generate_audio`, passing it fails free via `assertPublished`: `AMR invalid_arguments: model does not publish generate_audio` (`MEASURED` wan-2.7). For magi-2 `false` fails schema (`MEASURED`).
- `options` merges at top level with `...options` first, then named `omni_reference_task_type`/`watermark`; collisions refused before any request (`video.ts:121-134,173-180`; `MEASURED` collision message). `options.images`/`options.output` refused (`MEASURED`: `use references and image output options`). Any key not published by selected schema refused: `MEASURED` `options:{"return_last_frame":true}` → `model does not publish return_last_frame`.
- Reference ordering: when all refs are strings, request uses `references` (legacy member); with any role object, full ordered list goes via `imageReferences`; `videoBody` concatenates `references` then `imageReferences` preserving order (`SOURCE video.ts:173-186`, `schema.ts:292-293`). `videos[]`/`audios[]` take no role (role field is not accepted on those schemas; refs built as `{asset_id}` only).
- Reference caps checked: `min(caps.max_input_images, schema.images.maxItems)`, `min(caps.max_input_videos, schema.videos.maxItems)`, `min(caps.max_input_audios, schema.audios.maxItems)`, and `caps.max_total_inputs` across all (`SOURCE schema.ts:294-305`). Note happywan live `max_total_inputs=70` vs schema maxItems 50/10/10.
- `allow_standalone_last_frame=false` on happywan/prime/wan3: capability not enforced in `prepare()` (only schema `matches`+`assertPublished`); `MEASURED` happywan dryRun with only `{role:"last_frame"}` succeeded. Risk: server-side rejection after paid submit? Avoid; pair last_frame with first_frame or reference (`INFERENCE`).

---

## 8. Sidecar schema for video

Written to `<out>.generation.json` after successful download (`jobs.ts:219-245`, `sidecar.ts:8-131`, `results.ts:150-200`; `CONTRACT.md:513-545`). `MEASURED` source; test fixture asserts fields (`test/extension/surface.test.ts:498-506`).

```jsonc
{
  "schema_version": 1,
  "kind": "video",
  "role": "clip",                 // buildGenerationManifest role: image->cover, spatial->kind, video/audio->clip
  "platform": null,
  "provider": "amr",
  "model": "<id>",
  "request": {
    "prompt": "<prompt>",
    "negative_prompt": null,
    "width": null, "height": null, // native AMR: requested geometry not in pixels
    "duration_seconds": 5,         // requested durationSeconds (falls back to measured if omitted)
    "seed": null,
    "references": [{"name":"first.png","sha256":"<hex>"}, {"name":"ma_asset","sha256":""}],
    "aspect_ratio": "16:9",        // from manifestRequest.aspect_ratio (wire body uses ratio)
    "resolution": "720p",
    "parameters": {                // non-known keys of manifestRequest: generate_audio, omni_reference_task_type, watermark, options.*
      "generate_audio": true, "omni_reference_task_type": "reference", "watermark": false
    }
  },
  "provider_task_id": "<task id>",
  "output": {
    "name": "<basename(out)>", "sha256": "<hex>", "bytes": 123456,
    "width": null, "height": null,
    "duration_seconds": 4.04,      // measured via ffprobe; null if ffprobe absent/unreadable
    "postprocess": []
  },
  "synthetic": true,
  "started_at": "2026-12-17T...Z",  // submit time (UTC, ms stripped)
  "finished_at": "2026-12-17T...Z", // sidecar write time
  "evidence": "empirically_tested", // hardcoded by buildGenerationManifest (results.ts:198)
  "opdomp": {"jobId":"job-1", "tool":"opdomp_video", "transport":"native"} // jobId omitted inline
}
```
- Note `request.references` has no role info and includes basenames only; `request.aspect_ratio` comes from `manifestRequest` key `aspect_ratio` while wire uses `ratio`; `request.parameters` carries `generate_audio`, `omni_reference_task_type`, `watermark` and arbitrary `options` keys; does not carry `images/videos/audios` arrays. `SOURCE results.ts:150-205`, `video.ts:203-213`.
- Provenance writer: verifies asset file is regular, size equals `output.bytes` and >0; refuses existing sidecar (`absent(target)`) and uses temp+`link(temp,target)` atomic publish; checks keys/values for secret patterns; on failure after download, job keeps asset + `succeeded` state, result `sidecar:null` + note (`SOURCE sidecar.ts:94-131`, `jobs.ts:232-245`). If sidecar directory left workspace at write time, `containedSidecarWriter` re-checks containment and fails sidecar only (`context.ts` containedSidecarWriter; `CONTRACT.md:591-595`).
- Multi-output images only; video always 1 asset + 1 sidecar.

---

## 9. Failure codes and remote task id retention

Error surface: `AmrError` message format `AMR <code>: <detail> (HTTP <status>) [<bodyCode>]` (`errors.ts:3-20`; `VIDEO` main errors):

| Code | Trigger / observed message | Retry/submit behavior | Evidence |
| --- | --- | --- | --- |
| `invalid_arguments` | preflight schema/model/role/options/collision/seed/watermark, workspace outside, provenance guard, non-regular file, unsupported MIME/too many refs/prompt limit; **no request or no submit** | free refusal | `MEASURED` messages: `model does not publish image role last_frame`, `model does not publish image role reference`, `request does not satisfy the selected model's input schema`, `model does not publish generate_audio`, `options.generate_audio conflicts with the named parameter for generate_audio`, `use references and image output options`, `model does not publish seed`, `model does not publish return_last_frame`, `model does not publish watermark`, `references: expected image reference media, got audio`, `unsafe provenance field`, `out: path ... resolves outside the workspace ...`; `SOURCE schema.ts, video.ts, context.ts, sidecar.ts` |
| `asset_error` | existing `out` or sidecar (`refusing to overwrite an existing file`), unreadable/missing ref (`cannot read reference media`, `MEASURED` for missing png), save invalid/oversized/incomplete, sidecar write failure, `no downloadable asset` | free/terminal; no retry | `SOURCE assets.ts:9-27,262-325`, `client.ts:186-220` |
| `model_not_found` | model absent/disabled for kind, or submit 404 | free/terminal | `SOURCE schema.ts:362`, `errors.ts:45-58` |
| `quota_exceeded` | submit/poll bodyCode `tier_limit_exceeded`/`insufficient_quota`/`quota_exceeded`/`insufficient_balance` or HTTP 402 | non-retryable; **excluded from auth rotation/stop gate**; do not rotate keys/fan-out | `SOURCE errors.ts:30-58`, `auth.ts:42-44`; `MODELS.md:153-180` |
| `rate_limited` | HTTP 429 other bodyCodes (incl. `video_concurrency_limit_exceeded`): submit non-retryable; poll retryable to max 3 | submit: stop (follow Retry-After); poll: retries same task id | `SOURCE errors.ts:52-58`; `MODELS.md:310-315` |
| `auth_failed` | 401/403 or missing/keyless `N/A` credential; host `withAuth` may rotate keys, but `submittedError` blocks replaying paid POST | no duplicate submit | `SOURCE auth.ts:15-50`, `client.ts:60-113` |
| `outcome_unknown` | bodyCode `audio_outcome_unknown` (hard stop; check original task/usage; no resubmit) | non-retryable | `SOURCE errors.ts:38-42` |
| `timeout` | HTTP request timeout (transport; retryable only on GET) or poll deadline (`Polling timed out after <maxPollMs>ms for task <id>`, plain Error) | submit timeout outcome ambiguous (no task id) — do not blind retry; poll timeout keeps task id in state/tracked error | `SOURCE transport.ts:70-89`, `jobs.ts:149-156` |
| `network_error` | GET/POST transport failure; POST non-retryable, GET poll retryable until 3 retries; incomplete download (plain AmrError non-retryable) | — | `SOURCE transport.ts:82-88`, `assets.ts:296-298` |
| `api_error` | non-JSON/invalid id/response errors, 5xx (poll retryable; submit not), 404 poll non-retryable, `unknown` loop | — | `SOURCE transport.ts, errors.ts, client.ts` |
| terminal task failed/canceled/expired | `pollAndDownload` throws plain `Error` with status/error; state updated (async catch later overwrites to `failed`) | no resubmit; remote task id preserved in state entry + error/tracked | `SOURCE jobs.ts:249-261,313-327` |
| `No video model...` | plain Error before any client | free | `MEASURED` |

**Remote task id retention**: `providerTaskId` is recorded in state immediately after 202 (before polling), kept on poll/download/job failure, survives session restart via `io.opdomp.media.state` entries; `opdomp_status {id}` re-queries remote by providerTaskId (kind restored or pass `kind:"video"`; `model` optional hint). `SOURCE video.ts:217-219`, `state.ts`, `status.ts`; `README.md:621`. Even when async job catch marks state `failed`, the provider task id remains (`localCanceled` separate). **Uncertainty/gap**: on submit failure after provider accepted but response lost (network timeout / invalid task_id parsing), no providerTaskId exists locally; no automatic retry and no way to discover via opdomp tools. `INFERENCE` from `client.ts:108-113`, `video.ts:217`.

**Credential/account caveat**: key resolves via host model registry provider `amr-max` (else legacy `amr`), never env; a task id from one key/workspace must not be queried with another key (`MODELS.md:180`, `CONTRACT.md:552-559`; `INFERENCE` operational: same session/key for status re-query). `tier_limit_exceeded` may allow a 202 task id then fail on first poll (2026-12-11 recon in `MODELS.md:159-161`); the task id must be preserved and reported, poll with status only.

---

## 10. Overwrite & output-path behavior

- No overwrite parameter exists for `opdomp_video`; strict no-overwrite on both asset and sidecar: `preflightOutput` checks both before any network request (`absent` → `AMR asset_error: refusing to overwrite an existing file`), and the final `save` publishes via `link(temp,out)` (fails if destination appears mid-flight; temp removed; job fails → task already paid, no retry) (`SOURCE assets.ts:9-40,300-305`, `client.ts:93`, tests/README:271-272). `MEASURED` only source/README; dryRun does NOT check existence (by design, `client.validate` has no preflightOutput; `MEASURED` source).
- Default `out` when omitted = `out/opdomp/video-<epochMs>-<8hex>.mp4` (`context.ts` resolveOutputPath, `video.ts:139`); always workspace-contained, parent dirs created only after schema/upload preflight. Background job re-checks containment right before download and before sidecar write; if path escaped workspace during poll, job fails with `invalid_arguments` and writes nothing (`context.ts` `#clientConfig checkOutput`, `CONTRACT.md:591-595`; `SOURCE`/`INFERENCE`).
- For deterministic production outputs, always pass explicit `out` inside workspace and ensure neither `<out>` nor `<out>.generation.json` exists before the call (pre-allocate distinct per-shot names).

---

## 11. Approval / host behavior notes

- `generationApproval`: `dryRun:true` → `"read"`; anything else → `{tier:"write", override:true, reason:"Paid OpenDesign generation"}` (`context.ts:36-39`; `USAGE.md:169-172`). `override:true` forces prompt in non-yolo modes; default yolo does not prompt unless user policy; headless prompt-needed calls fail closed (`USAGE.md:196-201`; `INFERENCE` for 4 parallel paid calls: ensure approvals can be granted or batch behavior expected).
- Opdomp tool availability in this session: `opdomp_models`, `opdomp_video` (dryRun), `opdomp_status` were callable and verified; paid actions were NOT invoked (rules). `opdomp_upload`/`opdomp_cancel` read from source only.
- `opdomp_video` is `loadMode:"essential"` and registered in `registerOpdompExtension` (`index.ts:42-50`).

---

## 12. Exact production sequence — 4 hero shots in parallel, readiness, duplicate avoidance

Assumes workspace cwd `/home/vgpnk/Projects/ytchan` and opdomp tools available. All file paths inside workspace.

**Step 0 — decide shots and references (free).**
- Pick model(s) from live catalog; verify roles/params with `opdomp_models {model:<id>}`. Write prompts free of `?`-URLs, `op://`, `sk-…`, `bearer …`.
- If reusing image/video/audio references across shots: `opdomp_upload {file:"work/dawn/refs/hero1.png"}` → `{assetId:"ma_..."}` (write-approval, free, no generation); use `ma_` ids in `references`/`videoReferences`/`audioReferences`. If passing local paths, each video call uploads them again (sequential; duplicates upload twice).
- Preflight free: call `opdomp_video` with `dryRun:true` for each of the 4 shots (parallel batch is fine) using exact planned prompt/model/refs/params/out. Check returned `body` (roles, `ratio`, `generate_audio`, `resolution`, `duration`) and `uploads`. Ensures no paid call will fail schema/modality/provenance.

**Step 1 — submit 4 shots in parallel (4 paid tool calls in one batch).**
Example per shot:
```json
{
  "model": "happywan",
  "prompt": "<shot prompt>",
  "durationSeconds": 5,
  "aspectRatio": "16:9",
  "resolution": "720p",
  "references": [{"file": "work/dawn/refs/hero1-first.png", "role": "first_frame"}],
  "generateAudio": true,
  "watermark": false,
  "out": "work/dawn/shots/hero1.mp4"
}
```
(For `wan-2.7`/Seedance with first_frame, omit `aspectRatio` or set `adaptive`; for `kling-4.5-preview` every image needs explicit role `first_frame`/`last_frame`; for `magi-2` omit `generateAudio` or pass `true` only; never pass `seed`; never pass `generateAudio`/`watermark` to models that don't publish them.)
- Each call: free preflight → optional ref uploads → 1 paid POST → state record queued → receipt `{jobId, providerTaskId, status:"queued", kind:"video", model}` (async host) — collect and persist all 4 `jobId` + `providerTaskId` pairs externally (e.g. ledger file in `work/dawn/`; do not rely solely on transcript). If host has no `startAsyncJob`, each call blocks inline and returns `MediaPathDetails` when done (`taskId` = providerTaskId), so 4 parallel calls are still independent tool calls but each stays pending until download; in that case host-level parallelism/session timeouts matter (`INFERENCE`).
- If a submit returns `429 tier_limit_exceeded` / `429 video_concurrency_limit_exceeded` / `401/403/402` / other submit error: do NOT retry the same call; stop/report (tier/concurrency stop gates). For concurrency 429, follow `Retry-After` and reduce in-flight count before any new submission. `SOURCE MODELS.md:153-180, 300-315`.

**Step 2 — know when each file is ready (do not resubmit).**
- Async host: the background job completes when the `async-result` notice arrives with JSON `{jobId, providerTaskId, status:"succeeded", path, sidecar, bytes, durationSeconds?}` (`README.md:476`; `jobs.ts:302-312`). Consider shot ready only after:
  1. job completion with `status:"succeeded"` and `path === <expected out>` and `sidecar === <out>.generation.json`;
  2. both files exist as non-empty regular files (`test -s out/.../heroN.mp4 && test -s out/.../heroN.mp4.generation.json`);
  3. sidecar parses and matches `provider_task_id === providerTaskId`, `output.bytes` == file size, `kind:"video"`, `synthetic:true` (ffprobe duration in `output.duration_seconds`).
- Status check anytime (free): `opdomp_status {id:"<jobId>"}` (resolves localJob + stateEntry + remote poll) or `{id:"<providerTaskId>"}`; `remote:false` for local-only snapshot. `localJob.status` from host snapshot (`running`/`completed`/`failed`...), `remote.status` from AMR (`queued`/`running`/`succeeded`/`failed`/`canceled`/`expired`), `stateEntry.path` written only after the file lands (`jobs.ts:213-217`). **`opdomp_status` never downloads**; remote `succeeded` without local file means the job has not downloaded yet (keep waiting) or the job died (see risk).
- If job fails while remote is still `running` (transient poll exhaustion, local cancel, timeout): query `opdomp_status {id:"<providerTaskId>"}` to see true remote status; keep task id. Do NOT call `opdomp_video` again. (Note async catch marks state `failed` even for terminal canceled/expired/timeout — trust `remote.status` from status poll over `stateEntry.status`.) If remote `succeeded` but job already dead/session restarted: **no opdomp tool downloads video content by taskId** — this is a paid-asset recovery gap; only `opdomp_asset {action:"lastFrame", taskId}` can fetch last-frame JPEG. Escalate manually/AMR API rather than resubmitting (`INFERENCE` from tool inventory).
- If sidecar `null` in job result while asset exists: keep asset, note message; do not resubmit.

**Step 3 — avoid duplicate paid submissions (checklist).**
1. Never call `opdomp_video` (non-dryRun) again for a shot with an existing `providerTaskId`/receipt; use `opdomp_status` (free) and job completion notices only.
2. Use one deterministic `out` per shot; before submitting check neither `out` nor `out.generation.json` exists. Pre-existing file makes the call fail free before any POST, but two concurrent calls with the same `out` can both pass preflight and both pay (second download fails EEXIST via `link` after paying) — enforce unique `out` + an external lock/in-flight ledger (`INFERENCE` from `assets.ts:300-305`, `client.ts:93`).
3. Run free `dryRun:true` first; any `invalid_arguments` refusal must be fixed before paid call.
4. Use `opdomp_upload`/`ma_` ids for shared references (avoids repeated uploads, not paid duplicates but saves time).
5. After session restart: read restored state via `opdomp_status {id:<providerTaskId>, remote:true}` (or `remote:false` for state only) before considering any new submit; restored entries keep `providerTaskId/kind/model/status/path`.
6. Record receipts (jobId, providerTaskId, out, model, receipt timestamp) in a ledger file inside workspace immediately; the in-memory job map and host job handles do not persist across sessions (`README.md:621`).
7. Do not parallel-submit more shots than workspace concurrency allows; watch for `video_concurrency_limit_exceeded` (429) and `tier_limit_exceeded` (429) and stop on either.

---

## 13. Measured command/call log (free only)

All `opdomp_video` calls below used `dryRun:true`; no paid POST/upload/file/state was created. Verified `out/recon-tmp` does not exist afterward (`ls out/recon-tmp` → `No such file or directory`, exit 0). `ls out` shows pre-existing `dawn`, `lunar-spellcast` from other lanes.

1. `opdomp_models {kind:"video"}` → 9 models: doubao-seedance-2-5-260628, doubao-seedance-2-5-flash-261115, happywan, happywan-prime, kling-4.5-preview, magi-2, wan-2.7, wan3.0-video, wan3.0-video-prime. exit 0.
2. `opdomp_models {model:<each of 9>}` → full schemas/capabilities/limits/roles as tabulated in §6. exit 0.
3. `opdomp_video` happywan minimal, `out:"/fast/scratch/dawn/tmp/x.mp4"` (outside workspace) → `AMR invalid_arguments: out: path "/fast/scratch/dawn/tmp/x.mp4" resolves outside the workspace "/home/vgpnk/Projects/ytchan"; ...`. exit 0 (tool error payload).
4. happywan minimal, `out:"out/recon-tmp/x.mp4"` → `{"dryRun":true,"model":"happywan","kind":"video","route":"/videos/tasks","body":{"model":"happywan","prompt":"...","duration":5,"ratio":"16:9","resolution":"720p"},"uploads":[]}`. exit 0.
5. happywan full: 3 images with roles first_frame/last_frame/reference + video/audio ma_ ids + generateAudio true + omniReferenceTaskType reference + watermark false, ratio adaptive → body `images:[{role:"first_frame",asset_id:...},{role:"last_frame",...},{role:"reference",...}]`, `videos:[{asset_id:...}]`, `audios:[{asset_id:...}]`, `duration:5, ratio:"adaptive", resolution:"720p", generate_audio:true, omni_reference_task_type:"reference", watermark:false`. exit 0.
6. happywan local refs: png + `ma_existing_ref` + `ma_vid` + wav → `$upload:0` / `$upload:1` and `uploads:[abs png, abs wav]`. exit 0.
7. happywan duplicate local png twice → `$upload:0`, `$upload:1`, uploads lists same abs path twice. exit 0.
8. happywan wav in `references` → `AMR invalid_arguments: references: expected image reference media, got audio`. exit 0.
9. happywan missing local png → `AMR asset_error: cannot read reference media`. exit 0.
10. happywan lone `last_frame` → dryRun accepted (schema does not enforce `allow_standalone_last_frame`). exit 0.
11. doubao-seedance-2-5-260628 first_frame + ratio 16:9 → `AMR invalid_arguments: request does not satisfy the selected model's input schema`. With ratio adaptive or omitted → dryRun passes (`images:[{role:"first_frame",asset_id}]`, duration 5, resolution 720p, generate_audio true where given). exit 0.
12. doubao-seedance first_frame role last_frame → `AMR invalid_arguments: model does not publish image role last_frame`. exit 0.
13. kling-4.5-preview plain string ref `ma_some_image` → `AMR invalid_arguments: model does not publish image role reference`. With explicit `{first_frame,last_frame}` → dryRun passes. exit 0.
14. wan-2.7 generateAudio true → `AMR invalid_arguments: model does not publish generate_audio`; watermark true → `AMR invalid_arguments: model does not publish watermark`. exit 0.
15. magi-2 generateAudio false → `AMR invalid_arguments: request does not satisfy the selected model's input schema`; true → passes (body `generate_audio:true`). exit 0.
16. happywan `options:{"generate_audio":false}` + `generateAudio:true` → `AMR invalid_arguments: options.generate_audio conflicts with the named parameter for generate_audio`. exit 0.
17. happywan `options:{"images":[]}` → `AMR invalid_arguments: use references and image output options`. exit 0.
18. happywan `seed:42` → `AMR invalid_arguments: model does not publish seed`. exit 0.
19. happywan `options:{"return_last_frame":true}` → `AMR invalid_arguments: model does not publish return_last_frame`. exit 0.
20. happywan prompt with `https://example.com/ref?token=abc` → `AMR invalid_arguments: unsafe provenance field`. exit 0.
21. opdomp_video without model → `No video model: pass model, set the opdomp videoModel setting, or run opdomp_models.` exit 0.

Source-only reads (not run): `bun test` suites, `P/docs/USAGE.md`, `CONTRACT.md`, etc. No server/HTTP paid calls; `opdomp_status` only called with `remote:false` on bogus id.

---

## 14. Remaining unknowns / risks

- **Not live-tested (read-only rules)**: actual 202 response body, background job/`async-result` notice in this omp host session, download redirect behavior, ffprobe presence/duration, `opdomp_upload` live commit, `opdomp_cancel`, approval prompt semantics for 4 parallel paid calls. Evidence for these is `SOURCE`/test fixtures only.
- **Job loss after session end/crash**: paid video task cannot be downloaded via current opdomp tools after the background job handle dies; `opdomp_status` can only confirm remote state and `opdomp_asset lastFrame` can fetch last frame. Session continuity or external retrieval needed. (`INFERENCE`)
- **Async catch overwrites canceled/expired/timeout to `failed`** in persisted state; trust `opdomp_status remote.status` for provider truth. (`SOURCE` + `INFERENCE`)
- **`unknown` poll status loops until `maxPollMs`** instead of failing fast. (`SOURCE` + `INFERENCE`)
- **`allow_standalone_last_frame=false`** not enforced locally by schema validation; server may reject after paid submit. Avoid standalone last_frame on happywan/prime/wan3. (`SOURCE` + `INFERENCE`)
- **No video download-by-taskId tool**; if `save`/download fails after remote `succeeded` (e.g. network blip, existing file raced, sidecar issue), there is no `opdomp_video` option to resume download from provider taskId — must avoid by pre-checking paths and keeping session alive. (`INFERENCE`)
- **`duration_seconds` in sidecar `request`** equals requested duration (or measured if omitted); `output.duration_seconds` measured via ffprobe (may be null if ffprobe unavailable). (`SOURCE jobs.ts:229-237`, `assets.ts:303-322`)
- **Docs vs live catalog drift** on model count and happywan/prime durations/limits; use live `opdomp_models` output as authority. (`MEASURED`)
- **image/video/audio reference roles are not preserved in sidecar** (`request.references` only basename+sha256; roles/asset ids not recorded) — if production needs exact role provenance in `<out>.generation.json`, note this gap. (`SOURCE` + `INFERENCE`)
- No data on actual AMR video concurrency ceiling or generation latency; `video_concurrency_limit_exceeded` is a documented signal (`MODELS.md:310-315`), not measured here.
- `opdomp_status` remote call on a provider task id after session restart: `stateEntry` restore requires the same session branch (`state.ts:157-184`); a new session with no persisted entry needs `kind:"video"` (and maybe `model`) passed explicitly (`status.ts:45-56`). If key/workspace changed, remote poll may fail/404 (`INFERENCE`).
