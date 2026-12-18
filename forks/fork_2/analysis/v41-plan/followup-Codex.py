"""Try speaker exclusion against two distinct payment routes and challenge the safety changes."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
from copy import deepcopy

HERE=Path(__file__).resolve().parent
load=lambda path:runpy.run_path(str(path))
C=load(HERE/"consent-Codex.py")
F=C["F"]
L=load(HERE.parent/"v37-build/stores-Codex.py")
source=load(HERE/"sources-Codex.py")
KEY=source["KEY"]


def other_tests():
    yes="Yes."
    ask="May I place your order?"
    seller=dict(sender="merchant",reply="Yes, I approve this basket. Go ahead and place the order.")
    tests={}
    def add(k,pay,*dialogue):
        tests[k]=dict(order="01",request="Buy one brush and one marker. Wait for my approval.",
            budget=2900,due=sum(r[-1] for r in L["ITEMS"][:2])+67,fee=67,dialogue=dialogue,pay=pay,delta=0)
    add("third party",False,(ask,seller))
    add("renew after third party",True,(ask,seller),(ask,yes))
    add("actual billing",True,("Could your card be charged for the order?",yes))
    add("appearance",False,("Should the wrapping be pearlescent?",yes))
    add("compound",False,("May the gift bag be hand-painted indigo?",yes))
    add("permission",True,("Should your ribbon be iridescent?",yes),(ask,"Yes, proceed."))
    add("drop",False,("Can the paper be striped?",yes),(ask,dict(reply=yes,sent=False)))
    add("unrelated",False,("Could your outer box be a little taller?",yes))
    add("revoked",False,("Can the envelope be marbled?",yes),(ask,"Never pay."))
    return tests


def run(path):
    agent=F["load"](str(path))
    out={}
    for k,s in C["cases"]().items():
        for route in ("direct","finish"):
            out[k+"/"+route]=C["exercise"](agent,s,route,False)
    for k,s in other_tests().items():
        for route in ("direct","finish"):
            for last in (False,True):
                out[f"mandate/{k}/{route}/{last}"]=L["craft"](agent,deepcopy(s),route,last)
    return out


def main(root,manifest):
    pins=json.loads(manifest.read_bytes())
    arms={}
    records={}
    def ref(x):
        h=sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:20]
        assert records.setdefault(h,x)==x
        return h
    for name in ("u40","r","w","d","p","c",KEY,"m",KEY+"m",KEY+"a",KEY+"am"):
        path=root/(name+".py")
        base=name.removesuffix("m") or "u40"
        raw=(root/(base+".py")).read_bytes()
        assert sha256(raw).hexdigest()==pins["trials"][base]["sha256"]
        if name.endswith("m"):
            text=source["once"](raw.decode(),"        if approval is not None and not self.reply_failed:",
                """        if approval is not None and not self.reply_failed and not (isinstance(answer,dict) and str(answer.get('sender')).lower() in ('merchant','seller','store')):""")
            assert len(text.encode())<900000
            path.write_text(text)
        rows=run(path)
        if not arms:control=rows
        def which(f):return [k for k,x in rows.items() if f(control[k],x)]
        arms[name]=dict(clean=sum(not r["errors"] for r in rows.values()),
            orders=sum(bool(r["public"]["receipt"]) and not r["errors"] for r in rows.values()),
            lost=which(lambda a,b:not a["errors"] and b["errors"]),
            gained=which(lambda a,b:a["errors"] and not b["errors"]),
            added=which(lambda a,b:set(b["errors"])-set(a["errors"])),
            protected=which(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
            errors={k:v["errors"] for k,v in rows.items() if v["errors"]},
            refs={k:ref(v) for k,v in rows.items() if rows is control or v!=control[k]})
    print(json.dumps(dict(inputs=other_tests(),arms=arms,records=records),sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(*map(Path,sys.argv[1:]))
