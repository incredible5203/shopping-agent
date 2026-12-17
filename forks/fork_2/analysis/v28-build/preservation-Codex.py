"""Reproduce the v26 checks with their original assertions and account for five intended differences."""
import ast
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
P=runpy.run_path(str(HERE.parent/"v28-plan/preservation-Codex.py"))
G, V, BASE, read, digest = [P[k] for k in ("G","V","BASE","read","digest")]
OLD=P["P"]["OLD"]
D=runpy.run_path(str(OLD/"decisions-Codex.py"))
PINS=read(HERE/"source-Codex.json")


def legacy(source, reference, paid):
    old=D["legacy"](BASE)
    new=D["legacy"](source)
    assert old["untimed"]==reference["untimed_omissions"]
    differences=[]
    for a,b in zip(old.pop("untimed"),new.pop("untimed"),strict=True):
        assert a["outcome"]=="bought" and a["writes"]==1 and not a["due"]
        assert b==dict(a,outcome="declined",writes=int(a["instruction"]!="Disregard the request."))
        differences.append(dict(before=a,after=b))
    assert len(differences)==5 and old==new
    script=OLD/"decisions-Codex.py"
    tree=ast.parse(script.read_text())
    main,=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=="main"]
    node,=[n for n in main.body if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="cases"]
    scenarios=ast.literal_eval(node.value)
    assert len(scenarios)==19
    states=[]
    for info in G["STATES"]:
        mod,capture=G["capture"](source,paid,info)
        batch=[D["decision"](mod,capture,s) for s in scenarios]
        states.append(dict(cell=info[0],boundaries=len(batch),restrictions=D["raw_controls"](mod,capture),results=batch))
    assert json.loads(json.dumps(states))==reference["states"]
    return dict(omissions=differences,original_controls_identical=list(old),
                state_digest=digest(states),boundaries=sum(row["boundaries"] for row in states),
                raw_restrictions=sum(row["restrictions"] for row in states))


def compare(source, work, paid):
    work.mkdir(parents=True,exist_ok=False)
    pin=sha256(source.read_bytes()).hexdigest()
    assert pin==PINS["trials"]["proposed"]["sha256"]
    assert sha256(BASE.read_bytes()).hexdigest()==PINS["control"]["sha256"]
    baseline,old=P["measure"](BASE,work/"control",paid)

    def launch(family):
        runner=OLD/(family+"-Codex.py")
        result=subprocess.run([sys.executable,"-IB",runner,source,paid],capture_output=True)
        if family=="decisions":
            failure=result.stderr.decode().strip().splitlines()
            line="assert frozen == tested"
            assert result.returncode==1 and failure[-1]=="AssertionError" and line in [s.strip() for s in failure[-3:]],failure
            return dict(original_exit=1,assertion=line,**legacy(source,old[family],paid))
        result.check_returncode()
        data=json.loads(result.stdout)
        if family=="refusal":
            assert data.pop("candidate")==pin
            switch="recover = self.advised_turn!=self.loop_calls"
            assert source.read_text().count(switch)==1
            inverted=source.read_text().replace(switch,"recover = True")
            assert data.pop("ordinary_recovery")==sha256(inverted.encode()).hexdigest()
        else:
            assert data.pop("source")==pin
        if family=="variants":
            assert data["cases"]==list(V["CASES"]) and data["trials"]==264
            assert data["synthetic_state_seeds"]==[int(pin[:12],16)+i for i in range(12)]
            return data
        assert data==old[family],family
        return dict(cases=P["SAVED"]["matched"][family]["cases"],equal=True,sha256=digest(data))

    families=P["P"]["CHECKS"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(families,pool.map(launch,families),strict=True))
    new=results.pop("variants")
    seeds=sorted(set(new["synthetic_state_seeds"]+old["variants"]["synthetic_state_seeds"]))
    assert len(seeds)==24
    pairs={}
    for i,info in enumerate(G["STATES"]):
        before=P["play"](BASE,paid,info,i,old["variants"],seeds)
        assert before==P["play"](source,paid,info,i,new,seeds)
        pairs[info[0]]=dict(identical=len(before),sha256=digest(before))
    assert sum(r["identical"] for r in pairs.values())==528
    assert sha256(source.read_bytes()).hexdigest()==pin
    return dict(control=baseline,tested=pin,results=results,seeds=seeds,paired=pairs)


if __name__=="__main__":
    print(json.dumps(compare(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
