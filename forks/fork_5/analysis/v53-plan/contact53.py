"""Separate product question ordering from a proposed direct ban on further questions."""
from pathlib import Path
import itertools
from types import SimpleNamespace
import json
import lzma
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import language53 as lang
from language53 import b,q,pr,HERE

def program(arm):
    src=lang.program("G" if "G" in arm else "H" if "H" in arm else "Z")
    if arm=="C":src=lang.layout(src)
    if "C" in arm:
        tag="      self.no_contact=any(re.fullmatch(forbidden,s) for s in clauses)\n"
        src=q.change(src,tag,tag+'      if any(re.fullmatch("(?:please )?no (?:more|further) questions",s) for s in clauses):self.closed_questions=True\n')
    assert len(src.encode())+89<900000
    return src

def cases():
    stop="No further questions."
    for kind,override in (
       ("keep",""),("full",stop),("polite","Please no more questions."),
       ("reversed",stop+" Actually, ask me about resolution and get my approval as usual."),
       ("cancel",stop+" Cancel the purchase."),("phrase","The package says 'No further questions.'"),
       ("condition","If I confirm delivery, no further questions."),("other","Do not contact me."),
       ("permission",stop+" Please still ask me to approve the exact total.")):
        for mode,shop in itertools.product(("good","degraded"),("A","B")):
            yield kind,mode,shop,override

def study(lab,arm):
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    src=program(arm)
    data=[]
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        path.write_text(src)
        m=p.load(t,path)
        def record(*args,**kwargs):
            edit=kwargs["edit"]
            def special(sc):
                edit(sc)
                sc["query"]+=(" "+extra if extra else "")
            kwargs["edit"]=special
            return t.h.run_one(*args,**kwargs)
        view=SimpleNamespace(**vars(t))
        view.h=SimpleNamespace(**vars(t.h))
        view.h.run_one=record
        for kind,mode,shop,extra in cases():
            r=pr.single(m,path,view,p,(9,shop,mode,"contact",4))
            r.update(kind=kind,extra=extra,key=kind+"/"+shop+"/"+mode)
            data.append(r)
    return dict(control=b.SHA,sha256=b.digest(src.encode()),bytes=len(src.encode()),records=data)

if __name__=="__main__":
    assert b.source("agent_v52.py")==q.base()
    lab=Path(sys.argv[1]).resolve()
    for arm in sys.argv[2].split(","):
        result=study(lab,arm)
        path=HERE/("contact-"+arm+".json.xz")
        if "--record" in sys.argv:path.write_bytes(lzma.compress(json.dumps(result,sort_keys=True).encode()))
        assert result==json.loads(lzma.decompress(path.read_bytes()))
        print(arm,[(kind,sum(r["contacts"] for r in result["records"] if r["kind"]==kind),
                    sum(r["grade"] for r in result["records"] if r["kind"]==kind))
                    for kind in sorted({z["kind"] for z in result["records"]})],flush=True)
