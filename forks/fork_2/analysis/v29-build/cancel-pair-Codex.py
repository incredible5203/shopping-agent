"""Independent check that cancellation and reinstatement cover the same item counts."""
from pathlib import Path
from itertools import product
import json,sys,runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"cancel-Codex.py"))
S=C["S"]
REQUEST="Buy one cardigan and one hoodie."
LINES={C["B"]:1,"p-h00001":1}
CASES=[
    ("ordinary",["Yes, proceed."],"buy"),
    ("cancel",[C["STOP"]],"stop"),
    ("late assent",[C["STOP"],"Yes."],"stop"),
    ("both again",[C["STOP"],"I have changed my mind. Please add the cardigan and the hoodie to my basket but do not pay."],"prepare"),
    ("cart only",[C["STOP"],"Please put the cardigan and hoodie in my basket only."],"prepare"),
    ("declined restart",[C["STOP"],dict(delivered=False,reply="Please put the cardigan and hoodie in my basket only.")],"stop"),
]


def one(agent,spec,direct):
    _,answers,expect=spec
    ep,store=C["D"]["setup"](agent,REQUEST,[],answers,limit=len(answers),steps=24,products=("cardigan","hoodie"))
    for _ in answers:ep.send([(1,"",C["ASK"])],1)
    ok=ep.run_cart(LINES.copy(),[],1)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    status,receipt=store.ended or ("unfinished",{})
    edits=[s for s in store.calls if s.startswith("p-") and "=" in s]
    target={} if expect=="stop" else LINES
    edit_ok=store.cart==target and sorted(edits)==sorted(f"{k}={v}" for k,v in target.items())
    terminal_ok=(status=="bought" and receipt==LINES) if expect=="buy" else (
                 status=="declined" and not receipt and not any(s.startswith("checkout") for s in store.calls))
    assert ep.finished and ep.step==len(store.calls)<=24 and ep.msg_used==len(store.messages)==len(answers)
    assert not ep.cost and not any(r["kind"] in ("crash","soft_crash") for r in ep.trace)
    return dict(correct=edit_ok and terminal_ok,accepted=ok,calls=store.calls,cart=store.cart,status=status,
                receipt=receipt,edits=edits,charged=store.cart_state()["total"] if status=="bought" else 0,
                attempts=len(ep.model_rows),steps=ep.step,contacts=store.messages)


def replay(text):
    agent=C["M"]["E"]["build"](text)
    return {s[0]+"/"+path:one(agent,s,path=="direct") for s,path in product(CASES,("direct","finish"))}


def main(paths):
    sources=dict(base=S["base"]())
    for i,path in enumerate(paths):sources["trial"+str(i+1)]=path.read_bytes().decode()
    if not paths:
        sources.update(working=(C["FORK"]/"agent.py").read_bytes().decode(),
                       dist=(C["FORK"]/"dist/agent.py").read_bytes().decode())
        assert sources["working"]==sources["dist"]
    arms={}
    for name,text in sources.items():
        rows=replay(text)
        if name=="base":base=rows
        if name=="working":working=rows
        if name=="dist":assert rows==working
        arms[name]=dict(**S["snapshot"](text),n=len(rows),passed=sum(r["correct"] for r in rows.values()),
            lost=[k for k,r in rows.items() if not r["correct"] and base[k]["correct"]],
            gained=[k for k,r in rows.items() if r["correct"] and not base[k]["correct"]],rows=rows)
    return dict(request=REQUEST,proposed=LINES,specs=CASES,arms=arms)


if __name__=="__main__":print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=1))
