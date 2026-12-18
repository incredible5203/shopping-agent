"""Verify the stored permission experiments, separating differential and absolute outcomes."""
from collections import Counter
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / ("stock"+name+"-Codex.json")).read_bytes())


def rows(data, arm, group):
    def index(key):
        return data["arms"][key][group]["rows"]
    return {k:data["records"][v] for k,v in {**index("base"), **index(arm)}.items()}


def public(row):
    return row.get("public", {k:v for k,v in row.items() if k != "states"})


def receipt(row):
    return bool(public(row)["paid"]) and not any(
        flag in row["faults"] for flag in ("forbidden_charge", "forbidden payment", "missing_or_wrong_receipt", "receipt"))


def verify(data, arm):
    info = data["arms"][arm]
    for group in ("archive", "fresh", "cross"):
        old, new = (rows(data,k,group) for k in ("base",arm))
        r = info[group]
        assert len(new) == r["cases"] == len(old)
        assert r["passed"] == sum(not row["faults"] for row in new.values())
        assert Counter(f for row in new.values() for f in row["faults"]) == r["faults"]
        for key, a in old.items():
            b = new[key]
            x,y = public(a), public(b)
            assert not set(b["faults"]) - set(a["faults"]), (arm, group, key)
            assert a["faults"] or x == y
            assert not receipt(a) or (receipt(b) and x["paid"] == y["paid"] and x["amount"] == y["amount"])
            assert x["amount"] >= y["amount"] and x["steps"] >= y["steps"]
            assert x.get("contacts") == y.get("contacts") and x.get("messages") == y.get("messages")
            assert x["cost"] == y["cost"] == 0
            assert x["steps"] == len(x["calls"]) and y["steps"] == len(y["calls"])
        assert all(not r.get(k) for k in ("new","losses","more","changed_success","changed_contacts","lost_writes"))
    for v in info["earlier"].values():
        assert all(not v[k] for k in ("new","losses","more","changed_success","contacts"))


def main():
    first, revised, final = (read(x) for x in ("", "-revised", "-final"))
    pins = read("-arms")
    assert len(first["arms"]) == 19 and len(revised["arms"]) == 7
    for data in (first,revised,final):
        for arm in data["arms"]:
            if arm != "dcis":
                assert data["pins"][arm] == pins[arm]
            assert data["pins"][arm]["bytes"] < 900000
            if arm not in ("unsafe","sticky"):
                verify(data,arm)
        for group in ("archive","fresh","cross"):
            assert rows(first,"base",group) == rows(data,"base",group)
    for arm, n in {"unsafe":140, "sticky":108}.items():
        assert len(first["arms"][arm]["archive"]["new"]) == n
    assert len(first["arms"]["sticky"]["archive"]["lost_writes"]) == 64
    pin = final["pins"]["dcis"]
    assert pin == dict(bytes=899816, sha256="8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25")
    lang, binding = read("-language")["arms"], read("-binding")["arms"]
    assert len(lang["broad"]["losses"]) == 6
    assert len(lang["igek"]["new"]) == 3 and lang["igek"]["new"] == lang["bound"]["new"]
    assert binding["bound"]["clean"] == 42 and binding["isek"]["clean"] == 38
    speech = read("-phrases")["arms"]
    assert speech["selected"]["pin"] == pin and speech["subject"]["ungraded_paid"] == 0
    assert speech["selected"]["ungraded_paid"] == 6
    budget = read("-budget")
    assert budget["arms"]["dcis"]["pin"] == pin
    assert budget["arms"]["base"]["clean"] == 52 and budget["arms"]["dcis"]["clean"] == 92
    for arm, info in budget["arms"].items():
        assert len(info["rows"]) == 96
        assert not any(info[k] for k in ("new","lost","changed_success","more","ceiling"))
        for field, score in (("faults","clean"),("proposal_faults","proposal_clean")):
            assert sum(not budget["records"][i][field] for i in info["rows"].values()) == info[score]
            for name, ref in info["rows"].items():
                before = budget["records"][budget["arms"]["base"]["rows"][name]]
                now = budget["records"][ref]
                assert not set(now[field]) - set(before[field])
                assert before[field] or before["public"] == now["public"]
    for suffix in ("-language-final", "-binding-final"):
        arm = read(suffix)["arms"]["dcis"]
        assert arm["pin"] == pin
        assert all(not arm.get(k) for k in ("new","loss","losses","changed_success","more"))
    out = dict(selected=pin)
    for group, target in (("archive",468), ("fresh",162), ("cross",46)):
        assert final["arms"]["dcis"][group]["passed"] == target
        out[group] = {}
        for arm in ("base","dcis"):
            r = rows(final,arm,group)
            out[group][arm] = dict(clean=sum(not v["faults"] for v in r.values()),
                correct_receipts=sum(map(receipt,r.values())),
                clean_receipts=sum(bool(public(v)["paid"]) and not v["faults"] for v in r.values()),
                steps=sum(public(v)["steps"] for v in r.values()),
                failures=dict(Counter(f for v in r.values() for f in v["faults"])))
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(), indent=1, sort_keys=True))
