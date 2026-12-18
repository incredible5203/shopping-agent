"""Independent test of how a later explicit payment veto affects existing edit rights."""
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE/"stock-Codex.py"))
T = runpy.run_path(str(HERE/"stock-stores-Codex.py"))
B,F = T["B"],T["F"]
once = S["once"]
BIGGER = "if limit in (None,'wait') and q: self.mandate='hold'"


def extend(text, broad=False):
    binding, = [line for line in text.splitlines(True) if line.startswith("            linked=direct and topic and self.order_events ")]
    text = once(text, binding, "")
    text = once(text, "            if limit!='' and w:\n",binding+"            if (limit!='' or linked) and w:\n")
    text = once(text, "self.mandate=limit if limit=='stop' else 'hold'",
                "self.mandate='stop' if limit in ('stop','') else 'hold'")
    when = "limit in ('','hold')" if broad else "limit==''"
    return once(text, BIGGER,"if "+when+":self.mandate='stop'\n                    el"+BIGGER)


def apply(text):
    return extend(S["apply"](text))


def make(root):
    base = (root/"room.py").read_text()
    assert S["apply"](base)==(root/"bec.py").read_text()
    for name,src in (("plus",apply(base)),("over",extend(S["apply"](base),True))):
        assert len(src.encode()) < 900000
        (root/(name+".py")).write_text(src)


STOP,EDIT,PAY,OPEN = [T[k] for k in ("FIRST","PREP","PAY","YES")]
NO = "Please never check out."
DATE = "Only after next weekend."
CONFIRM = "Should I place your order?"
LABEL = "What should the label read?"
MORE = "Any further instructions?"
VETO = {
    "current_no":([STOP,PAY,NO],False,False),
    "current_delay":([STOP,PAY,DATE],False,False),
    "current_short":([STOP,PAY,"Not yet."],False,False),
    "edit_no":([STOP,EDIT,NO],True,False),
    "edit_delay":([STOP,EDIT,DATE],True,False),
    "edit_short":([STOP,EDIT,"Not yet."],True,False),
    "edit_fail":([STOP,EDIT,dict(ok=False,reply=NO)],True,False),
    "edit_no_buy":([STOP,EDIT,NO,OPEN],True,True),
    "reallow":([STOP,PAY,NO,OPEN],True,True),
    "reprepare":([STOP,PAY,NO,EDIT],True,False),
    "changed_twice":([STOP,PAY,EDIT,NO],True,False),
    "mixed":([STOP,EDIT,PAY,NO],False,False),
    "unrelated":([STOP,OPEN,NO],True,True,LABEL),
    "neutral":([STOP,PAY,"I prefer muted olive."],False,True),
    "failed":([STOP,PAY,dict(reply=NO,delivered=False)],False,True),
    "quote":([STOP,PAY,'Please print "Do not pay"'],False,True),
    "current_cancel":([STOP,PAY,"Cancel the order."],False,False),
    "explicit_delivery":([STOP,PAY,dict(reply=NO,delivered=True)],False,False),
    "delivered_delay":([STOP,PAY,dict(reply=DATE,delivered=True)],False,False),
    "veto_then_repeat":([STOP,PAY,NO,STOP],False,False),
}


def run(paths):
    results,records,index={},[],{}
    for path in paths:
        agent=F["load"](str(path))
        entries={}
        for name,(answers, edit, pay, *topic) in VETO.items():
            prompts = [MORE]*(len(answers)-1) + [topic[0] if topic else CONFIRM]
            for event in ("stock","both"):
                for route in ("buy","finish","replace"):
                    entries[f"{event}/{name}/{route}"] = B["play"](agent,event,route,(answers,edit,pay),prompts)
        if path.stem=="base":
            assert B["pin"](path)["sha256"]==S["PIN"]
            base=entries
        refs={}
        for k,r in entries.items():
            code=json.dumps(r,sort_keys=True)
            if code not in index:
                index[code]=len(records)
                records.append(r)
            refs[k]=index[code]
        results[path.stem]=dict(pin=B["pin"](path),rows=refs,**T["summarize"](base,entries))
    return dict(cases=VETO,arms=results,records=records)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    make(root)
    paths=[root/(key+".py") for key in ("base","bec","plus","over")]
    print(json.dumps(run(paths+list(map(Path,sys.argv[2:]))),sort_keys=True,separators=(",",":")))
