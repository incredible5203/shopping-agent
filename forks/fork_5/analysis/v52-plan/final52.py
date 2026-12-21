"""Reproduce the full controlled replays with the two extra wording rules."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import wording52 as w
from wording52 import first,b,c,HERE
import visits52
ARM="JLKU"
SIZE=899862
SHA="1e926356804a231820c3ef875b2824b3327327cf9b05d30cf001bcf47e41db60"

def candidate():
    assert b.source("agent_v51.py")==b.approved()
    src=w.trial(ARM)
    assert len(src.encode())==SIZE and b.digest(src.encode())==SHA
    before=b.planning().methods(b.approved())
    after=b.planning().methods(src)
    assert before.keys()==after.keys()
    assert [k for k in before if before[k]!=after[k]]==["CatalogNotes.note_changes"]
    return src

def run(lab,part):
    if part=="visits":
        candidate()
        rows=visits52.run(lab,("B",ARM),w.trial,expanded=True)
        c.save("final-visits.csv",rows,"--record" in sys.argv)
    else:
        data=first.compare(lab,part,ARM,candidate)
        path=HERE/("final-"+part+".json")
        if "--record" in sys.argv:
            path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
        assert data==json.loads(path.read_bytes())
    print(ARM,part,"verified",flush=True)

if __name__=="__main__":run(Path(sys.argv[1]).resolve(),sys.argv[2])
