"""Run each committed-input build once and retain actual checkpoint evidence."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

from integration import ROOT, OUT, git, record, write_new


def main(stage):
    assert git("branch", "--show-current").decode().strip() == "master"
    checkpoint = git("rev-parse", "HEAD").decode().strip()
    frozen = json.loads((OUT / "source-freeze.json").read_bytes())
    for row in frozen["sources"] + frozen["new_tests"]:
        assert record(ROOT / row["path"]) == row
        assert git("show", checkpoint + ":" + row["path"]) == (ROOT / row["path"]).read_bytes(), row["path"]
    names = [stage + "-build" + suffix for suffix in (".out", ".err", "-invocation.json", "-result.json")]
    assert not any((OUT / name).exists() for name in names)
    argv = [sys.executable, "prepare_miners.py"] if stage == "primary" else [
        sys.executable, "prepare_six_miners.py", "--source-commit", checkpoint]
    write_new(OUT / names[2], {"stage": stage, "argv": argv, "checkpoint": checkpoint,
                              "frozen_sources": frozen["sources"], "new_tests": frozen["new_tests"]})
    with (OUT / names[0]).open("wb") as stdout, (OUT / names[1]).open("wb") as stderr:
        code = subprocess.call(argv, cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, stdout=stdout, stderr=stderr)
    result = {"exit_code": code, "stdout": record(OUT / names[0]), "stderr": record(OUT / names[1])}
    write_new(OUT / names[3], result)
    assert code == 0, (stage, result)
    if stage == "six":
        primary = json.loads((OUT / "primary-build-invocation.json").read_bytes())
        previous = json.loads((OUT / "primary-build-result.json").read_bytes())
        assert previous["exit_code"] == 0
        inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
        assert inventory["source_commit"] == checkpoint
        write_new(OUT / "build-checkpoints.json", {"source_checkpoint": primary["checkpoint"],
                    "committed_build_inputs": checkpoint,
                    "primary_build": record(OUT / "primary-build-invocation.json"),
                    "six_build": record(OUT / names[2])})
    print(json.dumps({"stage": stage, "checkpoint": checkpoint, "exit_code": code}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("primary", "six"))
    main(parser.parse_args().stage)
