"""Record the outcome and the intermediate assertion of the original consent test separately."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v29-plan"
FORK=HERE.parents[1]
C=runpy.run_path(str(FORK/"checks/v23_consent.py"))
A=runpy.run_path(str(HERE/"amounts-check-Codex.py"))
V=runpy.run_path(str(OLD/"endpoints-Codex.py"))


def consent(agent,answer,allowed):
    ep,store=C["setup"](agent,C["approve"],[answer,C["yes"]])
    ep.gate("order")
    before=dict(cancelled=ep.cancelled_order,mandate=ep.mandate,calls=store.calls.copy())
    accepted=ep.run_cart({C["second"]:1},[C["first"]],1)
    after=dict(accepted=bool(accepted),cart=ep.held_cart(),hold=ep.edit_hold)
    ep.gate("order")
    correct=C["outcome"](ep,store,C["second"] if allowed else None) and len(store.messages)==1+allowed
    return dict(passed_terminal=correct,original_edit_expectation=bool(accepted),
                before=before,after=after,calls=store.calls,questions=store.messages,
                status=store.ended[0],charged=store.cart_state()["total"] if store.ended[0]=="bought" else 0)


def main(root,manifest):
    pins=json.loads(manifest.read_bytes())["trials"]
    records={}
    for name in ("base","narrow","rights","price","together"):
        path=root/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[name]["sha256"]
        agent=C["fixture"]["load"](str(path))
        prior=consent(agent,"Please cancel the order.",False)
        positive=consent(agent,"Yes, but nothing in indigo.",True)
        terms={k+"/"+route:A["measure"](agent,spec,route) for k,spec in A["fresh"]().items() for route in ("direct","finish")}
        if name=="base":base=terms
        changes={k:dict(before=base[k],after=r) for k,r in terms.items() if not r["ok"] or r!=base[k]}
        records[name]=dict(pin=pins[name]["sha256"],cancel=prior,exclusion=positive,
            fresh=dict(cases=len(terms),passed=sum(r["ok"] for r in terms.values()),
                       gains=[k for k,r in terms.items() if r["ok"] and not base[k]["ok"]],
                       losses=[k for k,r in terms.items() if not r["ok"] and base[k]["ok"]],changes=changes))
        print(name,prior["original_edit_expectation"],positive["passed_terminal"],records[name]["fresh"]["passed"],file=sys.stderr)
    return records


if __name__=="__main__":print(json.dumps(main(*map(Path,sys.argv[1:])),indent=1))
