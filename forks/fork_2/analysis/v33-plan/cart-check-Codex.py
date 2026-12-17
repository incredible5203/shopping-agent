"""Replay both original stock panels. Keep errors and control digests for every arm."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
B = HERE.parent / "v32-build"
P = HERE.parent / "v32-plan"
C = runpy.run_path(str(HERE / "cart-Codex.py"))
S = runpy.run_path(str(B / "stock-Codex.py"))
R = runpy.run_path(str(P / "stock-stores-Codex.py"))
BUILT = json.loads((B / "stock-Codex.json").read_bytes())
PRIOR = json.loads((P / "stock-joint-Codex.json").read_bytes())


def digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def sources(args):
    control = C["source"]()
    codes = C["variants"](control)
    for path in map(Path, args):
        assert path.stem not in codes
        codes[path.stem] = path.read_text()
    if "co" in codes:
        assert C["trial"](codes["o"]) == codes["co"]
        codes["op"] = C["preference"](codes["o"])
        codes["cop"] = C["preference"](codes["co"])
        assert C["trial"](codes["op"]) == codes["cop"]
    return codes


def measure(actual, before):
    def where(predicate):
        return [k for k, row in actual.items() if predicate(before[k], row)]
    def public(row):
        return {k: v for k, v in row.items() if k not in ("states", "mandates", "buy_hold", "edit_hold")}
    return dict(cases=len(actual), sha256=digest(actual),
                clean=sum(not r["faults"] for r in actual.values()),
                clean_orders=sum(bool(r["paid"]) and not r["faults"] for r in actual.values()),
                charged=sum(r.get("amount", r.get("charge")) for r in actual.values()),
                faults=dict(Counter(f for r in actual.values() for f in r["faults"])),
                fixes=where(lambda a,b: a["faults"] and not b["faults"]),
                losses=where(lambda a,b: not a["faults"] and b["faults"]),
                new=where(lambda a,b: set(b["faults"]) - set(a["faults"])),
                changed_success=where(lambda a,b: not a["faults"] and public(a) != public(b)),
                changed_calls=where(lambda a,b: a.get("calls", a.get("actions")) != b.get("calls", b.get("actions"))),
                contacts=where(lambda a,b: a["contacts"] != b["contacts"]),
                more=where(lambda a,b: any(b.get(k, 0) > a.get(k, 0)
                    for k in ("cost", "amount", "charge", "attempts", "model_attempts", "steps"))
                    or len(b.get("actions", [])) > len(a.get("actions", []))))


def replay(agent, control):
    built = {}
    for case in BUILT["rows"]:
        product, name, route = [case[k] for k in ("product", "case", "route")]
        row = S["trial"](agent, product, route, **S["CASES"][name])
        if control:
            assert row == BUILT["records"][case["records"]["dtos"]], (product, name, route)
        built["/".join((product, name, route))] = row
    assert len(built) == 182
    output = {"build": built}
    for group, archive in PRIOR.items():
        rows = output[group] = {}
        for case in archive["rows"]:
            name, pick, route = [case[k] for k in ("case", "pick", "route")]
            if group == "fresh":
                row = R["inspect_order"](agent, name, pick, route, **R["CASES"][name])
            else:
                row = R["R"]["fresh"](agent, name, pick, route)
            row = json.loads(json.dumps(row))
            refs = case["outcomes"]
            if control:
                assert row == archive["records"][refs.get("dtos", refs["base"])], (group, name, pick, route)
            rows["/".join((name, pick, route))] = row
        assert len(rows) == (164 if group == "prior" else 172)
    return output


def main(args):
    results = {}
    with TemporaryDirectory() as work:
        for name, text in sources(args).items():
            path = Path(work) / (name + ".py")
            path.write_text(text)
            data = replay(S["F"]["load"](str(path)), name == "base")
            if name == "base":
                base = data
            stats = {k: measure(v, base[k]) for k, v in data.items()}
            results[name] = dict(pin=C["pin"](text), groups=stats)
            print(name, [(k,v["clean"], len(v["losses"]), len(v["new"]), len(v["changed_success"]))
                         for k, v in stats.items()], file=sys.stderr, flush=True)
    return results


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), indent=1))
