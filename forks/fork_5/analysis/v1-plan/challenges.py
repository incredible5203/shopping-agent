"""Out-of-matrix counterexamples. These exercise the boundary of the design evidence."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
from variants import p

COMBINED="PEQDSXBIAGKYRJLMCT"
REVISIONS=("", "h", "n", "z", "f", "hnz", "hnzf")

def run(a,case):
    q=p.initial(a)
    sent, requests=[], []
    def service(path,body):
        if path=="/environment/call":
            name=body["action"]["name"]
            sent.append(body["action"])
            if name=="contact":
                words="Please proceed with this purchase." if case=="different-grant" else "Yes, I approve."
                return p.result(dict(step=body["step"],finished=False,observation=dict(reply=words)))
            if case=="uncertain-exit" and name=="pay":
                return p.result(dict(step=body["step"],finished=False,observation={"status":"pending"}))
            return p.result(dict(step=body["step"],finished=True,observation={"ok":True}))
        assert path=="/inference/chat/completions"
        requests.append(body["model"])
        if case=="meter-surprise":
            return p.reply({"ok":True},.016)
        if case=="uncertain-exit":
            return p.reply({})
        assert p.DUTY in body["messages"][0]["content"]
        if not sent:
            text="Do you approve this order at 8 USD?"
            if case=="different-currency":
                text="Do you approve this order at 8 EUR?"
            return p.reply(dict(call=dict(tool="contact",args=dict(message=text))))
        return p.reply(dict(steps=[dict(step=p.DUTY,done=True,lines=[1])],call=None))
    p.Proxy.target=service
    if case=="meter-surprise":
        q.cost=.0417
        q.think("loop",[{"role":"user","content":"continue"}],[a.LIGHT],40)
    elif case=="uncertain-exit":
        q.process=[]
        q.place_order({})
        q.bare_finish()
    elif case in ("balanced-wrong","crossed","two-valid"):
        q.process=[]
        q.items.append(type(q.items[0])("Vase","vases",2,[]))
        q.rows["V-4"]=dict(p.ROW,sku="V-4",category="vases",title="Vase")
        if case=="balanced-wrong":
            q.rows["C-55"]=dict(p.ROW,sku="C-55")
        q.cart_lines={"two-valid":{p.ARTICLE:1,"V-4":2},"crossed":{p.ARTICLE:2,"V-4":1},
                      "balanced-wrong":{p.ARTICLE:1,"C-55":2}}[case]
        q.act("pay",{})
    else:
        q.brief["budget_unit"]="USD"
        q.rows[p.ARTICLE]["currency"]="USD"
        q.gate("order")
        q.act("pay",{})
    assert not any(t["kind"] in ("crash","soft_crash") for t in q.trace)
    return dict(actions=sent,finished=q.finished,spend=round(q.cost*1e6),models=len(requests),
                reservations=getattr(q,"reservations",[]),bag=q.cart_lines,
                items=[[it.name,it.qty] for it in q.items],contacts=q.msg_used,step=q.step)

def measure():
    cases=("different-grant","different-currency","balanced-wrong","crossed","two-valid","uncertain-exit","meter-surprise")
    return {f or "v0":{case:run(a,case) for case in cases}
            for f in ("",*(COMBINED+suffix for suffix in REVISIONS)) for a,_ in [v.module(f)]}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,indent=1))
