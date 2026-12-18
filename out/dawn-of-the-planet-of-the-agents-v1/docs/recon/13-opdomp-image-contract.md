# Wave 1 / Lane 13 — opdomp image contract (`opdomp_image`)

Scope: deep-read of `/home/vgpnk/.omp/plugins/node_modules/opdomp/` image path + live catalog + free dry runs only (zero paid calls, repo untouched).
Evidence grades: **MEASURED** (command + exit/observed output), **SOURCE** (`file:line`), **INFERENCE**.
Live plugin: `package.json` version `opdomp`, git HEAD `07c7450`; live catalog queried with `opdomp_models` on 2026-12-17.

---

## 1. Quick verdict for production

- **8K poster**: only `nano-banana-3` publishes 8K (all 14 ratios incl. `2:3`, `4:5`, `16:9`, `4:5`). Output formats `png|jpeg|svg`, default `png`; input cap **15 MiB** (15728640 B), MIME `webp/jpeg/png`; `thinking_level=minimal|medium|high` (default `medium`); `background=auto|opaque|transparent` (default `auto`); **no `seed`, no `n`, no `quality`, no `negative_prompt`** on live schema. Price (public catalog): 1K $0.0336 / 2K $0.0504 / 4K $0.113 / 8K $0.3402 per image (SOURCE `docs/MODELS.md:103`).
- **4K cover background**: `gpt-image-2.6-flare` has exact pair `16:9@4K` (only `16:9`/`9:16` at 4K; 1:1 only 1K/2K; 4:3/3:4 only 3K; 21:9/9:21 only 2K). `quality` defaults **`low`** → must pass `quality:"high"`; `complexity` defaults `high`; `moderation` default `auto`; `background` default `auto`; `output_format=png|jpeg|webp|gif` default `png`; `n=1..10`; up to 16 refs, 30 MiB input. Live price range $0.025–$0.053/image (public/entitled differs; `docs/MODELS.md:99` says $0.008704–$0.046144 public). Top-tier alternative: `gpt-image-2` `16:9@4K`, `quality:"high"`, `output_format=png|jpeg` (default quality `low`, only 16:9/9:16 at 4K, 10 refs, 30 MiB).
- **Paid call is synchronous**: one submit → immediate inline polling → download → sidecar in the same tool call (MEASURED by source; unlike video/audio async jobs). No `jobId` receipt for images (`src/tools/image.ts:220-327`, `src/amr/client.ts:253-306`).

---

## 2. Exact invocation templates (all dry-run verified free)

### 2A. 8K poster (MEASURED dry run, exit ok)
`opdomp_image` args:
```json
{
  "model": "nano-banana-3",
  "prompt": "<poster prompt>",
  "aspectRatio": "2:3",
  "resolution": "8K",
  "outputFormat": "png",
  "thinkingLevel": "high",
  "background": "opaque",
  "out": "out/dawn/poster-8k.png",
  "dryRun": true
}
```
Observed output (identical body minus `dryRun`/`out` on paid):
```json
{"dryRun":true,"model":"nano-banana-3","kind":"image","route":"/images/generations",
 "body":{"output_format":"png","background":"opaque","thinking_level":"high",
         "model":"nano-banana-3","prompt":"test poster",
         "output":{"aspect_ratio":"2:3","resolution":"8K"}},"uploads":[]}
```
- 16:9@8K is also published (`resolutionPairs` 14 ratios × 4 resolutions = 56 pairs). For `4:5` poster use `aspectRatio:"4:5"`.
- 8K `png` may be huge: preview is omitted above **20 MiB** (`MAX_IMAGE_RESULT_BYTES`, SOURCE `src/results.ts:7,228-235`), asset save cap 256 MiB (`src/amr/assets.ts:140,265`), and the signed download shares the 30 s `requestTimeoutMs` default (SOURCE `src/amr/transport.ts:71,76-89`). If the 8K PNG download risks >30 s, raise `requestTimeoutMs` up to 120000 via user-level `omp plugin config set opdomp requestTimeoutMs <ms>` (setting range SOURCE `docs/USAGE.md:100`). 8K PNG preview + browser model context should not be relied on; the file + sidecar are still written.

