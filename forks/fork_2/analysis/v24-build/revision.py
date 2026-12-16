"""Re-evaluate a live shelf after a same-ID detail correction without adding listings."""
import json
from pathlib import Path
import runpy
import sys

fx = runpy.run_path("forks/fork_2/checks/finish.py")
agent = fx["load"](str(Path(sys.argv[1]).resolve()))
need = "frame: rimless"


def row(facts):
    return fx["listing"]("p-a", "Glasses", 120, {"material": "metal", **facts})


first = {"frame type": "rimless"}
ep, _ = fx["episode"](*agent, [row(first)], [("glasses", "Glasses", 1, [need])])
for name, facts, expected in [
    ("initial evidence", first, True),
    ("same id with competing field", {**first, "frame sample": "thick"}, False),
    ("corrected record", first, True),
    ("changed value", {"frame type": "full rim"}, False),
    ("changed value corrected", first, True),
    ("explicit disagreement", {**first, "frame": "thick"}, False),
]:
    ep.absorb(row(facts))
    result = ep.need_holds("p-a", need, True)
    print(json.dumps(dict(case=name, actual=result, expected=expected)))
    assert result == expected and len(ep.full) == 1, name
