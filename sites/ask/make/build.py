"""Asks a model for a site page and saves what it wrote, with the tokens it used.

    python build.py MODEL PROMPT.md OUT.html [--page CURRENT.html] [--shot IMAGE ...] [--data guide.json]

RELAY_URL, RELAY_CODE_FILE and RELAY_COOKIES say how to reach the OpenDesign Go key, which stays on Vercel.
"""
import argparse, base64, json, os, re, subprocess, sys, time

p = argparse.ArgumentParser()
p.add_argument("model"); p.add_argument("prompt"); p.add_argument("out")
p.add_argument("--page"); p.add_argument("--shot", nargs="*", default=[]); p.add_argument("--data")
p.add_argument("--effort", default="max"); p.add_argument("--room", type=int, default=128000)
a = p.parse_args()

text = open(a.prompt, encoding="utf-8").read()
if a.data:
    guide = json.load(open(a.data, encoding="utf-8"))
    outline = "\n".join(f"- {page['id']} | {page['name']} | {len(page['sections'])} sections: " + "; ".join(f"{s['id']} ({s['title']})" for s in page["sections"][:8]) for page in guide["pages"])
    text += f"\n\n## What guide.json holds\n{outline}\n"
if a.page:
    text += "\n\n## The page as it is now\n```html\n" + open(a.page, encoding="utf-8").read() + "\n```\n"
content = [{"type": "text", "text": text}]
for shot in a.shot:
    content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(open(shot, "rb").read()).decode()}})
body = {"model": a.model, "stream": True, "stream_options": {"include_usage": True}, "max_tokens": a.room, "reasoning_effort": a.effort, "reasoning": {"effort": a.effort},
        "messages": [{"role": "user", "content": content if a.shot else text}]}
json.dump(body, open(a.out + ".request.json", "w"))
start = time.time()
run = subprocess.Popen(["curl", "-sSN", "--max-time", "780", "-b", os.environ["RELAY_COOKIES"], os.environ["RELAY_URL"],
    "-H", "x-relay-code: " + open(os.environ["RELAY_CODE_FILE"]).read().strip(), "-H", "content-type: application/json",
    "--data-binary", "@" + a.out + ".request.json"], stdout=subprocess.PIPE, text=True)
answer, usage, why, first = "", None, None, None
for line in run.stdout:
    if not line.startswith("data:"):
        if line.strip() and not line.startswith(":"): print(line.strip()[:400], file=sys.stderr)
        continue
    data = line[5:].strip()
    if data == "[DONE]": continue
    chunk = json.loads(data)
    if chunk.get("error"): print(str(chunk["error"])[:400], file=sys.stderr)
    for choice in chunk.get("choices", []):
        piece = choice.get("delta", {}).get("content") or ""
        if piece and first is None: first = time.time() - start
        answer += piece; why = choice.get("finish_reason") or why
    usage = chunk.get("usage") or usage
os.remove(a.out + ".request.json")
found = re.search(r"<svg.*</svg>" if a.out.endswith(".svg") else r"<!doctype html.*</html>", answer, re.S | re.I)
open(a.out, "w", encoding="utf-8").write(found.group(0) if found else answer)
log = {"model": a.model, "seconds": round(time.time() - start, 1), "finish": why, "whole_page": bool(found), "usage": usage}
json.dump(log, open(a.out + ".json", "w"), indent=1)
print(json.dumps(log))
