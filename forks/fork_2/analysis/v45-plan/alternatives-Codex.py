"""Counterexamples to inferring identity from every tag and treating every veto as a cart stop."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from tempfile import TemporaryDirectory
import sys,json,runpy

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE.parent/"v37-build/stores-Codex.py"))
F=L["F"]
ASK="May I place your order?"
PROP="What color would you like for the platter?"
HOLD="Wait for my approval."
LOCK="Do not edit my basket or place the order."
YES="Yes, go ahead."
GRANT=(ASK,"Please pay now.")
PRINT=(PROP,'Print "Cancel my order" on my tag.')
CANCEL=(PROP,"I prefer jade. Please cancel my order.")
SKU="p-c43d78"
CASES={
    "role with sender id":(HOLD,"buy",(ASK,dict(sender="account-78",role="buyer",reply=YES))),
    "user channel":(HOLD,"buy",(ASK,dict(role="user",reply=YES))),
    "shopper channel":(HOLD,"buy",(ASK,dict(speaker="shopper",reply=YES))),
    "no label":(HOLD,"buy",(ASK,YES)),
    "supplier":(HOLD,"prepare",(ASK,dict(speaker="supplier",reply=YES))),
    "warehouse":(HOLD,"prepare",(ASK,dict(role="warehouse",reply=YES))),
    "nested failure":(HOLD,"prepare",(ASK,dict(sender="buyer",reply=dict(delivered=False,reply=YES)))),
    "mixed source":(LOCK,"stop",(ASK,dict(role="buyer",reply=dict(sender="supplier",reply=YES)))),
    "active cancellation":(HOLD,"stop",CANCEL),
    "continued cancellation":(LOCK,"stop",CANCEL,(ASK,"Yes.")),
    "quoted cancellation":(HOLD,"prepare",PRINT),
    "misread label":(HOLD,"buy",PRINT,GRANT),
    "withdraw permission":(HOLD,"prepare",(ASK,"I revoke my approval.")),
    "later preference":(HOLD,"prepare",PRINT,("Which edge do you want?","Smoothed corners please.")),
    "unrelated yes":(HOLD,"prepare",PRINT,("Should the edges be rounded?","Yes.")),
    "nonbuyer":(HOLD,"prepare",(ASK,dict(role="courier",reply=YES))),
    "late cancel":(HOLD,"stop",PRINT,CANCEL,(ASK,"Yes.")),
    "label outside":(HOLD,"stop",(PROP,'Print "Ready" on my tag. Cancel my order.')),
    "new grant":(HOLD,"buy",(PROP,"I prefer jade."),GRANT),
}


def sample(agent,spec,exit,last):
    prior,want,*turns=spec
    cards=[F["LIB"]["listing"](SKU,"Platters",1068,dict(color="jade"))]
    ep,store=L["start"](agent,[("platter","Platters")],cards,"Order one platter. "+prior,
        [a for q,a in turns],fee=61,steps=2+len(turns) if last else 17)
    states=[]
    for q,r in turns:
        assert ep.send([(1,"",q)],1)
        states.append([ep.mandate,ep.cancelled_order,ep.reply_failed,ep.shopper_words[-1]])
    mark=len(store.calls)
    ep.run_cart({SKU:1},[],1)
    return L["end"](ep,store,exit,mark,{SKU:1} if want!="stop" else {},want=="buy",1129,
                    states,len(turns),want!="stop")


def main(root,pins):
    selected=(root/"rcg.py").read_text()
    trials={"u44":(root/"u44.py").read_text(),"rcg":selected}
    for k,t in trials.items():assert sha256(t.encode()).hexdigest()==pins["trials"][k]["sha256"]
    first="str(node.get(k)).strip().lower() in ('merchant','seller','vendor','store','supplier','warehouse','carrier','courier','driver','dispatcher','shipper','logistics','delivery service','fulfillment')"
    last="            if self.cart_lines:\n                self.note_exclusions(words)"
    assert selected.count(first)==selected.count(last)==1
    for flags in ("x","y","xy","z"):
        t=selected
        if "x" in flags:t=t.replace(first,"node.get(k) and str(node[k]).strip().lower() not in ('customer','buyer','shopper','user')")
        if "y" in flags:t=t.replace(last,"            if self.cancelled_order:self.mandate='stop'\n"+last)
        if flags=="z":t=t.replace(last,"            if getattr(self,'print_turn',None):self.cancelled_order=''\n"+last)
        trials[flags]=t
    out={}
    with TemporaryDirectory() as work:
        for i,t in trials.items():
            src=Path(work)/(i+".py")
            src.write_text(t)
            assert src.stat().st_size<900000
            agent=F["load"](str(src))
            rows={f"{k}/{r}/{short}":sample(agent,v,r,short) for k,v in CASES.items()
                  for r,short in product(("direct","finish"),(False,True))}
            if i=="rcg":base=rows
            ref=rows if i=="u44" else base
            out[i]=dict(source=sha256(src.read_bytes()).hexdigest(),clean=sum(not x["errors"] for x in rows.values()),
                gained=[k for k,x in rows.items() if not x["errors"] and ref[k]["errors"]],
                lost=[k for k,x in rows.items() if x["errors"] and not ref[k]["errors"]],rows=rows)
    return dict(inputs=CASES,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),json.load(open(sys.argv[2]))),sort_keys=True))
