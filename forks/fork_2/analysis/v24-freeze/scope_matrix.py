"""Use the v24 planning fixture and its oracle without switching out the allocator."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

fixture = Path("forks/fork_2/analysis/v24-plan/scope.py")
definitions = fixture.read_text().split("stats, breakdown, samples, signs = ", 1)[0]
env = {}
exec(compile(definitions, str(fixture), "exec"), env)
play = env["play"]
report = {}
for encoding in ("aggregate", "split"):
    counts, holds = Counter(), Counter()
    for demand in env["demands"]:
        baskets = product(*[[(1,)] if d == "one" else [(2,), (1, 1)] for d in demand])
        for arrangement, family, route, reverse in product(baskets, env["families"], ("forced", "direct"), (False, True)):
            args = family, demand, arrangement, encoding, route, reverse
            row = play(*args)
            counts[("order" if row["should_buy"] else "block") if row["correct"] else
                   ("wrong" if row["charged"] else "miss")] += 1
            if row["should_buy"]:
                for veto in ("stock", "over_cap", "approval"):
                    result = play(*args, veto)
                    holds[veto if result["correct"] else "failed"] += 1
    report[encoding] = dict(counts=counts, vetoes=holds)
assert sha256(Path(sys.argv[1]).read_bytes()).hexdigest() == env["pin"]
print(json.dumps(dict(source=env["pin"], results=report), indent=2))
if "--check" in sys.argv:
    for arm in report.values():
        assert arm["counts"] == {"order": 128, "block": 112}
        assert arm["vetoes"] == {"stock": 128, "over_cap": 128, "approval": 128}
