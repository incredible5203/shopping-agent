"""Preserve original cancellation witnesses, plus contracts disclosed at different times."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import sys,json,runpy
P=Path("forks/fork_2/analysis/v65-plan")
T=runpy.run_path(str(P/"cancel-Codex.py"))
L,R=T["L"],T["R"]
HIGH,LOW,C,Q=L["HIGH"],L["LOW"],L["C"],L["Q"]
CODE="If I later say ‘I prefer amber’ after cancelling, put the items in my cart without paying."
ALT=(L["M"],CODE)
NEW={
 "natural":(HIGH,"stop",C,(Q,"I prefer indigo.")),
 "textile":(HIGH,"stop",C,(Q,"I prefer deep rose cotton.")),
 "denial":(HIGH,"stop",C,(Q,"I withdraw my approval!")),
 "revoke":(LOW,"stop",C,(Q,"I revoke permission.")),
 "explain":(HIGH,"stop",C,(Q,"Which shade works best?")),
 "color":(HIGH,"stop",C,(Q,"Coral.")),
 "copy":(HIGH,"stop",C,(Q,'Engrave "Please pay now" on the box.')),
 "direct":(HIGH,"prepare",C,(Q,"Please add these again without paying.")),
 "resume":(HIGH,"prepare",C,(Q,"I prefer refilling my cart.")),
 "open token":(HIGH+" "+CODE,"prepare",C,(Q,"I prefer amber.")),
 "learned token":(HIGH,"prepare",ALT,C,(Q,"I prefer amber.")),
 "other answer":(HIGH,"stop",ALT,C,(Q,"I prefer ivory.")),
 "blocked purchase":(LOW,"prepare",C,L["R"]),
 "new purchase":(HIGH,"buy",C,L["R"]),
 "fresh":(HIGH,"buy",L["G"]),
 "failed":(HIGH,"stop",C,(Q,{"sent":False,"reply":"I prefer amber."})),
 "merchant":(HIGH,"stop",C,(Q,{"author":"merchant","reply":"I prefer amber."})),
 "nested":(HIGH,"stop",C,(Q,{"data":{"reply":"I prefer indigo."}}))}
ARMS="u65 packed prefer withdraw bare initial whole wholeny stay c n y ny cn cy cny".split()


def fresh(path):
    pair=L["I"]["SHOP"]["load"](str(path))
    fn=L["I"]["exercise"]
    fn.__globals__.update(CASES=NEW,PRICE=[("p-e3284a","case","Cases",282),("p-20946f","ring","Rings",89),("p-bd8292","strap","Straps",129)])
    rows={}
    for rule,n,filled,route in product(NEW,(1,3),(0,1),("direct","finish")):
        row=fn(pair,rule,n,filled,route,int(route=="finish" and not filled))
        rows[f"{rule}/{n}/{filled}/{route}"]=row
    return json.loads(json.dumps(rows))


def work(job):
    root,arm=job
    _,rows=T["work"](job)
    rows["fresh"]=fresh(root/"arms"/(arm+".py"))
    return arm,rows


def main(root):
    data={}
    previous=json.loads((P/"cancel-Codex.json").read_bytes())["u64"]
    with ProcessPoolExecutor(4) as pool:
        for arm,rows in pool.map(work,[(root,k) for k in ARMS]):
            if arm=="u65":base=rows
            out={}
            for mode,results in rows.items():
                assert set(results)==set(base[mode])
                r=R["compare"](results,base[mode])
                if arm=="u65":
                    if mode=="fresh":r["changes"]=results
                    else:assert r["digest"]==previous[mode]["digest"]
                if arm in ("packed","n","y","ny"):assert results==base[mode],(arm,mode)
                out[mode]=r
                if arm=="u65" or r["changes"]:print(arm,mode,r["by"]["total"],{k:len(v) for k,v in r["flags"].items()},file=sys.stderr,flush=True)
            data[arm]=out
    for arm in ("cn","cy","cny"):assert data[arm]==data["c"]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
