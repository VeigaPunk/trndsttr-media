# trndsttr-media

An agent-operable media toolchain, not another video editor. Standard local CLIs manipulate media; native platform APIs publish it. Evidence and your manifest remain the ground truth.

- FFmpeg/ffprobe first. Adopt companions only for a measurable, distinct capability.
- Direct CLIs and official HTTP APIs. **No MCP.**
- Official API → Kimi WebBridge local HTTP CLI → `agent-browser` CLI → Andypip/ADB.
- No inferred private endpoints, patch for a vendor's missing API, credential extraction, or CAPTCHA bypass.
- A command executed is not necessarily a successful upload. Each integration states what actually ran.
- Generated media is an input, not a deliverable; a generated asset makes synthetic-media disclosure an operator step before any live upload.

**Status:** catalog, profiles and local transformations are tested; two live uploads done (YouTube, via Kimi WebBridge). Generation: AMR image generation and offline cover composition are live-tested; AMR video generation is wired but `operator_required` (the account returned `tier_limit_exceeded`); no generated asset has been uploaded. Other platforms are itemized, not presumed.

## Quick start

Requires Python 3.11+, FFmpeg and ffprobe. No Python runtime dependencies or model/API keys are needed for inspection, planning, rendering, or cover composition. A key is needed only for `media generate`, read from the `AMR_API_KEY` environment variable; `media compose` also needs a local Chromium.

```sh
uv tool install /path/to/trndsttr-media
media probe video.mp4 --json
media plan video.mp4 --platform youtube --json
media render video.mp4 --platform tiktok --out out/tiktok.mp4
media verify out/tiktok.mp4 --platform tiktok --json
```

Generation and cover composition ([GENERATION.md](docs/GENERATION.md) has the full flow through upload):

```sh
export AMR_API_KEY=…   # never on the command line or in a file in the repository
media generate models --kind image
media generate image --model nano-banana-2-lite --platform youtube --prompt "…" --out work/bg.jpg
media compose cover --background work/bg.jpg --title "…" --platform youtube --out work/cover.jpg
media generate video --model doubao-seedance-2-5-flash-261115 --platform youtube --duration 5 --prompt "…" --out work/clip.mp4
```

Or run from a checkout without installation:

```sh
PYTHONPATH=src python -m trndsttr_media --help
```

The `render` command never uploads. It encodes to a small, explicit working profile using native FFmpeg. `plan` reports whether a source is compatible with the documented delivery profile, requests an intentional duration decision where necessary, and never guesses crops, editorial cuts, publication rights, or audience declarations.

## Repository map

| Path | Authority |
| --- | --- |
| [`docs/POSTURE.md`](docs/POSTURE.md) | The adoption gate and evidence vocabulary |
| [`docs/TOPOLOGY.md`](docs/TOPOLOGY.md) | Component → tool → transport map across all five platforms |
| [`docs/TOOLING.md`](docs/TOOLING.md) | Selected capabilities, exact commands, rejected redundancy |
| [`docs/GENERATION.md`](docs/GENERATION.md) | AMR generation, cover composition, provenance sidecars, per-platform disclosure, substrate verdicts, known limits |
| [`docs/platforms/`](docs/platforms/) | Five platform deliverable/component/upload playbooks, each with Transferred / Processed / Public success checks |
| [`platforms/`](platforms/) | Versioned, source-backed machine-readable delivery profiles |
| [`catalog/`](catalog/) | Tools and capabilities, including those not adopted; `generation.json` lists AMR models, roles and limits |
| [`docs/FALLBACKS.md`](docs/FALLBACKS.md) | Official API and the three direct browser/Android surfaces, with stop conditions and the disclosure gate |
| [`docs/VERIFICATION.md`](docs/VERIFICATION.md) | Test commands, results on the reference host, sample deliverables |
| [`evidence/`](evidence/) | Sanitized host observations, render manifests, live upload and generation records |
| [`research/`](research/) | Raw research-lane reports (mostly Simplified Chinese) behind the profiles and catalog, including the OpenDesign/AMR recon; provenance, not authority |
| [`src/trndsttr_media/templates/covers/`](src/trndsttr_media/templates/covers/) | Cover HTML templates for `media compose cover` |

## If an agent points you at this repository

1. Read the posture and the target platform's playbook.
2. Run `media probe INPUT --json`, then make an editorial decision through `media plan`.
3. Render and locally verify; do not transcode solely because another tool exists.
4. Obtain publication authorization and required account credentials in the user's environment. Access tokens enter commands via environment-variable names, never committed files or prompts. If any asset was generated, pass `--generated` to `media metadata` and `--metadata-file … --ack-disclosure` to `media upload`, and set the platform's AI-disclosure control yourself.
5. Use the official API if the account, scopes, app approval and native feature support exist. Otherwise use a direct browser or Android surface and observe its success state.
6. Preserve the sanitized output and remote verification state. Never label a page load, a locally generated file, or an HTTP 200 alone as a published video.

## Scope

This project does not replace editorial judgment or grant rights to media, accounts, music or platforms. Sexual-content platform mechanics are covered only as technical upload documentation; rights, consent, age verification and platform rules are non-negotiable and outside media encoding.

MIT licensed. External tools and services retain their respective licenses and terms.
