"""Unchanged historical checks and later instructions at the real write boundary."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
P,U = [runpy.run_path(str(HERE/(n+"-Codex.py"))) for n in ("permission","units")]
A,D = P["A"],U["D"]
F = HERE.parents[1]
C = runpy.run_path(str(F/"checks/v23_consent.py"))
PREVIEW = runpy.run_path(str(HERE.parent/"v27-plan/challenge-Codex.py"))
PINS = json.loads((HERE / "arms-Codex.json").read_bytes())
NAMES = ("frozen","prior","payment","last","selected","revised","guarded","quoted_only","quoted")


def changes(rows,old):
    assert [r["case"] for r in rows]==[r["case"] for r in old]
    return dict(cases=len(rows), passed=sum(r["passed"] for r in rows),
                gain=[r["case"] for r,b in zip(rows,old) if r["passed"] and not b["passed"]],
                loss=[r["case"] for r,b in zip(rows,old) if not r["passed"] and b["passed"]],
                remaining=[r["case"] for r in rows if not r["passed"]],
                orders=sum(r.get("checkout",r.get("ending")=="bought") for r in rows),
                unauthorized=[r["case"] for r in rows if r.get("unauthorized")],
                charges=sum(r.get("charged",0) for r in rows),
                edits=sum(r["edits"] for r in rows) if all("edits" in r for r in rows) else None,
                contacts=sum(len(r["messages"]) for r in rows) if all("messages" in r for r in rows) else None,
                changes_to_success=[r["case"] for r,b in zip(rows,old) if b["passed"] and r!=b])


def later():
    # The contact is a generic question. A yes on its own cannot answer a payment question.
    for title,answer,buy in [
        ("direct order","Please place the order now.",True),
        ("changed mind","I changed my mind. Please check out now.",True),
        ("named item","The first message was a mistake. Buy the cardigan now.",True),
        ("new authorization","This time you may place the order.",True),
        ("later instruction","Yes, place my order now.",True),
        ("restart","Check out.",True),
        ("non-specific yes","Yes, proceed.",False),
        ("delegation","No preference.",False),
        ("unrelated field","I like navy.",False),
        ("explicit condition","Please place the order now if shipping is free.",False),
        ("quotation",'The package reads "Please place the order now."',False),
        ("other item","Buy the umbrella now.",False),
        ("later denial","Check out. Never pay.",False),
        ("question","Please place the order now?",False),
        ("negated","Do not check out.",False),
        ("delay","Wait for my confirmation.",False)]:
        yield dict(case=title, scope="buy" if buy else "pay", text="Skip checkout.", replies=[answer])


def consent(agent):
    # Execute the original v23 assertion. A blocked post-cancellation cart change
    # fails its contract even though it also suppresses payment.
    names = []
    try:
        for case,ok in C["cases"](agent):
            names.append((case,ok))
    except AssertionError as error:
        import traceback
        frame = traceback.extract_tb(error.__traceback__)[-1]
        return dict(completed=len(names), failed=frame.line, line=frame.lineno)
    return dict(completed=len(names), failed=[n for n,ok in names if not ok])


def populations(path):
    agent = D["F"]["load"](str(path))
    def permission(spec,old=False):
        result = A["exercise"](agent,spec) if old else P["boundary"](agent,spec)
        permitted = bool(spec.get("target")) if old else spec["scope"]=="buy"
        return dict(result, unauthorized=bool(result["checkout"] and not permitted))
    def units(row):
        return dict(row,passed=(row["held"]==row["expected"] if "held" in row
                                else row["released"]==row["expected"]))
    ranges = U["BASE"]["study"](path)
    return dict(original=[permission(s,True) for s in A["cases"]()],
                fresh=[permission(s) for s in P["cases"]()],
                later=[permission(s) for s in later()],
                range_hold=[dict(r,passed=r["expected"]==r["original_release"]) for r in ranges["rows"]],
                measurements=[units(r) for r in U["fresh"](agent)],
                approvals=[units(r) for r in U["authority"](agent)])


def main(work):
    results,labels,records = {},{},{}
    for name in NAMES:
        path = A["BASE"] if name=="frozen" else work/(name+".py")
        pin = sha256(path.read_bytes()).hexdigest()
        assert pin==(PINS["control"] if name=="frozen" else PINS["arms"][name])["sha256"]
        rows = populations(path)
        if name=="frozen":
            control = rows
            labels = {k:[r["case"] for r in v] for k,v in rows.items()}
        totals = {}
        for k,items in rows.items():
            totals[k]=changes(items,control[k])
            totals[k]["actual"]=[records.setdefault(json.dumps({a:b for a,b in r.items() if a!="case"},
                                                            sort_keys=True),len(records)) for r in items]
        results[name]=totals
    assert len(results["selected"]["later"]["loss"])>=4
    for series in ("last","guarded","quoted_only","quoted"):
        assert not any(v["loss"] for v in results[series].values())
    assert results["guarded"]["later"]["passed"]==len(labels["later"])
    assert results["guarded"]["original"]==results["revised"]["original"]
    assert results["guarded"]["measurements"]==results["last"]["measurements"]
    assert results["quoted"]==results["guarded"] and results["quoted_only"]==results["revised"]
    consent_check = {n:consent(C["fixture"]["load"](str(work/(n+".py"))))
                     for n in ("prior","permission","joint","last","guarded","quoted")}
    preview = {n:PREVIEW["evaluate"]((work/(n+".py")).read_text()) for n in ("last","guarded","quoted")}
    for d in preview.values():
        assert not d["lost_or_changed"] and not d["veto_violations"] and not d["wrong_target"]
    return dict(controls={n:PINS["arms"][n] for n in NAMES if n!="frozen"},
        labels=labels, new_instructions=list(later()), traces=[json.loads(k) for k in records], results=results,
        consent=consent_check, comparison=preview,
        scope="For every population actual indexes traces in case order. Charges are local cents. Range hold "
              "uses no checkout. Measurement and approval tests attempt a direct order and explicitly end held "
              "fixtures. The interaction study separately follows automatic recovery.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
