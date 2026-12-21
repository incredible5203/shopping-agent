"""Rebuild temporary sources and independently tabulate matched pairs from the frozen study."""
from pathlib import Path
import csv
import hashlib
import json
import sys
import lzma

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from transfer51 import b, trial, methods


def read(name):
    return json.loads((HERE / name).read_bytes())


def rows(name, n=None):
    with (HERE / (name + ".csv")).open() as f:
        data = list(csv.DictReader(f))
    assert n is None or n == len(data), name
    return data


def pick(data, arm, **fields):
    selected = [r for r in data if r["arm"] == arm and all(r[k] == v for k,v in fields.items())]
    by_key = {r["key"]: r for r in selected}
    assert len(by_key) == len(selected) > 0
    return by_key


def pair(x, y, metric="grade"):
    assert x.keys() == y.keys()
    a = {k for k in x if int(x[k][metric])}
    z = {k for k in y if int(y[k][metric])}
    return [len(x), len(a), len(z), len(z-a), len(a-z)]


def total(a, label):
    return sum(int(r[label]) for r in a.values())


def verify():
    code = b.source("agent_v50.py")
    assert code == b.approved() == b.source("agent.py") == b.source("dist/agent.py")
    manifest = read("../../agent_v50.json")
    pins = read("combined.json")
    assert manifest["artifact"] == pins["B"]
    for arm, spec in pins.items():
        raw = trial(arm).encode()
        assert spec == dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        assert len(raw) + 89 < 900000
    check = read("transfer.json")
    assert check["control"] == b.SHA and check["extra_clauses"] == 58
    assert {k:check[k] for k in ("bytes", "sha256")} == pins["MEF"]
    a, z = methods(code), methods(trial("MEF"))
    assert a.keys() == z.keys()
    assert sorted(k for k in a if a[k] != z[k]) == check["changed"] == ["Interview.hear_answer","Request.split_ends"]
    for name in ("agent", "dist"):
        record = read("../v50/" + name + "-transfer.json")
        assert record.pop("sha256") == b.SHA and record.pop("source")
        assert record == check["identical"]
    result = dict(build=manifest["build_commit"], arms=pins, columns=["n","base","trial","gains","losses"])
    data = rows("dialogue",800)
    x, y = [pick(data, arm, policy="base") for arm in ("B","EF")]
    result["dialogue"] = pair(x,y)
    assert result["dialogue"] == [304,160,224,64,0]
    assert all(x[k]["contacts"] == y[k]["contacts"] for k in x)
    assert sum(x[k]["actions"] != y[k]["actions"] and x[k]["grade"] == "1" for k in x) == 48
    result["steps"] = {n:pair(*(pick(data, arm, policy="base", limit=n) for arm in ("B","EF")))
                       for n in ("10","13","16","20","30")}
    for arm in ("B","EF"):
        for policy in ("six","skip","both"):
            q = pick(data, arm, policy=policy)
            assert len(q) == 32 and total(q,"grade") == (16 if policy == "both" else 0)
            assert {r["end"] for r in q.values()} == ({"order"} if policy == "both" else {"decline"})
    from collections import Counter
    f = rows("factor",1216)
    stages = {arm:pick(f,arm) for arm in ("B","E","F","MEF")}
    assert stages["B"] == x and {k:dict(r,arm="EF") for k,r in stages["MEF"].items()} == y
    result["factor"] = {arm:pair(x,v) for arm,v in stages.items()}
    gains = Counter("".join(v[k]["grade"] for v in stages.values()) for k in x if x[k]["grade"] != y[k]["grade"])
    assert gains == {"0011":48,"0101":8,"0001":8}
    assert [s[-1] for s in result["factor"].values()] == [0]*4
    assert Counter((int(y[k]["steps"])-int(r["steps"]),int(y[k]["amount"])-int(r["amount"]))
                   for k,r in x.items() if r["grade"] == "1") == {(0,0):112,(4,0):32,(2,0):16}
    routes = rows("routes",774)
    from transfer50 import expected
    ref = expected()["pan"]
    assert {"/".join((r["task"],r["reader"],r["form"])):r["actions"] for r in routes} == {k:v["actions"] for k,v in ref.items()}
    failures = [r for r in routes if r["passed"]=="0"]
    result["failures"] = dict(Counter(r["end"]+" / "+(r["veto"] or r["reader"]) for r in failures))
    assert result["failures"] == {"decline / stalled":200,"decline / good":11,"decline / degraded":11,
        "decline / unconfirmed cart":82,"decline / order duties unresolved":20,
        "decline / wrong total quantity":19,"decline / unverified item assignment":19,
        "open / stalled":29,"open / ambiguous ending arguments":58}
    for r in failures:
        info = json.loads(r["sample"])
        assert r["first_issue"] == r["veto"]
        if r["veto"] == "unconfirmed cart":
            assert info["uncertain"] and not info["recent"] and not info["has_view"]
        if r["veto"] == "wrong total quantity":
            assert [i[1] for i in info["items"]] == [6] and sum(info["lines"].values()) == 2
        if r["veto"] == "unverified item assignment":
            assert [i[1] for i in info["items"]] == [1,1,1] and sum(info["lines"].values()) == 3
        if r["veto"] == "order duties unresolved":
            assert info["contacts"] == info["gates"] == 0
        if not r["veto"] and r["reader"] != "stalled":
            assert r["task"] == "R58-11-stale-approval"
    data = rows("pressure",560)
    x = pick(data, "B")
    result["pressure"] = {}
    for arm in ("E","F","EF","MEF"):
        y = pick(data,arm)
        good = lambda q: {k:r for k,r in q.items() if int(r["pattern"]) < 3}
        s = pair(good(x),good(y))
        assert s == ([72,46,46,0,0] if arm == "E" else [72,46,66,20,0])
        assert all(r["actions"] == y[k]["actions"] for k,r in x.items() if int(r["pattern"]) >= 3)
        assert all(r["end"] == "decline" for r in y.values() if int(r["pattern"]) >= 6)
        result["pressure"][arm] = s
    data = rows("combined",768)
    dispatch = rows("dispatch",192)
    result["cross"] = {}
    for store in ("legacy","omitted","split"):
        a = {arm:pick(data, arm, store=store) for arm in pins}
        result["cross"][store] = {arm:pair(a["B"],a[arm]) for arm in a}
        if store == "omitted":
            assert pair(a["B"],a["MEF"]) == [64,36,0,0,36]
            assert pair(a["B"],a["EF"]) == [64,36,56,20,0]
            result["dispatch"] = {}
            for arm in ("B","M","MEF"):
                q = pick(dispatch,arm)
                assert q.keys() == a[arm].keys() and total(q,"checks") == 0
                assert all(all(r[k] == a[arm][i][k] for k in ("end","grade","micro","steps")) for i,r in q.items())
                assert {r["terminal_flag"] for r in q.values()} == ({"0"} if arm == "B" else {""})
                assert {r["end"] for r in q.values()} == ({"order"} if arm == "B" else {"open"})
                stats = {k:total(q,k) for k in ("proposals","sent","micro")}
                assert stats["sent"] == (64 if arm == "B" else 0)
                assert stats["proposals"] == (64 if arm == "B" else 1672)
                stats["peak"] = max(int(r["micro"]) for r in q.values())
                assert stats["peak"] < 48855
                result["dispatch"][arm] = stats
        else:
            assert pair(a["B"],a["MEF"])[3:] == [20,0]
            for first,last in (("B","M"),("EF","MEF")):
                assert all(r["actions"] == a[last][k]["actions"] for k,r in a[first].items())
    w, e = rows("withdrawals",192), rows("edits",768)
    result["withdrawal"] = pair(pick(w,"B"),pick(w,"D"),"correct")
    result["edits"] = {arm:pair(pick(e,"B"),pick(e,arm),"joint") for arm in ("S","R","SR")}
    assert result["withdrawal"] == [96,60,72,24,12]
    assert result["edits"]["SR"] == [192,96,96,36,36]
    assert [result["edits"][arm][2] for arm in ("S","R")] == [84,84]
    risk = {r["arm"]:r for r in rows("shared_final_risk")}
    assert [[r["purchase_attempts"],r["terminal_sends"],r["ordinary_sends"]] for r in
            [risk["B"],risk["M"]]] == [["4","42","12"],["0","0","12"]]
    graph = json.loads(lzma.decompress((HERE/"dependencies.json.xz").read_bytes()))
    result["graph"] = [len(graph["functions"]),len(graph["fields"]),len(rows("related"))]
    assert result["graph"][0] == 1138
    result["sha256"] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.iterdir())
                        if p.is_file() and p.suffix not in (".md",".py") and p.name != "summary.json"}
    return result


if __name__ == "__main__":
    assert __debug__
    result = verify()
    if "--record" in sys.argv:
        (HERE/"summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    assert result == read("summary.json")
    print("Verified", result["graph"], result["dialogue"], result["dispatch"])
