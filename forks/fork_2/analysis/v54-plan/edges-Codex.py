"""Vary prior cart visibility and failed proposals. The handoff experiment is instrumentation only."""
from pathlib import Path
from itertools import product
import json,sys,runpy
S=runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))


def handoff(module):
    see=module.Loom.see
    def record(self,tool,args,*a,**kw):
        reply=see(self,tool,args,*a,**kw)
        if reply and tool==self.role("cart_view") and self.checkout_quote_start is None:
            obs=module._obs(reply)
            if not module._cart_refused(obs):
                self.cart_view=obs
                self.cart_seen_at=self.step
        return reply
    module.Loom.see=record


def main(root):
    summary,delta,trace={},{},{}
    for arm in ("u53","p","pf","w","wt","wpce","wpcef","handoff"):
        pair=S["load"](root,"wpcef" if arm=="handoff" else arm)
        if arm=="handoff":handoff(pair[0])
        rows={f"{world}/{case}/{style}":S["play"](pair,world,case,1,style=style)
              for world,case,style in product(S["WORLDS"],("lock","both","open","pay"),("blind","repeat","partial"))}
        if arm=="u53":baseline=rows
        summary[arm],changed=S["diff"](baseline,rows)
        delta[arm]=rows if arm=="u53" else changed
        trace[arm]={}
        for world,case,full,style in [("units","lock",1,"blind"),("many","pay",0,"proposal"),("pair","both",0,"proposal")]:
            events=[]
            result=S["play"](pair,world,case,full,style=style,audit=events)
            trace[arm][world]=dict(events=events,result=result)
            if full:assert result==rows[f"{world}/{case}/{style}"]
    return dict(summary=summary,delta=delta,trace=trace)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
