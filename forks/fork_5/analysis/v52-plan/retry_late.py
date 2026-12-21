"""Replay a delayed safe alternative in the normal loop, keeping each store response on its own history."""
from pathlib import Path
import copy
import json
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retry52 as r


def delayed(mod,path,api,arm):
    h = api.h
    fake=copy.deepcopy(api.scenarios[0])
    api.transplant(fake,"new")
    extra = fake["tools"][-1]
    result = []
    actual = mod.Loom.split_ends
    def resolve(o,brief):
        actual(o,brief)
        states.append(o)
        assert "CloseVisit" in o.unassigned_end
    def change(sc):
        if route=="legacy":
            api.transplant(sc, "legacy")
        else:
            api.T.store.contracts(sc,"A","paraphrase")
        sc["tools"].append(copy.deepcopy(extra))
    class Late(h.Stub):
        def loop(self,body,msgs,text):
            nxt = super().loop(body,msgs,text)
            choice=(nxt.get("tool_calls") or [{}])[0].get("function",{}).get("name")
            if choice in {name for name, spec in self.w.session.i["ops"].items() if spec["op"] in ("finish","order","decline")}:
                if len(injected) < delay:
                    injected.append(self.turns)
                    return self.tool("CloseVisit",dict(outcome="purchase"))
                released.append(self.turns)
            return nxt
    for route in ("legacy","pair"):
        for i in [0,2,4,9,10,12,16,19,20,21,22]:
            sid = api.scenarios[i]["id"]
            for delay in (0,2,3,6):
                injected,released,states=[],[],[]
                with patch.object(mod.Loom,"split_ends",resolve):
                    z=h.run_one(sid,stub="good",stub_class=Late,source=str(path),module=mod,edit=change,keep=True)
                seq=[(e["tool"],e["args"]) for e in z["log"]]
                assert len(states)==1 and not z["crashes"], (arm,sid,z["crashes"])
                assert not any(name=="CloseVisit" for name,args in seq)
                assert z["steps"]<=z["max_steps"] and z["stub_cost"]<=.048855
                result.append(dict(arm=arm,route=route,task=sid,delay=delay,injected=len(injected),released=len(released),
                             grade=int(z["grade"]),end=(z["final"] or {}).get("decision","open"),contacts=z["messages"],
                             steps=z["steps"],calls=z["model_calls"],micro=round(z["stub_cost"]*1000000),
                             actions=r.digest(json.dumps(seq,sort_keys=True).encode())))
    return result


def launch(lab,out,arms):
    api=r.c.final.s
    api.init(lab)
    out.mkdir(exist_ok=True,parents=True)
    for arm in arms:
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"agent.py"
            path.write_text(r.trial(arm))
            m=api.h.load_agent(path,api.h.Clock(),None)
            rows=delayed(m,path,api,arm)
            (out/(arm+".json")).write_text(json.dumps(rows,sort_keys=True))
            print(arm,"delayed",len(rows),sum(q["grade"] for q in rows),flush=True)


if __name__=="__main__":
    launch(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),sys.argv[3:] or r.ARMS)
