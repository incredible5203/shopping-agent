"""Recheck price evidence, late changes, approvals, ambiguous tools and imperfect briefs."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
U=runpy.run_path(str(A/"v53-plan/authority-Codex.py"))
B,S=U["B"],U["S"]
I=runpy.run_path(str(HERE/"independent-Codex.py"))


def shared(agent,kind):
    ep,store=S["setup"](agent,[],[])
    ep.request="Buy a basin. I'll pay for this myself."
    ep.mandate=ep.request_scope()
    S["write"](ep,S["ONE"],1)
    original=ep.role
    name=original("buy")
    ep.role=lambda k:name if k=="refuse" else original(k)
    ep.brief.update(buy_args=dict(mode="pay"),refuse_args=dict(mode="close"))
    args=dict(pay={"mode":"pay"},decline={"mode":"close"},missing={},unknown={"mode":"different"})[kind]
    action=ep.ending_action(name,args)
    assert action==dict(pay="purchase",decline="decline",missing="unknown",unknown="unknown")[kind]
    calls=len(store.calls)
    if action=="unknown":
        assert ep.act(name,args) is None and len(store.calls)==calls
    return action


def measure(path):
    agent=I["X"]["F"]["load"](str(path))
    out={"shared":{k:shared(agent,k) for k in ("pay","decline","missing","unknown")}}
    out["revisions"]={k+"/"+rev:U["run"](agent,k,rev) for k,rev in product(U["CASES"],("same","swap","restore","fee"))}
    out["context"]=B["context"](agent)
    out["invoices"]={k+"/"+c:B["contract"](agent,k,c,False) for k,c in product(B["ANSWERS"],
           ("ordinary","exact","conflict","unknown","bad_sum","bad_count","duplicate","missing_fee","unit"))}
    return out


def narrow(path):
    agent=I["X"]["F"]["load"](str(path))
    results={}
    for qty,product_name in product((1,2,4),("basin","basin set","basin+")):
        ep,_=S["setup"](agent,[],[])
        ep.items[0].qty=qty
        ep.items[0].name=product_name
        ep.request="Please buy four basins! Leave payment to me."
        hit=ep.opening_block(False)
        assert hit==(qty==4 and product_name=="basin")
        results[f"{qty}/{product_name}"]=hit
    return results


def main(source):
    paths=I["F"]/"agent_v53.py",source
    for path,pin in zip(paths,I["PINS"],strict=True):assert sha256(path.read_bytes()).hexdigest()==pin
    old,new=map(measure,paths)
    assert old==new
    return dict(counts={k:dict(Counter(row["status"] for row in rows.values())) for k,rows in new.items() if k!="shared"},
                rows=new,proof=narrow(source))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
