"""A new lookup can still reveal useful information after all visible rows have been opened."""
from pathlib import Path
import copy
import itertools
import json
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retry52 as r


def late_reads(m,lab,arm,supplement=False):
    s,_=r.c.d.bootstrap(lab)
    h=s.shop.f.t.h
    result=[]
    old=m.Loom.split_ends
    loop=h.Stub.loop
    original=m._EnvLane.call
    def resolve(o,brief):
        o.roles.pop("refuse",None)
        o.roles.pop("buy",None)
        brief["roles"]=dict(o.roles)
        old(o,brief)
        states.append(o)
    def adapt(sc):
        r.c.final.s.transplant(sc, "new")
        product=copy.deepcopy(sc["catalog"][0])
        product.update(id="p-fresh-accessory",key="fresh",title="Protector",category="covers",price=100,
                       brand="Zinc",seller="Mall",description="Protector size guide")
        sc["catalog"].append(product)
        note="If checkout is unavailable, look up the protector size guide."
        if stage=="request":
            sc["query"] += " Look up the protector size guide too."
        if stage=="price":
            sc["query"] += " Find the price of a protector as well."
        if stage=="after":
            sc["query"] += " "+note
        if stage=="before":
            sc["query"] = note+" "+sc["query"]
    def delayed(o, body, msgs, text):
        name=next(iter(o.w.ops["finish"]))
        nxt=loop(o,body,msgs,text)
        if (nxt.get("tool_calls") or [{}])[0].get("function",{}).get("name")==name:
            tries.append(o.turns)
            if len(tries)==after+1:
                op,b=o.w.ops["search"]
                args={b["args"]["text"]:"protector"}
                for k, spec in o.w.session.tools[op]["properties"].items():
                    if spec.get("enum"):
                        args[k]=spec["enum"][0]
                return o.tool(op,args)
        return nxt
    def capture(o,name,args,terminal=False):
        assert name!="CloseVisit"
        res=original(o,name,args,terminal)
        if "protector" in args.values():
            queries.append([name,args,"p-fresh-accessory" in json.dumps(res)])
        return res
    with patch.object(m.Loom,"split_ends",resolve), patch.object(h.Stub,"loop",delayed), \
            patch.object(m._EnvLane,"call",capture):
        examples = list(r.c.select(s))
        tests=itertools.product(("before","after","optional"),(2,3,4,5,6,9,14))
        if supplement:
            tests=itertools.product(("request","price"),(6,9))
        for stage,after in tests:
            for i in [0,5,10,15]:
                key,z=examples[i]
                tries,states,queries=[],[],[]
                d=r.c.d.replay(s,m,arm,"base",key,z,adapt)
                assert len(states)==1 and d["end"]=="open" and d["micro"]<=48855
                result.append(dict(arm=arm,key=key,stage=stage,after=after,proposals=len(tries),lookup=len(queries),
                             discovered=sum(int(q[-1]) for q in queries),steps=d["steps"],micro=d["micro"],contacts=d["contacts"],
                             amount=d["amount"],actions=d["actions"]))
    return result


if __name__=="__main__":
    lab=Path(sys.argv[1]).resolve()
    out=Path(sys.argv[2]).resolve()
    out.mkdir(exist_ok=True,parents=True)
    s,_=r.c.d.bootstrap(lab)
    supplement="--supplement" in sys.argv
    for arm in [arg for arg in sys.argv[3:] if arg!="--supplement"] or r.ARMS:
        with tempfile.TemporaryDirectory() as work:
            f=Path(work)/"temporary.py"
            f.write_text(r.trial(arm))
            h=s.shop.f.t.h
            mod=h.load_agent(f,h.Clock(),None)
            rows=late_reads(mod,lab,arm,supplement)
            (out/(arm+".json")).write_text(json.dumps(rows,sort_keys=True))
            print(arm,"late reads",len(rows),sum(q["lookup"] for q in rows),sum(q["discovered"] for q in rows),flush=True)
