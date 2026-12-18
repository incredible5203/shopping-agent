"""Independent finish labels and adverse controls on frozen v34 or disposable sources."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v34-plan"
C=runpy.run_path(str(HERE/"choice-Codex.py"))
P=runpy.run_path(str(OLD/"capacity-Codex.py"))
J=runpy.run_path(str(HERE.parent/"v34-build/choice-Codex.py"))
W=runpy.run_path(str(OLD/"choice-store-Codex.py"))
V=W["V"]
READ=lambda file:json.loads(file.read_bytes())
DIR=("direct","finish")


def entries():
    out={}
    for i,label in enumerate(("polished walnut","anodized alloy","textured linen","satin titanium","bright coral",
                              "pale ice quartz","soft apricot","vivid violet","cloud stone","rich chestnut")):
        reply=label.capitalize()+(", please!" if i%2 else ".")
        for key,request,allowed,answer in (
                ("held",V["HOLD"],False,reply),
                ("limit",V["LIMIT"]+"1626 US cents.",False,reply),
                ("equal",V["LIMIT"]+"1627 US cents.",True,reply),
                ("plain",V["REQUEST"],True,reply),
                ("grant",V["HOLD"],True,reply+" Please pay now."),
                ("waiver",V["LIMIT"]+"1626 US cents.",True,reply+" "+V["WAIVER"])):
            out[label+"/"+key]=dict(color=label,request=request,allowed=allowed,reply=answer)
    for label in ("light credit","light charge","soft approval","soft launch","matte debit","bright transfer",
                  "light bill","by card","all set","green light","make it happen","do it","charge now",
                  "deep discount","light payment","light purchase","satin card","muted transaction"):
        for suffix in (".",", please."):
            out["collision/"+label+suffix]=dict(color=label,request=V["HOLD"],allowed=None,reply=label.capitalize()+suffix)
    return out


def materials():
    return J["cases"]({"surface":("hammered brass","Hammered brass, please."),
                       "shade":("muted lavender","Muted lavender."),
                       "compound":("matte antique pewter","Matte antique pewter, please."),
                       "named":("rough stone","I like rough stone."),
                       "outside":("pearl ivory","Pearl ivory, please.")})


def evaluate(job):
    name,path=job
    agent=J["F"]["load"](str(path))
    results=W["exercise"](agent)
    for group,specs in (("journal",J["cases"]()),("new journal",materials())):
        records={}
        for key,case in specs.items():
            for route in DIR:
                row=J["play"](agent,case,route)
                p=row["public"]
                records[key+"/"+route]=W["normalize"](row,case["allowed"],not row["failures"],p,p["paid"],p["calls"],
                                 p["messages"],p["models"],p["cost"],"edits" in row["failures"])
        results[group]=records
    rows={}
    for key,spec in entries().items():
        # The catalog also contains "violet". The older harness can record
        # a safe unresolved choice without assigning it a successful grade.
        row=V["entry"](agent,spec,16,clarification=spec["color"]=="vivid violet")
        p=row["public"]
        complete=bool(row["states"][0][1][2])
        rows[key]=W["normalize"](row,row["allowed"],complete and bool(p["paid"])==row["allowed"],p,p["paid"],p["actions"],
                                p["messages"],len(p["model"]),p["simulated_usd"])
    results["new entry"]=rows
    return name,json.loads(json.dumps(results))


def variants(control,extras):
    base=C["control"](control)
    spare=P["compact"](base,5)
    assert len(spare.encode())==897556
    if extras:
        sources=dict(v34=base)
        for file in extras:
            assert file.stem not in sources
            sources[file.stem]=file.read_text()
        return sources
    broad=C["modify"](spare,C["FINISH"]+"|"+C["SHADE"],False)
    all_labels=spare.replace(C["HUE"],"True")
    ledger="if getattr(self,'pay_term',None) and channel!='brief' and (channel=='shopper reply' or re.search("
    assert spare.count(ledger)==1
    sticky=spare.replace(ledger,"if False and (channel=='shopper reply' or re.search(")
    return dict(v34=base,room=spare,finish=C["apply"](spare),shade=C["modify"](spare,C["SHADE"]),
                both=C["modify"](spare,C["FINISH"]+"|"+C["SHADE"]),unfiltered=broad,all_labels=all_labels,sticky=sticky)


def main(args):
    sources=variants(args.control,args.extra)
    old=READ(OLD/"choice-final-Codex.json")
    journal=READ(HERE.parent/"v34-build/choice-Codex.json")
    records,reports={},{}
    def ref(row):
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(key,row)==row
        return key
    with TemporaryDirectory() as work:
        jobs=[]
        for name,source in sources.items():
            path=Path(work)/(name+".py")
            path.write_text(source)
            assert len(source.encode())<900000
            jobs.append((name,path))
        with ProcessPoolExecutor(args.workers) as pool:
            for name,groups in pool.map(evaluate,jobs):
                if name=="v34":
                    base=groups
                    for k,g in old["arms"]["dcis"]["panels"].items():
                        assert sha256(json.dumps(groups[k],sort_keys=True).encode()).hexdigest()==g["observations"],k
                    for key,digest in journal["arms"]["v34"]["rows"].items():
                        row=journal["records"][digest]
                        trial=groups["journal"][key]
                        assert trial["public"]==row["public"] and trial["states"]==row["states"]
                        assert trial["correct"]==(not row["failures"])
                panels={}
                for group,rows in groups.items():
                    report=W["score"](base[group],rows)
                    report["rows"]={k:ref(row) for k,row in rows.items() if row!=base[group][k] or
                                    name=="v34" and (group.startswith("new ") or not row["correct"])}
                    panels[group]=report
                data=sources[name].encode()
                reports[name]=dict(bytes=len(data),sha256=sha256(data).hexdigest(),panels=panels)
    return dict(inputs=dict(journal=materials(),entry=entries()),arms=reports,records=records)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--control",type=Path)
    parser.add_argument("--workers",type=int,default=2)
    parser.add_argument("extra",type=Path,nargs="*")
    print(json.dumps(main(parser.parse_args()),indent=1))
