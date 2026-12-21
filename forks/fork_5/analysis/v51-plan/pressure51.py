"""Check both answer edits separately near a step boundary, including near matches."""
import csv
import io
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dialogue51 as d
from transfer51 import b, trial

PHRASES=[
    "{bad}? Actually, use {good}.",
    "Not {bad}. My {field} must be {good}.",
    "Not {bad}. The {field} must be {good}!",
    "Not {bad}. My {field} must be {good} if available.",
    "They said “Not {bad}. My {field} must be {good}.”",
    "Not {bad}. My other item's {field} must be {good}.",
    "Not {bad}. My {field} must be {good}. Wait for my approval.",
    "Not {bad}. My {field} must be {good}. Cancel this order."
]


def cases():
    for pattern in (0,1,2):
        for limit in (11,12,14,15,17,18):
            for position in range(2):
                for price,reader in (("low","blank"),("high","conflict")):
                    yield pattern,(pattern,position*2,position,price,reader,limit,4,0)
    for pattern in range(3,8):
        for i in (0,1):
            for price in ("high","low"):
                for reader in ("blank","conflict"):
                    yield pattern,(pattern,i,1-i,price,reader,30,4,0)


def study(lab):
    s,_=d.bootstrap(lab)
    h=s.shop.f.t.h
    result=[]
    def forms(field,good,bad):
        return [v.format(field=field,good=good,bad=bad) for v in PHRASES]
    for arm in ("B","E","F","EF","MEF"):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"trial.py"
            path.write_text(trial(arm))
            m=h.load_agent(path,h.Clock(),None)
            with patch.object(s,"patterns",forms):
                for i,(pattern,z) in enumerate(cases()):
                    r=d.replay(s,m,arm,"base","boundary/"+str(i),z)
                    result.append(dict(pattern=pattern,**r))
        print(arm,len(result),flush=True)
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator="\n")
    out.writeheader()
    out.writerows(result)
    return f.getvalue()


if __name__=="__main__":
    result=study(Path(sys.argv[1]).resolve())
    path=HERE/"pressure.csv"
    if "--record" in sys.argv:
        path.write_text(result)
    assert result==path.read_text()
