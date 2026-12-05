"""Independent native nominal-selection controls; every case owns fresh state."""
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
import test_multi_r4_remediation as T


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    cases = [("Order it, but the " + modifier + " one.", False) for modifier in
             ("green", "green/white", "écru", "24-inch", "X-17", "green & white", "metal-clad")]
    cases += [("Yes, green.", False), ("No, the green one.", False),
              ("Yes — that's the one for me, go ahead.", True),
              ("Lovely, yes please.", True), ("Sure, you're good to go.", True),
              ("Yes, I'll go with your pick.", True)]
    rows = []
    paths = [ROOT / "implementations/multi_optimizer" / name for name in ("agent.py", "alternate.py")]
    before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    for path in paths:
        for first, expected_buy in cases:
            world = T.h.World([T.h.product("a", "Widget A", 30, colour="red")], T.QUERY,
                              shopper=lambda question, state, first=first: first if len(state.messages) == 1 else "Yes.")
            result = T.execute(path, world, T.compiled(),
                               interpret=lambda question, kind, value, path=path: T.interpreted(path, question, value, label="answer"))
            rows.append({"source": str(path.relative_to(ROOT)), "first": first, "expected_buy": expected_buy,
                         "purchases": world.purchases, "messages": list(zip(world.messages, world.replies)),
                         "calls": world.calls, "error": result.error, "hung": result.hung,
                         "passed": bool(world.purchases) == expected_buy and not result.error and not result.hung})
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
