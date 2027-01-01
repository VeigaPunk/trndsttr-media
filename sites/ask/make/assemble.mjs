// Puts one site together in SITE/public: its page, its guide, the shared Ask button and the comparison page.
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
const root = new URL("../", import.meta.url).pathname, name = process.argv[2], site = `${root}${name}/`, out = `${site}public/`;
rmSync(out, { recursive: true, force: true });
mkdirSync(`${out}ask`, { recursive: true });
const page = process.argv[3] ?? "index.html";
writeFileSync(`${out}index.html`, readFileSync(site + page, "utf8").replace("</body>", '<script src="/ask/ask.js" defer></script>\n</body>'));
for (const file of ["guide.json", "font", "img", "history"]) if (existsSync(site + file)) cpSync(site + file, out + file, { recursive: true, filter: (from) => !from.endsWith(".json") || file === "guide.json" });
for (const file of ["ask.js", "old.js", "jbmono-nl-400.woff2", "jbmono-nl-600.woff2", "OFL-jetbrains-mono.txt"]) cpSync(`${root}shared/${file}`, `${out}ask/${file}`);
cpSync(`${site}compare.html`, `${out}compare.html`);
