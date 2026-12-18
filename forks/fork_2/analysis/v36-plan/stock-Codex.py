"""Temporary stock-history and current-cart experiments for the committed v35 development source."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v35-plan"
BUILT=HERE.parent/"v35-build"
CONTROL=runpy.run_path(str(HERE/"baseline-Codex.py"))["control"]
PIN="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
ROOM="792000bd1fd2346b432aacfafb674119655720ff5a8226e3933a051a61f413e4"
CAP=runpy.run_path(str(HERE.parent/"v34-plan/capacity-Codex.py"))["compact"]
FOLLOW="            elif linked and (self.mandate in ('stop','hold') and instruction.startswith(('i prefer ','you ')) or "
GRANT=r"re.fullmatch(r'(you may|please) pay( for the current item)? now\. leave (my|the) (cart|basket) alone',instruction)"
TAIL=":self.joint_at=self.msg_used\n"
QUOTE="self.approval_context()"
VETO="        if self.mandate:\n            return 'Payment withheld'"
LABEL="            linked=direct and topic and self.order_events and "
AGE="getattr(self,'joint_at',-1)==self.msg_used-1"
HOLD="self.mandate in ('stop','hold')"


def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new)


def change(text,parts="fhdq",mode="selected"):
    if "f" in parts:
        place="        if approval is not None:\n            self.checkout_permission = None"
        text=once(text,place,"        elif "+AGE+":self.joint_at+=1\n"+place)
    if "d" in parts:
        place="                if q and re.fullmatch(r'(yes,? (but )?)?(only after|"
        text=once(text,place,place.replace("if q","if (q or linked)"))
    if mode=="stale":
        text=once(text,LABEL+AGE,LABEL+"getattr(self,'joint_at',0)")
    renewal=HOLD if "h" in parts else HOLD+" and instruction.startswith(('i prefer ','you '))"
    if "q" not in parts:
        return once(text,FOLLOW+GRANT+")"+TAIL,"            elif linked and ("+renewal+" or "+GRANT+")"+TAIL)
    text=once(text,"    mandate = ''\n","    mandate = ''\n    held_grant=None\n")
    text=once(text,"if (self.mandate=='stop' or getattr(self,'cart_cancelled',False))",
              "if (self.mandate=='stop' or self.held_grant or getattr(self,'cart_cancelled',False))")
    text=once(text,"if self.mandate=='stop' and not self.is_refuse(name,args):",
              "if (self.mandate=='stop' or self.held_grant) and not self.is_refuse(name,args):")
    eligible="linked"
    if mode!="prefix":
        text=once(text,LABEL+AGE,LABEL+"("+AGE+" or self.held_grant)") if mode!="stale" else text
        if mode!="no_revision":
            scope="scoped or linked or order_turn and (('stock',1) in self.order_events"
            text=once(text,scope,scope.replace("or order_turn","or direct and topic and self.order_events and active and self.msg_used==getattr(self,'term_turn',0)+1 or order_turn"))
        phrase="if active and self.pay_term is None and direct and topic and self.order_events and ("
        text=once(text,phrase,phrase+r"self.held_grant and re.match(r'(please )?(print|write|engrave) ',instruction) or ")
    lines=("            elif linked and "+renewal+TAIL
           +"            elif "+eligible+" and "+GRANT+":\n"
           +"                self.joint_at=self.msg_used\n"
           +"                self.held_grant="+QUOTE+"\n")
    text=once(text,FOLLOW+GRANT+")"+TAIL,lines)
    if mode!="permanent":
        free=r"re.match(r'(please |you (can|may) |i (authorize|allow) you to )(edit|change|update|put|add|prepare|switch)\b',instruction)"
        if mode!="prefix":
            free=r"re.match(r'(i changed my mind[.,] )?(please |you (can|may|have permission to) |i (authorize|allow) you to )((edit|change|update|prepare) (my|the) (cart|basket)\b|put |add |switch )',instruction)"
        if mode=="any":
            free="True"
        release=("            if self.held_grant and direct and topic and (self.mandate or "+free+"):self.held_grant=None\n")
        text=once(text,"            if self.cart_lines:\n                self.note_exclusions(words)",release+
                  "            if self.cart_lines:\n                self.note_exclusions(words)")
    if mode!="unbound":
        text=once(text,VETO,VETO.replace("if self.mandate:","if self.mandate or self.held_grant and self.held_grant!="+QUOTE+":"))
    return text


def apply(text):
    return change(text)


def pin(raw):
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest())


def make(dest):
    dest.mkdir(exist_ok=True,parents=True)
    raw=CONTROL().encode()
    assert pin(raw)==dict(bytes=899314,sha256=PIN)
    text=CAP(raw.decode(),1)
    assert pin(text.encode())==dict(bytes=897475,sha256=ROOM)
    candidates=dict(base=raw.decode(),room=text)
    for parts in ("f","h","d","q","fhd","hdq","fdq","fhq","fhdq"):
        candidates[parts]=change(text,parts)
    for mode in ("permanent","unbound","stale","any","prefix","no_revision"):
        candidates[mode]=change(text,mode=mode)
    assert apply(text)==candidates["fhdq"]
    out={}
    for name,value in candidates.items():
        path=dest/(name+".py")
        data=value.encode()
        compile(data,str(path),"exec")
        assert len(data)<900000
        path.write_bytes(data)
        out[name]=pin(data)
    return out


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
