"""Follow the additional internal hold, including a change back to the original basket."""
from pathlib import Path
from itertools import product
import sys, json, runpy
S=runpy.run_path("forks/fork_2/analysis/v51-race58/shops-Codex.py")
ANSWERS={"existing":"Please do not check out.","new":"Never check out.","veto":"Do not pay.","normal":"Thanks."}


def exercise(agent,label,revision):
    ep,store=S["setup"](agent,[ANSWERS[label]],[S["TELL"]])
    S["write"](ep,S["ONE"],1)
    ep.tell_total(ep.order_steps())
    def state():
        return dict(mandate=ep.mandate,refused=bool(ep.refusal_stands()),told=ep.total_done(ep.order_steps()),
                    permission=bool(ep.checkout_permission))
    start=state()
    if revision in ("swap","restore"):
        S["write"](ep,S["ONE"],0)
        S["write"](ep,S["OTHER"],1)
    if revision=="restore":
        S["write"](ep,S["OTHER"],0)
        S["write"](ep,S["ONE"],1)
    if revision=="fee":
        store.fee=7
        ep.act(ep.role("cart_view"),{})
    current=state()
    allowed=label=="normal" and revision in ("restore","same")
    result=S["end"](ep,store,allowed)
    return dict(result,initial=start,current=current)


def main(root):
    data={}
    for arm in ("u51","ab"):
        agent=S["F"]["load"](str(root/"arms"/(arm+".py")))
        data[arm]={k+"/"+r:exercise(agent,k,r)
                   for k,r in product(ANSWERS,("same","swap","restore","fee"))}
    for k,before in data["u51"].items():
        after=data["ab"][k]
        assert after["status"]=="ok", (k,after)
        if before["status"]=="ok":
            for key in ("calls","end","paid","contacts","model"):
                assert before[key]==after[key],(k,key)
    return data


if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1])),indent=1,sort_keys=True))