### 2B. 4K cover background (MEASURED dry run, exit ok)
```json
{
  "model": "gpt-image-2.6-flare",
  "prompt": "<cover background prompt, no text/title>",
  "aspectRatio": "16:9",
  "resolution": "4K",
  "quality": "high",
  "outputFormat": "png",
  "background": "opaque",
  "options": {"complexity": "high", "moderation": "auto"},
  "out": "out/dawn/cover-bg-4k.png",
  "dryRun": true
}
```
Observed dry-run body:
```json
{"complexity":"high","moderation":"auto","quality":"high","output_format":"png",
 "background":"opaque","model":"gpt-image-2.6-flare","prompt":"test cover background",
 "output":{"aspect_ratio":"16:9","resolution":"4K"}}
```
- `n` is optional; keep `n:1` omitted (default 1) for one cover. If you need variations, `n:2..10` produces ONE task and writes `<stem>-1.ext … <stem>-N.ext` (see §4).
- `--` `gpt-image-2.6-flare` live schema has `n` 1..10, `frame_count` 2..16 / `frame_duration_ms` 20..2000 (only meaningful for gif); capabilities note `transparent` disallows `jpeg`,`gif`, but the plugin does **not** enforce that combination client-side (see §8).

### 2C. Sketch of a paid command (never executed in this recon)
The tool call is the same JSON with `dryRun` removed. For 1 image + sidecar:
- writes `<out>` atomically (temp file + hard link, mode 0600),
- writes `<out>.generation.json` (`out/dawn/poster-8k.png.generation.json`),
- returns `ImageResultDetails {mediaPath,imagePaths,model,taskId,sidecar,bytes,sha256,mime,width?,height?,imageIncluded,imageOmittedReason?,note?}` (SOURCE `src/results.ts:14-29,243-286`).

---

## 3. dryRun vs paid (full contract)

| Aspect | `dryRun: true` | Paid (no `dryRun`/`false`) |
| --- | --- | --- |
| Approval | `read` (SOURCE `src/tools/context.ts:46-49`) | `write` + `override:true` + `reason:"Paid OpenDesign generation"` (`context.ts:36-40`) — prompts in non-yolo modes; default yolo does not prompt unless user policy `tools.approval.opdomp_image: prompt` (`docs/USAGE.md:195-197`) |
| Network | Exactly one authenticated catalog GET `GET /models?expand=schema&include_audio=false` via `client.validate` (`client.ts:53-56,242-252`); no upload, no POST | 1 catalog GET (unless snapshot reused), optional `POST /uploads` + signed PUT (public storage, no auth) + `POST /uploads/{id}/commit` per local reference, then ONE `POST /images/generations` or `/images/edits` (202 `task_id,status:"queued"`), then polls `GET /images/tasks/{id}`, then signed-URL GET download |
| Writes | None: no file, no sidecar, no dir, no state entry, no job; does **not** check existing `out` or reserve name (MEASURED: dryRun with `out:"README.md"` succeeded; docs `USAGE.md:269-271`) | Preflight refuses existing `out` or `<out>.generation.json` before any network request; creates parent dir; writes asset + sidecar; persists state `io.opdomp.media.state` (`queued` at 202, then `succeeded`+path or `unknown`/task status) |
| Result | `ImageDryRunDetails {dryRun:true,model,kind:"image",route,body,uploads}` as text JSON + `details`; `route` is relative to media base (`/images/generations` or `/images/edits`); local refs appear as `$upload:<n>` in `body` and **absolute path** in `uploads` (MEASURED) | `ImageResultDetails` (1 asset) or `MultiImageResultDetails {…,sidecars[],assets[],previewsOmitted}` (n>1) |
| Validates | Workspace containment of `out`, refs/mask/markup; reference file existence/regular/modality/size limits; provenance safety; schema exactness against entitled live catalog | Same preflight + same schema validation + uploads + submit |
| Entitlement | **Not** an entitlement proof; does not reveal `tier_limit_exceeded` (STOP gate only appears on paid submit/poll) (SOURCE `docs/USAGE.md:271`, `MODELS.md:308-309`) | Could fail with `quota_exceeded`/`tier_limit_exceeded` |

