"""Run and bind the complete rebuilt-artifact suite without overwriting evidence."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def record(path):
    data = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def main():
    destinations = [OUT / name for name in ("full-suite.out", "full-suite.xml",
                    "artifact-suite-invocation.json", "artifact-suite-result.json")]
    assert not any(path.exists() for path in destinations), "Preserve existing run evidence before a justified rerun."
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    artifacts = [record(ROOT / row["artifact"]) for row in inventory["candidates"]]
    for candidate, actual in zip(inventory["candidates"], artifacts):
        assert actual["bytes"] == candidate["preflight"]["bytes"] < 900000
        assert actual["sha256"] == candidate["preflight"]["sha256"]
        assert (ROOT / candidate["artifact"]).read_bytes() == (ROOT / candidate["source"]["path"]).read_bytes()
    tests = [record(path) for path in sorted((ROOT / "tests").glob("*.py"))]
    for test in tests:
        committed = subprocess.check_output(["git", "show", inventory["source_commit"] + ":" + test["path"]], cwd=ROOT)
        assert hashlib.sha256(committed).hexdigest() == test["sha256"], test["path"]
    argv = ["python3", "-m", "pytest", "-q", "tests", "--tb=short",
            "--junitxml=notes/six-candidate-r6-remediation/full-suite.xml", "-o", "junit_family=legacy"]
    policy = {"ORO_PARITY_ARTIFACTS": "1", "PYTHONDONTWRITEBYTECODE": "1",
              "PYTHONPATH": "/tmp/oro-private-test-deps"}
    invocation = {"started_at_utc": datetime.now(timezone.utc).isoformat(),
                  "source_commit": inventory["source_commit"], "argv": argv,
                  "environment": policy, "artifacts": artifacts, "test_inputs": tests,
                  "committed_test_tree": subprocess.check_output(["git", "rev-parse", inventory["source_commit"] + ":tests"], cwd=ROOT, text=True).strip(),
                  "scope": "Actual complete generated-artifact pytest invocation. All inference/tools are scripted offline test fixtures."}
    (OUT / "artifact-suite-invocation.json").write_text(json.dumps(invocation, indent=2) + "\n")
    print(json.dumps({"started": True, "artifacts": len(artifacts), "test_files": len(tests)}), flush=True)
    with (OUT / "full-suite.out").open("wb") as stream:
        code = subprocess.call(argv, cwd=ROOT, env={**os.environ, **policy}, stdout=stream, stderr=subprocess.STDOUT)
    result = {"exit_code": code, "stdout": record(OUT / "full-suite.out")}
    if (OUT / "full-suite.xml").exists():
        result["junit"] = record(OUT / "full-suite.xml")
        tree = ET.parse(OUT / "full-suite.xml").getroot()
        suites = tree.findall("testsuite") if tree.tag == "testsuites" else [tree]
        result["totals"] = {key: sum(int(suite.get(key, "0")) for suite in suites)
                            for key in ("tests", "failures", "errors", "skipped")}
    (OUT / "artifact-suite-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
