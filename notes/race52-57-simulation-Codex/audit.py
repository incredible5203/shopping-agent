"""Reconcile local billing, replay all actions offline, and report only completed matched trials."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
import lzma
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import encode, digest
from history import leaders
from run import PINS, REVISION, FROZEN, ROOT, Shop, pe, schedule, stage

PILOT = "f59c51f10e2965f49bd39aa87a07d4d9d1cb2fba"
DATA = HERE / "evidence.json.xz"


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    with path.open("rb") as f:
        return [json.loads(row) for row in f if row.endswith(b"\n")]


def collect(location, live=False):
    data = {}
    seen = set()
    for name in ("pilot", "main"):
        base = location / name
        plan = read(base / "plan.json")
        settled = read(base / "settled.json") if (base / "settled.json").is_file() else None
        assert live or settled
        results = lines(base / "episodes.jsonl")
        charges = defaultdict(list)
        for row in lines(base / "calls.jsonl"):
            response = row.get("response_id")
            if response:
                assert response not in seen and response != "dry"
                seen.add(response)
            charges[row["episode"]].append([row["call"], row["model"], row.get("status"),
                                          row.get("cost"), row.get("cost_reported", False),
                                          row.get("transport_error"), row.get("reserved")])
        trials = []
        for record in results:
            eid = record["episode"]
            trial = read(base / "actions" / (eid + ".json"))
            assert trial["result"] == record
            trial["inference"] = charges.pop(eid, [])
            trials.append(trial)
        if settled:
            assert not charges and len(list((base / "actions").glob("*.json"))) == len(results)
        files = {f.name: digest(f) for f in base.glob("*.json*")} if settled else {}
        data[name] = dict(plan=plan, settled=settled, records=trials, source_sha256=files)
    return data


def verify_plan(name, group, cases):
    plan = group["plan"]
    assert plan["paid"] is True and plan["pins"] == {s:list(v) for s,v in PINS.items()}
    assert plan["commit"] == REVISION and plan["cases_sha256"] == FROZEN
    assert (plan["first"], plan["stop"]) == ((0,6) if name == "pilot" else (6,540))
    assert plan["tasks"] == [x["task"] for x in cases]
    assert plan.get("wording", ["observed"]*6) == [x["wording"] for x in cases]
    for script, expected in plan["hashes"].items():
        path = Path(pe.__file__) if script == "paid_eval.py" else HERE/script
        if name == "pilot" and script != "paid_eval.py":
            raw = subprocess.check_output(["git", "show", f"{PILOT}:{path.relative_to(ROOT)}"], cwd=ROOT)
            assert sha256(raw).hexdigest() == expected
        else:
            assert digest(path) == expected
    return {(c["task"], s) for c in cases for s in PINS}


def replay(trial, case):
    record = trial["result"]
    assert record["episode"] == record["label"] + "-" + case["task"]
    assert record["race"] == case["race"] and record["family"] == case["family"]
    assert record["mode"] == case["mode"] and record.get("wording", "observed") == case["wording"]
    shop = Shop(case)
    for i, action in enumerate(trial["actions"], 1):
        shop.respond(dict(step=i, action=action))
    assert record["cart"] == dict(shop.cart) and record["finish"] == shop.finish
    assert record["asked"] == shop.asked and record["approval"] == shop.consent
    assert record["messages"] == shop.messages and record["steps"] == len(shop.history) <= 55
    verdict = "agent_exception" if record["error"] else shop.verdict()
    assert record["verdict"] == verdict and record["passed"] == verdict.startswith("correct_")
    payments = trial["inference"]
    assert len(payments) == record["calls"] > 0
    assert sorted(p[0] for p in payments) == list(range(1, len(payments)+1))
    paid = sum((Decimal(str(p[3])) for p in payments if p[3] is not None), Decimal(0))
    assert abs(float(paid)-record["charged"]) < 1e-8
    reserved = sum((Decimal(str(p[6])) for p in payments if p[5]), Decimal(0))
    assert all(p[1] in pe.r16.APPROVED for p in payments)
    return dict(record, wording=case["wording"], usd=paid+reserved,
                unconfirmed=sum(not p[4] for p in payments),
                errors=sum(p[2] != 200 for p in payments))


def stats(rows):
    n = len(rows)
    passed = sum(r["passed"] for r in rows)
    return dict(n=n, passed=passed, percent=round(100*passed/n, 2) if n else None,
                no_shop_action=sum(r["steps"] == 0 for r in rows),
                errors=sum(bool(r["error"]) for r in rows), crash_events=sum(r.get("crashes",0) for r in rows),
                verdicts=dict(sorted(Counter(r["verdict"] for r in rows).items())),
                requests=sum(r["calls"] for r in rows), non_200=sum(r["errors"] for r in rows),
                without_reported_cost=sum(r["unconfirmed"] for r in rows),
                usd=str(sum((r["usd"] for r in rows), Decimal(0))),
                max_usd=str(max((r["usd"] for r in rows), default=0)))


def analyze(data, live=False):
    stage()
    panel = schedule()
    fixtures = {c["task"]:c for c in panel}
    assert len(fixtures) == 540
    assert Counter((c["family"],c["wording"]) for c in panel).most_common()[-1][1] == 15
    groups, rows = {}, []
    assert sum(Decimal(str(group["plan"]["cap"])) for group in data.values()) == 80
    for name, group in data.items():
        subset = panel[:6] if name == "pilot" else panel[6:]
        pending = verify_plan(name, group, subset)
        batch = []
        for trial in group["records"]:
            row = trial["result"]
            pending.remove((row["task"], row["label"]))
            batch.append(replay(trial, fixtures[row["task"]]))
        s = stats(batch)
        settle = group["settled"]
        if not live or settle:
            assert not pending and settle and not settle["refused"]
            assert s["requests"] == settle["calls"] and abs(float(s["usd"])-settle["total"]) < 1e-7
            assert float(s["usd"]) <= group["plan"]["cap"]
        groups[name] = dict(**s, start=group["plan"]["start"], end=settle and settle["end"])
        rows.extend(batch)

    def split(selection):
        return {s:stats([r for r in selection if r["label"] == s]) for s in PINS}

    out = dict(batches=groups, overall=stats(rows), by_agent=split(rows))
    if live:
        print(json.dumps(out["overall"], indent=2))
        return
    assert len(rows) == 1620 and all(v["n"] == 540 for v in out["by_agent"].values())
    out["by_race"] = {}
    for n, official in leaders().items():
        current = [r for r in rows if r["race"] == n]
        result = split(current)
        assert all(v["n"] == 90 for v in result.values())
        out["by_race"][n] = dict(simulation=result, historical=official)
    for key in ("wording", "mode"):
        out["by_"+key] = {k:split([r for r in rows if r[key]==k]) for k in sorted({r[key] for r in rows})}
    out["files"] = {p.name:digest(p) for p in (DATA, HERE/"cases.jsonl.xz", HERE/"history.json.xz")}
    return (json.dumps(out, indent=2, ensure_ascii=False)+"\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path, help="directory with the two settled local batches")
    parser.add_argument("--live", type=Path, help="check the completed subset during execution")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions required.")
    report = HERE / "results-Codex.json"
    if args.live:
        analyze(collect(args.live, live=True), live=True)
    elif args.collect:
        data = collect(args.collect)
        assert not DATA.exists() and not report.exists()
        DATA.write_bytes(lzma.compress(encode(data),preset=3))
        report.write_bytes(analyze(data))
    else:
        with lzma.open(DATA) as f:
            data = json.load(f)
        assert analyze(data) == report.read_bytes()
    if not args.live:
        print(json.dumps(read(report)["overall"], indent=2))


if __name__ == "__main__":
    main()