Pre-submit free refusals confirmed by MEASURED dry runs (all zero cost):
- `seedream-5.5` `size:"4K"` → `AMR invalid_arguments: unsupported model option` (size enum is 1K/1.5K/2K).
- `nano-banana-3` `outputFormat:"webp"` → `AMR invalid_arguments: request does not satisfy the selected model's input schema` (enum png|jpeg|svg).
- `options.output_format:"png"` with `outputFormat` unset → `AMR invalid_arguments: options.output_format is covered by named parameter outputFormat; use outputFormat instead` (even when named param absent; if both present: `options.output_format duplicates named parameter outputFormat`; SOURCE `image.ts:61-69,122-149`).
- `size:"2K"` + `aspectRatio`/`resolution` → `AMR invalid_arguments: size and output cannot be combined` (`schema.ts:278-280`).
- `nano-banana-3` + `seed:7` → `AMR invalid_arguments: model does not publish seed` (`schema.ts:380`); flare + `watermark:false` → `AMR invalid_arguments: model does not publish watermark`.
- `mask:"ma_fake123"` with no `references` → `AMR invalid_arguments: mask and markup require at least one reference image` (`schema.ts:263-265`).
- `references:["nonexistent-ref.png"]` → `AMR asset_error: cannot read reference media` (`assets.ts:47-55`).
- `out:"/fast/scratch/dawn/tmp/x.png"` → `AMR invalid_arguments: out: path … resolves outside the workspace "/home/vgpnk/Projects/ytchan"…` (`workspace.ts`, `context.ts:218-225`).
- `n:11` on flare → `AMR invalid_arguments: request does not satisfy the selected model's input schema` (schema max 10).
- `references:["ma_committed_ref_01"]` → body `images:["ma_committed_ref_01"]`, `uploads:[]`, route `/images/edits` (MEASURED).
- Local ref `work/lunar-spellcast/tmp/images/png-youtube-cover.png` + `mask:"ma_existing_mask_01"` → body `images:["$upload:0"]`, `mask_asset_id:"ma_existing_mask_01"`, `uploads:["/home/vgpnk/Projects/ytchan/work/lunar-spellcast/tmp/images/png-youtube-cover.png"]` (MEASURED).

---

## 4. `out`, `outputFormat`, `n>1` naming

- Explicit `out` is **verbatim** (`resolveWorkspacePath`, SOURCE `context.ts:228-232`; `USAGE.md:293`). It is **never** rewritten to match `outputFormat` or actual MIME. If you pass `out:"x.png"` with `outputFormat:"jpeg"`, you get JPEG bytes at `x.png` (sniffed MIME in details is `image/jpeg`; sidecar `output.name` stays `x.png`) — downstream `media`/pipeline codec-vs-extension checks will see a mismatch (`trndsttr-media src/trndsttr_media/generate.py:154-160` checks codec against suffix). **Rule: keep `out` extension consistent with `outputFormat`.**
- `out` omitted + `outputFormat` present → `<outputDir>/image-<epochMs>-<uuid8>.<ext>`; map: png→.png, jpeg/jpg→.jpg, webp→.webp, gif→.gif, svg→.svg; unknown → `.png` (SOURCE `image.ts:16,22-25`, `context.ts:230-231`).
- `out` and `outputFormat` both omitted on **paid** path → extra catalog read (`publishedDefaultFormat`) to use the selected endpoint's `output_format.default` for the extension (seedream-5.0 default jpeg→`.jpg`; gpt-image-2/flare/nano-banana-3/seedream-5.5 default png→`.png`). If no default, falls back to downloaded MIME then png. That catalog snapshot is reused by the submit (no second GET) (SOURCE `image.ts:37-59,182-190,247-259`; `CONTRACT.md:604-609`).
- `out` and `outputFormat` both omitted on **dryRun** → skips the default-format probe; dryRun output has no `out` field at all; still one catalog GET inside `validate`.
- **`n > 1`** (only models whose schema publishes `n`; live: `gpt-image-2.6-flare`, `gpt-image-2.6-sunburst`, 1..10):
  - Paths are `<stem>-<n><ext>` with **n starting at 1**; single asset (`n=1` or n omitted) uses `out` verbatim (`assets.ts:128-138`). MEASURED dryRun `n:3` body includes `"n":3`; no `out` in body.
  - `out:"out/cover.png"` + `n:3` writes `out/cover-1.png`, `out/cover-2.png`, `out/cover-3.png`; **`out/cover.png` itself is not written and not checked** (submit skips preflight for `multiple:true`, SOURCE `client.ts:79-101,265-306`). Each numbered path + its `.generation.json` is checked before any byte lands; if any exists → `asset_error: refusing to overwrite an existing file` and nothing written.
  - One task, `n` is the submitted count. `generateImages` checks `task.assets.length === body.n`, else `AMR asset_error: task <id> returned X asset(s) for n=N`. Downloads staged as `<path>.<uuid>.partial`, then all final paths linked; cleanup on any failure. One independent sidecar per asset. Only first image preview is attached (`results.ts:288-351`).
  - `n>1` response shape (`assets[]`) is **documented, not live-verified** for images (SOURCE `client.ts:266-269,192-193`; `docs/MODELS.md:326-329`).
  - `n` cannot be smuggled via `options.n` (covered-option refusal).

---

## 5. Reference upload flow (local path vs `ma_` id)

