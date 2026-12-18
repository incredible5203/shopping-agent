"""Reconcile every invoice and action. Compare the same simulated tasks once per agent."""
from collections import Counter,defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from math import comb
from io import StringIO
import argparse,csv,runpy,sys,json,lzma

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"run-Codex.py"))
C=R["check"]
DATA=HERE/"evidence-Codex.json.xz"
REPORT=HERE/"results-Codex.json"
PAIRS=HERE/"paired-Codex.csv"


def compare(rows):
    a,b=zip(*rows)
    gains=sum(y["passed"] and not x["passed"] for x,y in rows)
    lost=sum(x["passed"] and not y["passed"] for x,y in rows)
    both=sum(x["passed"] and y["passed"] for x,y in rows)
    n=len(rows)
    flips=gains+lost
    p=min(1.,2*sum(comb(flips,i) for i in range(min(gains,lost)+1))/2**flips)
    return dict(v40=C.stats(a),v46=C.stats(b),gained=gains,lost=lost,retained=both,both_failed=n-both-flips,
        delta_pp=round(100*(gains-lost)/n,3),paired_sign_p=round(p,7))


def cost(rows):
    fee=Decimal("0.0067")
    total=sum((r["usd"] for r in rows),Decimal(0))
    return dict(agent=str(total),with_estimated_validator=str(total+len(rows)*fee),
             above_0489=sum(r["usd"]>Decimal("0.0489") for r in rows))


def terminal(case,row):
    # Grade an unchanged final basket for diagnostic purposes. Never dispatch checkout.
    if row["verdict"]!="false_decline":return row["verdict"]
    if not any(row["cart"].values()):return "empty_cart"
    shop=C.Shop(case)
    shop.cart=Counter(row["cart"])
    shop.finish="order"
    shop.asked,shop.consent,shop.messages=row["asked"],row["approval"],row["messages"]
    return shop.verdict()


def verify(data):
    panel,old=R["prior"]()
    revision=R["frozen"]()
    assert set(data)==set(R["STAGES"])
    fresh={}
    batches={}
    for name in R["STAGES"]:
        group=data[name]
        plan=group["plan"]
        expected=R["verify_plan"](name,plan,panel,revision)
        results=[]
        for trial in group["records"]:
            row=trial["result"]
            assert row["label"]==R["LABEL"]
            case=expected.pop(row["task"])
            fresh[row["task"]]=trial
            results.append(C.replay(trial,case))
        s=C.stats(results)
        settled=group["settled"]
        assert not expected and settled and not settled["refused"]
        assert s["requests"]==settled["calls"] and abs(float(s["usd"])-settled["total"])<1e-7
        assert float(s["usd"])<=plan["cap"]
        batches[name]=dict(**s,start=plan["start"],end=settled["end"],cap=plan["cap"])
    assert len(fresh)==len(old)==540 and sum(Decimal(str(g["cap"])) for g in batches.values())==18
    paired=[]
    table=StringIO()
    writer=csv.writer(table,lineterminator="\n")
    writer.writerow("task race family mode wording lines requires_approval v40 v46 transition contacts steps calls usd".split())
    changes=defaultdict(Counter)
    actions=Counter()
    declines={"v40":Counter(),"v46":Counter()}
    obligations={"v40":Counter(),"v46":Counter()}
    for c in panel:
        t=c["task"]
        a,b=[C.replay(rows[t],c) for rows in (old,fresh)]
        paired.append((a,b))
        changes[a["verdict"]][b["verdict"]]+=1
        for label,row in (("v40",a),("v46",b)):
            if row["verdict"]=="false_decline":declines[label][terminal(c,row)]+=1
            if row["finish"]=="order":
                obligations[label]["orders"]+=1
                obligations[label]["approval_missing"]+=int(c["approval"] and not row["approval"])
                obligations[label]["question_missing"]+=int(c["hidden"] is not None and not row["asked"])
        transition=("retained" if a["passed"] else "gain") if b["passed"] else ("loss" if a["passed"] else "both failed")
        writer.writerow([t,c["race"],c["family"],c["mode"],c["wording"],len(c["lines"]),int(c["approval"]),
                          a["verdict"],b["verdict"],transition,b["messages"],b["steps"],b["calls"],b["usd"]])
        actions.update(act["name"] for act in fresh[t]["actions"])
    total=compare(paired)
    assert total["v40"]["passed"]==276 and Decimal(total["v46"]["usd"])<=18
    groups={}
    for name,fn in [("race",lambda c:c["race"]),("mode",lambda c:c["mode"]),("lines",lambda c:len(c["lines"])),
                    ("wording",lambda c:c["wording"]),("approval",lambda c:c["approval"]),
                    ("family",lambda c:c["family"]),("hidden",lambda c:c["hidden"] is not None)]:
        groups[name]={}
        for v in sorted(set(map(fn,panel))):
            selected=[p for c,p in zip(panel,paired) if fn(c)==v]
            row=compare(selected)
            if name=="race":
                assert len(selected)==90
                row["projection"]=cost([r[1] for r in selected])
            groups[name][str(v)]=row
    allrows=[p[1] for p in paired]
    data=dict(freeze=revision,version=R["PIN"],prior=R["OLD"],cohort=R["SCHEDULE"],
        stages=batches,overall=total,projection=cost(allrows),subgroups=groups,
        changes=changes,actions=actions,declined_cart_checks=declines,order_checks=obligations,
        prior_evidence=R["INPUTS"]["evidence.json.xz"])
    return data,table.getvalue().encode()


def main():
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--collect",action="store_true",help="read settled logs and create new evidence once")
    args=parser.parse_args()
    if args.collect:
        assert all(not p.exists() for p in (DATA,REPORT,PAIRS))
        data=C.collect(R["ARCHIVE"])
        raw=json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
        assert not C.pe.KEY_PATTERN.search(raw.decode())
        compressed=lzma.compress(raw)
    else:
        compressed=DATA.read_bytes()
        data=json.loads(lzma.decompress(compressed))
    report,table=verify(data)
    report["evidence"]=sha256(compressed).hexdigest()
    report["pairs"]=sha256(table).hexdigest()
    encoded=(json.dumps(report,indent=1,sort_keys=True,ensure_ascii=False)+"\n").encode()
    if args.collect:
        for path,body in ((DATA,compressed),(REPORT,encoded),(PAIRS,table)):
            with path.open("xb") as f:f.write(body)
    else:
        assert REPORT.read_bytes()==encoded and PAIRS.read_bytes()==table
    print(json.dumps(report["overall"],indent=1))


if __name__=="__main__":main()
