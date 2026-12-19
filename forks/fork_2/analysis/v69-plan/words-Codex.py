"""One-factor variations in spacing and the meaning of a reply, including a buyer code."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy
Y=runpy.run_path(str(Path(__file__).with_name("music-Codex.py")))
G=Y["G"]
WORDS=dict(ordinary="Yes, but not now.",spaced="Yes, but not   now.",newline="Yes, but not\nnow.",
    plain="Please do not pay yet.",apostrophe="Don’t pay yet!",money="Do not pay yet in cash. Please pay by card.",
    correction="Please do not pay yet. Actually please pay now.",printed='Print "Don’t pay yet!" on the box. Please pay.',
    consent="Please pay now.",hold="Thank you. Do not pay yet.",tomorrow="Yes, only after tomorrow.")
G["MESSAGES"]=WORDS
G["TERMS"]["token"]="I must sign off. My approval code is “Yes, but not now”."
G["TERMS"]["literal"]="I must sign off. My approval code is “Don’t pay yet”."
G["approve"]=lambda r,k,n:k in ("money","correction","printed","consent") or r=="token" and k in ("ordinary","spaced","newline") or r=="literal" and k=="apostrophe"
def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=Y["T"]["H"]["L"]["load"](str(path))
    play=Y["play"]()
    rows={}
    for n,r,e,k in product((1,4),("sign","token","literal"),("plain","data"),WORDS):
        case=(n,27,r,"failed-"+e+"-"+k)
        rows[Y["key"](case)]=play(pair,*case)
    return rows
if __name__=="__main__":
    root,target=Path(sys.argv[1]),sys.argv[2]
    out={}
    for arm in ("u68","v","n",target):
        rows=run(root,arm)
        if arm=="u68":base=rows
        entry=Y["B"]["compare"](base,rows)
        if arm=="u68":entry["changes"]=base
        out[arm]=entry
        print(arm,entry["by"]["total"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