- Any entry matching `^ma_[\w-]+$` is passed straight into `images[]`/`mask_asset_id`/`markup_asset_id` with zero upload (MEASURED; `schema.ts:22-25,223-234`).
- Any non-`ma_` string is resolved as workspace input (regular file, containment, no `scheme://`), preflight-sniffed as image magic bytes (`png/jpeg/webp/gif/bmp`; SVG accepted only on response sniff, **not** for references: `referenceMime` returns no svg and `assertReferenceModality` requires sniffed modality image, so SVG refs are refused `unsupported reference media` — INFERENCE from `assets.ts:62-77,93-126,233-241`), size-checked against row limits (`max_file_bytes`, `by_modality`), MIME-checked against `allowed_mime_types`, then uploaded right before submit:
  1. `POST /api/v1/media/uploads` `{mime_type,size_bytes}` → `{asset_id,upload_url}`
  2. `PUT <signed upload_url>` with `Content-Type`, `Content-Length`, body=blob **without** AMR `Authorization` (signed URL, `transport.ts:120-131`)
  3. `POST /api/v1/media/uploads/{asset_id}/commit` → requires `status === "ready"`
  (`client.ts:58-72,102-106`).
- Uploaded ids replace `$upload:<n>` placeholders in the body (`schema.ts:236-240`).
- Dry run shows `$upload:<n>` and local absolute paths, does not upload (MEASURED).
- Any `references.length > 0` OR `mask` OR `markup` forces `/images/edits` route; mask/markup require ≥1 `references` (MEASURED). A model with `capabilities.edits === false` refuses references (`model does not support edits`); reference count capped by `min(capabilities.max_input_images, schema.images.maxItems)` (`schema.ts:258-283`).
- To avoid re-uploading the same reference across retries/iterations, commit first with `opdomp_upload {file:"<image>"}` (approval `write`; returns `{assetId,file,name}`) and reuse `ma_…` (SOURCE `docs/USAGE.md:551-557`). Note: sidecar records `ma_` refs with `sha256:""` (empty digest) and local refs with real sha256 computed **before** submit (`results.ts:109-128`).
- Model input limits (live catalog): all image models ≤30 MiB except **`nano-banana-3` ≤15728640 B (15 MiB)**; allowed MIME all `image/webp,image/jpeg,image/png`. Max refs: nano-banana-3 14; gpt-image-2.6-flare/sunburst 16; gpt-image-2 / seedream-5.0/5.0-flash/5.0-pro/5.5 10; nano-banana-2/2-lite 14 (MEASURED `opdomp_models` + `MODELS.md:80,96-107`).

---

## 6. Sidecar schema & location

- Path: **`<assetPath>.generation.json`** (e.g. `out/dawn/poster-8k.png.generation.json`); one per asset including each `-1..-N` sibling (`image.ts:263-289`, `sidecar.ts:94-145`).
- Written **after** asset is saved and verified (`stat(assetPath).isFile()`, size equals downloaded bytes, non-zero); atomic temp `${target}.${uuid}.tmp` + `link()`; mode 0600; refuses existing sidecar (`absent`); JSON pretty-printed 2 spaces + trailing `\n`; UTF-8 (`sidecar.ts:94-145`).
- Exact shape (SOURCE `sidecar.ts:7-44` + `results.ts:149-217`), byte-compatible with `trndsttr-media` `generate.py`:
```jsonc
{
  "schema_version": 1,
  "kind": "image",
  "role": "cover",                    // hardcoded "cover" for all opdomp_image calls (image.ts:269)
  "platform": null,                   // hardcoded null
  "provider": "amr",                  // always "amr" even if key came from amr-max
  "model": "nano-banana-3",
  "request": {
    "prompt": "...",
    "negative_prompt": null,          // or string if model published & passed
    "width": null, "height": null,    // requested pixels unknown: AMR takes aspect_ratio/resolution
    "duration_seconds": null,
    "seed": null,                     // params.seed ?? actual.seed ?? null
    "references": [{"name":"ref.png","sha256":"<hex>"}],  // ma_ id -> sha256 ""
    "aspect_ratio": "2:3",            // read from wire body.output.aspect_ratio
    "resolution": "8K",               // from body.output.resolution
    "quality": "high",                // only when present in wire body
    "output_format": "png",
    "background": "opaque",
    "parameters": {"thinking_level":"high", "n":3, "complexity":"high"} // any wire keys not in known set
  },
  "provider_task_id": "<task id or null>",
  "output": {
    "name": "poster-8k.png",          // basename only
    "sha256": "<hex>", "bytes": 123456,
    "width": 4096, "height": 6144,    // measured from image header (PNG/JPEG/WebP/GIF/SVG), or null
    "duration_seconds": null,
    "postprocess": []                 // AMR image path never post-processes; ffmpeg only via media CLI
  },
  "synthetic": true,
  "started_at": "<UTC ISO Z>", "finished_at": "<UTC ISO Z>",
  "evidence": "empirically_tested",   // hardcoded string
  "opdomp": {"tool": "opdomp_image", "transport": "native"}  // no jobId for sync image
}
```
- `request.width/height` always `null`; measured geometry is `output.width/height` (SOURCE `results.ts:183-185`; `CONTRACT.md:538-539`).
- Known wire keys excluded from `parameters`: `model,prompt,negative_prompt,output,images,mask_asset_id,markup_asset_id,seed,aspect_ratio,resolution,quality,output_format,background,duration` (`results.ts:165-172`). Thus `thinking_level`, `n`, `complexity`, `moderation`, `web_search`, `image_search`, `task`, `frame_count`, `frame_duration_ms`, `optimize_prompt`, `watermark` land in `request.parameters`.
- Sidecar failure policy: pre-submit provenance guard prevents paying for an unrecordable manifest; if sidecar still fails after download, **asset is kept**, `sidecar:null` in details, `note:"generation sidecar not written: …"` (`image.ts:264-290`; `CONTRACT.md:578-580`).
- Provenance guard (`sidecar.ts:52-92`, `errors.ts:60-63`): refuses keys matching `authorization|api_key|access_token|token|secret|key`, strings containing `bearer …`, `op://`, `sk-…` (16+), or `https?://…?…` (URL with query); applied pre-submit to model, prompt, basename(out), reference basenames. Also refuses requests containing the active API key anywhere (`checkSecret` in `client.ts:88`, `transport.ts:106,110,123`). So a prompt with a query-string URL is refused free with `invalid_arguments: unsafe provenance field`.

