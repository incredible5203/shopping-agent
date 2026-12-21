"""Replay each nominated question rule against intact transfer, safety and revision controls."""
from pathlib import Path
import tempfile
from unittest.mock import patch
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import space53 as space
from space53 import b
import questions53 as q
import replay52 as rel
import deliver52 as delivery
N_SHA="a3eccc8a2390ce3f50e8d8d0fe1e146c522609c01f3d0c2eabb9e7983fbbf87c"

def selected():
    code=q.program("N")
    assert len(code.encode())==898584 and b.digest(code.encode())==N_SHA
    return code

def check(lab,part,src,tag="N"):
    sha=b.digest(src.encode())
    reference=rel.expected()
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        path.write_text(src)
        if part=="challenge":
            import challenge50 as ch
            def load(name):
                assert name==path and path.read_text()==src
                return src
            with patch.multiple(ch.b,source=load,approved=lambda:src,SHA=sha):
                records=ch.evaluate(path,lab)
            result=rel.digest(records)
            assert result==reference["transfer"]["challenge"]
        elif part=="revision":
            result=rel.states(path)
            assert result==reference["states"]
            data=delivery.load(path)
            assert data==json.loads((b.HERE/"delivery.json").read_bytes())["agent.py"]
            result=dict(result,delivery=rel.digest(data))
        else:
            assert part in ("shared","dialogue","transfer")
            result=q.f.first.compare(lab,part,tag,lambda:src)["records"]
        assert path.read_text()==src
    return dict(control=b.SHA,bytes=len(src.encode()),sha256=sha,part=part,records=result)

if __name__=="__main__":
    assert __debug__ and b.source("agent.py")==b.source("dist/agent.py")==space.original()
    lab,part=sys.argv[1:3]
    result=check(Path(lab).resolve(),part,selected())
    out=HERE/("trial-"+part+".json")
    if "--record" in sys.argv:out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    assert result==json.loads(out.read_bytes())
    print("verified",part,N_SHA)
