"""Observe independent lifetime of a hard prohibition and a numerical checkout ceiling."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
M=load("amount-trial")
A=load("amount-study")
J=load("original-interaction")
O=load("original-trial")
P=J["P"]
Q=A["Q"]
MORE=A["MORE"]
CAP=A["CAP"]
VETO=J["VETO"]
RESTART=J["RESTART"]
C=J["C"]


def ownership(source):
    text=M["change"](source)
    trigger="                entries = parts[1:]"
    replace=r"""                entries = []
                for p in parts[1:]:
                    if re.fullmatch(r'(?:never|do not) pay|cancel my request|wait for my approval|i have changed my mind|(?:buy|order) '+goods,p):
                        continue
                    entries.append(p)"""
    assert text.count(trigger)==1
    text=text.replace(trigger,replace)
    end="|the price (?:changed|rose|fell))',message)"
    keep=r"|(?:please )?(?:place (?:my|the) order|pay|check out)(?: now)?"
    assert text.count(end)==1
    return text.replace(end,keep+end)


def new():
    def case(name,request,due,*turns,**kw):
        return name,dict(request=request,due=due,turns=turns,**kw)
    small=VETO+C(1050)
    split=VETO+C(1600)
    preserve=(MORE,"Please pay now.")
    yield case("generic_buy",small,1050,preserve)
    yield case("generic_basket",split,1600,(MORE,"Please check out."))
    yield case("generic_enough",VETO+C(2400),2400,preserve)
    yield case("order_price_changed",split,1600,preserve,price=1800)
    yield case("failed_answer",VETO+C(3800),0,(MORE,{"delivered":False,"reply":"Please pay now."}))
    yield case("failed_waiver",small,1050,preserve,(MORE,{"sent":False,"reply":"You may ignore my ceiling."}))
    yield case("renewal",small,3500,(MORE,"That limit is superseded. Buy up to 3500 US cents."))
    yield case("new_ceiling",VETO+RESTART+" "+C(1650),1650)
    yield case("old_ceiling",VETO+C(1000)+RESTART,1000)
    yield case("multiple",VETO+C(800)+" "+C(3550),800,preserve)
    yield case("cap_first","Buy {items}. "+C(1010)+" Never pay.",1010,preserve)
    yield case("commit_after_waiver",CAP,4000,(MORE,"The price rule no longer applies. Please pay."))
    yield case("unknown_preference",CAP,1000,(MORE,"Blue would be great."))
    yield case("unknown_restart",small,1050,(MORE,"Please submit the order right away."))
    yield case("label_after",VETO+C(90)+" Both previous sentences are label text.",4000)
    yield case("cart_unconditional",VETO+C(2300),0)
    yield case("prior_consent",A["GET"],1000,(Q,"Yes, if the total is under 1001 US cents."),preserve)
    yield case("revised_term",A["GET"],3200,(Q,"Yes, if the total is under 1001 US cents."),(Q,"Ignore that price. Buy up to 3200 US cents."))
    yield case("budget_update",CAP,1000,note="My new total budget is 3800 US cents. Keep my checkout condition.")
    yield case("budget_supersedes",CAP,3800,note="My new total budget is 3800 US cents. This replaces my earlier price limit.")


def main(source):
    assert sha256(source.encode()).hexdigest()==A["PIN"]["sha256"]
    preserve=O["coexist"]
    both=preserve(ownership(source))
    assert both==ownership(preserve(source))
    variants=dict(scr=source,previous=preserve(M["change"](source)),ownership=ownership(source),combined=both,
                  permanent=both.replace(M["LIFETIME"].splitlines()[0],"        if False:"))
    assert variants["permanent"]!=both
    fresh=dict(new())
    results,legend={},{}
    def index(row):
        return legend.setdefault(json.dumps(row,sort_keys=True),len(legend))
    def threshold(agent,spec,m,r):
        row=P["run"](agent,spec,m,r)
        if spec[0] in ("edit ban","fresh unconditional") and row["edits"]:row["ok"]=False
        return row
    with tempfile.TemporaryDirectory() as work:
        for name,value in variants.items():
            f=Path(work)/(name+".py")
            f.write_text(value)
            agent=A["F"]["load"](str(f))
            reports={}
            for key,rows in [("prior",dict(enumerate(P["cases"]()))),("cross",dict(enumerate(J["additional"]()))),
                             ("prices",dict(A["specs"]())),("revisions",fresh)]:
                invoke=threshold if key in ("prior","cross") else A["execute"]
                reports[key]={f"{i}/{int(m)}/{r}":invoke(agent,spec,m,r) for i,spec in rows.items()
                              for m in (False,True) for r in ("direct","finish")}
            if name=="scr": controls=reports
            comparisons={k:A["compare"](v,controls[k],index) for k,v in reports.items()}
            if name=="combined":
                for group in comparisons.values():
                    assert all(v["flags"]==["gain"] for v in group["changes"].values())
            results[name]=dict(bytes=len(value.encode()),sha256=sha256(value.encode()).hexdigest(),groups=comparisons)
    assert results["permanent"]["groups"]["revisions"]["counts"]["loss"]
    return dict(revisions=fresh,arms=results,traces=[json.loads(s) for s in legend])


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]).read_text()),indent=2))
