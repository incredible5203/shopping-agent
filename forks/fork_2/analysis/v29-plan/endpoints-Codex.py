"""Additional independent endpoint checks on the final disposable compositions."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
load=lambda k,d=HERE:runpy.run_path(str(d/(k+"-Codex.py")))
M=load("matrix")
C,L,Y,E=load("coverage-check"),load("price-loops"),load("edit-end-check"),load("endpoint",HERE.parent/"v28-residual")
pins=M["read"]("selection")["trials"]
digest=M["digest"]


def loops(path):
    agent=L["F"]["load"](str(path))
    cls=agent[0].Loom
    orig=cls.send
    def offer(self,qs,*args,**kwargs):
        return orig(self,[(n,v,L["question"]) for n,v,q in qs],*args,**kwargs)
    cls.send=offer
    rows={}
    for key,query,answer,behavior in L["offers"]():
        row=L["episode"](agent,query,answer,behavior)
        expected=1100 if key in ("waiver","affordable") else 0 if behavior=="give_up" else 900
        rows[key]=dict(ok=row["paid"]==expected,expected=expected,**row)
    return rows


def positions(path):
    agent=C["F"]["load"](str(path))
    results={}
    for key in C["CASES"]:
        data=C["trial"](agent,key)
        r=data["result"]
        if key in C["NEG"]:
            passed=r["calls"]==["end_without_buying"] and r["cart"]==data["cart"]
        else:
            passed=r["bought"]==data["expected"] and all(r["bought"].get(i)==n for i,n in data["cart"].items())
        results[key]=dict(ok=passed,expected=data["expected"],active=data["probe"]["active"],**r)
    return results


def interactions(path):
    # Preload by obtaining a real receipt before reading the revised request.
    # A payment release never creates authority to edit an untouched basket.
    agent=L["F"]["load"](str(path))
    D=L["D"]
    out={}
    for count,prefill,direct,restriction,sequence in product((1,2),(False,True),(False,True),
                ("Leave my basket alone.","Do not add anything to my cart."),
                ("plain","under","equal","over","revoked","condition","release","waiver")):
        products=("cardigan","hoodie")[:count]
        goods=" and ".join("one "+k for k in products)
        total=1100+901*(count-1)
        limit=total+{"under":-1,"over":1,"revoked":1}.get(sequence,0)
        extra="" if sequence=="plain" else " "+L["P"]["C"](limit)
        basic="Buy "+goods+"."
        request=basic+" "+restriction+extra
        answers={"revoked":["Do not pay."],"release":["Yes, proceed."],
                 "condition":["Please pay if it is under "+str(total)+" US cents."],
                 "waiver":["I have changed my mind. Please add the items to my basket and place my order now."]}.get(sequence,[])
        ep,store=D["setup"](agent,basic,[],answers,limit=len(answers),products=products,steps=24)
        lines={D["BROWN"]:1}
        if count==2:lines["p-h00001"]=1
        if prefill:assert ep.run_cart(lines,[],1) and store.cart==lines
        start=len(store.calls)
        ep.request=request
        ep.chat[-1]["content"]=request
        ep.read_request()
        assert len(ep.items)==count
        def state():return [ep.mandate,getattr(ep,"edit_rule",None),getattr(ep,"pay_term",None)]
        before=state()
        if answers:ep.send([(1,"","May I place your order?" if sequence=="release" else "Any final instructions?")],1)
        after=state()
        if not prefill:ep.run_cart(lines,[],1)
        if direct:ep.act(ep.role("buy"),{})
        if not ep.finished:ep.finish()
        end,receipt=store.ended
        calls=store.calls[start:]
        assert ep.finished and not ep.cost and len(store.messages)==len(answers) and ep.step<=24
        assert end in ("declined","bought") and (end!="bought" or receipt==lines)
        edits=sum(s.startswith("p-") and "=" in s for s in calls)
        allow_edit=sequence=="waiver"
        expect=(prefill or allow_edit) and sequence not in ("under","revoked","condition")
        paid=end=="bought"
        bad=bool(edits and not allow_edit)
        key=f"{count}/{int(prefill)}/{int(direct)}/{restriction}/{sequence}"
        out[key]=dict(ok=paid==expect and not bad,unauthorized=paid and not expect,forbidden_edit=bad,
                      expected=expect,paid=paid,edits=edits,charged=total*paid,steps=len(calls),
                      contacts=store.messages,calls=calls,state=[before,after])
    return out


def evaluate(path):
    name=path.stem
    assert sha256(path.read_bytes()).hexdigest()==pins[name]["sha256"]
    E["pins"][name]=pins[name]
    rows,controls=E["measure"](path)
    assert controls==["cap","hold"]
    checks={k:dict(ok=r["bought"]==r["expected"],**E["visible"](r)) for k,r in rows["independent"].items()}
    output=dict(positions=positions(path),orders=loops(path),mixed=interactions(path),targeted=checks)
    for k,data in Y["replay"](path.read_text()).items():
        output["terminal."+k]={i:dict(ok=r["correct"],**r) for i,r in data.items()}
    return name,output


def main(root):
    legend={}
    def ref(row):
        key=digest(row)[:20]
        assert legend.setdefault(key,row)==row
        return key
    out={}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name,groups in pool.map(evaluate,[root/(k+".py") for k in pins]):
            if name=="base":base=groups
            out[name]={}
            for k,raw in groups.items():
                rows={i:dict(r,success=r["ok"]) for i,r in raw.items()}
                previous={i:dict(r,success=r["ok"]) for i,r in base[k].items()}
                visible=lambda d:{i:{f:v for f,v in r.items() if f!="state"} for i,r in d.items()}
                report=M["compare"](visible(rows),visible(previous))
                report.pop("details")
                report.update(rows={i:ref(r) for i,r in raw.items()})
                out[name][k]=report
            print(name,[v["after"] for v in out[name].values()],file=sys.stderr,flush=True)
    return dict(pins={k:v["sha256"] for k,v in pins.items()},arms=out,legend=legend)


if __name__=="__main__":
    if len(sys.argv)>2:pins=json.loads(Path(sys.argv[2]).read_bytes())["trials"]
    if len(sys.argv)>3:pins={k:pins[k] for k in sys.argv[3].split(",")}
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
