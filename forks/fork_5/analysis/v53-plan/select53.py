"""Verify the later decision against the first candidate and every protected record."""
from pathlib import Path
import csv
import json
import lzma
import sys
import tempfile
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import language53 as lang
from language53 import b,pr,q,controls
import transfer53 as broad
import questions53_stale as stale

def prior(label):
    return json.loads(lzma.decompress((HERE/("questions53-"+label+".json.xz")).read_bytes()))

def visits(lab,arm):
    with patch.object(q,"program",lang.program),patch.object(q,"report",lambda x:None):
        data=q.visits(lab,[arm])
    with (HERE/"questions53-N.csv").open() as fh:
        ref=list(csv.DictReader(fh))
    for z,r in zip(data,ref,strict=True):
        assert z["key"]==r["key"]
        if arm in ("F","G","H"):assert dict(r,arm=arm)=={k:str(v) for k,v in z.items()},(z["key"],z,r)
    return data

def reserve(lab,arm):
    with patch.object(q,"program",lang.program):
        results=pr.run(lab,[arm])[arm]
    if arm in ("F","G","H"):
        expected=prior("pressure-N")["N"]
        for z,r in zip(results,expected,strict=True):assert z==r,(z["key"],z,r)
    return results

def signed(lab,arm):
    with patch.object(q,"program",lambda _:lang.program(arm)):
        data=stale.check(lab)
    assert data==json.loads((HERE/"questions53-stale.json").read_bytes())
    return data

def verify(lab,part,arm):
    assert q.base()==b.source("agent_v52.py")==b.source("agent.py")==b.source("dist/agent.py")
    src=lang.program(arm)
    if part=="visits":data=visits(lab,arm)
    elif part=="pressure":data=reserve(lab,arm)
    elif part=="snapshots":data=signed(lab,arm)
    elif part=="controls":
        raw=lang.raw(arm)
        with patch.multiple(q,program=lambda a:src,trial=lambda a:raw):
            data=controls.main(lab,[arm])[arm]
        if arm in ("F","G","H"):assert data==prior("controls")["N"]
    else:return broad.check(lab,part,src,arm)
    return dict(control=b.SHA,bytes=len(src.encode()),sha256=b.digest(src.encode()),part=part,records=data)

if __name__=="__main__":
    lab=Path(sys.argv[1]).resolve()
    part,arm=sys.argv[2:4]
    data=verify(lab,part,arm)
    path=HERE/("select-"+arm+"-"+part+".json.xz")
    if "--record" in sys.argv:path.write_bytes(lzma.compress(json.dumps(data,sort_keys=True).encode()))
    assert data==json.loads(lzma.decompress(path.read_bytes()))
    print("verified",arm,part,data["bytes"],data["sha256"])
