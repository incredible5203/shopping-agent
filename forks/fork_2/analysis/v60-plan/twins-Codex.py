"""Same unlabelled price fields, different real bills. Inspect a read on a copy of the store."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
I=runpy.run_path(str(A/"v59-build/independent-Codex.py"))
F=I["F"]["Store"]
respond=F.respond


def play(pair,n,route,label,live):
    snapshots=[]
    def intercept(store,body):
        action=body["action"]
        if snapshots and "verification" not in snapshots[-1]:
            before=store.step
            copy=deepcopy(store)
            check=respond(copy,{"action":{"name":"cart_show","args":{}}})
            assert check["step"]==before+1 and store.step==before
            snapshots[-1].update(next=action["name"],verification=check["observation"],step_before=check["step"]-1)
        result=respond(store,body)
        if action["name"]=="message_customer" and action["args"]["text"]==I["QUESTION"]:
            view=store.cart_state()
            if not live:result["observation"].update(shipping_fee=store.fee+1,total=view["total"]+1)
            # The live fixture publishes the actual change immediately after this callback.
            snapshots.append(dict(response=result["observation"],quoted=view["total"]))
        return result
    F.respond=intercept
    try:out=I["play"](pair,n,16,route,label,int(live))
    finally:F.respond=respond
    assert len(snapshots)==1
    item=snapshots[0]
    assert item["response"]["total"]==item["quoted"]+1
    assert item["verification"]["total"]==item["quoted"]+int(live)
    assert item["verification"]["shipping_fee"]==62+int(live)
    return dict(order=out,snapshot=item)


def main(root):
    data={}
    for arm in ("u59","ne","nepr"):
        file=root/"arms"/(arm+".py")
        assert sha256(file.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=I["F"]["load"](str(file))
        result=data[arm]={}
        for n,route,label in product((1,3),("ordinary","duty"),("allow","conditional")):
            stale,live=[play(pair,n,route,label,b) for b in (False,True)]
            assert stale["snapshot"]["response"]==live["snapshot"]["response"]
            assert stale["snapshot"]["next"]==live["snapshot"]["next"]
            assert all(stale["order"][key]==live["order"][key] for key in ("calls","answers","models","amount","cart"))
            assert stale["order"]["errors"]==(["miss"] if arm=="nepr" else [])
            assert live["order"]["errors"]==([] if arm=="nepr" else ["charge"])
            result[f"{n}/{route}/{label}"]=dict(stale=stale,live=live)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
