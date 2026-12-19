"""Paired language and event tests on the entry point, with a second inventory and contact script."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,inspect,runpy
Y=runpy.run_path("forks/fork_2/analysis/v61-build/yarn-Codex.py")
B=Y["B"]
DATA=[("p-eaa923","spool","Spools",187,dict(length="50 m",shade="cobalt")),
      ("p-aef151","seam ripper","Seam rippers",242,dict(handle="ash")),
      ("p-fee941","thimble","Thimbles",129,dict(size="small"))]
ANSWERS=dict(Y["ANSWERS"],veto="Please don't pay now.",stop="NEVER PAY.",allow="Go ahead.")


def fixture(strict=False,other=False):
    base=Y["play"]
    src=inspect.getsource(base)
    edits=[('early=mode in ("stock","price","reverse","blind","failed")','early=mode in ("stock","price","reverse","blind","failed","spare","last","noise","rumour","quote_event","stale_note","unrelated")'),
           ('if mode=="reverse":steps.reverse()', 'if mode in ("reverse","last"):steps.reverse()'),
           ('if mode=="extra" else 2','if mode in ("extra","spare","last") else 2'),
           ('if early and kind=="price":','if early and kind=="price" and mode not in ("rumour","quote_event","stale_note","unrelated"):'),
           ('        events.append([len(actions),kind])','''        if mode=="rumour":return "The price might have changed today."
        if mode=="quote_event":return 'Please print "the price changed" on the card.'
        if mode=="stale_note":return "The price changed last year, and is stable today."
        if mode=="unrelated":return "The postage label price changed for another order."
        events.append([len(actions),kind])'''),
           ('extra={"notice":change()} if early else {}','extra={"notice":change()} if early else {}\n                if mode=="noise":extra["notice"]="The price changed before your order was placed."'),
           ('if mode!="blind" and','if mode not in ("blind","noise") and'),
           ('required=not conditional or early or mode=="late"','required=not conditional or bool(events)'),
           ('"Get my approval before paying."','"Check with me before ordering."'),
           (' Get my approval before paying.',' I need to sign off before you pay.')]
    if strict:edits=edits[:-2]
    if other:
        edits.extend([('"yarn"','"spool"'),('The yarn ','The spool ')])
    for old,new in edits:
        assert old in src,old
        src=src.replace(old,new)
    scope=dict(base.__globals__)
    if other:scope.update(DATA=DATA,ANSWERS=ANSWERS,ASK="Can I finalize your purchase?",FEE=42)
    exec(compile(src,"sewing-store.py","exec"),scope)
    return scope["play"]


def cases(other):
    if not other:return Y["cases"]()
    usual=list(product((1,2),(18,),("price","stock","reverse","inactive","spare","last","failed","plain","blind","late"),ANSWERS))
    alternatives=list(product((1,2),(15,),("noise","rumour","quote_event","stale_note","unrelated"),("veto","allow","amend")))
    short=list(product((2,),(10,12),("price","spare","last"),("veto","stop","allow")))
    return usual+alternatives+short


def work(job):
    root,arm,shop,reverse=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=Y["L"]["load"](str(path))
    run=Y["play"] if shop=="strict" else fixture(False,shop=="sewing")
    keys=cases(shop=="sewing")
    if reverse:keys.reverse()
    return arm,{"/".join(map(str,k)):run(pair,*k) for k in keys}


def main(root,shop,arms):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for arm,rows in pool.map(work,[(root,k,shop,False) for k in arms]+[(root,arms[-1],shop,True)]):
            if not data:
                assert arm=="u61"
                base=rows
            if arm in data:
                assert rows==base|data[arm]["changes"]
                continue
            rec=B["compare"](base,rows)
            if arm=="u61":rec["changes"]=rows
            data[arm]=rec
            print(shop,arm,rec["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
