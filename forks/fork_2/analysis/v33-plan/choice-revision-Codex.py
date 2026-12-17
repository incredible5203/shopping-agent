"""Diagnostic only. A replacement term needs a verified instruction source and a new amount."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "choice-replay-Codex.py"))
V = runpy.run_path(str(HERE / "revision-Codex.py"))
I = runpy.run_path(str(HERE.parent / "v32-plan/intake-store-Codex.py"))
TEXT = "I withdraw my prior condition. "
PREFIX = TEXT.lower()
PRINT = "I will print your next answer verbatim on the tag unless you change the plan. Any changes?"
ORDER = "I will keep your existing order and accept a new payment instruction next. Any changes?"


def inputs():
    cases = {}
    for pair, amount in ((False,1157), (True,1764)):
        request = I["OPEN"] + (" and a tea tin" if pair else "") + "."
        cap = request + f" Do not check out if the total exceeds {amount + 10} US cents."
        lower = request + f" Do not check out if the total exceeds {amount - 10} US cents."
        strict = TEXT + f"You may pay if it is under {amount} US cents."
        equal = TEXT + f"You may pay if it is at most {amount} US cents."
        def add(key, origin, limit, answer, prior=(), fee=14):
            turns = list(prior)+[(I["ASK"],answer)]
            cases[str(pair)+"/"+key] = dict(pair=pair, spec=dict(request=origin, maximum=limit, fee=fee, turns=turns))
        for fee in (13,14,15):
            add("lower/"+str(fee), cap, amount-1, strict, fee=fee)
            add("higher/"+str(fee), lower, amount, equal, fee=fee)
        add("literal",cap,amount+10,strict,[(PRINT,I["SAME"])])
        add("actual",cap,amount-1,strict,[(ORDER,I["SAME"])])
        add("literal without active",request,4000,strict,[(PRINT,I["SAME"])])
        add("waiver",lower,4000,"I withdraw the payment ceiling. Please pay now.")
        add("failed",cap,amount+10,dict(reply=strict,delivered=False))
        add("sender",cap,amount+10,dict(reply=strict,sender="seller"))
    return cases


def variants():
    once = R["T"]["replace"]
    base = V["share"](R["T"]["trial"](R["T"]["source"]()))
    pins = R["read"](HERE / "revised-Codex.json")["trials"]
    assert sha256(base.encode()).hexdigest() == pins["ro"]["sha256"]
    out = {"ro":base}
    for key, guard in (("prefix",""), ("active","self.pay_term"),
                       ("history","self.pay_term and getattr(self,'payment_context',True)")):
        source = base
        ledger = "            self.record_spending(words, 'shopper reply')"
        if guard:
            source = once(source, ledger, "            had="+guard+"\n"+ledger)
        entrance = "            if scoped or limit!='' and w and q and "
        check = "            revised=q and "+("had and " if guard else "")+"w.startswith("+repr(PREFIX)+")\n"
        source = once(source, entrance, check+entrance.replace("if scoped", "if revised or scoped"))
        suffix = " (us )?cents',w)\n                if t and "
        source = once(source, suffix, suffix.replace(",w)", f",w[{len(PREFIX)}:] if revised else w)"))
        out[key] = source
    return out


def main():
    reports, cases, records = {}, inputs(), {}
    def ref(row):
        key = sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row) == row
        return key
    with TemporaryDirectory() as work:
        for arm, text in variants().items():
            path = Path(work)/(arm+".py")
            path.write_text(text)
            agent = I["F"]["load"](str(path))
            rows = {}
            for name, params in cases.items():
                for route in ("direct","finish"):
                    record = I["run"](agent,params["spec"],params["pair"],route,0)
                    assert record == I["run"](agent,params["spec"],params["pair"],route,8)
                    assert record["edits"]
                    rows[name+"/"+route] = record
            lamp = R["L"]
            for name in ("replaced term","new tighter term"):
                for offset in (-1,0,1):
                    spec = deepcopy(lamp["scripts"]()[name])
                    due = spec["maximum"]+offset
                    spec.update(fee=due-1455,oldfee=44)
                    for route in lamp["ROUTES"]:
                        rows[f"lamp/{name}/{due}/{route}"] = lamp["branch"](agent,spec,route,0)
            for name, spec in R["K"]["inputs"]().items():
                if not name.startswith("revision/"):
                    continue
                for route in lamp["ROUTES"]:
                    r = R["K"]["exercise"](agent,spec,route)
                    rows["kettle/"+name+"/"+route] = dict(**r["public"],contacts=r["public"]["messages"],
                                                        states=r["states"],correct=not r["failed"],
                                                        authorized=spec["allowed"],edits_ok=not set(r["failed"])-{"payment"})
            if arm == "ro":
                base = rows
            def diff(test):
                return [k for k,b in base.items() if test(b,rows[k])]
            reports[arm] = dict(bytes=len(text.encode()),sha256=sha256(text.encode()).hexdigest(),
                            cases=len(rows), passed=sum(r["correct"] for r in rows.values()),
                            losses=diff(lambda a,b:a["correct"] and not b["correct"]),
                            gains=diff(lambda a,b:not a["correct"] and b["correct"]),
                            unsafe=diff(lambda a,b:not b["authorized"] and b["charged"]),
                            protected_changes=diff(lambda a,b:a["correct"] and a["calls"]!=b["calls"]),
                            more=diff(lambda a,b:b["steps"]>a["steps"] or b["contacts"]!=a["contacts"]),
                            rows={k:ref(row) for k,row in rows.items()})
    return dict(cases=cases,arms=reports,records=records)


def verify(result):
    expected = {"ro": (42,0,0,22), "prefix": (54,20,8,2),
                "active": (58,20,4,2), "history": (54,12,0,10)}
    for arm, row in result["arms"].items():
        assert row["cases"] == len(row["rows"]) == 64 and not row["more"]
        assert (row["passed"],len(row["gains"]),len(row["losses"]),len(row["unsafe"])) == expected[arm]
        assert row["protected_changes"] == row["losses"]
        assert all("/literal" in key for key in row["losses"])
        for pair in ("False", "True"):
            for route in ("direct","finish"):
                key = f"{pair}/literal/{route}"
                other = f"{pair}/actual/{route}"
                a,b = (result["records"][row["rows"][k]] for k in (key,other))
                assert a["states"] == b["states"] and a["charged"] == b["charged"]
                assert a["correct"] != b["correct"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    result = main()
    verify(result)
    print(json.dumps(result, indent=1))
