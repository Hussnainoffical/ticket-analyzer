import csv
import functools
import os
import subprocess
import sys
from pathlib import Path

import main
from analyzer.llm import LLM

ROOT = Path(__file__).parent.parent


def run(*args, **env):
    clean_env = {k: v for k, v in os.environ.items() if not k.startswith("LLM_")}
    return subprocess.run([sys.executable, "main.py", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                          env={**clean_env, "LLM_API_KEY": "", **env})


def test_sample_file_end_to_end(tmp_path):
    result = run("data/sample_tickets.csv", "--out", tmp_path)
    assert result.returncode == 0, result.stderr
    assert "Bug Report" in result.stdout and (tmp_path / "tickets.db").exists()
    with open(tmp_path / "results.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    fields = ("status", "category", "priority", "sentiment")
    assert [tuple(r[f] for f in fields) for r in rows[:3]] == [
        ("Processed", "Bug Report", "Urgent", "Negative"),
        ("Processed", "Feature Request", "Medium", "Positive"),
        ("Ignored", "", "", ""),
    ]


def test_mistakes_get_one_clear_line_not_a_traceback(tmp_path):
    for name, content in (("missing.csv", None), ("bad.json", "{"), ("no_column.csv", "a,b\n1,2\n")):
        if content:
            (tmp_path / name).write_text(content)
        result = run(tmp_path / name, "--out", tmp_path)
        assert result.returncode == 1 and result.stderr.startswith("Error:") and "Traceback" not in result.stderr


def test_unreachable_llm_falls_back_to_local(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(main, "LLM", functools.partial(LLM, retries=0))
    monkeypatch.setenv("LLM_API_KEY", "x")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:9/v1")
    main.main([str(ROOT / "data" / "sample_tickets.csv"), "--out", str(tmp_path)])
    assert "local model" in capsys.readouterr().out
    assert (tmp_path / "results.csv").exists()
