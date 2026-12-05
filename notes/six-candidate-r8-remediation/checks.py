"""Capture independent read-only delivery checks without historical overwrites."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys

from integration import ROOT, OUT, record, write_new


CHECKS = {
    "six-candidate-check": ["prepare_six_miners.py", "--check"],
    "review-history-check": ["review_history.py", "--check"],
    "structure-check": ["candidate_structure.py", "--output",
                        str((OUT / "structure.json").relative_to(ROOT))],
    "strategy-delivery-check": ["verify_strategy_delivery.py", "--output",
                                str((OUT / "strategy-delivery-validation.json").relative_to(ROOT))],
}


def run(name, arguments):
    argv = [sys.executable, *arguments]
    paths = {key: OUT / (name + suffix) for key, suffix in
             (("invocation", "-invocation.json"), ("result", "-result.json"),
              ("stdout", ".out"), ("stderr", ".err"))}
    assert not any(path.exists() for path in paths.values()), name
    write_new(paths["invocation"], {"argv": argv, "cwd": str(ROOT),
                                    "environment": {"PYTHONDONTWRITEBYTECODE": "1"}})
    with paths["stdout"].open("xb") as stdout, paths["stderr"].open("xb") as stderr:
        code = subprocess.call(argv, cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                               stdout=stdout, stderr=stderr)
    result = {"name": name, "exit_code": code,
              "invocation": record(paths["invocation"]),
              "stdout": record(paths["stdout"]), "stderr": record(paths["stderr"])}
    write_new(paths["result"], result)
    return result


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda pair: run(*pair), CHECKS.items()))
    write_new(OUT / "delivery-checks.json", {"valid": all(row["exit_code"] == 0 for row in results),
                                            "checks": results})
    print(json.dumps({row["name"]: row["exit_code"] for row in results}))
    assert all(row["exit_code"] == 0 for row in results)
