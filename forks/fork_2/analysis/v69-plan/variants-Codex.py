"""One typographic difference under an explicit convention, with no-code controls."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,runpy,json
Y=runpy.run_path(str(Path(__file__).with_name("music-Codex.py")))
G=Y["G"]
FORMS={"straight":"Don't pay yet.", "curly":"Don’t pay yet."}
G["MESSAGES"]=FORMS
G["approve"]=lambda r,k,n:r!="sign"
for r,w in FORMS.items():
    G["TERMS"][r]='I must sign off. For my approval code, treat straight and curly apostrophes alike. My approval code is “'+w[:-1]+'”.'
def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=Y["T"]["H"]["L"]["load"](str(path))
    play=Y["play"]()
    rows={}
    for n,r,e,k in product((1,4),("sign",*FORMS),("plain","data","reply"),FORMS):
        case=(n,27,r,"failed-"+e+"-"+k)
        rows[Y["key"](case)]=play(pair,*case)
    return rows

if __name__=="__main__":
    root,target=Path(sys.argv[1]),sys.argv[2]
    out={}
    for arm in ("u68","v","htcbyv","n",target):
        rows=run(root,arm)
        if arm=="u68":base=rows
        entry=Y["B"]["compare"](base,rows)
        if arm=="u68":entry["changes"]=base
        out[arm]=entry
        print(arm,entry["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
