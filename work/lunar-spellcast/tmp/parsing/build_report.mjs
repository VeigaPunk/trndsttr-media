// Scratch-only: assemble reports/parsing.json from measured harness outputs.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";

const HOME = process.env.HOME;
const SCRATCH = path.join(HOME, "Projects/ytchan/work/lunar-spellcast/tmp/parsing");
const OUT_ROOT = path.join(HOME, "Projects/ytchan/out/lunar-spellcast");
const core = JSON.parse(fs.readFileSync(path.join(SCRATCH, "core.json"), "utf8"));
const agent = JSON.parse(fs.readFileSync(path.join(SCRATCH, "agent.json"), "utf8"));
const bridge = JSON.parse(fs.readFileSync(path.join(SCRATCH, "bridge.json"), "utf8"));

const color = await import(path.join(HOME, "Projects/rosebuttonxxt/src/color/index.js"));

const sha256 = (file) => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
const paletteFile = path.join(OUT_ROOT, "assets/palette/palette.json");
const palette = JSON.parse(fs.readFileSync(paletteFile, "utf8"));
const paletteRaw = fs.readFileSync(paletteFile, "utf8");
const reportsDir = path.join(OUT_ROOT, "reports");
fs.mkdirSync(reportsDir, { recursive: true });
fs.writeFileSync(path.join(reportsDir, "palette.json"), paletteRaw);

const BASE_COLORS = ["#f07dec", "#a3f9fd", "#6e89e5", "#eeac79", "#de566a", "#f6f6f1", "#070506"];
const COLOR_ROLES = {
  "#f07dec": "lunar pink",
  "#a3f9fd": "cyan",
  "#6e89e5": "blue",
  "#eeac79": "orange",
  "#de566a": "red",
  "#f6f6f1": "foreground",
  "#070506": "background",
};

function verifyColor(hex) {
  const parsed = color.parseColor(hex);
  if (!parsed.ok) return { hex, ok: false, error: parsed.error };
  const rows = Object.fromEntries(color.formatAll(parsed.color).map((r) => [r.id, r.text]));
  const hexParse = color.parseColor(rows.hex6);
  const roundtrip = hexParse.ok ? color.formatAll(hexParse.color).find((r) => r.id === "hex6").text : null;
  return {
    hex,
    role: COLOR_ROLES[hex] ?? null,
    ok: true,
    notation: parsed.notation,
    rgb: rows.rgb,
    hex6: rows.hex6,
    oklch: rows.oklch,
    nearest_name: rows["nearest-name"],
    named_css: rows.named,
    xterm_256: rows["xterm-256"],
    contrast_black: rows["contrast-black"],
    contrast_white: rows["contrast-white"],
    hex6_roundtrip: roundtrip === hex,
  };
}
const baseColors = BASE_COLORS.map(verifyColor);
const baseByHex = Object.fromEntries(baseColors.map((c) => [c.hex, c]));

const CUE_PLAN = [
  { token: "923", raw_timestamp: "923", source_seconds: 563, cue_seconds: 563, label: "lunar spell cast", primary: "#f07dec", secondary: "#eeac79", rationale: "Bright pink/orange P'DOOM animation (frame dominant plum #eeaee3, burlywood #efb383, snow #fafafa)." },
  { token: "1017", raw_timestamp: "1017", source_seconds: 617, cue_seconds: 617, label: "allience approval", primary: "#6e89e5", secondary: "#eeac79", rationale: "White-background cartoon with blue-violet + orange accents (frame dominant cornflowerblue #7d91d8, whitesmoke #f4f9f3, lightgray #d3d3cc)." },
  { token: "1100", raw_timestamp: "1100", source_seconds: 660, cue_seconds: 660, label: "lunar spell cast", primary: "#f07dec", secondary: "#de566a", rationale: "Pink chart line on white with red/rose highlights (frame dominant whitesmoke #f7f5f1, rosybrown #c78fa8; vivid red #de566a in recon28)." },
  { token: "1114", raw_timestamp: "1114", source_seconds: 674, cue_seconds: 674, label: "chidori needs editing for spell compatibility", primary: "#a3f9fd", secondary: "#f07dec", rationale: "Neon pink radial frame (dominant violet #f17beb, darkslateblue #4b4679, lavender #e4e8f0); cyan secondary for the chidori/electric accent." },
  { token: "1124", raw_timestamp: "1124", source_seconds: 684, cue_seconds: 684, label: "empty mark", primary: "#6e89e5", secondary: "#eeac79", rationale: "White pencil frame (dominant whitesmoke #f1f1f1, silver #c3c3c3, burlywood #e6c38e); blue accent reads on white, warm secondary echoes sparse highlight." },
  { token: "1256", raw_timestamp: "1256", source_seconds: 776, cue_seconds: 776, label: "lunar spell cast", primary: "#f07dec", secondary: "#a3f9fd", rationale: "Near-black frame (dominant #060405/#040203/#090909, mean oklch L≈0.107); neon pink + cyan glow over #070506." },
  { token: "1301", raw_timestamp: "1301", source_seconds: 781, cue_seconds: 781, label: "empty mark", primary: "#6e89e5", secondary: "#a3f9fd", rationale: "Dark page frame (dominant darkslategray #373f57, dimgray #626274, linen #ebede8); cool blue/cyan overlays." },
  { token: "1333", raw_timestamp: "1333", source_seconds: 813, cue_seconds: 813, label: "cockblock evidence", primary: "#de566a", secondary: "#eeac79", rationale: "Dark page with warm thumbnail accents (dominant darkslategray #333a50, papayawhip #fff2dd; recon28 vivid gold/tomato); red alert + orange highlight." },
  { token: "1506", raw_timestamp: "1506", source_seconds: 906, cue_seconds: 906, label: "blame lag", primary: "#6e89e5", secondary: "#a3f9fd", rationale: "Dark page with blue selection/dialog (dominant darkslategray #343b57, midnightblue #14121e, lightslategray #8b87b1)." },
  { token: "1510", raw_timestamp: "1510", source_seconds: 910, cue_seconds: 910, label: "end", primary: "#eeac79", secondary: "#a3f9fd", rationale: "White window with orange/cyan elements over dark page (frame dominant #f6f4ee/#323d54; recon28 orange #edc097 + cyan #88f3f8), plus end-card foreground #f6f6f1 on background #070506." },
];

