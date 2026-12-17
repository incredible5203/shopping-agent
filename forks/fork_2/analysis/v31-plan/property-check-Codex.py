"""Recheck the fixed earlier expectations. Record gains, losses and adverse trials."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
load=lambda name:runpy.run_path(str(HERE.parent/(name+"-Codex.py")))
M=load("v31-plan/property")
G=load("v30-plan/property")
PAY=load("v30-build/payment")
O=load("v30-build/offer")
J=G["J"]
D=J["D"]
BUILD=J["G"]["BUILD"]
H=lambda a:sha256(a.encode()).hexdigest()


def source():
    text=load("v31-plan/sources")["base"]()
    assert H(text)==M["PIN"]
    return text


def dpt(text):
    pin=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]["dpt"]
    for k in ("denial","property","terms"):
        text=load("v31-plan/"+k)["trial"](text)
    assert len(text.encode())==pin["bytes"] and H(text)==pin["sha256"]
    if len(sys.argv)>1:assert Path(sys.argv[1]).read_bytes()==text.encode()
    return text


def variants(text):
    p,b,f=M["trial"],M["broad"],M["bare"]
    assert f(p(text))==p(f(text))
    return dict(base=text,trial=p(text),broad=b(text),bare=f(text),both=f(p(text)))


def previous(text):
    prior=G["measure"](text)
    agent=BUILD(text)
    result=dict(joint={k:r for k,r in prior.items() if not k.startswith("mixed/")},
                mixed={k:r for k,r in prior.items() if k.startswith("mixed/")},offers=O["panel"](agent))
    result["receipts"]={}
    for label,swap,route,spare in product(PAY["SPECS"],(False,True),("direct","finish"),(0,7)):
        k=f"{label}/{'replace' if swap else 'keep'}/{route}/{spare}"
        result["receipts"][k]=PAY["branch"](agent,PAY["SPECS"][label],swap,route,spare)
    return result


def compare(rows,base,index):
    assert rows.keys()==base.keys()
    def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
    def external(row):
        return {k:v for k,v in row.items() if k not in ("states","comparison","mandates","term")}
    return dict(cases=len(rows),passed=sum(r["correct"] for r in rows.values()),
        gains=diff(lambda b,r:r["correct"] and not b["correct"]),losses=diff(lambda b,r:b["correct"] and not r["correct"]),
        open=diff(lambda b,r:not r["correct"]),changed_wins=diff(lambda b,r:b["correct"] and external(b)!=external(r)),
        more=diff(lambda b,r:any(r.get(k,0)>b.get(k,0) for k in ("steps","charged","cents","attempts","cost"))),
        contacts=diff(lambda b,r:b["contacts"]!=r["contacts"] if "contacts" in r else b["questions"]!=r["questions"]),
        rows={k:index(r) for k,r in rows.items()})


def report(arms,measure):
    out,legend={},{}
    def ref(row):
        key=H(json.dumps(row,sort_keys=True))[:20]
        assert legend.setdefault(key,row)==row
        return key
    for v,text in arms.items():
        rows=measure(text)
        if not out:baseline=rows
        out[v]=dict(sha256=H(text),bytes=len(text.encode()),
            groups={k:compare(g,baseline[k],ref) for k,g in rows.items()})
        print(v,{k:(g["passed"],len(g["losses"]),len(g["more"])) for k,g in out[v]["groups"].items()},file=sys.stderr,flush=True)
    return dict(arms=out,legend=legend)


def verify(result):
    arms=result["arms"]
    old=arms["base"]["groups"]
    assert [old[k]["passed"] for k in ("joint","mixed","offers","receipts")]==[28,4,44,120]
    for group,name in [("joint","v30-plan/joint"),("offers","v30-build/offer"),("receipts","v30-build/payment")]:
        prior=json.loads((HERE.parent/(name+"-Codex.json")).read_bytes())
        assert prior["arms"]["ac"]["rows"]==old[group]["rows"],group
    prop=json.loads((HERE.parent/"v30-plan/property-Codex.json").read_bytes())
    assert old["joint"]["rows"]|old["mixed"]["rows"]==prop["arms"]["ac/original"]["rows"]
    current=arms["trial"]["groups"]
    assert [current[k]["passed"] for k in ("joint","mixed","offers","receipts")]==[44,12,44,120]
    for k,g in current.items():
        assert not any(g[f] for f in ("losses","changed_wins","more","contacts")),k
        if k in ("receipts","offers"):assert g["rows"]==old[k]["rows"]
        for case in g["gains"]:
            before,after=[result["legend"][a["rows"][case]] for a in (old[k],g)]
            assert before["charged"]==1500 and not before["authorized"] and after["charged"]==0
            assert after["cart"]==before["cart"] and not after["receipt"] and after["status"]=="declined"
    assert len(arms["broad"]["groups"]["mixed"]["losses"])==4
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(verify(report(variants(source()),previous)),indent=1))