---

## 7. Output size/format handling, preview, overwrite

- Save pipeline (`assets.ts:262-325`): validates content-type (`image|video|audio/*` or `application/octet-stream`); streams to `<out>.<uuid>.tmp` (`wx`, 0600); enforces **256 MiB** hard cap and `Content-Length` exact match (when no content-encoding); checks response body magic bytes for `image/*` (not a valid image → `asset_error: response body is not a valid image`); publishes atomically via `link(temp,out)` (fails if target appeared concurrently); deletes temp in `finally`.
- MIME sniffing: PNG/JPEG/WebP/GIF/BMP magic; dimensions parsed from headers (PNG/GIF/WebP/JPEG SOF/SVG) into `width/height` (`assets.ts:174-223`). If output is SVG, MIME `image/svg+xml`, `normalizeImageMime` returns null → preview omitted (`unsupported image MIME type: image/svg+xml`).
- Preview: attached only if active model `input` includes `"image"`, MIME normalizes to png/jpeg/webp, and bytes ≤ **20 MiB** (`results.ts:7,219-241`). Otherwise text includes `Image preview omitted: …` and details `imageIncluded:false,imageOmittedReason`. Multi-output attaches at most first preview (`previewsOmitted`).
- **Overwrite refusal**: `absent()` uses `lstat`; ENOENT allowed, anything else → `AMR asset_error: refusing to overwrite an existing file` (`assets.ts:7-15`). `preflightOutput` checks **both** `out` and `<out>.generation.json` before ANY request; `prepareOutput` creates parent dirs only after schema+reference validation (`assets.ts:22-41`; `client.ts:89-101`). For images, refusal happens before the catalog GET (zero AMR calls; e2e test asserts `amr.mediaCalls()).toHaveLength(0)` — SOURCE `test/e2e/generation.e2e.test.ts:145-150`, unit `test/amr/requests.test.ts:239-256`). It is a hard fail, no `overwrite` flag on `opdomp_image`: use a new filename or delete/rename existing asset+sidecar first.
- Workspace containment: `out`/`outputDir`/references must resolve inside session cwd (lexical + symlink realpath); `allowOutsideWorkspace` is **user-level only**; write-time re-check runs before download and before sidecar (`context.ts:191-210`, `client.ts:201,282`; dry run outside path MEASURED refused).

---

## 8. Model-specific parameter facts (live catalog 2026-12-17)

