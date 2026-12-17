"""Run the v24 independent suites against explicit v25 inputs, without changing their expectations."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

F = Path("forks/fork_2").resolve()
K, J = (F / "analysis" / name for name in ("v24-freeze", "v24-plan"))
BASE = F / "agent_v24.py"
OLD = "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
PIN = "21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def staged(test, path, scratch):
    # Repoint runners that pin the v24 development snapshot. The test data and assertions stay intact.
    title = test + ".py"
    original = (K / title).read_text()
    if test == "independent":
        assert original.count(PIN) == 1
        original = original.replace(PIN, digest(path)).replace("here = Path(__file__).parent", f"here = Path({str(K)!r})")
    assert original.count(OLD) == 1
    runner = scratch / title
    runner.write_text(original.replace(OLD, PIN))
    args = [path, BASE] if test == "resources" else [BASE, path]
    out = subprocess.check_output([sys.executable, "-IB", runner, *args])
    if test == "pages":
        return list(map(json.loads, out.splitlines()))
    return json.loads(out)


def secondary(path, scratch):
    questions = (J / "questions.py").read_text()
    assert questions.count(OLD) == 2 and questions.count("source=F/'agent.py'") == 1
    (scratch / "questions.py").write_text(questions.replace(OLD, digest(path)).replace(
        "source=F/'agent.py'", f"source=Path({str(path)!r})"))
    test = scratch / "secondary.py"
    test.write_bytes((J / test.name).read_bytes())
    rows = list(map(json.loads, subprocess.check_output([sys.executable, "-IB", test]).splitlines()))
    assert len(rows) == 9 and sum(r["correct"] for r in rows if r["arm"] == 3) == 3
    return rows


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    pin = digest(path)
    assert digest(BASE) == PIN and path.stat().st_size < 900000
    with tempfile.TemporaryDirectory() as work:
        scratch = Path(work)
        result = {test: staged(test, path, scratch) for test in ("independent", "pages", "resources")}
        assert result["independent"]["frozen"] == pin and result["independent"]["control"] == PIN
        assert result["pages"][1]["source"] == result["resources"]["candidate"] == pin
        result["secondary"] = secondary(path, scratch)
        assert result["secondary"] == secondary(BASE, scratch)
    model = runpy.run_path(str(J / "recovery_frontier.py"))
    def cases(source):
        return {tuple(row[k] for k in ("event", "control", "consent", "left")): row
                for row in model["run"](source, "base")}
    reference, actual = cases(BASE), cases(path)
    assert len(actual) == 672 and reference == actual
    result["recovery"] = model["summary"](actual, reference)
    assert not result["recovery"]["invalid_or_unfinished"]
    assert pin == digest(path) and digest(BASE) == PIN
    print(json.dumps(result, indent=2))
