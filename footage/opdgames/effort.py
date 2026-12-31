"""How much a model reasons when no effort is sent, against each level.   python effort.py MODEL LEVEL[,LEVEL...] [TIMES]

A level of "none" sends nothing, which is what OPD Code did before 0.4.0. Two small design tasks, asked TIMES each.
Needs OPD_AMR_KEY. Prints one line for each answer: level, task, tokens written, characters of reasoning, seconds.
"""
import concurrent.futures
import json
import os
import statistics
import sys
import time
import urllib.request

TASKS = [
    "Write one JavaScript function that draws a pseudo-3D road with curves and hills on a 160 by 192 canvas, one scanline at a time, from an array of segments. Cars must be hidden behind a hill. Answer with the code only.",
    "A 3 against 3 arena game has bots that carry a crate to a stall. Write one JavaScript function that decides the next move of a bot from the positions, health and ammo of everyone, without two bots of a team doing the same job. Answer with the code only.",
]
model, levels, times = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]) if len(sys.argv) > 3 else 3


def ask(job):
    level, task, _ = job
    body = {"model": model, "messages": [{"role": "user", "content": TASKS[task]}], "max_tokens": 32000}
    if level != "none":
        body["reasoning_effort"] = level
    request = urllib.request.Request("https://amr-link.open-design.ai/v1/chat/completions", json.dumps(body).encode(),
                                     {"Authorization": "Bearer " + os.environ["OPD_AMR_KEY"], "Content-Type": "application/json", "User-Agent": "OPDCode"})
    began = time.time()
    try:
        answer = json.load(urllib.request.urlopen(request, timeout=600))
    except urllib.error.HTTPError as e:
        return level, task, 0, 0, 0, f"HTTP {e.code} {e.read()[:160]!r}"
    said = answer["choices"][0]["message"]
    thought = said.get("reasoning_content") or said.get("reasoning") or ""
    inner = (answer["usage"].get("completion_tokens_details") or {}).get("reasoning_tokens")
    return level, task, answer["usage"]["completion_tokens"], len(thought), round(time.time() - began, 1), inner


rows = []
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    for row in pool.map(ask, [(level, task, n) for n in range(times) for level in levels for task in range(len(TASKS))]):
        rows.append(row)
        print(*row, flush=True)
for level in levels:
    mine = [r for r in rows if r[0] == level and r[2]]
    if mine:
        print(f"{model} {level}: median {statistics.median(r[2] for r in mine):.0f} tokens written, {statistics.median(r[3] for r in mine):.0f} characters of reasoning, {statistics.median(r[4] for r in mine):.0f} s, {len(mine)} answers")
