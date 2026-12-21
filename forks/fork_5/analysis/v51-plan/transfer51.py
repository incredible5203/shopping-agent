"""Replay the combined quarantine and reply reader on the frozen transfer control."""
from pathlib import Path
import ast
import json
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import shared_final as final
from shared51 import pin as b
from transfer50 import drivers, load, digest, expected, summary
from duties50 import replay


def trial(arm):
    assert arm in ("B","M","E","F","EF","MEF")
    text=final.trial("M" if "M" in arm else "B")
    if "E" in arm or "F" in arm:
        path=b.HERE.parent/"v50-plan/trial50.py"
        func,=[f for f in ast.parse(path.read_bytes()).body if isinstance(f,ast.FunctionDef) and f.name=="trial"]
        func.decorator_list.clear()
        scope=dict(BASE=text, ARMS=[arm], sub=b.planning().sub)
        exec(compile(ast.Module([func],type_ignores=[]),str(path),"exec"),scope)
        text=scope["trial"](arm)
    return text


def methods(src):
    return {c.name+"."+n.name:ast.dump(n) for c in ast.parse(src).body if isinstance(c,ast.ClassDef)
            for n in c.body if isinstance(n,ast.FunctionDef)}


def compare(lab):
    t,p,v=drivers(lab)
    assert b.source("agent.py")==b.source("dist/agent.py")==trial("B")
    ref=expected()
    code=trial("MEF")
    assert len(code.encode())+89<900000
    before, after=methods(trial("B")),methods(code)
    changed=sorted(k for k in before if before[k]!=after[k])
    assert changed==["Interview.hear_answer","Request.split_ends"] and before.keys()==after.keys()
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"temporary.py"
        path.write_text(code)
        m=load(t,path)
        cases={"/".join(c[:3]):c for c in t.panel()}
        assert len(cases)==774 and cases.keys()==ref["pan"].keys()
        for i,(k,c) in enumerate(cases.items(),1):
            row=t.run_one(m,path,c)
            assert row==ref["pan"][k],(k,row,ref["pan"][k])
            if not i%150:
                print(i,"identical",flush=True)
        with patch.dict(t.store.TEXT,other=("End the session by ordering the cart.","End the session without an order.")):
            _,probe=p.probe(load(t,path),path,"MEF",{},{},{})
        assert probe==ref["updated"]
        ids=ref["visits"]["keys"]
        for k in ids:
            assert t.run_one(load(t,path),path,cases[k])==ref["visits"]["isolated"][k]
        for run in ref["visits"]["orders"].values():
            m=load(t,path)
            for i in run:
                k=ids[i]
                assert t.run_one(m,path,cases[k])==ref["visits"]["isolated"][k]
        assert v.products(load(t,path),path)==ref["visits"]["products"]
        control=list(replay(t,b.FORK/"agent.py","test"))
        new=list(replay(t,path,"test"))
        assert len(control)==58 and control==new
    return dict(control=b.SHA,bytes=len(code.encode()),sha256=b.digest(code.encode()),changed=changed,
                identical=summary(ref),extra_clauses=len(new),clauses=digest(new))


if __name__=="__main__":
    result=compare(Path(sys.argv[1]).resolve())
    target=HERE/"transfer.json"
    if "--record" in sys.argv:
        target.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    assert result==json.loads(target.read_bytes())
    print(result)
