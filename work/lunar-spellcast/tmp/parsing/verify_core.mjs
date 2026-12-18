// Scratch-only verification harness for L4 parsing slice.
// Emits JSON with sections: color, png, font. Run with fnm node.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const HOME = process.env.HOME;
const RB_XXT = path.join(HOME, "Projects/rosebuttonxxt");
const RB_AGENT = path.join(HOME, "Projects/rosebutton-agent");
const FRAMES = path.join(HOME, "Projects/ytchan/out/lunar-spellcast/assets/palette/frames");
const OUT = process.argv[2];

const color = await import(path.join(RB_XXT, "src/color/index.js"));
const png = await import(path.join(RB_XXT, "tools/png.mjs"));
const font = await import(path.join(RB_XXT, "src/font/index.js"));

// ---------- (a) color core ----------
const registry = color.registry;
const parseable = registry.filter((e) => typeof e.parse === "function");
const formatOnly = registry.filter((e) => typeof e.parse !== "function");
const reachSamples = {
  hex3: "#fff", hex4: "#ffff", hex6: "#1e90ff", hex8: "#1e90ff80",
  rgb: "rgb(30 144 255)", "rgb-legacy": "rgb(30, 144, 255)", named: "white",
  hsl: "hsl(210 100% 50%)", hwb: "hwb(210 0% 0%)", lab: "lab(50 10 -10)",
  lch: "lch(50 10 250)", oklab: "oklab(0.6 0.1 -0.1)", oklch: "oklch(0.65 0.19 253)",
  "color-srgb": "color(srgb 0.1 0.2 0.3)", "color-srgb-linear": "color(srgb-linear 0.1 0.2 0.3)",
  "color-display-p3": "color(display-p3 0.1 0.2 0.3)", "color-a98-rgb": "color(a98-rgb 0.1 0.2 0.3)",
  "color-prophoto-rgb": "color(prophoto-rgb 0.1 0.2 0.3)", "color-rec2020": "color(rec2020 0.1 0.2 0.3)",
  "color-xyz-d50": "color(xyz-d50 0.1 0.2 0.3)", "color-xyz-d65": "color(xyz-d65 0.1 0.2 0.3)",
  "hex-0x": "0x1e90ff", "tuple-8bit": "30, 144, 255", "tuple-float": "0.1, 0.2, 0.3",
  hsv: "hsv(210 100% 50%)", okhsl: "okhsl(210 50% 50%)", okhsv: "okhsv(210 50% 50%)",
  cmyk: "cmyk(0.1 0.2 0.3 0.4)", "ansi-truecolor": "\x1b[38;2;30;144;255m",
  "tmux-colour": "colour33", "tmux-rgb": "fg=#1e90ff", "nvim-guifg": "guifg=#1e90ff",
  "nvim-set-hl": 'vim.api.nvim_set_hl(0, "Color", { fg = "#1e90ff" })',
  compose: "Color(0xFF1E90FF)", swiftui: "Color(red: 0.1, green: 0.2, blue: 0.3, opacity: 1)",
  "glsl-vec3": "vec3(0.1, 0.2, 0.3)", "glsl-vec4": "vec4(0.1, 0.2, 0.3, 1)",
};
const reachResults = [];
for (const [id, text] of Object.entries(reachSamples)) {
  const r = color.parseColor(text);
  reachResults.push({ id, ok: Boolean(r.ok && r.notation === id), notation: r.ok ? r.notation : null });
}
const formatOnlyRejection = {};
for (const e of formatOnly) {
  const r = color.parseColor(e.id);
  formatOnlyRejection[e.id] = r.ok ? `parsed:${r.notation}` : r.error.kind;
}
const parseableIds = parseable.map((e) => e.id);
const reachMismatches = reachResults.filter((r) => !r.ok);
const unreachable = parseableIds.filter((id) => !reachResults.some((r) => r.id === id));

