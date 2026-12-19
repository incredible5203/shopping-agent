"""Pin frozen v57, separate selection from release, and check individual losses."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast,json,runpy,sys,subprocess

HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
PRIOR=A/"v57-plan"
T=runpy.run_path(str(HERE/"trials-Codex.py"))
REV="8978e546349113e4500f3c1d310bdba6f8ab7904"
K="bct"
PIN="115d264989bd3038d3aefc7e86f1906845b4e0a841b5066637c5dcf62f1986b8"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
old=lambda name:read(name,PRIOR)
H=lambda raw:sha256(raw).hexdigest()


def sources():
    path=F/"agent_v57.py"
    raw=path.read_bytes()
    assert H(raw)==T["PIN"] and len(raw)==899897
    assert raw==subprocess.check_output(["git","show",REV+":"+str(path)])
    if "--working" in sys.argv:assert raw==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    m=read("sources")
    assert set(m["trials"])=={"u57","base",*T["ARMS"]}
    assert m["reference"]==T["PIN"]
    for key,pin in m["trials"].items():
        src=T["B"]["control"]() if key=="base" else raw.decode() if key=="u57" else T["build"](raw.decode(),key)
        if key not in ("base","u57"):assert T["build"](raw.decode(),key[::-1])==src
        size=len(src.encode())
        assert pin==dict(bytes=size,room=899999-size,sha256=H(src.encode())) and size<900000
    chosen=m["trials"][K]
    assert chosen==dict(bytes=899974,sha256=PIN,room=25)
    def clean(program):
        tree=ast.parse(program)
        funcs={}
        for node in tree.body:
            if not isinstance(node,ast.ClassDef):continue
            for fn in node.body:
                if isinstance(fn,ast.FunctionDef) and fn.name in ("read_budget","note_reply","opening_block"):
                    funcs[node.name+"."+fn.name]=ast.dump(fn)
                    fn.body=[]
        return ast.dump(tree),funcs
    prior,before=clean(raw)
    edited,after=clean(T["build"](raw.decode(),K))
    assert prior==edited and set(after)=={"Request.read_budget","Interview.note_reply","Runtime.opening_block"}
    assert all(before[k]!=after[k] for k in after)
    cap=read("capacity")
    assert cap["u57"]["control"]==T["PIN"] and cap[K]["control"]==PIN
    assert cap["u57"]["sites"]==cap[K]["sites"] and cap[K]["saved"]==cap["u57"]["saved"]==600
    return dict(identity=chosen,methods=sorted(after),reference=REV)


def store_results():
    data=read("legacy")
    stats=old("audit")["stores"]
    result={}
    for name in (*stats,"music"):
        entry=data[name]
        counts=entry["by"]["total"]
        prior=stats[name]["after"] if name!="music" else read("independent",A/"v57-build")["summary"]["total"]
        assert counts["valid"]==prior["valid"] and counts["cases"]==prior["cases"]
        assert counts["gain"]==counts["correct"]-prior["correct"]==len(entry["changes"])
        assert counts["loss"]==counts["new"]==counts["lost"]==counts["extra"]==0
        assert all(not x["errors"] and not x["charge"] and x["calls"][-1][1]["reason"]=="No order placed." for x in entry["changes"].values())
        result[name]=counts
    assert (sum(x["cases"] for x in result.values()),sum(x["correct"] for x in result.values()))==(1660,1434)
    assert result["music"]["gain"]==30 and result["cloth"]["gain"]==15
    assert data["review"]["cases"]==54 and data["review"]["timings"]==36 and data["choices"]["cases"]==324
    paths=read("paths")
    base=paths["u57"]["studio"]["changes"]
    for key in ("u57",K):
        x=paths[key]
        rows=base|x["studio"]["changes"]
        assert len(rows)==225 and x["clauses"]==1116
        assert H(json.dumps(rows,sort_keys=True).encode())==x["studio"]["reverse"]
        for n,r in rows.items():
            previous=base[n]
            assert set(r["errors"])<=set(previous["errors"])
            if not previous["errors"]:assert previous==r
            if r!=previous:assert r["calls"][-1][1]["reason"]=="No order placed."
    assert paths[K]["studio"]["changes"]==paths["t"]["studio"]["changes"]
    assert paths["bc"]["studio"]["changes"]=={}
    assert not paths[K]["studio"]["by"]["total"]["extra"]
    assert len(paths[K]["studio"]["changes"])==69
    return dict(stores=result,interleaved=paths[K]["studio"]["by"]["total"])


def check_flags(group):
    total=group["by"]["total"]
    assert all(total[k]==0 for k in ("extra","loss","new","different_contact","lost_receipt"))
    assert not set(group["flags"])-{"gain"}
    return total


def decisions():
    b=read("boundaries")
    assert len(b["u57"]["rows"])==48 and len(b["u57"]["errors"])==432
    assert b[K]["clock"]==2592 and not b[K]["errors"] and b[K]["counts"]["loss"]==b[K]["counts"]["scope"]==0
    assert b[K]["counts"]["correct"]==44 and b["u57"]["counts"]["correct"]==32
    bills=read("bills")
    out={}
    for k,data in bills.items():
        total=check_flags(data[K])
        assert total==data["bc"]["by"]["total"]
        assert total["valid"]==data["u57"]["by"]["total"]["valid"]
        assert total["correct"]==total["gain"]+data["u57"]["by"]["total"]["correct"]
        out[k]=total
    assert out["entry"]["correct"]==88 and out["stage"]["correct"]==288
    reserve=read("reserve")
    out["reserve"]=check_flags(reserve[K])
    assert len(reserve["abct"]["flags"]["extra"])==16
    assert reserve["a"]["flags"]["extra"]==reserve["abct"]["flags"]["extra"]
    assert all(name in reserve["abct"]["flags"]["gain"] for name in reserve["abct"]["flags"]["extra"])
    dialogue=read("dialogue")
    for mode,cases in (("dialogue",672),("revisions",144)):
        total=dialogue[K][mode]["by"]["total"]
        assert total["cases"]==cases and total["valid"]==dialogue["u57"][mode]["by"]["total"]["valid"]
        assert not set(dialogue[K][mode]["flags"])-{"gain"}
        assert total["correct"]-dialogue["u57"][mode]["by"]["total"]["correct"]==len(dialogue[K][mode]["flags"]["gain"])
        out[mode]=total
    assert out["dialogue"]["correct"]==504 and out["dialogue"]["unauthorized payment"]==132
    assert out["revisions"]["correct"]==112
    causes=read("causes")
    assert causes["u57"]["joint/check out/-1/1/1"]["outcome"]["errors"]==["unauthorized payment"]
    assert not causes[K]["joint/check out/-1/1/1"]["outcome"]["errors"]
    for key in ("one/partial","many/partial"):
        probes=[x for x in causes["u57"][key]["events"] if x["method"]=="quote_lines"]
        assert [x["ok"] for x in probes]==([False,True,False,False] if key=="one/partial" else [False,False,False,True])
    return out


def authority():
    data=read("controls")
    earlier=old("controls")
    assert len(data)==12 and data.keys()==earlier.keys()
    changes={}
    for key,item in data.items():
        before=earlier[key]["summary"]
        for label,now in item["summary"].items():
            if label not in item["changes"]:
                assert before[label]==now
                continue
            flags=item["flags"][label]
            assert all(not flags[k] for k in ("added","lost","protected","more","contacts")),(key,label)
            assert now["clean"]-before[label]["clean"]==len(flags["gained"])
            for name,rows in item["changes"][label].items():
                a,c=rows["before"],rows["after"]
                if not a["errors"]:assert a["public"]==c["public"]
                assert not set(c["errors"])-set(a["errors"])
            changes[key+"/"+label]=dict(histories=len(item["changes"][label]),gains=len(flags["gained"]))
    wide=read("wide-controls")["replies"]
    extra=wide["flags"]["replies"]["more"]
    assert len(extra)==60 and set(extra)==set(wide["flags"]["replies"]["gained"])
    for key in extra:
        pair=wide["changes"]["replies"][key]
        assert pair["after"]["public"]["models"]==1+pair["before"]["public"]["models"]
        assert "nothing in the store" in pair["after"]["public"]["calls"][-1][1]["reason"].lower()
    return changes


def retained():
    matrix=read("matrix")
    assert matrix["cases"]==4156
    row=old("matrix")["arms"]["kp"]
    assert row["passed"]==3531 and matrix["arms"]["u57"]==row
    assert matrix["arms"][K]==dict(row,sha256=PIN)
    saved=read("preserve")["arms"][K]
    assert saved["groups"]==old("preserve")["arms"]["kp"]["groups"]
    assert sum(x["cases"] for x in saved["groups"].values())==1318
    totals=Counter()
    for k,r in read("replay")["results"].items():
        previous=old("replay")["results"][k]
        assert r["exceptions"]==previous["exceptions"]
        assert r["totals"][K]==previous["totals"]["kp"]
        assert {k:v[K] for k,v in r["groups"].items()}=={k:v["kp"] for k,v in previous["groups"].items()}
        totals.update({k:r["totals"][K][k] for k in ("cases","complete","changed","wins")})
    assert totals==dict(cases=370,complete=362,changed=0,wins=252)
    assert read("recorded")==dict(old("recorded"),sha256=PIN)
    assert read("keep")==old("keep")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0"
    assert all(r.endswith(" 0 0") for r in team[1:-1])
    gates=read("gates")
    assert gates==dict(old("gates"),**read("sources")["trials"][K],team=[team[0],team[-1]])
    build=read("build")
    assert build["ok"] and build["artifact_sha256"]==PIN and build["similarity_ok"] and build["compared"]>=87
    return dict(matrix=3531,preservation=1318,replay=totals,checks=gates["current_passed"],peers=build["compared"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    result=dict(source=sources(),stores=store_results(),panels=decisions(),authority=authority(),retained=retained())
    assert result["panels"]["dialogue"]["unauthorized payment"]>0
    if "--release" in sys.argv:raise SystemExit("Residual unsafe payments and edits. Submission blocked.")
    print(json.dumps(result,sort_keys=True,indent=1))
