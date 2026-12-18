"""Replay each v35 failure with a state substitution after a real, fresh product answer."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE=Path(__file__).resolve().parent
PIN=HERE.parent/"v35-build/choice-Codex.json"
B=runpy.run_path(str(PIN.with_suffix(".py")))
C=runpy.run_path(str(HERE/"choice-Codex.py"))
F=B["F"]

def book(agent,subset=None,repair=""):
    rows={}
    original=F["episode"]
    def attach(*args,**kw):
        ep=original(*args,**kw)
        offer=ep.offer_choices
        def choose(*a,**k):
            mandate,condition,turn=ep.mandate,ep.pay_term,ep.msg_used
            ok=offer(*a,**k)
            if ok and ep.msg_used==turn+1 and ep.chosen:
                if "scope" in repair:
                    ep.mandate=mandate
                if "term" in repair and condition:
                    ep.pay_term=condition
                if "turn" in repair and condition:
                    ep.term_turn=ep.msg_used
            return ok
        ep.offer_choices=choose
        return ep
    if repair:
        F["episode"]=attach
    try:
        for name,spec in B["plans"]().items():
            for route in ("direct","finish"):
                key=name+"/"+route
                if subset is None or key in subset:
                    rows[key]=B["run"](agent,spec,route)
    finally:
        F["episode"]=original
    return json.loads(json.dumps(rows))

def baseline():
    old=json.loads(PIN.read_bytes())
    return {k:old["records"][v] for k,v in old["arms"]["v35"]["rows"].items()}

def main():
    source=C["control"]()
    data=baseline()
    failures={k:r for k,r in data.items() if r["failures"]}
    assert len(failures)==52 and all("forbidden checkout" in r["failures"] for r in failures.values())
    assert sum("forbidden edit" in r["failures"] for r in failures.values())==4
    with TemporaryDirectory() as work:
        def load(name,text):
            file=Path(work)/(name+".py")
            file.write_text(text)
            return F["load"](str(file))
        agent=load("control",source)
        assert book(agent)==data
        candidate=book(load("physical",C["apply"](C["room"](source))),failures)
        reports={}
        for repair in ("scope","term","turn","term turn","scope term","scope term turn"):
            rows=book(agent,failures,repair)
            remaining=[key for key,r in rows.items() if r["failures"]]
            changed=[key for key,r in rows.items() if r["public"]!=candidate[key]["public"]]
            reports[repair]=dict(correct=len(rows)-len(remaining),edits=sum("forbidden edit" in r["failures"] for r in rows.values()),
                                 remaining=remaining,unmatched=changed)
        assert not reports["scope term turn"]["unmatched"]
        assert not reports["scope term turn"]["remaining"]
        assert all(not row["failures"] for row in candidate.values())
        return dict(control=C["PIN"],total=len(failures),probes=reports,
                    examples={key:dict(before=failures[key],after=candidate[key]) for key in
                              ("unhandled/stop/direct","long/hold/finish","long/replace/2120/less than/2089/direct",
                               "unhandled/prior strict/2089/finish")})

if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
