"""Audit the earliest evidence rejection without asking the agent for extra facts."""
from collections import Counter
from pathlib import Path
import runpy, json, sys

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE / "choice-history-Codex.py"))
R,A = H["R"],H["A"]
READ=A["read"]


def profile_one(ep, disk, rows, expected, caller="offer_choices", observe=None):
    pending, checks = {}, []
    def profile(frame,event,value):
        if event != "return":
            return
        fn = frame.f_code.co_name
        if observe and fn=="review_verdict" and frame.f_back.f_code.co_name=="purchase_hold":
            observe(frame,value)
        if fn not in {"named_ids", "review_available", "price_of", "need_holds", "proven_candidates"}:
            return
        parent = frame.f_back
        if fn == "need_holds" and parent.f_code.co_name == "<genexpr>":
            parent=parent.f_back
        target=frame if fn=="proven_candidates" else parent
        if target.f_code.co_name!="proven_candidates" or target.f_back.f_code.co_name!=caller:
            return
        f = target.f_locals
        ident = id(target)
        a = f["self"]
        if fn=="named_ids":
            pending[ident] = {i:("no detail" if i not in a.full else None) for i in value}
        elif ident in pending:
            trace=pending[ident]
            if fn=="proven_candidates":
                for i in value:
                    assert trace[i] is None
                    trace[i]="eligible"
                assert all(trace.values()),trace
                checks.append(dict(step=a.step, owner=f["number"], named=len(trace),
                                   first=Counter(trace.values())))
                del pending[ident]
            else:
                i=f.get("i")
                if i not in trace or trace[i]:return
                if fn=="price_of" and value is None:
                    trace[i]="no price"
                elif fn=="review_available":
                    price = f["price"]
                    if not value:
                        trace[i]="unavailable"
                    elif f["cap"] is not None and price>f["cap"]+1e-9:
                        trace[i]="item price"
                    elif f["capped"] and (price if f["each"] else f["others"]+price*f["item"].qty)>a.budget+1e-9:
                        trace[i]="overall price"
                elif fn=="need_holds" and not value:
                    trace[i]="need / "+str(frame.f_locals["need"])
    prior = sys.getprofile()
    try:
        sys.setprofile(profile)
        result=A["trace"]("v29",ep,disk,rows,expected["clock"]=="provider estimate")
    finally:
        sys.setprofile(prior)
    result.pop("states",None)
    assert result==expected["v29"] and not pending
    return checks


def main(root):
    R["PLAN"]["HISTORY"]=READ(H["OLD"]/"results-Codex.json")["cells"]
    pending={(r["cell"],r["task"]):r["histories"] for r in READ(HERE/"choice-history-Codex.json")["episodes"] if r["histories"]}
    cases=[]
    for group in A["CELLS"]:
        for path,ep,disk,rows in R["records"]("v29",root,group):
            key = group,ep["task"]
            if key not in pending:continue
            assert A["sha"](path)==H["C"]["PIN"]
            rows.sort(key=lambda r:r["call"])
            expected=H["EXPECTED"][key]
            checks=profile_one(ep,disk,rows,expected)
            assert [[x["owner"],x["first"].get("eligible",0)] for x in checks]==[v for h in pending[key] for v in h["candidates"]]
            calls=[r for r in pending[key] if r["caller"]=="act" and not r["allowed"]]
            same = sum(all(a[k]==b[k] for k in ("step","revision","proposed","due","candidates","full")) for a,b in zip(calls,calls[1:]))
            cases.append(dict(group=group,task=ep["task"],credit=expected["credited"],blocked=len(calls),
                              adjacent_same_observed_inputs=same,checks=checks))
    assert len(cases)==len(pending) and sum(r["blocked"] for r in cases)==69
    return dict(control=H["C"]["PIN"],cases=cases)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
