"""Compare mandatory event proof with the original optional-read witness."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import test_mixed_specialization_policy as fixture


def main():
    output = HERE / sys.argv[1]
    assert output.resolve().is_relative_to(HERE) and not output.exists()
    os.environ["ORO_PARITY_ARTIFACTS"] = "0"
    for key in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    initial = json.loads((HERE / "before.json").read_text())["starting_commit"]
    with tempfile.TemporaryDirectory(prefix="oro-r14-native-ruling-") as temporary:
        folder = Path(temporary)
        current = ROOT / "implementations/mixed_adaptive/alternate.py"
        before = hashlib.sha256(current.read_bytes()).hexdigest()
        modules = {"current": fixture.load(current, "r14_ruling_current")}
        witnesses = {}
        for label, revision in (("reviewed", initial), ("common", fixture.COMMON)):
            data = subprocess.check_output(["git", "show", revision + ":implementations/mixed_adaptive/alternate.py"], cwd=ROOT)
            path = folder / label / "alternate.py"
            path.parent.mkdir()
            path.write_bytes(data)
            modules[label] = fixture.load(path, "r14_ruling_" + label)
            witnesses[label] = {"commit": revision, "sha256": hashlib.sha256(data).hexdigest()}
        rows = []
        for order in (0, 1):
            for mode in ("baseline", "cart_stockout", "after_approval", "purchase_rejection", "price_increase"):
                for label, module in modules.items():
                    with pytest.MonkeyPatch.context() as monkeypatch:
                        world, events = fixture.menu_episode(module, monkeypatch, order=order, mode=mode)
                    rows.append({"implementation": label, "identity": module.IMPLEMENTATION_ID,
                                 "order": order, "mode": mode, "finished": world.finished,
                                 "bought": world.bought, "calls": world.calls,
                                 "requests": len(world.requests),
                                 "native_decisions": [row["decision"] for row in events if row.get("event") == "transaction" and row.get("decision", {}).get("owner") == "runtime_progress"]})
        after = hashlib.sha256(current.read_bytes()).hexdigest()
        record = {"source_sha256": before, "source_stable": before == after,
                  "original_fixture_git_object": initial + ":tests/test_mixed_specialization_policy.py",
                  "fixture_sha256": hashlib.sha256((ROOT / "tests/test_mixed_specialization_policy.py").read_bytes()).hexdigest(),
                  "controls": witnesses, "rows": rows,
                  "scope": "Visible native menu fixture; mandatory proof and optional saving distinguished, not an official score."}
        with output.open("x") as handle:
            handle.write(json.dumps(record, indent=2) + "\n")
        print(json.dumps({"source_stable": record["source_stable"], "rows": len(rows),
                          "outcomes": [{k: row[k] for k in ("implementation", "order", "mode", "finished", "bought")} | {"calls": len(row["calls"])} for row in rows]}))


if __name__ == "__main__":
    main()
