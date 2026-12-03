"""End-to-end tests for the P&ID -> JSON-LD -> Lean pipeline (stdlib + pytest)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def run(script, *args, check=True):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        capture_output=True, text=True, check=check,
    )


def test_valid_example_builds_graph(tmp_path):
    out = tmp_path / "pid.jsonld"
    run("pid_to_jsonld.py", ROOT / "examples/simple-loop/pid.csv", "-o", out)
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert "@context" in doc
    assert doc["meta"]["nodes"] == 4
    assert doc["meta"]["edges"] == 4


def test_valid_example_passes_validation(tmp_path):
    out = tmp_path / "pid.jsonld"
    run("pid_to_jsonld.py", ROOT / "examples/simple-loop/pid.csv", "-o", out)
    res = run("validate_pid.py", out)
    assert "OK" in res.stdout


def test_broken_example_fails_validation(tmp_path):
    out = tmp_path / "broken.jsonld"
    run("pid_to_jsonld.py", ROOT / "examples/broken/pid.csv", "-o", out)
    res = run("validate_pid.py", out, check=False)
    assert res.returncode == 1
    assert "self-loop" in res.stdout
    assert "dangling" in res.stdout


def test_gen_lean_emits_counts(tmp_path):
    out = tmp_path / "pid.jsonld"
    lean = tmp_path / "PidData.lean"
    run("pid_to_jsonld.py", ROOT / "examples/simple-loop/pid.csv", "-o", out)
    run("gen_lean.py", out, "-o", lean)
    text = lean.read_text(encoding="utf-8")
    assert "import PidInvariants" in text
    assert "nodes: 4, edges: 4" in text
    assert "example : check diagram = true := by decide" in text


def test_bad_csv_reports_error(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("tag,kind,src,dst\nX-1,unknown,,\n", encoding="utf-8")
    res = run("pid_to_jsonld.py", bad, "-o", tmp_path / "x.jsonld", check=False)
    assert res.returncode == 2
    assert "unknown kind" in res.stderr