| Model | Resolutions | 4K 16:9 pair? | 8K? | Formats (default) | Key params (defaults) | Refs / input cap | Live price hint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `nano-banana-3` | 1K,2K,4K,8K (all 14 ratios) | yes | **yes (all ratios)** | png,jpeg,svg (png) | `thinking_level` minimal/medium/high (medium), `background` auto/opaque/transparent (auto), `web_search`, `image_search` false; no seed/watermark/n/quality | 14 / **15 MiB** | 8K $0.3402, 4K $0.113 (public, MODELS.md) |
| `gpt-image-2.6-flare` | 1K,2K,3K,4K (15 pairs) | yes | no | png,jpeg,webp,gif (png) | `quality` high/low/medium (**low**), `background` auto/opaque/transparent (auto), `complexity` low/medium/high (**high**), `moderation` auto/low (auto), `n` 1..10 (1), `frame_count` 2..16 (9, gif only), `frame_duration_ms` 20..2000 (200, gif only), edits `mask_asset_id`/`markup_asset_id` | 16 / 30 MiB | $0.0087–$0.046 (public) |
| `gpt-image-2.6-sunburst` | same as flare | yes | no | same | same schema/defaults | 16 / 30 MiB | same |
| `gpt-image-2` | 1K,2K,3K,4K (16 pairs) | yes | no | png,jpeg (png) | `quality` high/low/medium (**low**) | 10 / 30 MiB | $0.0091–$0.222 /image |
| `nano-banana-2` | 1K,2K,4K (30 pairs) | yes | no | **no output_format published** (so `outputFormat` refused; default ext falls back actual MIME then png) | `seed` -1..2147483647, `thinking_level` minimal/high (minimal), `web_search`, `image_search`, `temperature`/`top_p` 0..1 | 14 / 30 MiB | $0.08–$0.12 |
| `nano-banana-2-lite` | 1K only | no | no | none | seed, thinking_level | 14 / 30 MiB | $0.042 |
| `seedream-5.0` | 2K,3K | no | no | jpeg,png (jpeg) | — | 10 / 30 MiB | $0.035 |
| `seedream-5.0-flash` | 1K,1.5K,2K | no | no | jpeg,png (jpeg) | seed, `negative_prompt`, `optimize_prompt`, `watermark` false, edits-only background opaque/transparent | 10 / 30 MiB | $0.018 |
| `seedream-5.0-pro` | 1.5K,2K | no | no | jpeg,png (jpeg) | `prompt_optimization_mode` standard/fast, edits-only background | 10 / 30 MiB | $0.0675–$0.135 |
| `seedream-5.5` | 1K,1.5K,2K | no | no | png,jpeg (png) | seed, background auto/opaque/transparent, `optimize_prompt` default true, `watermark` false | 10 / 30 MiB | $0.02–$0.035 |

(SOURCE: live `opdomp_models` output for `nano-banana-3`, `gpt-image-2`, `gpt-image-2.6-flare`, `seedream-5.5`, `nano-banana-2`; table from `docs/MODELS.md:96-125` cross-checked; MEASURED dry runs confirmed `nano-banana-3` 8K 2:3 png+thinking high+background opaque accepted, flare 4K 16:9 quality high+complexity high accepted, `nano-banana-2` 4K 16:9 thinking high accepted, seedream-5.5 4K rejected.)

---

## 9. Concurrency, polling, timeouts, error codes / stop gates

- **No client-side concurrency limiter** for images: `opdomp_image` has no semaphore/queue; parallel tool calls each submit independently (SOURCE full read of `client.ts`, `image.ts`; only background job manager exists for video/audio/3D/world). Image concurrency quota is not published in the catalog; server-side limit would surface as HTTP 429.
- **Submit (paid POST)**: single submit per tool call, fresh `Idempotency-Key: <uuid>` per body-carrying POST, **never retried** — even if host credential rotation kicks in, `submittedError` prevents replaying the POST (`client.ts:84-116`; `transport.ts:108-113`). 429 on submit → `rate_limited`, `retryable:false` → immediate error.
- **Polling** (image inline in `awaitImage`, `client.ts:140-184`, `polling.ts`):
  - First poll immediately after 202; then `delay = min(pollIntervalMs * 2^attempt, 10000)` with `attempt` 0,1,2… Default `pollIntervalMs=2000` → 2s, 4s, 8s, 10s, 10s…; setting range 250–30000 but capped at 10 s before ×2 (`settings.ts:63-69`; `polling.ts:5-14`).
  - Total deadline `maxPollMs` default **1,800,000 ms (30 min)**; expiry → `AMR timeout: task did not finish before the deadline`.
  - Transient poll errors (`network_error`, `timeout`, `rate_limited`, 5xx `api_error`) retried up to 3 times (4th consecutive failure stops); non-transient (auth/quota/tier/invalid) stop immediately; a successful poll resets the failure counter (`polling.ts:16-26`; `client.ts:147-159`).
  - Poll response status mapping: `queued|pending|submitted`→queued; `running|processing|in_progress`→running; `succeeded`; `failed|error`→failed; `cancelled|canceled`→canceled; `expired`; unknown → `api_error: unrecognized task status` (`client.ts:13-17,162`).
  - Terminal failed task: if `row.error` maps to quota/model_not_found (e.g. `tier_limit_exceeded`) → `quota_exceeded` (bodyCode preserved) with taskStatus; otherwise `job_failed` with bodyCode=task.error (`client.ts:163-174`).
  - Per-request HTTP timeout `requestTimeoutMs` default **30,000 ms** (range 1000–120000), applies to catalog, submit, each poll, and each signed download (`transport.ts:71-89`).
