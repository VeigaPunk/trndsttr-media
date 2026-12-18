# Run inside the omp eval kernel (Python): %load work/dawn/v4/shots/run_queue.py
# Fires work/dawn/v4/shots/queue-v4.json through opdomp_video, <=3 in flight.
# Stop gate: the first HTTP 402 / quota_exceeded halts the whole wave; nothing is retried.
# Skips any shot whose out file already exists. Appends every event to ledger.jsonl.
import asyncio, json, pathlib, time

QUEUE = pathlib.Path("work/dawn/v4/shots/queue-v4.json")
LEDGER = pathlib.Path("work/dawn/v4/shots/ledger.jsonl")
ONLY = globals().get("ONLY")          # optional list of shot ids to run
MAX_IN_FLIGHT = 3
_stop = {"flag": False, "why": ""}

def _log(ev):
    ev["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with LEDGER.open("a") as f:
        f.write(json.dumps(ev) + "\n")

async def _one(q, sem):
    out = f"work/dawn/v4/shots/{q['id']}-seedance26-4k.mp4"
    if pathlib.Path(out).exists():
        return (q["id"], "exists")
    async with sem:
        if _stop["flag"]:
            return (q["id"], "skipped: " + _stop["why"])
        args = {k: v for k, v in q.items() if k not in ("id", "fallback")}
        args.update(out=out, i="Generating " + q["id"])
        _log({"event": "submitted", "id": q["id"], "model": q["model"], "seconds": q["durationSeconds"], "out": out})
        try:
            r = await tool.opdomp_video(args)
            _log({"event": "accepted", "id": q["id"], "receipt": str(r)[:600]})
            return (q["id"], "accepted")
        except Exception as e:
            msg = str(e)
            _log({"event": "failed", "id": q["id"], "error": msg[:400]})
            if "402" in msg or "quota_exceeded" in msg or "insufficient_balance" in msg:
                _stop.update(flag=True, why="402 insufficient_balance")
            return (q["id"], "failed: " + msg[:160])

async def run_queue():
    Q = json.loads(QUEUE.read_text())
    if ONLY:
        Q = [q for q in Q if q["id"] in ONLY]
    sem = asyncio.Semaphore(MAX_IN_FLIGHT)
    # Probe with the first pending shot alone, so a 402 costs one refused submit, not three.
    first = await _one(Q[0], sem) if Q else None
    rest = await asyncio.gather(*[_one(q, sem) for q in Q[1:]])
    res = ([first] if first else []) + list(rest)
    for r in res:
        print(r)
    return res

await run_queue()
