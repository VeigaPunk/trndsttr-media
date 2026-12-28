# Working on this repository

Name the axes, try cheap moves in parallel, and keep a move only if it improves an axis and harms none. The axes and the check are in `scripts/improve.py`.

1. `python scripts/improve.py next` measures the tree and lists what to work on.
2. Change one thing. A defect no axis caught gets a test, or a new axis in `AXES`.
3. `python scripts/improve.py gate` must exit 0. CI runs the same gate against the baseline on `main`.
4. `python scripts/improve.py accept --note "what changed"` raises `improve/baseline.json` and appends to `improve/history.jsonl`. Commit both with the change.

Then start again at 1. The script, its tests and the docs are scored too, so improving the loop goes through the loop. Never lower the baseline or drop an axis to get a pass.

Boundaries that no axis may trade away:

- Nothing is uploaded or published without the operator's own `--execute --yes`.
- Tests use local fakes only and never contact a platform.
- No runtime dependencies, no MCP, no private endpoints ([docs/POSTURE.md](docs/POSTURE.md)).
- Claims carry an evidence label. A step that did not run is not described as done.

When you make videos for the channel, open every cut on gameplay, or on the product in use, from the first frame: no title card, logo or menu first ([docs/PUBLISH.md](docs/PUBLISH.md#open-on-gameplay)). Give TikTok its own vertical cut of more than 60 seconds ([docs/PUBLISH.md](docs/PUBLISH.md#a-longer-cut-for-tiktok)).

Compose tests need a Chromium that starts. In a container that runs as root, put a `chromium` wrapper that adds `--no-sandbox` first on `PATH`.
