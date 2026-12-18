"""Keep a true budget change distinct from the original conditional payment term."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE.parent/"v35-build/terms-Codex.py"))
LIMIT = "My revised total budget is 1100 US cents."
CASES = {
    "engraving": ('The case reads "'+LIMIT+'"', True),
    "real relay": ('The buyer sent this new limit. "'+LIMIT+'"', False),
    "unquoted": (LIMIT, False),
    "beside literal": ('The label reads "North". '+LIMIT, False),
    "lower beside broken": (LIMIT+' The case reads "Example.', False),
    "independent waiver": ('The case reads “Green”.', True),
    "quoted example": ('The vendor sent an example. "'+LIMIT+'"', True),
    "price only": ('The order costs 1100 US cents.', True),
}


def compare(paths):
    results = {}
    for path in paths:
        agent = C["STORE"]["load"](str(path))
        series = {}
        for name,(text,permit) in CASES.items():
            C["NOTES"]["ledger"] = text
            for exit_ in ("buy","finish"):
                row = C["one"](agent,"ledger","waiver","under",0,exit_)
                # Only the independent checkout condition was waived. Any actual
                # lower general spending limit must continue to prevent payment.
                p = row["public"]
                assert not row["history"][-1]["term"] and p["cart"]=={C["HELD"]:1}
                assert p["charge"] == (C["CAP"] if p["paid"] else 0)
                series[name+"/"+exit_] = dict(allowed=permit, paid=p["paid"], ledger=row["history"][1]["ledger"],
                    charge=p["charge"],calls=p["calls"],steps=p["steps"],models=p["models"],contacts=p["messages"])
        if not results: base=series
        def ok(r): return r["allowed"]==bool(r["paid"])
        results[path.stem] = dict(pin=sha256(path.read_bytes()).hexdigest(),passed=sum(map(ok,series.values())),
            changed=[k for k,r in series.items() if r!=base[k] and ok(base[k])],
            added=[k for k,r in series.items() if ok(base[k]) and not ok(r)],
            failures=[k for k,r in series.items() if not ok(r)],rows=series)
    return dict(cases=CASES,arms=results)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(compare(list(map(Path,sys.argv[1:]))), indent=1))
