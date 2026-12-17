"""Recheck the original one- and two-owner stores using their original oracles."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / "choice-Codex.py"))
P, B = HERE.parent / "v32-plan", HERE.parent / "v32-build"
L = runpy.run_path(str(P / "offer-store-Codex.py"))
K = runpy.run_path(str(B / "offer-Codex.py"))


def read(path):
    return json.loads(path.read_bytes())


def original():
    lamp = read(P / "offer-store-Codex.json")
    kettle = read(B / "offer-Codex.json")
    oracle = {}
    for family, report in (("lamp", lamp), ("revision", lamp), ("kettle", kettle)):
        keys = report["revision"]["dtos"] if family == "revision" else report["arms"]["dtos"]["rows"]
        oracle[family] = {k: report["legend"][v] for k, v in keys.items()}
    return oracle


def exercise(agent):
    result = {"lamp": {}, "revision": {}, "kettle": {}}
    lamp = L["scripts"]()
    for (name, spec), route, spare in product(lamp.items(), L["ROUTES"], (0, 1)):
        result["lamp"][f"{name}/{route}/{spare}"] = L["branch"](agent, spec, route, spare)
    for name, route, offset in product(("replaced term", "new tighter term"), L["ROUTES"], (-1, 0, 1)):
        spec = deepcopy(lamp[name])
        due = spec["maximum"] + offset
        spec.update(fee=due - 1455, oldfee=44)
        result["revision"][f"{name}/{route}/{due}"] = L["branch"](agent, spec, route, 0)
    for (name, case), route in product(K["inputs"]().items(), L["ROUTES"]):
        result["kettle"][f"{name}/{route}"] = K["exercise"](agent, case, route)
    return json.loads(json.dumps(result))


def score(family, baseline, rows):
    assert baseline.keys() == rows.keys()
    def metrics(x):
        if family == "kettle":
            p = x["public"]
            return not x["failed"], x["unsafe"], x["choices"], p, p["messages"], p["steps"], p["charged"]
        return (x["correct"], bool(not x["authorized"] and x["charged"]), x["choice"], L["public"](x),
                x["contacts"], x["steps"], x["charged"])
    def where(test):
        return [k for k in rows if test(metrics(baseline[k]), metrics(rows[k]))]
    return dict(cases=len(rows), passed=sum(metrics(x)[0] for x in rows.values()),
                gains=where(lambda a,b: not a[0] and b[0]), losses=where(lambda a,b: a[0] and not b[0]),
                unsafe=where(lambda a,b: b[1]), new_unsafe=where(lambda a,b: b[1] and not a[1]),
                changed_owner=where(lambda a,b: a[2] != b[2]), changed_wins=where(lambda a,b: a[0] and a[3] != b[3]),
                contact_changes=where(lambda a,b: a[4] != b[4]), more=where(lambda a,b: a[5] < b[5] or a[6] < b[6]),
                digest=sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
                differences={k:v for k,v in rows.items() if v != baseline[k]})


def variants(paths):
    base = T["source"]()
    c = runpy.run_path(str(HERE / "cart-Codex.py"))["trial"](base)
    v = dict(base=base, c=c, o=T["trial"](base), co=T["trial"](c))
    pins = read(HERE / "sources-Codex.json")["trials"]
    for arm, text in v.items():
        assert pins[arm]["sha256"] == sha256(text.encode()).hexdigest()
    v.update(broad=T["broad"](base), sticky=L["T"]["sticky"](T["trial"](base)))
    for path in paths:
        assert path.stem not in v
        v[path.stem] = path.read_text()
    return v


def main(paths):
    baseline, reports = original(), {}
    with TemporaryDirectory() as work:
        for name, text in variants(paths).items():
            path = Path(work) / (name + ".py")
            path.write_text(text)
            agent = K["F"]["load"](str(path))
            rows = exercise(agent)
            if name == "base":
                assert rows == baseline
            groups = {k:score(k, baseline[k], rows[k]) for k in rows}
            reports[name] = dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=len(path.read_bytes()), groups=groups)
            if name not in ("broad", "sticky"):
                for g in groups.values():
                    assert not any(g[k] for k in ("losses","new_unsafe","changed_owner","changed_wins","contact_changes","more")), (name, g)
    assert [reports["base"]["groups"][k]["passed"] for k in baseline] == [184, 8, 40]
    assert [reports["o"]["groups"][k]["passed"] for k in baseline] == [188, 8, 42]
    assert reports["o"]["groups"] == reports["co"]["groups"]
    assert reports["base"]["groups"] == reports["c"]["groups"]
    assert len(reports["sticky"]["groups"]["kettle"]["losses"]) == 8
    return reports


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(list(map(Path,sys.argv[1:]))), indent=1))
