# The adoption gate

The local source of architectural truth is the [trndsttr posture](https://github.com/VeigaPunk/mypostures/blob/main/postures/trndsttr.md), accessed 2026-12-09. Summary: **tools adapt to our contract; we do not redesign our contract around their gaps.**

Native fields, documented CLI arguments, and stable file formats may be wired through. A tool that requires a client-side patch to invent a missing server capability fails the gate. Local transformations are not a bypass for a platform's upload policy or native API: they only shape the artifact within a documented ingestion contract.

## Why not MCP

Every service in the required fallback sequence has a superior direct substrate: documented HTTPS APIs, Kimi WebBridge's local HTTP command endpoint, `agent-browser`'s shell CLI, and Andypip's shell/ADB commands. This repository neither requires nor wraps an MCP server. These direct substrates remain independently useful without this package.

## Evidence labels

| Label | Meaning |
| --- | --- |
| `documented` | Current official source backs the claim; no execution implied. |
| `environment_observed` | A local executable, package, page or read-only request returned the cited state. |
| `empirically_tested` | A named fixture or explicitly authorized disposable interaction executed and produced an asserted result. |
| `unavailable` | No official native capability, missing local prerequisite, or a concrete blocked step. Not an invitation to invent one. |
| `operator_required` | Account/rights/app approval/2FA/CAPTCHA/publication confirmation requires the operator. |

For live integrations, evidence also needs UTC time, command, sanitized request metadata, HTTP/DOM/Android result, and a platform-success assertion. A documentation page, login page, upload dialog, file picker, transcoded MP4, 200 response, or send-button click is **not** a successful video publication.

## Pipeline ownership

```mermaid
flowchart LR
    Gen[AMR native generation + local Chromium compose] -->|provenance sidecar| Media
    Media[Source + editorial decisions] --> Probe[ffprobe / local inspection]
    Probe --> Plan[Local versioned manifest]
    Plan --> FFmpeg[FFmpeg and niche CLIs]
    FFmpeg --> Verify[Local stream/duration/decode assertions]
    Verify --> API[Native platform API]
    API -->|supported and configured| Publish[Upload, processing, native status]
    API -->|not available| WebBridge[Kimi WebBridge HTTP CLI]
    WebBridge -->|blocked or missing| Browser[agent-browser CLI]
    Browser -->|Android-specific need| Android[Andypip + ADB]
    Publish --> Evidence[Sanitized remote success evidence]
    WebBridge --> Evidence
    Browser --> Evidence
    Android --> Evidence
```

The fallbacks are an operational decision sequence, not infinite automated retries. Authentication failure, rate limiting or CAPTCHA stops automation and records `operator_required`; it does not rotate transports until something appears to succeed. Platform processing is asynchronous for most services: upload receipt and public playback must be distinguished.
