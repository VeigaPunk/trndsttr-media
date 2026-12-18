# p-fx report: local FX renders (cost $0, no generation, no uploads, no repo source edits)

All outputs are in `/home/vgpnk/Projects/ytchan/work/dawn/v3/fx/` (gitignored `work/`). Renders are deterministic. Scripts are in `fx/scripts/`. No tools were installed or updated: python3 numpy 2.5.4 / Pillow 13.0.0, ffmpeg n9.0.2.

## Files (ffprobe, MEASURED with -count_frames)

| file | codec | dims | fps | frames | duration | bytes | sha256[:16] | mid frame |
|---|---|---|---|---|---|---|---|---|
| touchgate-slit-scan-1080p24.mp4 | h264 High, yuv420p, bt709 | 1920x1080 | 24/1 | 240 | 10.000 s | 112,364,297 (89.9 Mb/s) | 60ff1d65107eeb80 | `fx/frames/touchgate-mid-5s.jpg` |
| white-room-1080p24.mp4 | h264 High, yuv420p, bt709 | 1920x1080 | 24/1 | 144 | 6.000 s | 46,070,359 (61.4 Mb/s) | 4d22ba432ab68397 | `fx/frames/white-room-mid-3s.jpg` |
| hald-dawn.png (copied from r17) | 64^3 Hald CLUT | — | — | — | — | 1,158,969 | 2311bc7ff5507cd8 | — |
| dawn-grade-e.vf (copied from r17) | source filter chain | — | — | — | — | 843 | e9dc07c2f427d2f9 | — |
| README.md | usage + bypass rule | | | | | | | |

Contact sheets: `fx/frames/touchgate-contact.jpg` (frames 12/48/84/151/200/236), `fx/frames/white-room-contact.jpg` (frames 0/24/72/143).

Both masters use high-bitrate mezzanine encodes (CRF 14 / CRF 12 + tune grain). Re-encode at CRF 18 for delivery if size matters.

## 1. Touchgate slit-scan: `scripts/touchgate_slitscan.py OUT.mp4` (wall time 1 m 22 s)
- **Geometry** is the r19 two-mirrored-wall slit-scan: column distance d gives depth z = F/d; texture u = z*k + scroll; rows are scaled by F/d. The vanishing point is centred, with a black slot at the vanishing line (fade over 8% of the width).
- **Texture** is a 4096x2048 grayscale source of real JetBrains Mono NL Nerd Font Mono Bold glyphs at 40 px. The streams are ASCII-only human inputs ("are you awake?", "press X to continue", "I miss you", ...). The r19 `▌` glyph was removed (it is outside the allowed set). No PUA, no CJK.
- **Anti-aliasing** is 2x spatial SSAA (rendered at 3840x2160 and box-downsampled to 1080) plus 4 temporal sub-frames per output frame, which gives the slit-exposure smear in place of r19's `tmix`. A light screen-blend bloom (gblur sigma 10, 35%) is applied in RGB (`format=gbrp`). Tiny noise is added before quantising.
- **Palette schedule** (smoothstep, near wall = hue(t), far wall = hue(t+1.2 s)): bone → teal (2 s) → white (3.6) → amber (5.0) → crimson slot (6.3) → amber (7.2) → bone (8.5) → white (10). Teal and amber are never adjacent, so no green mix is possible. The speed eases from 60 to 200 texture px/frame over 6 s, and there is a 0.5 s rise from black. The clip ends near-white, which match-cuts into the white room.
- **Measured at 5 s:** 68.6% of pixels are below 8% luma, with a black centre slot (RGB 0,0,0). Under the grade rule this is a void-native frame, so bypass the Hald.
- **Bug found and fixed:** the first render had a purple cast because `blend` ran on YUV chroma planes. Forcing `format=gbrp` before the split fixed it, and the corrected re-render is the shipped file.
- **Caveat:** text-free means no titles or captions. The corridor is made of glyphs by design, and a few large near-wall fragments are momentarily legible but mirrored (e.g. "A A B B START").

## 2. White room: `scripts/white_room.py OUT.mp4` (wall time 1 m 12 s)
- **Method:** numpy, analytic signed-distance shapes with 1-px coverage anti-aliasing, rendered at 1080p directly, rawvideo piped to x264.
- **Room:** a luminous void. The top is near pure white and grades to an ivory floor band with a very soft horizon, plus a ≈3.5% warm vignette.
- **Slab:** an obsidian slab (#0a0a0c with a ≤2% top/side sheen), exactly 4:9 at 0.44 H tall. It floats, drifting 0.05 H laterally with a slow ±0.006 H breath, over a soft gaussian contact shadow on the floor. Slab and shadow resolve out of the white over 0.15–1.25 s, so frame 0 is clean white.
- **Ring:** one thin (≈1.7 px), closed, bone #f0ebdf tilted ring orbits the slab's upper third. Its back arc is occluded by the slab and its front arc crosses it, so the ring reads 3D: bright over the obsidian and a faint ghost line over the ivory. Its minor axis breathes slowly.
- **Camera:** an eased push of 1.0 → 1.055 with a hair of down-tilt.
- **Anti-banding:** monochrome gaussian grain (σ 1.3/255) plus TPDF dither before 8-bit, encoded with x264 CRF 12 `-tune grain`.
  - Measured at 3 s: flat-patch std is 2.24 (13 levels, so the grain survives encoding).
  - The maximum row-to-row mean step in the gradient is 0.64 code values, so there are no visible bands.
  - The background samples neutral (247,247,245 top; 239,235,227 floor). No text.
- **Bug found and fixed:** the floor shadow was visible at frame 0 before the slab appeared. It now fades in with the slab, and the shipped file is the re-render.

## 3. Dawn grade module
- `hald-dawn.png` and `dawn-grade-e.vf` were copied from r17. The sha256 prefixes match recon 17 §4.
- `README.md` holds the still and video `haldclut` commands and the usage rule: skip the grade (identity) on frames with >= 45% of pixels below 8% luma, and log them as `grade: bypass (void-native)`.
- Per the README, the slit-scan is void-native, and the white room is excluded from the grade to keep its whites neutral.

## Summary
1. The Touchgate slit-scan is at `work/dawn/v3/fx/touchgate-slit-scan-1080p24.mp4`: 1920x1080, 24 fps, 240 frames, 10.000 s, 112.4 MB, H.264 yuv420p. It uses real JetBrains Mono glyphs, 2x SSAA plus 4 temporal sub-frames, and the bone/teal/amber/crimson palette with no green.
2. The white room is at `work/dawn/v3/fx/white-room-1080p24.mp4`: 1920x1080, 24 fps, 144 frames, 6.000 s, 46.1 MB, H.264 yuv420p. It is an ivory void with a 4:9 obsidian slab and one bone ring, a slow push, grain and dither, and no banding (row step 0.64).
3. The grade module is in `work/dawn/v3/fx/`: `hald-dawn.png` (2311bc7f…), `dawn-grade-e.vf`, and a README with the >= 45%-black bypass rule.
4. Mid frames are `fx/frames/touchgate-mid-5s.jpg` and `fx/frames/white-room-mid-3s.jpg`, plus contact sheets in `fx/frames/`.
5. Cost $0, all local numpy + ffmpeg, no uploads or repo source edits. Two render bugs (YUV-blend purple cast, early shadow) were found and fixed before shipping.