- **Error code map** (`errors.ts:17-58`, `auth.ts:36-52`):
  - `invalid_arguments`: empty/missing out, schema/published-property/range/pair failures, duplicate `options` vs named param, `size`+`output`, empty prompt or >`limits.max_prompt_length`, seed/watermark not published, mask/markup without reference, workspace containment, unsafe provenance field.
  - `model_not_found`: model not in entitled catalog for this key/kind or `enabled===false`; or HTTP 404 on submit.
  - `auth_failed`: missing/empty/`N/A` key (refused locally before any request, never sends `Bearer N/A`); 401/403; resolver failure. Host `withAuth` may rotate credentials on `auth_failed` / `402 quota_exceeded` (but never replays an already-submitted paid POST). Provider resolution: `amr-max` if configured else legacy `amr`; never `amr-pro` (`context.ts:165-192`).
  - `quota_exceeded` (non-retryable stop gate): body code `tier_limit_exceeded` | `insufficient_quota` | `quota_exceeded` | `insufficient_balance`, or HTTP 402. `tier_limit_exceeded` is explicitly **excluded from `isAuthError`**: no key rotation, no cross-model fan-out, no retry; keep task id and stop (`auth.ts:40-42`; `CONTRACT.md:560-563`). NOTE: `insufficient_balance` is not excluded from `isAuthError` unless status/body? Actually `isAuthError` checks `error.code === "auth_failed" || (error.status === 402 && error.code === "quota_exceeded")` and `bodyCode !== "tier_limit_exceeded"`; a body `insufficient_balance` mapped to `quota_exceeded` with status 402 would trigger withAuth rotation attempt, but submittedError prevents paid POST replay. Treat all quota codes as stop gates. (INFERENCE from `auth.ts:40-42`, `errors.ts:32-58`, `client.ts:84-115`.)
  - `rate_limited`: HTTP 429 without quota body code (e.g. `video_concurrency_limit_exceeded`, documented for video only, follow `Retry-After`); retryable only for GET/polls, never for paid submit.
  - `outcome_unknown`: body code `audio_outcome_unknown` (audio only) — hard stop, inspect original task/usage before any new submit.
  - `job_failed`: terminal failed/canceled/expired task without quota/model_not_found code.
  - `asset_error`: overwrite refusal; reference unreadable/invalid; upload not committed; invalid/oversized media download; response body not a valid image; no downloadable asset; `task <id> returned X asset(s) for n=N`; HTTP failure on signed storage transfer.
  - `timeout` / `network_error` / `api_error`: transport/poll/API envelope failures. `readJson` caps JSON responses at 16 MiB; oversized → `api_error: oversized API response`.
- State recovery: provider task id persisted immediately on 202 (`image.ts:228-233`), status updated to `succeeded`+path or on error `unknown` (or terminal `taskStatus`), or `localCanceled` on abort (`image.ts:291,312-326`). Remote cancel for image exists via documented `DELETE /api/v1/media/images/tasks/{id}` (used by `opdomp_cancel`), not live-verified (`client.ts:212-223`; `MODELS.md:81-83`).

---

## 10. Pitfalls checklist (for the production run)