const sampleInputs = [
  "#1e90ff", "rgb(74.455 146 246)", "oklch(0.65 0.19 253)",
  "#ffffff", "#000000", "#f07dec", "#a3f9fd",
  "#6e89e5", "#eeac79", "#de566a", "#f6f6f1", "#070506",
];
const sampleResults = [];
for (const text of sampleInputs) {
  const parsed = color.parseColor(text);
  if (!parsed.ok) {
    sampleResults.push({ input: text, ok: false, error: parsed.error });
    continue;
  }
  const rows = color.formatAll(parsed.color);
  const byId = Object.fromEntries(rows.map((r) => [r.id, r]));
  const hex6 = byId.hex6.text;
  const pHex = color.parseColor(hex6);
  const hex6Roundtrip = pHex.ok ? color.formatAll(pHex.color).find((r) => r.id === "hex6").text : null;
  sampleResults.push({
    input: text,
    ok: true,
    notation: parsed.notation,
    space: parsed.color.space,
    coordinates: parsed.color.coordinates,
    alpha: parsed.color.alpha,
    row_count: rows.length,
    hex6,
    rgb: byId.rgb.text,
    oklch: byId.oklch.text,
    nearest_name: byId["nearest-name"].text,
    named: byId.named.text,
    xterm_256: byId["xterm-256"].text,
    contrast_black: byId["contrast-black"].text,
    contrast_white: byId["contrast-white"].text,
    hex6_roundtrip: hex6Roundtrip === hex6,
  });
}

const invalidInputs = ["", "   ", "\t\n", "garbage", "not a color", "#zzzzzz", "#12345", "rgb(1 2)", "rgb(1px 2 3)"];
const invalidResults = invalidInputs.map((text) => {
  const r = color.parseColor(text);
  return {
    input: JSON.stringify(text),
    ok: r.ok,
    error_kind: r.ok ? null : r.error.kind,
    error_message: r.ok ? null : r.error.message,
  };
});
const rgba8Results = [
  [30, 144, 255, 255], [30, 144, 255, 128], [-5, 300, NaN, 999], [240, 125, 236, 255], [0, 0, 0, 255],
].map((a) => ({ input: a, output: color.fromRgba8(...a), hex6: color.formatAll(color.fromRgba8(...a)).find((r) => r.id === "hex6").text }));

// ---------- (b) PNG reader ----------
const expectedFrames = [
  ["cue_923_t563s.png", 923, 563], ["cue_1017_t617s.png", 1017, 617],
  ["cue_1100_t660s.png", 1100, 660], ["cue_1114_t674s.png", 1114, 674],
  ["cue_1124_t684s.png", 1124, 684], ["cue_1256_t776s.png", 1256, 776],
  ["cue_1301_t781s.png", 1301, 781], ["cue_1333_t813s.png", 1333, 813],
  ["cue_1506_t906s.png", 1506, 906], ["cue_1510_t910s.png", 1510, 910],
];
const frameChecks = [];
for (const [file, raw, t] of expectedFrames) {
  const buf = fs.readFileSync(path.join(FRAMES, file));
  const t0 = performance.now();
  const size = png.pngSize(buf);
  const img = png.readPng(buf);
  const decodeMs = Number((performance.now() - t0).toFixed(2));
  const pts = [[40, 120], [540, 400], [1000, 620]];
  let pixelMatches = true;
  const pixels = {};
  for (const [x, y] of pts) {
    const i = (y * img.width + x) * 4;
    const full = [img.rgba[i], img.rgba[i + 1], img.rgba[i + 2], img.rgba[i + 3]];
    const px = png.readPngPixel(buf, x, y);
    const ok = px.rgba.every((v, k) => v === full[k]);
    if (!ok) pixelMatches = false;
    pixels[`${x},${y}`] = { rgba: full, matches_readPngPixel: ok };
  }
  frameChecks.push({
    file, cue: raw, t_seconds: t,
    png_size: size,
    read_png: { width: img.width, height: img.height, rgba_bytes: img.rgba.length },
    expected_rgba_bytes: img.width * img.height * 4,
    decode_ms: decodeMs,
    pixel_matches: pixelMatches,
    pixels,
  });
}

const fixtureNames = ["apple.png", "small-palette-trns.png", "small-rgb16.png", "small-rgba.png", "interlaced.png"];
const fixtureChecks = [];
for (const name of fixtureNames) {
  const p = path.join(RB_AGENT, "eval/fixtures", name);
  const buf = fs.readFileSync(p);
  const entry = { file: name };
  try {
    entry.png_size = png.pngSize(buf);
    const img = png.readPng(buf);
    entry.read_png = { width: img.width, height: img.height, rgba_bytes: img.rgba.length, first_pixel: [...img.rgba.subarray(0, 4)] };
    const cx = Math.floor(img.width / 2), cy = Math.floor(img.height / 2);
    const px = png.readPngPixel(buf, cx, cy);
    const i = (cy * img.width + cx) * 4;
    entry.center = { x: cx, y: cy, rgba: [...px.rgba], matches_readPng: px.rgba.every((v, k) => v === img.rgba[i + k]) };
  } catch (e) {
    entry.error = { name: e.name, code: e.code ?? null, message: e.message };
  }
  fixtureChecks.push(entry);
}
const errorProbes = [];
for (const [label, buf] of [["empty_buffer", Buffer.alloc(0)], ["non_png_text", Buffer.from("not a png")]]) {
  try {
    png.readPng(buf);
    errorProbes.push({ label, threw: false });
  } catch (e) {
    errorProbes.push({ label, threw: true, code: e.code ?? null, message: e.message });
  }
}

