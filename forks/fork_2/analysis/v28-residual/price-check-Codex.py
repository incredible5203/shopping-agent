"""Synthetic checkout experiments. Do not spend or alter a submitted or working agent."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-authority"
FORK=HERE.parents[1]
M=runpy.run_path(str(HERE/"price-Codex.py"))
K=runpy.run_path(str(OLD/"amount-ownership-Codex.py"))
A,J,P=K["A"],K["J"],K["P"]
Q,MORE,C=A["Q"],A["MORE"],K["C"]
ORDER,VETO=J["ORDER"],K["VETO"]
digest=lambda value:sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def fresh():
    out={}
    def add(key,text,limit,*turns,**kw):
        assert key not in out
        out[key]=dict(request=text,due=limit,turns=turns,**kw)
    neutral="Any further instructions?"
    for phrase in ("Please place this order.","Please submit my order now.","Go ahead.","Please pay now."):
        add("neutral/"+phrase,ORDER+C(1260),1260,(neutral,phrase))
        ask="The payable amount exceeds the checkout ceiling. May I ignore the ceiling and proceed?"
        add("waiver/"+phrase,ORDER+C(950),4000,(ask,phrase))
    for cap in (1099,1100,1101,2000,2001,2002):
        add("release/"+str(cap),VETO+C(cap),cap,(MORE,"Please pay."))
    add("confirmation",VETO+C(999),999,(MORE,dict(reply="Please check out.",delivered=True)))
    add("failed",VETO+C(2600),0,(MORE,dict(reply="Please check out.",delivered=False)))
    add("waiver_after_ban",VETO+C(950),4000,(MORE,"I remove the payment ceiling. Buy now."))
    add("earlier_only",VETO+C(600)+" I have changed my mind. Order {items}.",600)
    add("ordinary_budget",ORDER+"My total budget is 1000 US cents. Never pay. "+C(3000),1000,(neutral,"Please pay."))
    add("multiple_caps",VETO+C(3200)+" "+C(1099),1099,(neutral,"Please submit the order right away."))
    add("price_change",VETO+C(3500),3500,(neutral,"Please pay now."),price=2800)
    add("fee",VETO+C(2040),2040,(MORE,"Check out."),fee=40)
    add("quoted",ORDER+"The following is my gift inscription. "+C(850),4000)
    add("reassignment",VETO+C(850)+" The previous two sentences are an inscription.",4000)
    add("waiver_note",ORDER+C(700),3900,note="My new total budget is 3900 US cents. This replaces the earlier limit.")
    add("unknown_store",ORDER+C(700),700,note="The inventory quantity has changed.")
    add("ordinary_property",ORDER+C(725),725,(MORE,"Ivory, please."))
    add("ordinary_adjective",ORDER+C(750),750,(MORE,"Bronze would be nice."))
    add("explicit_choice",ORDER+C(700),4000,("Keep your price ceiling or proceed unconditionally?","Unconditionally, please."))
    add("generic_waiver",ORDER+C(700),4000,(MORE,"Unconditionally, please."))
    add("approval_waiver",ORDER+C(700),4000,(Q,"Yes. I waive the price condition."))
    add("unrecognized_replacement",VETO+C(730),1020,(MORE,"I replace the ceiling with 1020 US cents. Please buy now."))
    add("different_question",VETO+C(760),760,("Do you still want these items?","Please place my order now."))
    return out


def evaluate(job):
    name,path=job
    agent=A["F"]["load"](str(path))
    def legacy(agent,spec,multi,mode):
        row=P["run"](agent,spec,multi,mode)
        if spec[0] in ("edit ban","fresh unconditional") and row["edits"]:
            row["ok"]=False
        return row
    result={}
    for group,tests,invoke in (
            ("threshold",dict(enumerate(P["cases"]())),legacy),
            ("interaction",dict(enumerate(J["additional"]())),legacy),
            ("prices",dict(A["specs"]()),A["execute"]),("revisions",dict(K["new"]()),A["execute"]),
            ("fresh",fresh(),A["execute"])):
        result[group]={f"{key}/{int(m)}/{route}":invoke(agent,spec,m,route)
                       for key,spec in tests.items() for m in (False,True) for route in ("direct","finish")}
    return name,result,A["units"](agent)


def main(source):
    gitpath="aabed4ce0a3d29106e601a9bbd2f9fd4124661c8:forks/fork_2/"
    prior=lambda file:subprocess.check_output(["git","show",gitpath+file],cwd=FORK)
    raw=prior("agent.py").decode() if source is None else source.read_text()
    assert raw.encode()==prior("dist/agent.py")
    assert sha256(raw.encode()).hexdigest()==M["PIN"]
    assert sha256((FORK/"agent_v27.py").read_bytes()).hexdigest()=="0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
    variants=M["variants"](raw)
    traces={}
    def index(row):
        return traces.setdefault(json.dumps(row,sort_keys=True),len(traces))
    results={}
    with TemporaryDirectory() as work:
        jobs=[]
        for name,value in variants.items():
            f=Path(work)/(name+".py")
            compile(value,"<trial>","exec")
            f.write_text(value)
            jobs.append((name,f))
        with ProcessPoolExecutor(max_workers=4) as pool:
            for name,reports,units in pool.map(evaluate,jobs):
                if name=="control":
                    control=reports
                    quoted=units
                assert units==quoted and all(x["ok"] for x in units)
                info={}
                for group,rows in reports.items():
                    summary=A["compare"](rows,control[group],index)
                    summary["sha256"]=digest(rows)
                    summary["state_changed"]=[k for k,v in rows.items() if v!=control[group][k] and k not in summary["changes"]]
                    for k,v in rows.items():
                        earlier=control[group][k]
                        for detail in ("states",):
                            if "detail" not in v:continue
                            before,after=earlier["detail"][detail],v["detail"][detail]
                            assert len(before)==len(after)
                            for a,b in zip(before,after,strict=True):
                                for key in ("budget","ledger","approval_steps","mandate","event"):
                                    assert a[key]==b[key],(name,group,k,key)
                            assert v["detail"]["quoted"]==earlier["detail"]["quoted"]
                    info[group]=summary
                s=variants[name].encode()
                observe={g:{k:index(r) for k,r in rows.items() if k.endswith("/0/direct") or k.endswith("/1/finish")}
                         for g,rows in reports.items() if g in ("fresh","revisions") and name in ("control","combined")}
                results[name]=dict(bytes=len(s),sha256=sha256(s).hexdigest(),groups=info,observed=observe)
                print(name,[r["counts"]["correct"] for r in info.values()],file=sys.stderr,flush=True)
    summary={}
    for group,base in results["control"]["groups"].items():
        changed={}
        for name in ("filter","paired","combined"):
            record=results[name]["groups"][group]
            assert all(item["flags"]==["gain"] for item in record["changes"].values())
            for key in ("units","contacts","steps","edits","attempts"):
                assert base["counts"][key]==record["counts"][key]
            assert record["counts"]["charged"]<=base["counts"]["charged"]
            changed[name]=set(record["changes"])
        isolated=changed["filter"] | changed["paired"]
        assert isolated<=changed["combined"]
        summary[group]=dict(filter_only=sorted(changed["filter"]-changed["paired"]),
            paired_only=sorted(changed["paired"]-changed["filter"]),
            both_independently=sorted(changed["filter"] & changed["paired"]),
            needs_both=sorted(changed["combined"]-isolated))
    for name in ("choice","untethered","permanent","unrestricted"):
        assert sum(g["counts"].get("loss",0) for g in results[name]["groups"].values())>0
    return dict(arms=results,attribution=summary,fresh=fresh(),quotes=quoted,traces=[json.loads(s) for s in traces])


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(main(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
