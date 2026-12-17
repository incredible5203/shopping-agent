"""Check superficially similar cart operations and the lifetime of preview state."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"challenge-Codex.py"))
D=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
BASE=HERE.parents[1]/"agent_v26.py"


def carts(path):
    agent=D["F"]["load"](str(path))
    out=[]
    for batch in (None, [], [{"one":1}], [{"one":1},{"two":2}]):
        for keep in (1, 25):
            for fault in ("none","invalid","no reply","cart failed","finished"):
                results=[]
                for name in ("run_cart","set_cart"):
                    ep,shop=D["setup"](agent,"Buy one cardigan.",[],[],limit=0)
                    trace=[]
                    ep.cart_calls=lambda *args:deepcopy(batch)
                    ep.cart_args=lambda tool,args:(args,fault=="invalid")
                    def dispatch(tool,args):
                        trace.append(args)
                        if fault=="finished":
                            ep.env.finished=True
                        if fault!="no reply":
                            return {"observation":{}}
                    ep.act=dispatch
                    ep.note_cart=lambda *args:fault!="cart failed"
                    success=ep.run_cart({},[],keep) if name=="run_cart" else ep.set_cart({},keep)
                    assert not ep.buys and not shop.writes and not ep.cost
                    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
                    results.append((success,trace))
                out.append((batch,keep,fault,results))
    delta=[r for r in out if r[-1][0]!=r[-1][1]]
    assert delta and all(r[0]==[] and r[1]==1 and r[-1]==[(True,[]),(False,[])] for r in delta)
    return dict(pairs=len(out),mismatches=len(delta),different_on="empty plan with reserve available",
                run_cart=True,set_cart=False,digest=sha256(json.dumps(out).encode()).hexdigest())


def capacity(text):
    m=C["load"](text)
    calls=Counter()
    for name in ("_numeric","_integer","_scalar"):
        def monitor(x,fn=getattr(m,name),key=name):
            calls[key]+=1
            return fn(x)
        setattr(m,name,monitor)
    states=[]
    for count in (0,2,4096):
        a=C["fixture"](m,["closure: buckle"])
        a.bindings={("section","property",str(i),1,0):["field"] for i in range(count)}
        a.trace.extend({"kind":"checkpoint","position":i} for i in range(2*count))
        old_cache,events=deepcopy(a.bindings),deepcopy(list(a.trace))
        old=deepcopy((a.full,a.cart_lines,a.cost,a.calls,a.msg_used,a.buys))
        received=[]
        def read(route,body):
            assert route=="/environment/call" and not received
            received.append(body["action"]["name"])
            observed=[{**a.rows[i],"facts":{"closure_style":"buckle","finish":"linen"}}
                      for i in body["action"]["args"]["ids"]]
            return SimpleNamespace(data=dict(observation=observed,step=1,finished=False),error=None)
        m._env=SimpleNamespace(post_verbose=read)
        note=a.compare_gap()
        assert note and "N-730" in note and not a.compare_gap() and a.step==1
        assert old==(a.full,a.cart_lines,a.cost,a.calls,a.msg_used,a.buys)
        assert events==a.trace and old_cache==a.bindings
        assert received==["lookup_group"]
        states.append(dict(keys=count,events=len(events),extra_store_steps=a.step,
                 model_calls=a.calls,contacts=a.msg_used,purchases=a.buys,
                 mapping_copy_bytes=sys.getsizeof(a.bindings.copy()),list_copy_bytes=sys.getsizeof(a.trace.copy())))
    for case in C["cases"]():
        C["exercise"](m,case)
    # Exercise integral ID and paging logic separately if the synthetic product
    # format contains no numeric IDs. These controls are local shape checks.
    live_counts=dict(calls)
    assert m._id_texts({"name":"wood box","id":123})["id"]=="123"
    assert m._id_texts({"name":"wood box","id":False})["id"] is False
    return dict(preview_containers=states, guard_calls_in_preview_suite=live_counts,
                guard_calls_with_id_probe=dict(calls))


def main(path):
    space=json.loads((HERE/"space-Codex.json").read_bytes())
    assert sha256(path.read_bytes()).hexdigest()==space["arms"]["selected"]["sha256"]
    result=carts(BASE)
    assert carts(path)==result
    return dict(stamp=space["arms"]["selected"], cart_loop=result, capacity=capacity(path.read_text()))


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
