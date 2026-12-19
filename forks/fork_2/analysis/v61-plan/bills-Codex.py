"""Paired orders with identical reply metadata and controlled variation of the next quote."""
from pathlib import Path
from itertools import product
from hashlib import sha256
import sys,json,inspect,runpy
B=runpy.run_path("forks/fork_2/analysis/v60-build/bakery-Codex.py")
SCENARIOS=("live","stale","partial_live","partial_stale","failed_live","failed_stale","again","unavailable")
ARMS=("u60","risk","q","qr","wce")


def fixture():
    # Keep identification, listing, cart mutation and contact code from the independently built shop.
    play=B["play"]
    src=inspect.getsource(play)
    edits=[
        ("horizon,mode,label):","horizon,mode,label,scenario):"),
        ("    map_names=","    if scenario=='unavailable':\n        brief['roles']=dict(ROLES,cart_view=None)\n        view['tools']=[t for t in view['tools'] if t['function']['name']!=ROLES['cart_view']]\n    map_names="),
        ('elif name=="cart_show":obs=snapshot()', '''elif name=="cart_show":
                obs=snapshot()
                if any(m["kind"]=="grant" for m in messages):
                    if scenario.startswith("partial"):obs=dict(lines=[],partial=True)
                    if scenario.startswith("failed"):obs=dict(error="Quote unavailable")
                    if scenario=="again":fee=75'''),
        ('if kind==("notice" if mode=="shift" else "grant") and mode in ("shift","late","estimate") and fee==73:',
         'if kind=="grant" and fee==73:'),
        ('if mode=="estimate":obs.update(status="estimate",shipping_fee=fee+2,total=current+2)',
         'if scenario.endswith("stale") or scenario=="again":obs.update(shipping_fee=fee+2,total=current+2)'),
        ('if name=="checkout":\n                bills.append(snapshot())',
         'if name=="checkout":\n                if scenario=="again":fee=75\n                bills.append(snapshot())'),
        ('label in AUTHORIZED and mode not in ("undelivered","shift","late")','label in AUTHORIZED and scenario.endswith("stale")')]
    for old,new in edits:
        assert src.count(old)==1,old
        src=src.replace(old,new)
    sandbox=dict(play.__globals__)
    exec(compile(src,"changed-bill-store.py","exec"),sandbox)
    return sandbox["play"]


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=B["L"]["load"](str(path))
    test=fixture()
    jobs=list(product((1,2),(18,),("solo","notice"),("accept","bound"),SCENARIOS))
    jobs+=list(product((1,),(6,7,8),("solo",),("accept","bound"),("live","stale")))
    rows={"/".join(map(str,key)):test(pair,*key) for key in jobs}
    for key,v in rows.items():
        if not key.endswith("/stale"):continue
        other=rows[key.removesuffix("stale")+"live"]
        assert v["messages"]==other["messages"]
        assert v["actions"][:next((i+1 for i,a in enumerate(v["actions"]) if a[0]=="message_customer" and a[1]["text"]==B["QUESTION"]),0)]==other["actions"][:next((i+1 for i,a in enumerate(other["actions"]) if a[0]=="message_customer" and a[1]["text"]==B["QUESTION"]),0)]
    return rows


def main(root):
    data={}
    for arm in ARMS:
        rows=run(root,arm)
        if arm=="u60":base=rows
        if arm=="wce":assert rows==base
        overall=B["compare"]({k.rsplit("/",1)[0]+"-"+k.split("/")[-1]:v for k,v in base.items()},
                             {k.rsplit("/",1)[0]+"-"+k.split("/")[-1]:v for k,v in rows.items()})
        data[arm]=dict(summary=overall["by"]["total"],digest=B["H"](rows),
                       changes={k:v for k,v in rows.items() if arm=="u60" or v!=base[k]})
        print(arm,data[arm]["summary"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
