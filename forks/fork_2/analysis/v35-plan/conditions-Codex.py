"""Vary store provenance, independent buyer conditions and a current-cart grant separately."""
from hashlib import sha256
from pathlib import Path
import json, runpy, sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent/"v34-plan"
CAPACITY = runpy.run_path(str(PLAN/"capacity-Codex.py"))
PIN = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
PAY = r"(?:you may|please) pay(?: for the current item)? now\. leave (?:my|the) (?:cart|basket) alone"
ANCHOR = "            if self.cart_lines:\n                self.note_exclusions(words)"
CH = "channel=='shopper reply' or re.search(\n"


def control(path):
    data = path.read_bytes()
    assert len(data)==899816 and sha256(data).hexdigest()==PIN
    frozen = FORK/"agent_v34.py"
    if frozen.exists():
        assert frozen.read_bytes()==data
    return data.decode()


def once(text, old, new):
    assert text.count(old)==1, (old,text.count(old))
    return text.replace(old,new)


def quote(text, mode="mask"):
    if mode=="shopper":
        return once(text,CH,"channel=='shopper reply' or False and re.search(\n")
    if mode=="all":
        return once(text,CH,"channel=='shopper reply' or not re.search('[“”\"\\u2018\\u2019]',text) and re.search(\n".replace("'[“”\"","'[“”\\\""))
    line = next(s for s in text.splitlines() if s.endswith(",text,re.I)):") and "supersedes" in s)
    pattern = r"""re.sub(r'''“[^”]*”|"[^"]*"|‘[^’]*’|(?<!\w)'[^']*'(?!\w)''',' ',text)"""
    return once(text,line,line.replace(",text,re.I)):",","+pattern+",re.I)):"))


def retain(text, mode="both", anchor=ANCHOR):
    # The independent restriction exists before the generic reader runs.
    if mode=="sticky":
        condition="True"
    else:
        paid = "re.fullmatch(r'"+PAY+"',instruction)"
        stopped = "self.mandate in ('stop','hold')"
        neutral = r"re.fullmatch(r'(?:i prefer [\w-]+(?: [\w-]+){0,2}|either (?:finish|colou?r|size) is fine)',instruction)"
        condition = "direct and topic and self.order_events and ("+{
            "ban":stopped, "grant":paid, "both":stopped+" or "+paid,
            "turns":stopped+" or "+paid+" or "+neutral,
        }[mode]+")"
    extra = "            if active and self.pay_term is None and "+condition+":self.pay_term=active\n"
    return once(text,anchor,extra+anchor)


def bind(text, snapshot=True):
    # Diagnostic pay-only operation. No turn labels or answers are given to the agent.
    text = once(text, "if (self.mandate=='stop' or getattr(self,'cart_cancelled',False))",
                "if (self.mandate in ('stop','keep') or getattr(self,'cart_cancelled',False))")
    guard = "self.mandate!='keep'" + (" or self.kept_order!=self.approval_context()" if snapshot else "")
    text = once(text, "if self.mandate:\n            return 'Payment withheld'",
                "if self.mandate and ("+guard+"):\n            return 'Payment withheld'")
    extra = ("            if direct and topic and self.order_events and limit in ('stop','hold','keep') and re.fullmatch(r'"+PAY+"',instruction):\n"
             "                self.mandate='keep'\n")
    if snapshot: extra += "                self.kept_order=self.approval_context()\n"
    text = once(text,"elif limit in ('hold','stop') and ","elif limit in ('hold','stop','keep') and ")
    text = once(text,"elif q and limit in ('stop','hold') and ","elif q and limit in ('stop','hold','keep') and ")
    text = once(text,"if limit in (None,'wait') and q: self.mandate='hold'",
                "if limit=='keep':self.mandate='stop'\n                    elif limit in (None,'wait') and q: self.mandate='hold'")
    text = once(text,"self.mandate=limit if limit=='stop' else 'hold'",
                "self.mandate='stop' if limit in ('stop','keep') else 'hold'")
    text = text.replace("limit in ('stop','hold') and re.fullmatch(r'you (may|",
                        "limit in ('stop','hold','keep') and re.fullmatch(r'you (may|")
    return once(text, ANCHOR, extra+ANCHOR)


def save(root, variants):
    root.mkdir(exist_ok=False)
    pins = {}
    for name,text in variants.items():
        raw = text.encode()
        assert len(raw)<900000, (name,len(raw))
        compile(raw,"agent.py","exec")
        (root/(name+".py")).write_bytes(raw)
        pins[name] = dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),room=899999-len(raw))
    return pins


def experiments(path, root):
    base = control(path)
    room = CAPACITY["compact"](base,5)
    sources = dict(base=base,room=room,mask=quote(room),blanket=quote(room,"all"),shopper=quote(room,"shopper"),
        ban=retain(room,"ban"),grant=retain(room,"grant"),both=retain(room),
        turns=retain(room,"turns"),sticky=retain(room,"sticky"),cart=bind(room,False),bound=bind(room))
    for mode in ("ban","grant","both","turns","sticky"):
        sources["bind_"+mode] = bind(sources[mode])
    return dict(control=PIN,trials=save(root,sources))


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(experiments(*map(Path,sys.argv[1:])),indent=1))
