// Scratch-only bridge probe: reads token file into memory, never prints it.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const tokenFile = path.join(process.env.XDG_RUNTIME_DIR || `/run/user/${process.getuid()}`, "rosebutton-bridge.token");
const token = fs.readFileSync(tokenFile, "utf8").trim();
const base = "http://127.0.0.1:5180";
const headers = { Authorization: `Bearer ${token}` };

async function get(url, auth = true) {
  const res = await fetch(url, { headers: auth ? headers : {} });
  const text = await res.text();
  let body = null;
  try { body = JSON.parse(text); } catch { body = text.slice(0, 200); }
  return { status: res.status, body };
}

const noAuth = await get(`${base}/health`, false);
const health = await get(`${base}/health`);
const clock = await get(`${base}/clock`);
const tmux = await get(`${base}/tmux/dictionary`);
const sections = tmux.body?.sections ?? {};
const tmuxSummary = {
  status: tmux.status,
  errors: tmux.body?.errors ?? null,
  usedProbe: tmux.body?.usedProbe ?? null,
  probeSocketPresent: typeof tmux.body?.probeSocket === "string" && tmux.body.probeSocket.length > 0,
  version: sections.version?.trim() ?? null,
  prefix: sections.prefix?.trim() ?? null,
  prefix2: sections.prefix2?.trim() ?? null,
  listKeys_chars: sections.listKeys?.length ?? 0,
  listKeys_lines: sections.listKeys ? sections.listKeys.split("\n").length : 0,
  listCommands_chars: sections.listCommands?.length ?? 0,
  listCommands_lines: sections.listCommands ? sections.listCommands.split("\n").length : 0,
  section_keys: Object.keys(sections).sort(),
};
let webbridge = null;
try {
  const out = execFileSync("/home/vgpnk/.kimi-webbridge/bin/kimi-webbridge", ["status"], { encoding: "utf8", timeout: 5000 });
  webbridge = JSON.parse(out);
  delete webbridge.skills;
} catch (error) {
  webbridge = { error: String(error.message).slice(0, 200) };
}
const result = {
  token_file_present: fs.existsSync(tokenFile),
  token_length: token.length,
  no_auth_health: { status: noAuth.status },
  health: { status: health.status, body: health.body },
  clock: { status: clock.status, body: clock.body },
  tmux_dictionary: tmuxSummary,
  webbridge_10086: {
    recon17_observed: "down",
    observed_now: webbridge,
    action_taken: "none (status read only; daemon not started or stopped by this slice)",
  },
};
console.log(JSON.stringify(result, null, 2));
if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(result, null, 2) + "\n");
