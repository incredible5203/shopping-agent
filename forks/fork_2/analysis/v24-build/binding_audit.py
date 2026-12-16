"""Probe strict property evidence on controlled listings using only the public decisions."""
import json
import runpy
import sys

fixture = runpy.run_path("forks/fork_2/checks/finish.py")

# Holding a requested value under a different subject cannot settle the request.
cases = [
    ("direct", "finish: matte", {"finish": "matte"}, True),
    ("same spelling normalized", "surface finish: matte", {"surface_finish": "matte"}, True),
    ("clear extension", "frame: rimless", {"frame type": "rimless", "lens": "clear"}, True),
    ("compound option", "dietary: halal", {"dietary_needs": "halal, organic"}, True),
    ("wrong component", "color: rust", {"strap color": "rust"}, False),
    ("missing component", "strap color: rust", {"color": "rust"}, False),
    ("other property", "frame: rimless", {"lens": "rimless"}, False),
    ("explicit disagreement", "finish: matte", {"finish": "gloss", "finish type": "matte"}, False),
    ("part of item", "size: large", {"size of case": "large", "size of item": "small"}, False),
    ("not the item", "color: red", {"color of wrapping": "red", "color of item": "blue"}, False),
    ("example only", "finish: satin", {"finish sample": "satin", "finish applied": "matte"}, False),
    ("another version", "model: raven", {"model shown": "raven", "model shipped": "sparrow"}, False),
]

def audit(source):
    agent, client = fixture["load"](source)
    passed = 0
    for case, need, facts, expected in cases:
        row = fixture["listing"]("p-a", "Things", 30, {"origin": "local", **facts})
        ep, _ = fixture["episode"](agent, client, [row], [("thing", "Things", 1, [need])])
        assert set(facts) <= set(ep.fact_keys("p-a")), case
        actual = ep.need_holds("p-a", need, True)
        passed += actual == expected
        print(json.dumps(dict(case=case, need=need, facts=facts, expected=expected, actual=actual)))
    print(json.dumps(dict(cases=len(cases), passed=passed)))
    return passed == len(cases)


if __name__ == "__main__":
    sys.exit(0 if audit(sys.argv[1]) else 1)
