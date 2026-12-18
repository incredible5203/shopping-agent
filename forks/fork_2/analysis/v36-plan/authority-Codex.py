"""Temporary relay and order-renewal interventions. Leave the v35 files unchanged."""
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
B = runpy.run_path(str(HERE/"baseline-Codex.py"))
QUOTED = r"""re.sub(r'''“[^”]*”|"[^"]*"|‘[^’]*’|(?<!\w)'[^']*'(?!\w)''',' ',text)"""
OPEN = r"""["“‘]|(?<!\w)'(?=\w)"""
REPORT = r"\b(?:(?:inscription|label|engraving) reads as follows|(?:vendor|seller) sent (?:this|an) example)\s*[.:!]"
CANCEL = "                if (linked or limit=='stop') and self.order_events:self.mandate='stop'\n"
BEFORE = "            if self.cancelled_order and direct and topic and len(self.items)==1 and self.items[0].qty==1 and re.fullmatch(\n"
RENEW = r"(?:please |you may )(?:edit|change) (?:my|the) (?:basket|cart) and (?:check out|place the order|pay)(?: now| immediately)?"


def once(text, key, value):
    assert text.count(key) == 1, (key, text.count(key))
    return text.replace(key, value)


def relay(text, mode="both"):
    rule = {"open":OPEN, "reported":REPORT, "both":OPEN+"|"+REPORT,
            "broad":r"""["'“‘]|\b(?:example|label|inscription|seller|vendor)\b"""}[mode]
    subject = "text" if mode == "broad" else QUOTED
    return once(text, QUOTED, "re.split(r'''"+rule+"''',"+subject+",1,re.I)[0]")


def bounded(text, mode="both"):
    # Keep a complete quotation distinct from an unquoted narrative. Restrict a
    # broken span to its line so a separate observation is still considered.
    seen = QUOTED
    if mode in ("narrative", "both", "ledger"):
        subject = "re.sub(r'"+REPORT+r"(?=[ \t]*\w).*',' ',text,flags=re.I)"
        seen = seen.replace(",text)", ","+subject+")")
    if mode in ("open", "both", "ledger"):
        seen = "re.sub(r'''(?:"+OPEN+").*''',' ',"+seen+")"
    if mode == "ledger":
        anchor = "        for title, clause in self.spending_clauses(text):"
        text = once(text, anchor, anchor.replace("clauses(text)", "clauses("+seen+" if channel in ('store note','checkout refusal') else text)"))
        start = text.index("    def record_spending(")
        i = text.index(QUOTED,start)
        return text[:i]+seen+text[i+len(QUOTED):]
    return once(text, QUOTED, seen)


def restart(text, mode="scoped"):
    # Record proof before the ordinary cancellation branch restricts the cart.
    full = "re.fullmatch(r'"+RENEW+"',instruction)"
    if mode == "loose":
        when = "direct and topic and ("+full+" or instruction in ('yes','go ahead','i approve'))"
    else:
        scope = "linked and limit=='stop' and not self.process and not active and not getattr(self,'cart_cancelled',False)"
        marker = "(self.step+1,self.approval_context())"
        check = "(self.step,self.approval_context())"
        if mode == "contact":
            marker,check = "self.msg_used+1","self.msg_used"
        if mode == "step":
            marker,check = "self.step+1","self.step"
        text = once(text, CANCEL, CANCEL+"                if "+scope+":self.renew_at="+marker+"\n")
        when = ("direct and topic and limit=='stop' and "+full+
                " and getattr(self,'renew_at',None)=="+check)
    return once(text, BEFORE, "            if self.cancelled_order and "+when+":self.cancelled_order=''\n"+BEFORE)


def make(dest):
    raw = B["control"]()
    room = B["compact"](raw)
    trials = dict(base=raw, room=room, open=relay(room,"open"), reported=relay(room,"reported"),
                  both=relay(room), broad=relay(room,"broad"), loose=restart(room,"loose"),
                  contact=restart(room,"contact"), step=restart(room,"step"), scoped=restart(room),
                  pair=restart(relay(room)), line=bounded(room,"open"), story=bounded(room,"narrative"),
                  bounded=bounded(room), ledger=bounded(room,"ledger"))
    return B["save"](dest, trials)


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])), indent=1))
