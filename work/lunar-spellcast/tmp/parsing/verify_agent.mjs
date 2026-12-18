// Scratch-only: invoke rosebutton-agent tool functions via bun and capture results.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const AGENT = path.join(process.env.HOME, "Projects/rosebutton-agent");
const BUN = path.join(process.env.HOME, ".local/bin/bun");
const OUT = process.argv[2];

const env = {
  ...process.env,
  RB_ROSEBUTTON_DIR: path.join(process.env.HOME, "Projects/rosebutton"),
  RB_XXT_DIR: path.join(process.env.HOME, "Projects/rosebuttonxxt"),
};

function run(name, args, extraEnv, input) {
  const code = `import { ${args.fn} } from "./src/${args.dir}/index.ts"; const r = await ${args.fn}(JSON.parse(process.env.ARG)); console.log(JSON.stringify(r));`;
  const res = { name, tool: args.fn, input };
  try {
    const stdout = execFileSync(BUN, ["-e", code], {
      cwd: AGENT,
      env: { ...env, ...extraEnv, ARG: JSON.stringify(args.input) },
      encoding: "utf8",
      timeout: 20000,
    });
    res.exit_code = 0;
    res.result = JSON.parse(stdout.trim().split("\n").pop());
  } catch (error) {
    res.exit_code = error.status ?? 1;
    res.error = String(error.stderr || error.message).slice(0, 500);
  }
  return res;
}

const results = [];
results.push(run("rb_color_text", { dir: "color", fn: "colorTool", input: { text: "#1e90ff" } }, {}, { text: "#1e90ff" }));
results.push(run("rb_color_image", { dir: "color", fn: "colorTool", input: { image: "eval/fixtures/apple.png", x: 512, y: 512 } }, {}, { image: "eval/fixtures/apple.png", x: 512, y: 512 }));

const keysEnv = { RB_TMUX_LIST_KEYS: "eval/fixtures/tmux-list-keys.txt", RB_TMUX_PREFIX: "C-Space" };
for (const keys of ["C-Space c", "C-Space M-0", "C-Space g 1"]) {
  results.push(run(`rb_keys_${keys.replaceAll(" ", "_")}`, { dir: "keys", fn: "keysTool", input: { keys } }, keysEnv, { keys }));
}
results.push(run("rb_pad_rest", { dir: "pad", fn: "padTool", input: {} }, { RB_PAD_FIXTURE: "src/pad/fixtures/rest.hex" }, {}));
results.push(run("rb_spatial_pitch_roll", { dir: "spatial", fn: "spatialTool", input: {} }, { RB_PAD_FIXTURE: "src/pad/fixtures/pitch-roll-30-45.hex" }, {}));
results.push(run("rb_spatial_touch_two", { dir: "spatial", fn: "spatialTool", input: {} }, { RB_PAD_FIXTURE: "src/pad/fixtures/touch-two.hex" }, {}));

const payload = { runtime: execFileSync(BUN, ["--version"], { encoding: "utf8" }).trim(), results };
if (OUT) fs.writeFileSync(OUT, JSON.stringify(payload, null, 2) + "\n");
for (const r of results) {
  console.log(`${r.name}: exit=${r.exit_code} ok=${r.result ? r.result.isError !== true : false}`);
  console.log(`  ${(r.result?.text ?? r.error ?? "").split("\n")[0]}`);
}
