"""Recheck the proposed revision rule on the full comparison including mixed visits and pressure."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import json
import sys
import ast
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import overlap52 as q
from overlap52 import b
sys.path.insert(0,str(b.HERE))
import replay51 as release

ARM="JLK"

def trial():
    source=q.trial(ARM)
    other=b.planning().methods(b.approved())
    methods=b.planning().methods(source)
    assert other.keys()==methods.keys()
    assert [k for k in methods if other[k]!=methods[k]]==["CatalogNotes.note_changes"]
    assert len(source.encode())==899766 and b.digest(source.encode())=="ea99d5397e8fbbe487cfd5cb2dac4d3a077cfd35a3c4d7058617639116cdf17c"
    return source

def compare(lab,part,arm=ARM,build=trial):
    src=build()
    expected=release.expected()
    p=b.planning()
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        path.write_text(src)
        if part=="transfer":
            t,probes,v=p.drivers(lab)
            ref=p.expected()
            m=p.load(t,path)
            tests={}
            for i,case in enumerate(t.panel(),1):
                key="/".join(case[:3])
                r=t.run_one(m,path,case)
                assert r==ref["pan"][key],(key,r)
                tests[key]=r
                if not i%150: print("matched",i,flush=True)
            assert len(tests)==774
            with patch.dict(t.store.TEXT,other=("End the session by ordering the cart.","End the session without an order.")):
                _,result=probes.probe(p.load(t,path),path,arm,{},{},{})
            assert result==ref["updated"]
            keys=ref["visits"]["keys"]
            for k in keys:
                case=next(z for z in t.panel() if "/".join(z[:3])==k)
                assert t.run_one(p.load(t,path),path,case)==ref["visits"]["isolated"][k]
            cases={"/".join(z[:3]):z for z in t.panel()}
            for seq in ref["visits"]["orders"].values():
                m=p.load(t,path)
                for i in seq:
                    k=keys[i]
                    assert t.run_one(m,path,cases[k])==ref["visits"]["isolated"][k]
            assert v.products(p.load(t,path),path)==ref["visits"]["products"]
            clauses=list(p.replay(t,path,"test"))
            assert len(clauses)==58
            result=dict(identical=p.summary(ref),extra=len(clauses),clauses=p.digest(clauses))
            assert all(expected["transfer"][k]==v for k,v in result.items())
        else:
            assert part in ("shared","dialogue")
            result=release.shared(path,lab,b.digest(src.encode())) if part=="shared" else release.dialogue(path,lab)
            assert result==expected[part]
    return dict(control=b.SHA,bytes=len(src.encode()),sha256=b.digest(src.encode()),part=part,records=result)

if __name__=="__main__":
    lab=Path(sys.argv[1]).resolve()
    part=sys.argv[2]
    result=compare(lab,part)
    output=HERE/("proposed-"+part+".json")
    if "--record" in sys.argv:
        output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    assert result==json.loads(output.read_bytes())
    print(part,"verified",flush=True)
