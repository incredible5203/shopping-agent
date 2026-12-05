"""Independent mixed native guard audit, with fresh state for every case."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys


def offline(*args, **kwargs):
    raise RuntimeError("Network connections are forbidden in this offline audit")


socket.socket.connect = socket.socket.connect_ex = socket.create_connection = offline
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import pytest
from test_mixed_r8_remediation import episode, PAIRS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    texts = [("Yes, " + modifier + ".", False) for modifier in
             ("green", "green/white", "écru", "24-inch", "X-17", "green & white", "metal-clad")]
    texts += [("No, green.", False), ("Yes, red.", True),
              ("Yes, great.", True), ("Yes, that's the one.", True)]
    paths = [ROOT / "implementations/mixed_adaptive" / filename for filename, _ in PAIRS]
    before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    rows = []
    for filename, name in PAIRS:
        for text, expected_buy in texts:
            error = None
            result = {}
            try:
                with pytest.MonkeyPatch.context() as patch:
                    result = episode(filename, name, text, patch, complete=True)
            except Exception as exc:
                error = repr(exc)
            rows.append({"source": "implementations/mixed_adaptive/" + filename,
                         "first": text, "expected_buy": expected_buy,
                         "purchases": result.get("bought"), "questions": result.get("questions"),
                         "calls": result.get("calls"), "error": error,
                         "passed": error is None and bool(result.get("bought")) == expected_buy})
    after = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    record = {"scope": "Scripted native choices in fresh synthetic worlds; not live model accuracy or score.",
              "before": before, "after": after, "inputs_stable": before == after, "rows": rows}
    with args.output.open("x") as handle:
        json.dump(record, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"cases": len(rows), "passed": sum(row["passed"] for row in rows),
                      "inputs_stable": before == after,
                      "failures": [{key: row[key] for key in ("source", "first", "expected_buy", "purchases", "error")} for row in rows if not row["passed"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
