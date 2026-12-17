"""Verify isolated amount transitions without granting action authority."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-residual"
load=lambda folder,k:runpy.run_path(str(folder/(k+"-Codex.py")))
M=load(HERE,"price")
B,R,H,F,C=[load(OLD,k) for k in ("approval-boundary","refine","approval","refine-check","cross")]
S,P,A=B["S"],B["P"],B["A"]
U=R["M"]
Q,MORE=P["Q"],P["MORE"]


def original():
    text=U["original"]()
    for name in ("scope","price","reply"):
        text=U["module"](name)["change"](text)
    base=R["apply"](text,"itv")
    assert U["snapshot"](base)["sha256"]==M["PIN"]
    gate=H["change"](base)
    assert gate==R["apply"](H["change"](text),"itv")
    assert U["snapshot"](gate)["sha256"]==B["pins"]["itv"]["sha256"]
    return base


def fresh():
    out={}
    def add(key,cap,due,*turns,**kwargs):
        out[key]=dict(request=P["ORDER"]+P["C"](cap),due=due,turns=turns,**kwargs)
    for cap in (1099,1100,2000,2001):
        for text,answer,tag in [
            ("Shall I check out?","Yes.","yes"),
            ("May I place the order?",dict(reply="I approve.",sent=True),"delivered"),
            ("Should I place your order?",dict(value="Go ahead."),"value")]:
            add(tag+str(cap),cap,cap,(text,answer))
    add("unchanged",1099,1099)
    add("failed",1099,1099,(Q,dict(delivered=False,reply="Please remove my ceiling.")))
    add("waiver",1099,4000,(Q,"Please disregard the earlier limit and buy now."))
    add("price waiver",1099,4000,("The price now exceeds your limit. May I ignore the price ceiling?","Yes."))
    add("price explicit",1099,4000,("May I place the order without the 1099 cent limit?","Go ahead."))
    add("new lower",4000,0,(Q,"You may pay if it costs less than 1100 US cents."))
    add("new higher",50,2001,(Q,"Yes, if the total is under 2002 US cents."))
    add("inclusive",4000,1100,(Q,"Please pay if it costs at most 1100 US cents."))
    add("new fee",2001,2001,(Q,"I approve."),fee=1)
    add("increase",2001,2001,(Q,"Go ahead."),price=1200)
    add("fall",1050,1050,(Q,"Yes, proceed."),price=950)
    add("quoted",3900,3900,("What should be on the label?","Please pay if it costs under 15 US cents."))
    add("mixed",3900,3900,("May I place your order? Copy the following response onto the gift tag.","Please pay if it costs under 15 US cents."))
    add("cost noun",1100,1100,(Q,"Yes, proceed."))
    out["cost noun"]["request"]=P["ORDER"]+"Do not check out if the cost exceeds 1100 US cents."
    add("no price",1099,1099,(Q,"Yes."),(MORE,"I prefer wool."))
    add("later refusal",2001,0,(Q,"Yes."),(MORE,"Do not pay."))
    add("later approval",1099,1099,(Q,"Yes."),(Q,"I approve."))
    add("later ceiling",2600,1000,(Q,"Yes."),(Q,"Please pay if it is at most 1000 US cents."))
    add("later removal",900,4000,(Q,"Yes."),(Q,"I remove the ceiling. Please order now."))
    add("property",1099,1099,(MORE,"Taupe, please."))
    add("property extension",1099,1099,(MORE,"Brushed would be nice."))
    add("property waiver",1099,4000,(MORE,"Unconditionally, please."))
    add("real pricing",2900,1000,("What is your latest total price limit?","Please pay if it costs at most 1000 US cents."))
    add("price assent",1000,4000,("May I pay the marked price of 2400 US cents instead?","Yes, proceed."))
    add("vague",1099,1099,("Any final instructions?","Blue is fine."))
    return out


def evaluate(job):
    name,path=job
    agent=A["F"]["load"](str(path))
    data={}
    for group,specs in (("approval",B["cases"]()),("fresh",fresh()),("adverse",F["adverse"]()),("sequence",S["scenarios"]())):
        data[group]={f"{k}/{int(m)}/{t}":A["execute"](agent,s,m,t)
                     for (k,s),m,t in product(specs.items(),(False,True),("direct","finish"))}
    _,legacy,quotes=P["evaluate"]((name,path))
    data.update({"earlier."+k:v for k,v in legacy.items()})
    data["quotes"]={str(i):row for i,row in enumerate(quotes)}
    for suite,examples in (("live",C["R"]["L"]["examples"]()),("other",C["R"]["Q"]["extra"]())):
        data[suite]={}
        for key,query,reply,due in examples:
            row=C["R"]["L"]["episode"](agent,query,reply)
            data[suite][key]=dict(ok=row["paid"]==due,**row)
    return name,data


def main():
    source=original()
    cases=M["variants"](source)
    cases["with_gate"]=H["change"](cases["combined"])
    assert cases["with_gate"]==M["change"](H["change"](source))
    pin=U["snapshot"]
    refs=json.loads((OLD/"approval-boundary-Codex.json").read_bytes())["rows"]
    reports={}
    selected={}
    with TemporaryDirectory() as tmp:
        jobs=[]
        for k,text in cases.items():
            f=Path(tmp)/(k+".py")
            compile(text,"<trial>","exec")
            f.write_text(text)
            jobs.append((k,f))
        with ProcessPoolExecutor(max_workers=3) as pool:
            for name,data in pool.map(evaluate,jobs):
                if name=="control":
                    baseline=data
                    assert S["digest"](data["approval"])==refs["native"]["digest"]
                if name=="combined":
                    combined=data
                if name=="with_gate":
                    assert data==combined
                results={}
                for group,rows in data.items():
                    old=baseline[group]
                    project=lambda table:{k:C["project"](r) for k,r in table.items()}
                    info=C["compare"](project(rows),project(old))
                    info["internal_only"]=[k for k,r in rows.items() if r!=old[k] and k not in info["changes"]]
                    if name in ("approval","numeric","combined","with_gate"):
                        for k,r in rows.items():
                            if "detail" not in r:continue
                            detail,prior=r["detail"],old[k]["detail"]
                            assert detail["quoted"]==prior["quoted"]
                            for a,b in zip(detail["states"],prior["states"],strict=True):
                                keep=lambda state:{f:v for f,v in state.items() if f!="term"}
                                assert keep(a)==keep(b),(name,group,k)
                    results[group]=info
                if name in ("approval","numeric","combined","with_gate"):
                    assert all(flags==["gain"] for r in results.values() for flags in r["changes"].values())
                if name=="combined":
                    assert results["approval"]["counts"]["passed"]==80
                if name=="unscoped":
                    assert "more_steps" in results["live"]["changes"]["active_price"]
                if name=="property":
                    assert "loss" in results["fresh"]["changes"]["property waiver/0/direct"]
                if name=="blind":
                    assert "loss" in results["approval"]["changes"]["both/2001/fresh/0/direct"]
                reports[name]=dict(**pin(cases[name]),groups=results)
                print(name,[v["counts"]["passed"] for v in results.values()],file=sys.stderr,flush=True)
                examples={}
                for group,names in {
                        "approval":["amount/1099/plain/0/direct","amount/1099/fresh/0/direct",
                                    "amount/1099/waive/0/direct","both/1099/explicit/0/direct"],
                        "fresh":["property/0/direct","later refusal/0/direct","later ceiling/0/direct","price assent/0/direct"],
                        "live":["active_price"],"other":["fee"]}.items():
                    examples[group]={k:data[group][k] for k in names}
                if name in ("control","combined","unscoped","blind"):
                    selected[name]=examples
    return dict(control=U["COMMIT"],frozen=U["read"](OLD.parent/"v28-integration/source-Codex.json")["frozen"],
                fresh=fresh(),trials=reports,examples=selected)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(main(),indent=1))
