"""Locate calls made only after a withheld checkout. Inspect the store boundary."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v46-build/independent-Codex.py"))


def trace(agent,case,filled,route,short,batch):
    env=S["exercise"].__globals__
    original=env["L"]["start"]
    events=[]
    def with_trace(*args,**kwargs):
        ep,store=original(*args,**kwargs)
        respond=store.respond
        def call(body):
            chain=[]
            f=sys._getframe(1)
            while f and len(chain)<15:
                if f.f_locals.get("self") is ep:chain.append(f.f_code.co_name)
                f=f.f_back
            group=body.get("actions")
            actions=group or [body["action"]]
            events.append(dict(step=ep.step,names=[a["name"] for a in actions],chain=chain,scope=ep.mandate,
                left=ep.left(),group=bool(group)))
            if group and batch:
                assert all(a["name"]=="open_item" for a in group)
                seen=[respond({"action":a})["observation"] for a in group]
                return dict(step=store.step,observations=seen,finished=False)
            return respond(body)
        store.respond=call
        return ep,store
    env["L"]["start"]=with_trace
    try:out=S["exercise"](agent,case,3,filled,route,short)
    finally:env["L"]["start"]=original
    assert sum(len(v["names"]) if batch else 1 for v in events)==out["public"]["steps"]
    return dict(result=out,events=events)


def main(root,pins):
    out={}
    for k in ("u46",pins["selected"]):
        file=root/(k+".py")
        assert sha256(file.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
        agent=S["S"]["load"](str(file))
        out[k]={f"{c}/{int(b)}/{r}/{int(s)}/{int(batch)}":trace(agent,c,b,r,s,batch)
                for c in ("mixed after grant","older grant","size only","real buyer")
                for b in (False,True) for r in ("direct","finish") for s in (False,True) for batch in (False,True)}
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())),sort_keys=True))