1. **Existing output/sidecar = hard refusal** (`refusing to overwrite an existing file`), zero network; no overwrite flag. Check `out` and `out.generation.json` (and `-1..-N` siblings for n>1) before rerunning. `out` (unnumbered) is ignored for n>1.
2. **dryRun does not check existing files nor reserve the name**; it also hides `out` from the returned payload. Two dry runs with same `out` both pass.
3. **`nano-banana-3` 15 MiB reference cap** (not 30 MiB); other models 30 MiB; refs must be real PNG/JPEG/WebP (no SVG reference support); local refs are re-uploaded every call unless you reuse `opdomp_upload`'s `ma_` id.
4. **8K is exclusive to `nano-banana-3`**; `size:"8K"`/`size:"4K"` with `aspectRatio`/`resolution` is refused (`size and output cannot be combined`); `aspectRatio`+`resolution` must be an exact published pair (e.g. flare 1:1@4K / 21:9@4K are invalid; 4K only 16:9 or 9:16).
5. **`quality` defaults to `low`** on `gpt-image-2` and `gpt-image-2.6-flare` — always pass `quality:"high"` for max quality. `complexity` defaults `high` on flare; pass explicitly for clarity. `nano-banana-3` has no quality knob; use `thinkingLevel:"high"`.
6. **Format vs extension mismatch**: explicit `out` is verbatim; `outputFormat:"jpeg"` + `out:"x.png"` writes JPEG bytes named `.png` (breaks downstream codec-vs-suffix checks). Also `background:"transparent"` is incompatible with `jpeg` (nano-banana-3/seedream-5.5) and `jpeg`/`gif` (flare) per `capabilities.parameters.background.disallowed_formats_when`, but the plugin does **not** validate that combination client-side (MEASURED dryRun flare `jpeg`+`transparent` accepted) — server may reject; avoid.
7. **`options` vs named params**: `options.output_format`, `options.size`, `options.quality`, `options.background`, `options.n`, `options.watermark`, `options.thinking_level`, `options.negative_prompt`, `options.web_search`, `options.image_search` are always refused (even if the named param is not supplied); use named fields for those and `options` only for `complexity`, `moderation`, `task`, `optimize_prompt`, `prompt_optimization_mode`, `frame_count`, `frame_duration_ms`, `temperature`, `top_p`, etc. Unknown keys / unpublished fields are refused locally (`model does not publish <key>`).
8. **No `seed` on `nano-banana-3` or `gpt-image-2*`; no `watermark` except seedream flash/5.5; no `negativePrompt` except seedream-5.0-flash**; passing them is a free refusal, not ignored.
9. **Sidecar is mandatory for downstream metadata**; pre-submit guard refuses prompts containing URL-with-query / `op://` / `sk-…` / `bearer …`, and requests containing the API key. Sidecar failure after download still leaves the asset (`sidecar:null` + note) — check `details.sidecar` and write/repair manually if needed before pipeline hand-off.
10. **Sidecar `role` is always `"cover"` and `platform` null** for `opdomp_image`; if a non-cover role matters downstream, the sidecar will need post-edit (risk: `media metadata --generated`/cover selection only reads role/platform/width/height). Multiple images each get independent sidecar.
11. **Requested vs measured geometry**: `request.width/height` null; `output.width/height` measured. For pipeline `plan/render --cover` geometry checks, rely on measured output dims. 8K exact pixel dimensions are model-defined and unobserved here (**unknown** until a paid 8K call).
12. **Preview limit 20 MiB** (only png/jpeg/webp; model must accept image input); 8K PNG likely exceeds → `imageIncluded:false`; not an error. Multi-image attaches only first preview.
13. **Download timeout 30 s** default per request (including signed download) — large 8K PNG may need `requestTimeoutMs` raised (max 120000). Signed asset URLs expire ~300 s (historical `url_expires_in_seconds:300`, documented) but download starts immediately after poll; no automatic refresh implemented if a download fails (unknown whether re-query works live).
14. **No paid retry ever**: if submit/poll/download fails, do not rebuild the same call blindly; inspect `taskId`/state and workspace usage first (tier/quota stop gate, `audio_outcome_unknown`-style safety). Paid POST is never replayed on credential rotation.
15. **Image calls block synchronously for up to 30 min (`maxPollMs`)**: for a batch of 8K/4K posters, run independent calls with distinct `out` paths; there is no client-side concurrency gate, and server-side image concurrency limits are unknown — expect possible `429 rate_limited` on parallel fan-out.
16. **Budget estimate** (public catalog, INFERENCE): 8K nano-banana-3 ≈ **$0.3402/image**; 4K flare ≈ **$0.025–$0.053/image** (entitled display may differ; plugin itself never estimates cost). A 4K nano-banana-3 cover ≈ $0.113/image if you prefer same-model consistency with the 8K poster.

---

## 11. Remaining unknowns / not live-verified

- No paid call was made: actual 8K output pixel dimensions, file size (PNG vs JPEG), latency to completion, and whether 8K succeeds under the workspace tier (`tier_limit_exceeded` risk) are **UNKNOWN** until an authorized paid run.
- Multi-asset (`n>1`) response shape and `assets[index]` download are documented/public-OpenAPI only, not live-observed (`client.ts:266-269`, `MODELS.md:326-329`).
- `mask_asset_id` / `markup_asset_id` edits, signed-URL refresh after 300 s expiry, and `transparent` + restricted format server behavior are documented only, not live-verified (SOURCE `MODELS.md:90-93`, `client.ts:192-193`, `schema.ts:273-276`).
- Image API concurrency quotas / `Retry-After` handling: client does not read `Retry-After`; unknown server behavior for image concurrency.
- Whether `tier_limit_exceeded` can appear on the initial paid POST vs first poll for images (video observed at first poll as HTTP 429); either way `httpError` maps it to non-retryable `quota_exceeded` (bodyCode preserved) (`errors.ts:32-58`).
