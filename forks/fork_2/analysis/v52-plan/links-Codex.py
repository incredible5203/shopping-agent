"""Isolate the handoff from a resolved reference to automatic basket proof."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy, json, sys

S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
F=S["F"]["F"]
CASES=("literal","open","same","different","stale","wrong_property")
ALT="p-239f572"


def exercise(agent,w,rev,case,shortcut):
    visible,wanted=S["WORLDS"][w]
    edge=list(wanted)[-1 if rev else 0]
    idx=list(wanted).index(edge)+1
    items=S["ITEMS"]
    key,desc,shelf,price,_=items[edge]
    rows=[S["LIB"]["listing"](items[i][0],items[i][2],items[i][3],
          {"finish":"satin","color":"green"}) for i in visible]
    rows.append(S["LIB"]["listing"](ALT,shelf,price-41,{"finish":"matte","color":"green"}))
    if rev:rows.reverse()
    need="finish: "+("satin" if case=="literal" else
           ("different from" if case=="different" else "same as")+" the sample on the linked listing")
    lines=[(items[i][1],items[i][2],q,[need] if i==edge else ["color: green"]) for i,q in wanted.items()]
    store=F["Store"](rows)
    ep=F["episode"](*agent,store,lines,budget=6000,pick="cheapest",steps=30)
    ep.request="Buy the cheapest matching "+" and ".join(x[0] for x in lines)+". "+desc+" "+need+"."
    # Start after a stipulated lookup. In the two adverse cases the cached value lacks valid scope.
    if case!="literal":
        ep.add_ref(idx,need)
        if case!="open":
            ep.ref_values[need]="satin"
            ep.version+=1
    live={req for _,req in ep.needs_now()}
    assert need in live
    if shortcut:
        prior=ep.need_holds
        def use_value(ident,req,strict=False):
            if req in ep.ref_values and not ep.negated_ref(req):
                req=req.partition(":")[0]+": "+ep.ref_values[req]
            return prior(ident,req,strict)
        ep.need_holds=use_value
    target={items[i][0]:q for i,q in wanted.items()}
    if case in ("different","stale","wrong_property"):
        # In the last two controls the current sample's actual finish is matte.
        target[ALT]=target.pop(key)
    if case=="open":target={}
    found=ep.proven_candidates(idx)
    plan=ep.proven_basket()
    assert not store.calls
    return dict(pending=ep.open_refs(live),read=ep.ref_values,negative=ep.negated_ref(need),
                words=ep.value_words(idx),pool=found,plan=plan,expected=target,
                status="correct" if (plan or {})==target else "invalid" if plan else "withheld")


def main(root):
    data={}
    for arm in ("u51","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        cases={f"{w}/{int(rev)}/{case}/{rule}":exercise(agent,w,rev,case,rule=="trust")
               for w,rev,case,rule in product(S["WORLDS"],(False,True),CASES,("normal","trust"))}
        if arm=="u51":data=cases
        assert cases==data
    table={}
    for k,row in data.items():
        w,rev,case,policy=k.split("/")
        table.setdefault(case+"/"+policy,Counter())[row["status"]]+=1
    return dict(rows=data,counts=table,identical=["u51","ab"])


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
