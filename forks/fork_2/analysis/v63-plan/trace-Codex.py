"""Instrument the complete shop only after collecting its uninstrumented full history."""
from pathlib import Path
import runpy,sys,json
D=Path(__file__).resolve().parent
A=runpy.run_path(str(D/"answers-Codex.py"))
H=A["H"]
FIELDS=("msg_used","msg_limit","notes","pending_write","total_told","held_call","reply_failed","mandate",
        "checkout_permission","checkout_terms","checkout_blocked")
METHODS=("note_reply","take_note","gate","code_gate","approval_hold","tell_total","total_done","refusal_stands",
         "purchase_hold","act","quiet","decline_now","after_cart","interview","read_cart_facts","checkout_refused")
KEYS=("1/22/signoff-author/thanks","3/22/signoff-failed/thanks2","1/22/explicit-author/correction",
      "1/22/signoff-author/correction","1/22/signoff-author/yes","3/14/signoff-failed/thanks",
      "1/22/active/thanks","1/22/late/yes","1/22/signoff-author/noted","1/22/signoff-author/nested",
      "3/22/spare/yes","3/22/first/thanks","1/22/explicit-failed/thanks")
HARD=("3/22/unreported/allow","1/22/new_revision/allow","1/22/late/allow","3/22/pending/allow",
      "3/22/spare/allow","1/22/price/stop","3/22/packs/allow","1/22/refused/allow")


def trace(pair,play,key):
    cls=pair[0].Loom
    events,old=[],{}
    def wrap(name):
        fn=getattr(cls,name)
        old[name]=fn,name in vars(cls)
        def record(ep,*args,**kw):
            start=ep.step
            out=fn(ep,*args,**kw)
            d={k:getattr(ep,k,None) for k in FIELDS}
            d.update(method=name,start=start,step=ep.step,left=ep.left())
            if name=="act":d.update(tool=args[0],args=args[1],advanced=start<ep.step)
            if name=="note_reply":d.update(question=args[-1],answer=out)
            if name in ("gate","code_gate"):d.update(stage=args[0],proceed=out[0])
            if isinstance(out,str):d["out"]=out[:180]
            elif isinstance(out,(bool,int)) or name=="quiet":d["out"]=out
            events.append(json.loads(json.dumps(d)))
            return out
        setattr(cls,name,record)
    try:
        for name in METHODS:
            if hasattr(cls,name):wrap(name)
        n,h,m,r=key.split("/")
        row=play(pair,int(n),int(h),m,r)
    finally:
        for name,(fn,own) in old.items():
            if own:setattr(cls,name,fn)
            else:delattr(cls,name)
    compact=[]
    recent={}
    for e in events:
        m=e["method"]
        if m in ("total_done","refusal_stands","approval_hold"):
            if recent.get(m)==e:continue
            recent[m]=e
        compact.append(e)
    return row,compact


def main(root):
    data={}
    study=json.loads((root/"answers.json").read_bytes())
    original=json.loads(Path("forks/fork_2/analysis/v62-build/hardware-Codex.json").read_bytes())
    panel=json.loads((root/"panels.json").read_bytes())["hardware"]
    for arm in ("u62","nm","block","strict","expanded","scope"):
        pair=H["L"]["load"](str(root/"arms"/(arm+".py")))
        base=study["u62"]["changes"]|study[arm]["changes"]
        play=A["fixture"]()
        for key in KEYS:
            row,events=trace(pair,play,key)
            assert row==base[key],(arm,key)
            data["answers/"+arm+"/"+key]=events
        if arm not in ("u62","scope"):continue
        physical=original["u61"]["changes"]|original["am"]["changes"]
        if arm=="scope":physical.update(panel[arm]["changes"])
        for key in HARD:
            row,events=trace(pair,H["play"],key)
            assert row==physical[key],(arm,key)
            data["hardware/"+arm+"/"+key]=events
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
