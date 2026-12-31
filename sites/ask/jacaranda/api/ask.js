import guide from "../guide.json" with { type: "json" };
import site from "../site.js";
import { ask } from "../../shared/ask.server.mjs";

export const { GET, POST } = ask(guide, site);
