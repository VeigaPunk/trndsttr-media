"""What a take used, and how much of an OpenDesign Go plan that is.   python cost.py FILES.tar [--json OUT]

Reads the app's own log of every answer (tokens read, written and read from the cache) out of the files that host.sh
packs. The plan figures were published on open-design.ai/model-credits and router.open-design.ai on 2026-12-30.
A plan charges the value of the tokens at the list price, times the model's multiplier. That the value is the list
price is inferred: the published requests per week of both models only agree with each other at that price.
"""
import argparse
import json
import tarfile
from collections import defaultdict

LIST = {"input": 0.30, "cached": 0.006, "output": 1.20}  # US dollars per million tokens, the same for both models
MODELS = {"deepseek": 0.42, "kimi": 0.60}                # Coding Plan multiplier
GO = {"month": 60.0, "week": 15.0, "five_hours": 5.0}     # credits: $220, $55 and $18 of the 0.27x model, rounded
PRICE = 10.0                                             # dollars a month, after a first month at 8


def requests(path):
    """One row for each request of each project: which model, how many answers, how many tokens."""
    rows = []
    with tarfile.open(path) as tar:
        for member in tar:
            if member.isfile() and member.name.endswith("/chat.json"):
                row = None
                for turn in json.load(tar.extractfile(member))["turns"]:
                    if "modelName" not in turn and "usage" not in turn and "calls" not in turn:
                        if not turn.get("automatic"):
                            row = defaultdict(int, asked=turn["text"][:60], start=turn["time"])
                            rows.append(row)
                    elif row is not None:
                        used = turn.get("usage") or {}
                        row["model"] = turn.get("modelName") or row["model"]
                        row["answers"] += 1
                        row["uncounted"] += not used
                        row["end"] = turn["time"]
                        for key in ("input", "cached", "output"):
                            row[key] += used.get(key, 0)
    return rows


def value(row):
    fresh = row["input"] - min(row["cached"], row["input"])
    return (fresh * LIST["input"] + min(row["cached"], row["input"]) * LIST["cached"] + row["output"] * LIST["output"]) / 1e6


def report(rows):
    out, total = [], defaultdict(float)
    for row in rows:
        times = next(m for name, m in MODELS.items() if name in str(row["model"]).lower())
        dollars = value(row)
        made = {**row, "minutes": round((row["end"] - row["start"]) / 60000, 1), "list_usd": round(dollars, 4),
                "credits": round(dollars * times, 4), "week_pct": round(100 * dollars * times / GO["week"], 3)}
        out.append(made)
        for key in ("answers", "uncounted", "input", "cached", "output", "minutes", "list_usd", "credits"):
            total[key] += made[key]
    total = dict(total)
    for name, limit in GO.items():
        total[f"{name}_pct"] = round(100 * total["credits"] / limit, 2)
    total["runs_a_week"] = int(GO["week"] / total["credits"]) if total["credits"] else 0
    total["share_of_price_usd"] = round(PRICE * total["credits"] / GO["month"], 4)
    return {"requests": out, "total": total}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files")
    parser.add_argument("--json")
    args = parser.parse_args()
    text = json.dumps(report(requests(args.files)), indent=1, ensure_ascii=False)
    if args.json:
        open(args.json, "w", encoding="utf-8").write(text + "\n")
    print(text)
