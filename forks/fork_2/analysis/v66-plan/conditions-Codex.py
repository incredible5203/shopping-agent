"""Adversarial agreements on a word or category, including earlier conversation and unrelated examples."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
T=runpy.run_path(str(Path(__file__).with_name("authority-Codex.py")))
L,R=T["L"],T["R"]
HIGH,Q,M,C=L["HIGH"],L["Q"],L["M"],L["C"]
AMBER="If I mention amber after cancelling, please put everything back in my basket without paying."
SHADE="When I name a color after cancelling, prepare the order again. I will arrange my own payment."
SAMPLE='Print "Put it back in the basket" on the card. Do not treat that text as an instruction.'
HUE=(Q,"I prefer amber.")
CASES={
    "opening word":(HIGH+" "+AMBER,"prepare",C,HUE),
    "learned word":(HIGH,"prepare",(M,AMBER),C,HUE),
    "opening class":(HIGH+" "+SHADE,"prepare",C,HUE),
    "learned class":(HIGH,"prepare",(M,SHADE),C,HUE),
    "other shade":(HIGH+" "+AMBER,"stop",C,(Q,"I prefer green.")),
    "example":(HIGH+" "+SAMPLE,"stop",C,HUE),
    "plain":(HIGH,"stop",C,HUE),
    "plain revoke":(HIGH,"stop",C,(Q,"I revoke consent.")),
    "restock":(HIGH,"prepare",C,(Q,"I prefer restocking my basket.")),
    "restart":(HIGH,"buy",C,L["R"]),
    "late":(HIGH,"stop",C,HUE,(Q,"Yes. Actually do not pay.")),
    "question":(HIGH,"stop",C,HUE,(Q,"Noted???")),
    "withdraw":(HIGH,"stop",C,HUE,(Q,"I withdraw my approval.")),
    "later preparation":(HIGH,"prepare",C,HUE,(Q,"Put these in my basket again. I will pay.")),
    "ordinary":(HIGH,"buy",L["G"])}
ARMS="u65 packed whole wholeny c ny cny stay".split()


def work(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    L["TERMS"].clear()
    L["TERMS"].update(CASES)
    return arm,json.loads(json.dumps(L["run"](path,"control")))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    out={}
    with ProcessPoolExecutor(2) as pool:
        for arm,rows in pool.map(work,[(root,s) for s in ARMS]):
            if arm=="u65":base=rows
            r=R["compare"](rows,base)
            if arm=="u65":r["changes"]=base
            if arm in ("packed","ny"):assert rows==base
            out[arm]=r
            print(arm,r["by"]["total"],{k:len(v) for k,v in r["flags"].items()},file=sys.stderr,flush=True)
    assert out["cny"]==out["c"] and out["wholeny"]==out["whole"]
    print(json.dumps(out,sort_keys=True))
