# work/dawn/v3/fx — local FX (rendered locally, $0, text-free)

- `touchgate-slit-scan-1080p24.mp4`: the Touchgate slit-scan corridor. Script: `scripts/touchgate_slitscan.py OUT.mp4`.
- `white-room-1080p24.mp4`: the white room (ivory void, obsidian 4:9 slab, one bone ring). Script: `scripts/white_room.py OUT.mp4`.
- `frames/`: mid-frame JPGs for review.

## Dawn grade module

- `hald-dawn.png` is the baked 64^3 Hald CLUT (recipe e, sha256 prefix 2311bc7ff5507cd8). `dawn-grade-e.vf` is the source filter chain (e9dc07c2f427d2f9).
- Still:
  `ffmpeg -i IN.png -i hald-dawn.png -filter_complex "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=rgb48le" -frames:v 1 OUT.png`
- Video:
  `ffmpeg -i IN.mp4 -i hald-dawn.png -filter_complex "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=yuv420p10le" -c:v libx264 -crf 16 OUT.mp4`
- **Usage rule:** skip the grade (identity) on any frame where >= 45% of pixels are below 8% luma. These are void-native frames (HALCYON, Monolith plate, void shots, the slit-scan corridor). Log them as `grade: bypass (void-native)`. Grade everything else: daylight, exterior and character heroes.
- Do not grade the white room. It is a deliberate neutral ivory and its whites must stay clean.
- One knob: if the amber wash reads too strong, lower `rh` in the .vf from 0.07 to 0.04 and re-bake the Hald.
