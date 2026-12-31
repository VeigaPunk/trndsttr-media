# Two sites that show Ask

Two sites built from scratch to show Ask, the small helper button of the VeigaPunk sites, answering from a whole rulebook. Each answer links to the exact rules it used and says what it cost.

| Site | Language | The guide |
| --- | --- | --- |
| `zion/` | English | Unofficial. The National Park Service's own rules for Zion, read on 2026-12-31 by `gather.py` (public domain) |
| `jacaranda/` | Portuguese | A fictional building. The rules are invented, in `write.py` |

`compare.html` puts a recreated menu chatbot beside Ask.

| File | What it is |
| --- | --- |
| `shared/ask.js` | The button and the panel, grown from `helper/` in sitecast |
| `shared/ask.server.mjs` | Puts the whole guide in front of the question, streams the answer, counts tokens |
| `make/build.py` | Asks a model for a page. `make/*.md` are the prompts |
| `make/assemble.mjs` | Puts one site together in `SITE/public` |
| `SITE/history/` | Every version of the page as the model wrote it, with its tokens and time |

DeepSeek V4.1 Flash 1214 wrote the first version of each page and Kimi K3.2 Flash polished it, both on max effort. `index.html` is the last version with small hand fixes.

## Models and keys

Visitors ask Muse Glimmer. DeepSeek and Kimi answer only in a browser that opened a link ending in `#ask=CODE`. No key is here or on these two Vercel projects:

- Muse Glimmer goes through `/relay` of the `muse-helper` worker (sitecast), which holds the omp pass key.
- DeepSeek and Kimi go through the `ytchan-filming` project, which holds the OpenDesign Go key. It is protected, so each site has to be added there under Deployment Protection, Trusted Sources (production to production).

Settings on each Vercel project: `RELAY_CODE`, `OWNER_HASH` (SHA-256 of the owner's code), `GO_URL`, `MUSE_URL`.

The plans' terms restrict offering a personal key to others. The owner decided who may use what on these sites; check your plan before you copy this.
