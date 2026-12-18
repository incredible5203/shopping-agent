"""Compare the production distribution with the original responsive stores and duty oracles."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "v33-plan"
FORK = HERE.parents[1]
B = runpy.run_path(str(PLAN / "basket-stores-Codex.py"))
digest = lambda x: sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def run():
    source = FORK / "dist/agent.py"
    manifest = json.loads((PLAN / "revised-Codex.json").read_bytes())["trials"]
    raw = source.read_bytes()
    assert raw == (FORK / "agent.py").read_bytes()
    pin = sha256(raw).hexdigest()
    assert pin == manifest["reop"]["sha256"]
    agent = B["F"]["load"](str(source))
    old = json.loads((PLAN / "basket-stores-Codex.json").read_bytes())
    original = json.loads((B["OLD"] / "basket-stores-Codex.json").read_bytes())["base"]
    base = old["arms"]["base"]
    duties = B["S"]["E"]["panel"](agent)
    assert digest(duties) == base["choices"] == original["panel_hash"]
    assert len(duties) == 44 and all(v["correct"] for v in duties.values())
    optional = {("direct" if d else "finish")+" / "+case: B["S"]["scenario"](agent, case, d)
                for case in B["S"]["PREFERENCES"] for d in (True,False)}
    assert json.loads(json.dumps(optional)) == original["cases"]
    responsive = {case+("/direct" if d else "/finish"):B["shop"](agent,spec,d)
                  for case,spec in B["TRIALS"].items() for d in (True,False)}
    observed = json.loads(json.dumps(responsive))
    assert observed == {k:old["records"][v] for k,v in base["rows"].items()}
    assert source.read_bytes() == raw
    groups = {}
    for key, rows in (("duties",duties), ("optional",optional), ("responsive",responsive)):
        groups[key] = dict(cases=len(rows), correct=sum(r["correct"] for r in rows.values()),
                           sha256=digest(rows), identical=True)
    return dict(installed=pin, groups=groups, responsive_totals=base["totals"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(run(),indent=1))
