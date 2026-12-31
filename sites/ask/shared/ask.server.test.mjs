import test from "node:test";
import assert from "node:assert/strict";
import { ask, bill, cleanMessages } from "./ask.server.mjs";
const guide = { pages: [{ id: "p", name: "Page", sections: [{ id: "p-rule", title: "Rule", blocks: [{ kind: "p", text: "No dogs." }] }] }] };
const site = { lang: "en-US", zone: "UTC", role: "R", words: { today: "Today is", refused: "no", empty: "empty", slow: "slow", down: "down" } };
const post = (body, headers = {}) => new Request("https://site.test/api/ask", { method: "POST", headers: { host: "site.test", origin: "https://site.test", ...headers }, body: JSON.stringify(body) });
const q = [{ role: "user", content: "Dog?" }];
process.env.OWNER_HASH = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"; // "test"

test("the owner's models need the code, and nothing is asked without it", async (t) => {
  const call = t.mock.method(globalThis, "fetch", async () => { throw new Error("called"); });
  const { GET, POST } = ask(guide, site);
  for (const model of ["deepseek-v4.1-flash-1214", "kimi-k3.2-flash"]) {
    assert.equal((await POST(post({ model, messages: q }))).status, 401);
    assert.equal((await POST(post({ model, messages: q }, { "x-ask-code": "wrong" }))).status, 401);
  }
  assert.equal(call.mock.callCount(), 0);
  const names = async (headers) => (await (await GET(new Request("https://site.test/api/ask", { headers }))).json()).models.length;
  assert.equal(await names({}), 1);
  assert.equal(await names({ "x-ask-code": "test" }), 3);
});
test("other sites, unknown models and empty questions are refused", async () => {
  const { POST } = ask(guide, site);
  assert.equal((await POST(post({ messages: q }, { origin: "https://evil.test" }))).status, 403);
  assert.equal((await POST(post({ model: "toString", messages: q }))).status, 400);
  assert.equal((await POST(post({ messages: [] }))).status, 400);
  assert.equal(cleanMessages([{ role: "system", content: "x" }]), null);
});
test("the whole guide goes along, the answer streams, the bill comes last", async (t) => {
  let sent;
  t.mock.method(globalThis, "fetch", async (url, init) => { sent = JSON.parse(init.body);
    return new Response('data: {"choices":[{"delta":{"content":"No [[p-rule]]"}}]}\n\ndata: {"choices":[],"usage":{"prompt_tokens":1000,"completion_tokens":10}}\n\ndata: [DONE]\n'); });
  const text = await (await ask(guide, site).POST(post({ messages: q }))).text();
  assert.match(sent.messages[0].content, /\[\[p-rule\]\] Rule\nNo dogs\./);
  assert.match(text, /"text":"No \[\[p-rule\]\]"/);
  assert.match(text.trim().split("\n\n").at(-1), /"done":true.*"input":1000.*"output":10/);
});
test("a plan's share is the tokens' list price times the model's multiplier", () => {
  const one = bill("deepseek-v4.1-flash-1214", { prompt_tokens: 1_000_000, prompt_tokens_details: { cached_tokens: 500_000 }, completion_tokens: 0 });
  assert.ok(Math.abs(one.credits - (0.15 + 0.003) * 0.42) < 1e-9);
  assert.equal(bill("muse-glimmer-1.5", { prompt_tokens: 5, completion_tokens: 1 }).credits, undefined);
});
