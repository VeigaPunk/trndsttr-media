# trndsttr-media

An agent-operable media toolchain, not another video editor. Standard local CLIs manipulate media; native platform APIs publish it. Evidence and your manifest remain the ground truth.

- FFmpeg/ffprobe first. Adopt companions only for a measurable, distinct capability.
- Direct CLIs and official HTTP APIs. **No MCP.**
- Official API → Kimi WebBridge local HTTP CLI → `agent-browser` CLI → Andypip/ADB.
- No inferred private endpoints, patch for a vendor's missing API, credential extraction, or CAPTCHA bypass.
- A command executed is not necessarily a successful upload. Each integration states what actually ran.

**Status:** initial catalog and reproducible local transformations; platform API/UI verification is itemized, not presumed. No uploads have been completed by this toolchain yet.

## Quick start

Requires Python 3.11+, FFmpeg and ffprobe. No Python runtime dependencies or model/API keys are needed for inspection, planning, or rendering.

```sh
uv tool install /path/to/trndsttr-media
media probe video.mp4 --json
media plan video.mp4 --platform youtube --json
media render video.mp4 --platform tiktok --out out/tiktok.mp4
media verify out/tiktok.mp4 --platform tiktok --json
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
| [`docs/platforms/`](docs/platforms/) | Five platform deliverable/component/upload playbooks, each with Transferred / Processed / Public success checks |
| [`platforms/`](platforms/) | Versioned, source-backed machine-readable delivery profiles |
| [`catalog/`](catalog/) | Tools and capabilities, including those not adopted |
| [`docs/FALLBACKS.md`](docs/FALLBACKS.md) | Official API and the three direct browser/Android surfaces, with stop conditions |
| [`docs/VERIFICATION.md`](docs/VERIFICATION.md) | Test commands, results on the reference host, sample deliverables |
| [`evidence/`](evidence/) | Sanitized host observations and render manifests |
| [`research/`](research/) | Raw research-lane reports (Simplified Chinese) behind the profiles and catalog; provenance, not authority |

## If an agent points you at this repository

1. Read the posture and the target platform's playbook.
2. Run `media probe INPUT --json`, then make an editorial decision through `media plan`.
3. Render and locally verify; do not transcode solely because another tool exists.
4. Obtain publication authorization and required account credentials in the user's environment. Access tokens enter commands via environment-variable names, never committed files or prompts.
5. Use the official API if the account, scopes, app approval and native feature support exist. Otherwise use a direct browser or Android surface and observe its success state.
6. Preserve the sanitized output and remote verification state. Never label a page load, a locally generated file, or an HTTP 200 alone as a published video.

## Scope

This project does not replace editorial judgment or grant rights to media, accounts, music or platforms. Sexual-content platform mechanics are covered only as technical upload documentation; rights, consent, age verification and platform rules are non-negotiable and outside media encoding.

MIT licensed. External tools and services retain their respective licenses and terms.