// ---------- (c) font core ----------
const run = {
  chars: 12,
  sample: "LUNAR SPELL",
  element: { description: "div.caption-line" },
  parentFontSizePx: 16,
  computed: {
    fontFamily: '"JetBrainsMonoNL Nerd Font Mono", "Noto Sans", sans-serif',
    fontSize: "48px", fontWeight: "700", fontStyle: "normal", fontStretch: "100%",
    fontVariantCaps: "normal", fontVariantLigatures: "normal", fontVariantNumeric: "normal",
    fontVariantEastAsian: "normal", fontVariantAlternates: "normal", fontVariantPosition: "normal",
    fontKerning: "auto", fontOpticalSizing: "auto", fontSizeAdjust: "none", fontSynthesis: "weight",
    fontFeatureSettings: "normal", fontVariationSettings: "normal",
    lineHeight: "60px", letterSpacing: "0.5px", wordSpacing: "normal",
    textTransform: "none", color: "rgb(255, 255, 255)",
  },
  rendered: { family: "JetBrainsMonoNL Nerd Font Mono", method: "font-face", generic: "sans-serif", note: "" },
  faces: [{
    family: "JetBrainsMonoNL Nerd Font Mono", style: "normal", weight: "700", stretch: "100%",
    unicodeRange: "U+0-10FFFF", display: "swap", featureSettings: "normal", variationSettings: "normal",
    src: 'url("data:font/ttf;base64,AA==")', status: "loaded", sheet: null,
  }],
};
const fontRows = font.formatFontAll(run, { rootFontSizePx: 16, viewport: { width: 1080, height: 1920 } });
const families = [...new Set(fontRows.map((r) => r.familyId))];
const nonEmpty = fontRows.filter((r) => r.text !== "");
const rowById = Object.fromEntries(fontRows.map((r) => [r.id, r]));
const fontSection = {
  registry_count: font.fontRegistry.length,
  row_count: fontRows.length,
  family_count: families.length,
  families,
  non_empty_rows: nonEmpty.length,
  empty_rows: fontRows.filter((r) => r.text === "").map((r) => r.id),
  sample_rows: {
    "font-shorthand": rowById["font-shorthand"]?.text,
    "size-px": rowById["size-px"]?.text,
    "weight-number": rowById["weight-number"]?.text,
    "line-height-px": rowById["line-height-px"]?.text,
    "declaration-block": rowById["declaration-block"]?.text?.slice(0, 160),
  },
  first_row_ids: fontRows.slice(0, 6).map((r) => r.id),
};

const report = {
  color: {
    registry_count: registry.length,
    parseable_count: parseable.length,
    format_only_count: formatOnly.length,
    format_only_ids: formatOnly.map((e) => e.id),
    family_ids: [...new Set(registry.map((e) => e.familyId))],
    family_count: new Set(registry.map((e) => e.familyId)).size,
    reachable_notation_count: parseableIds.length - unreachable.length,
    reach_mismatches: reachMismatches,
    unreachable,
    format_only_parse_rejection: formatOnlyRejection,
    sample_roundtrips: sampleResults,
    invalid_inputs: invalidResults,
    from_rgba8: rgba8Results,
  },
  png: {
    frames: frameChecks,
    fixtures: fixtureChecks,
    error_probes: errorProbes,
  },
  font: fontSection,
};
const json = JSON.stringify(report, null, 2) + "\n";
if (OUT) fs.writeFileSync(OUT, json);
console.log(JSON.stringify({
  color: { registry: registry.length, parseable: parseable.length, format_only: formatOnly.length, reachable: parseableIds.length - unreachable.length, reach_mismatches: reachMismatches.length, invalid_ok_false: invalidResults.every((r) => !r.ok) },
  png_frames: frameChecks.length,
  png_frames_ok: frameChecks.every((f) => f.read_png.width === 1080 && f.read_png.height === 1920 && f.pixel_matches && f.read_png.rgba_bytes === f.expected_rgba_bytes),
  fixtures: fixtureChecks.map((f) => `${f.file}:${f.error ? f.error.code ?? f.error.name : "ok"}`),
  font: { rows: fontSection.row_count, families: fontSection.family_count, non_empty: fontSection.non_empty_rows, empty: fontSection.empty_rows },
}, null, 2));
