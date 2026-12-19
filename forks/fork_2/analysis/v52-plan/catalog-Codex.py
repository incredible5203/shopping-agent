"""Vary product evidence independently of names, catalog composition and arrival order."""
from collections import Counter
from itertools import product
from pathlib import Path
import copy, json, runpy, sys

S=runpy.run_path(str(Path(__file__).with_name("stores-Codex.py")))
F=S["F"]["F"]
SHAPES=("category","renamed","unknown","sparse","late","misleading","details","no_kind")


def run(agent,world,shape,rev,policy):
    visible,wanted=S["WORLDS"][world]
    if rev:visible=visible[::-1]
    items=S["ITEMS"]
    rows=[]
    for i in visible:
        sku,kind,shelf,price,facts=items[i]
        row=S["LIB"]["listing"](sku,shelf,price,{**facts,"color":"blue"})
        row.update(merchant="Outlet",currency="USD")
        if shape=="renamed":row["rack"]=row.pop("category")
        if shape in ("unknown","no_kind") or (shape=="sparse" and i==next(iter(wanted))):del row["category"]
        if shape=="no_kind":row["title"]="Blue listing with more technical information in the separate details panel"
        if shape=="misleading":
            row["rack"]=row.pop("category")
            row["category"]="Warehouse"
        rows.append(row)
    store=F["Store"]([])
    lines=[(items[i][1],items[i][2],qty,["color: blue"]) for i,qty in wanted.items()]
    ep=F["episode"](*agent,store,lines,budget=5000)
    ep.request="Buy "+" and ".join(x[0] for x in lines)+" in blue."
    ep.id_key="item_id"
    store.listings={r["item_id"]:r for r in rows}
    keys=[]
    for j,row in enumerate(rows):
        partial={k:v for k,v in row.items() if k!="attributes" and (k!="category" or shape not in ("late","details"))}
        ep.absorb({"results":[partial]})
        keys.append(ep.category_key())
    first=keys[-1]
    if policy=="lock":ep.category_key=lambda:first
    for row in rows:
        if shape=="details":
            ep.absorb({k:v for k,v in row.items() if k!="attributes"})
            ep.absorb({k:row[k] for k in ("item_id","attributes")})
        else:ep.absorb(row)
        keys.append(ep.category_key())
    if policy=="only_named" and ep.category_key() not in ("category","department","aisle"):
        ep.category_key=lambda:None
    ep.adopt_labels()
    per=[ep.proven_candidates(i) for i in ep.item_numbers()]
    expected={items[i][0]:qty for i,qty in wanted.items()}
    picks=ep.proven_basket()
    assert not store.calls
    state="unproven" if not picks else "exact" if picks==expected else "wrong"
    if shape=="no_kind":
        # With both the kind and name withheld, an accidental match cannot establish fitness.
        state="unsupported" if picks else "withheld"
    return dict(shape=shape,keys=keys,chosen=ep.category_key(),pools=per,plan=picks,
                expected=expected if shape!="no_kind" else None,state=state,
                available=len(ep.full),adopted=ep.adopted)


def main(root):
    data={}
    for arm in ("u51","ab"):
        agent=F["load"](str(root/"arms"/(arm+".py")))
        cases={f"{w}/{shape}/{int(rev)}/{policy}":run(agent,w,shape,rev,policy)
               for w,shape,rev,policy in product(S["WORLDS"],SHAPES,(False,True),("normal","lock","only_named"))}
        if arm=="u51":data=cases
        assert data==cases
    table={}
    for k,row in data.items():
        w,shape,r,policy=k.split("/")
        table.setdefault(shape+"/"+policy,Counter())[row["state"]]+=1
    return dict(rows=data,counts=table,identical=["u51","ab"])


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