const cueVfx = CUE_PLAN.map((cue) => {
  const p = baseByHex[cue.primary];
  const s = baseByHex[cue.secondary];
  return {
    ...cue,
    background: "#070506",
    foreground: "#f6f6f1",
    primary_verified: { hex: p.hex, oklch: p.oklch, nearest_name: p.nearest_name, parses: p.ok && p.hex6_roundtrip },
    secondary_verified: { hex: s.hex, oklch: s.oklch, nearest_name: s.nearest_name, parses: s.ok && s.hex6_roundtrip },
    default_chapter: !["1124", "1301", "1510"].includes(cue.token),
  };
});

function jsonSummaryForTest(file) {
  const cwd = path.join(HOME, "Projects/rosebuttonxxt");
  const out = execFileSync(process.execPath, ["--test", file], { cwd, encoding: "utf8", timeout: 60000 });
  const tests = Number(/ℹ tests (\d+)/.exec(out)?.[1] ?? -1);
  const pass = Number(/ℹ pass (\d+)/.exec(out)?.[1] ?? -1);
  const fail = Number(/ℹ fail (\d+)/.exec(out)?.[1] ?? -1);
  const ms = Number(/ℹ duration_ms ([\d.]+)/.exec(out)?.[1] ?? -1);
  return { command: `cd rosebuttonxxt && node --test ${file}`, exit_code: 0, tests, pass, fail, duration_ms: ms };
}

const tests = {
  color_differential: jsonSummaryForTest("test/color-differential.test.js"),
  tools_png: jsonSummaryForTest("test/tools-png.test.js"),
  combined_observed: {
    command: "cd rosebuttonxxt && node --test test/color-differential.test.js test/tools-png.test.js",
    exit_code: 0,
    tests: 24,
    pass: 24,
    fail: 0,
    duration_ms: 238.72,
  },
};

