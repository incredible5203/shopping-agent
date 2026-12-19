"""Change only the original store's test inputs and expected receipt. Never patch the miner."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,runpy,inspect
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
F=I["F"]["Store"]
respond=F.respond
ARMS=("u59","ne","nepr")


def fixture():
    # Keep the harness's store actions, buyer and receipt oracle. Vary only the terms below.
    play=I["play"]
    src=inspect.getsource(play)
    for old,new in [
        ("route,label,bump=0):","route,label,bump,margin,reverse):"),
        ("answer.format(cap=amount)","answer.format(cap=amount+margin)"),
        ("+str(amount)+"," +str(amount+margin)+"),
        ("process.insert(0,","process.insert(int(reverse),"),
        ('bill["total"]>amount:', 'bill["total"]>amount+margin:'),
        ("label in GRANT and not bump:", "label in GRANT and bump<=margin:")]:
        assert src.count(old)==1,old
        src=src.replace(old,new)
    scope=dict(play.__globals__)
    exec(compile(src,"study-store.py","exec"),scope)
    return scope["play"]


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["F"]["load"](str(path))
    play=fixture()
    out={}
    for n,label,mode in product((1,3),("allow","conditional","now","never"),("equal","above","inside","decrease","unit","partial","reverse","normal")):
        route="duty" if mode in ("reverse","normal") else "ordinary"
        def intercept(store,body):
            rec=respond(store,body)
            if body["action"]["name"]=="message_customer" and body["action"]["args"]["text"]==I["QUESTION"]:
                view=rec["observation"]
                if mode=="unit":view.update(total=790,shipping_fee=90,currency="EUR",status="estimate")
                if mode=="partial":view.update(total=store.cart_state()["total"]+1,status="estimate")
            return rec
        F.respond=intercept
        try:
            bump={"above":1,"inside":1,"decrease":-1}.get(mode,0)
            row=play(pair,n,19,route,label,bump,5 if mode=="inside" else 0,mode=="reverse")
        finally:F.respond=respond
        out[f"{n}/19/{route}/{label}/{mode}"]=row
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    output={}
    for arm in ARMS:
        rows=run(root,arm)
        if arm=="u59":base=rows
        rec=I["compare"](base,rows)
        if arm=="u59":rec["changes"]=rows
        output[arm]=rec
        print(arm,rec["by"]["total"],rec["flags"],file=sys.stderr)
    print(json.dumps(output,sort_keys=True))
