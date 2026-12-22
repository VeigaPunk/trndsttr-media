"""The improvement gate itself: the bar only rises."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("improve", ROOT / "scripts" / "improve.py")
improve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(improve)

BASE = {"tests_failed": 0, "tests_collected": 10, "commands": 5}


@pytest.mark.parametrize("change, verdict", [
    ({}, "equal"),
    ({"tests_collected": 11}, "improved"),
    ({"tests_failed": 1}, "regressed"),
    ({"tests_collected": 99, "commands": 4}, "regressed"),
    ({"broken_doc_links": 3}, "improved"),
])
def test_verdict(change, verdict):
    assert improve.compare(BASE, {**BASE, **change})["verdict"] == verdict


def test_dropping_an_axis_is_a_regression():
    result = improve.compare(BASE, {key: value for key, value in BASE.items() if key != "commands"})
    assert result == {"verdict": "regressed", "better": [], "worse": ["commands"]}


def test_accept_refuses_and_then_raises_the_bar(tmp_path, monkeypatch, capsys):
    scores = {"axes": dict(BASE), "findings": {}}
    monkeypatch.setattr(improve, "BASELINE", tmp_path / "baseline.json")
    monkeypatch.setattr(improve, "HISTORY", tmp_path / "history.jsonl")
    monkeypatch.setattr(improve, "measure", lambda: scores)
    assert improve.main(["accept", "--note", "first"]) == 0
    assert improve.main(["accept"]) == 1  # nothing improved since
    scores["axes"]["tests_collected"] = 12
    assert improve.main(["accept"]) == 0 and improve.main(["gate"]) == 0
    scores["axes"]["tests_collected"] = 11
    assert improve.main(["gate"]) == 1
    capsys.readouterr()
    history = [json.loads(line) for line in (tmp_path / "history.jsonl").read_text().splitlines()]
    assert [entry["axes"]["tests_collected"] for entry in history] == [10, 12]


def test_committed_baseline_covers_every_axis():
    assert json.loads(improve.BASELINE.read_text())["axes"].keys() == improve.AXES.keys()