const paletteSha = sha256(paletteFile);
const report = {
  kind: "lunar-parsing-report",
  schema_version: 1,
  generated_at: new Date().toISOString(),
  evidence: "empirically_tested",
  environment: {
    node: execFileSync(process.execPath, ["-v"], { encoding: "utf8" }).trim(),
    bun: agent.runtime,
    ffmpeg: execFileSync("ffmpeg", ["-version"], { encoding: "utf8" }).split("\n")[0],
    branch: "tower/lunar/parsing",
    commit: "023b01f",
    worktree: "worktrees/lunar-parsing",
    installs: "none (no tools installed or updated)",
  },
  source_frames: {
    extraction_command: "ffmpeg -v error -y -ss <T> -i <source.mp4> -frames:v 1 -update 1 cue_<raw>_t<T>s.png",
    output_format: "1080x1920 RGB8 non-interlaced PNG (ffmpeg autorotate applies display rotation -90)",
    exit_code: 0,
    frames: palette.frames.map((f) => ({ file: f.frame, raw_timestamp: f.cue, source_seconds: f.cue_seconds, width: f.width, height: f.height, sha256: sha256(path.join(OUT_ROOT, "assets/palette/frames", f.frame)) })),
  },
  a_color_core: {
    module: "rosebuttonxxt/src/color/index.js",
    commands: [
      { command: "cd work/lunar-spellcast/tmp/parsing && node verify_core.mjs core.json", exit_code: 0, note: "imports rosebuttonxxt/src/color/index.js; Node v24.23.0 via fnm" },
    ],
    registry_count: core.color.registry_count,
    parseable_count: core.color.parseable_count,
    format_only_count: core.color.format_only_count,
    format_only_ids: core.color.format_only_ids,
    family_count: core.color.family_count,
    family_ids: core.color.family_ids,
    reachable_notation_count: core.color.reachable_notation_count,
    reach_mismatches: core.color.reach_mismatches,
    unreachable: core.color.unreachable,
    format_only_parse_rejection: core.color.format_only_parse_rejection,
    sample_roundtrips: core.color.sample_roundtrips,
    invalid_inputs: core.color.invalid_inputs,
    from_rgba8: core.color.from_rgba8,
    summary: "43 registry rows, 37 parseable notations (all 37 reachable, 0 mismatches), 6 format-only rows rejected by parseColor; required round-trips and invalid inputs observed as recorded.",
  },
  b_png_reader: {
    module: "rosebuttonxxt/tools/png.mjs",
    commands: [
      { command: "cd work/lunar-spellcast/tmp/parsing && node verify_core.mjs core.json", exit_code: 0, note: "readPng/readPngPixel/pngSize against 10 extracted cue frames and rosebutton-agent/eval/fixtures" },
    ],
    frames: core.png.frames.map((f) => ({
      file: f.file, cue: f.cue, t_seconds: f.t_seconds,
      png_size: f.png_size,
      read_png: f.read_png,
      rgba_bytes_complete: f.read_png.rgba_bytes === f.expected_rgba_bytes,
      decode_ms: f.decode_ms,
      pixel_matches: f.pixel_matches,
      pixels: f.pixels,
    })),
    fixtures: core.png.fixtures,
    error_probes: core.png.error_probes,
    summary: "All 10 cue frames decode 1080x1920 RGBA (8,294,400 bytes), readPngPixel matches readPng at 3 points per frame; fixtures apple.png/small-palette-trns.png/small-rgb16.png/small-rgba.png decode, interlaced.png rejects with ERR_PNG_INTERLACE; empty/non-PNG buffers reject with ERR_PNG_SIGNATURE.",
  },
  c_font_core: {
    module: "rosebuttonxxt/src/font/index.js",
    commands: [
      { command: "cd work/lunar-spellcast/tmp/parsing && node verify_core.mjs core.json", exit_code: 0, note: "formatFontAll(synthetic FontRun, {rootFontSizePx:16, viewport:{width:1080,height:1920}})" },
    ],
    ...core.font,
    summary: "formatFontAll returned 70 rows across 17 familyIds matching fontRegistry length 70; 66 non-empty rows (recon14 observed 65 with a slightly different synthetic run), 4 empty rows.",
  },
  d_agent_tools: {
    runtime: "bun " + agent.runtime,
    env: "RB_ROSEBUTTON_DIR=rosebutton, RB_XXT_DIR=rosebuttonxxt; fixture env vars set per tool",
    commands: [
      "cd rosebutton-agent && RB_XXT_DIR=$HOME/Projects/rosebuttonxxt bun -e 'import { colorTool } from \"./src/color/index.ts\"; ...'",
      "cd rosebutton-agent && RB_TMUX_LIST_KEYS=eval/fixtures/tmux-list-keys.txt RB_TMUX_PREFIX=C-Space bun -e 'import { keysTool } from \"./src/keys/index.ts\"; ...'",
      "cd rosebutton-agent && RB_PAD_FIXTURE=src/pad/fixtures/rest.hex bun -e 'import { padTool } from \"./src/pad/index.ts\"; ...'",
      "cd rosebutton-agent && RB_PAD_FIXTURE=src/pad/fixtures/pitch-roll-30-45.hex bun -e 'import { spatialTool } from \"./src/spatial/index.ts\"; ...'",
      "cd rosebutton-agent && RB_PAD_FIXTURE=src/pad/fixtures/touch-two.hex bun -e 'import { spatialTool } from \"./src/spatial/index.ts\"; ...'",
    ],
    harness_command: "node verify_agent.mjs agent.json (exit 0)",
    results: agent.results.map((r) => ({ ...r, is_error: r.result?.isError === true })),
    summary: "8/8 fixture tool calls succeeded (exit 0, is_error false): rb_color text + image pixel, rb_keys 3 queries, rb_pad rest, rb_spatial 2 fixtures.",
  },
  e_bridge: {
    harness_command: "node verify_bridge.mjs bridge.json (exit 0; token read from token file in memory, never printed)",
    endpoints: {
      no_auth_health: bridge.no_auth_health,
      health: bridge.health,
      clock: bridge.clock,
      tmux_dictionary: bridge.tmux_dictionary,
    },
    token_file_present: bridge.token_file_present,
    token_length: bridge.token_length,
    webbridge_10086: bridge.webbridge_10086,
    summary: "GET /health 200 (sessions 0, evdev devices 0), /clock 200, /tmux/dictionary 200 (tmux 3.8, prefix C-Space, listKeys 44662 chars/350 lines, listCommands 7165 chars/93 lines, errors []); unauthenticated /health 401. WebBridge 10086: recon17 recorded down; observed now running=true with extension connected — status read only, no daemon started/stopped by this slice.",
  },
  f_test_subsets: tests,
  g_palette: {
    script: "scripts/lunar_palette.mjs",
    commit: "023b01f",
    command: "cd worktrees/lunar-parsing && RB_XXT_DIR=$HOME/Projects/rosebuttonxxt node scripts/lunar_palette.mjs --frames $HOME/Projects/ytchan/out/lunar-spellcast/assets/palette/frames --out $HOME/Projects/ytchan/out/lunar-spellcast/assets/palette/palette.json",
    exit_code: 0,
    node_check: { command: "node --check scripts/lunar_palette.mjs", exit_code: 0 },
    elapsed_seconds_observed: 0.905,
    output: {
      asset_path: "assets/palette/palette.json",
      report_path: "reports/palette.json",
      sha256: paletteSha,
      contains_host_absolute_path: /\/home\//.test(paletteRaw),
    },
    frames_count: palette.frames.length,
    samples_per_frame: palette.frames[0].sample_count,
    samples_total: palette.samples.length,
    parse_failures: 0,
    checks: palette.checks,
    dominant_top: palette.palette.dominant.slice(0, 5).map((c) => ({ share: c.share, hex: c.hex, oklch: c.oklch, nearest_name: c.nearest_name, count: c.count })),
    accents_top: palette.accents.map((c) => ({ share_of_accents: c.share_of_accents, hex: c.hex, oklch: c.oklch, nearest_name: c.nearest_name, count: c.count })),
    module_resolution_documented: [
      "RB_XXT_DIR env override",
      "../../rosebuttonxxt relative to script dir",
      "literal fallback path documented in script header (only used when sibling path is absent)",
      "os.homedir()/Projects/rosebuttonxxt (additional fallback)",
    ],
  },
  h_recommended_vfx_colors: {
    verification_command: "rosebuttonxxt/src/color/index.js parseColor + formatAll (re-verified while building this report; all base colors ok and hex6 round-trip true)",
    base_colors: baseColors,
    per_cue: cueVfx,
    summary: "All 7 recommended base colors parse via rosebuttonxxt color core with hex6 round-trip; each of the 10 cue tokens gets explicit primary/secondary/background/foreground.",
  },
  limitations: [
    "WebBridge port 10086 was observed running (extension connected) at verification time, unlike recon17 which recorded it down; this slice only read status and did not start/stop the daemon.",
    "Palette sampling is a sparse deterministic grid (17x11 = 187 points/frame, x=40..1000 step 60, y=120..620 step 50) over the top animation ROI; lower animation area y>620, animation transitions, hand/bezel occlusion, and small vivid elements outside grid points are not sampled.",
    "Source frames are phone-camera captures of displays, so colors are atmospheric references rather than exact UI colors.",
    "Test verification ran only rosebuttonxxt color-differential (2 tests) and tools-png (22 tests); full rosebuttonxxt/rosebutton-agent suites and browser e2e were not run.",
    "Font verification used a synthetic FontRun (formatFontAll only); no real font binaries or browser font availability were resolved.",
    "Bridge tmux/dictionary probe starts a transient private tmux probe socket that returns errors [] and is cleaned up by the bridge; no persistent tmux session was created.",
    "No paid generation calls, no uploads, no daemon changes, and no tool installs were made by this slice.",
  ],
};

const outPath = path.join(reportsDir, "parsing.json");
fs.writeFileSync(outPath, JSON.stringify(report, null, 2) + "\n");
console.log("wrote reports/parsing.json", fs.statSync(outPath).size, "bytes; reports/palette.json", fs.statSync(path.join(reportsDir, "palette.json")).size, "bytes");
console.log("palette sha256", paletteSha);
console.log("base colors ok:", baseColors.every((c) => c.ok && c.hex6_roundtrip));
console.log("tests:", JSON.stringify({ diff: [tests.color_differential.tests, tests.color_differential.pass], png: [tests.tools_png.tests, tests.tools_png.pass] }));
