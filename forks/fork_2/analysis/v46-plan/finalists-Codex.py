"""Revised trial after the shipping-value and copied-text counterexamples."""
from pathlib import Path
from itertools import combinations
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
once=S["once"]
KEY="jkh"


def change(t,part,broad=False):
    if part=="j":
        t=S["edit"](t,"b")
        t=once(t,"k in ('text','value','content','message','messages','data','reply','response','answer','payload')",
                 "k in ('text','content','message','messages','data','reply','response','answer','payload') or k=='value' and 'reply' not in answer")
    if part=="k":
        marker="            if limit=='stop' and self.cancelled_order and self.cancelled_order==getattr(self,'cancel_pair',None) and instruction in"
        t=once(t,marker,r"""            if direct and not asking and not self.order_events and re.fullmatch(r'what (?:colou?r(?: or material)?|finish|material|size) would you like for the [\w -]+\?',text.strip(),re.I) and not re.search(r'\b(?:wording|print|engrave|label|copy|text)\b',brief):
                cancel=r'(?:please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)'
                other=r'''(?:i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,11}|(?:please )?(?:write|print|engrave) (?:"[^"]+"|'[^']+'|“[^”]+”) on (?:the |my )?(?:card|tag|label))'''
                join=r'(?:[.!] |, then )'
                if re.fullmatch(other+join+cancel+'|'+cancel+join+other+'|'+cancel,instruction):
                    self.cancel_pair=self.cancelled_order=words[:300]
                    self.mandate='stop'
"""+marker)
    if part=="h":
        marker="            if self.cart_lines:\n                self.note_exclusions(words)"
        t=once(t,marker,r"""            if limit=='' and self.mandate=='' and asking and isinstance(answer,dict) and answer.get('reply')==words and re.fullmatch(r'(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?',instruction):
                self.mandate='hold'
"""+marker)
        if not broad:
            t=once(t,"if limit=='' and self.mandate=='' and asking and isinstance(answer,dict)",
                     r"if limit=='' and self.mandate=='' and asking and self.shopper_words and re.fullmatch(r'(?:please |you may )?(?:pay|check out|place (?:the|my) order)(?: now)?[.!]?',self.shopper_words[-1].strip(),re.I) and isinstance(answer,dict)")
    return t


def variants(working=False,broad=False):
    raw=S["control"](working)
    arms=dict(base=S["B"]["control"](),u45=raw)
    for n in range(1,len(KEY)+1):
        for parts in combinations(KEY,n):
            k="".join(parts)
            arms[k]=change(arms[k[:-1] or "u45"],k[-1],broad)
            for ch in k:assert change(arms[k.replace(ch,"") or "u45"],ch,broad)==arms[k]
    return arms


def make(root,working=False,broad=False):
    arms=variants(working,broad)
    a,b=map(S["shape"],(arms["u45"],arms[KEY]))
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    return dict(S["B"]["save"](root,arms),selected=KEY,control45=S["PIN"],revision=S["REV"],scope=[a,b])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv,"--broad" in sys.argv),indent=1))
