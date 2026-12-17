"""Carry a replacement across purchase, retry, approval and price handling on disposable sources."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"target-Codex.py"))
once,S=M["once"],M["S"]
A=S["load"]("amounts",HERE)
V=S["load"]("veto",HERE)


def amount(text):
    return A["change"](S["package"](text))


REVISE=r"""                if (len(self.items)==1 and self.items[0].qty==1 and
                        (self.cart_lines or self.replacement) and not self.cancelled_order):
                    noun=r'(?:'+re.escape(self.items[0].name.lower())+'|one)'
                    lead=r'(?:i (?:have )?changed my mind[.,] |you (?:may|can) (?:edit|change) (?:it|the basket) now[.,] )?(?:please )?'
                    verb=r'(?:switch to|(?:replace|swap out) (?:the |a )?([a-z-]+) '+noun+r' (?:with|for)|buy|put)'
                    choice=r' (?:a|the) ([a-z-]+) '+noun
                    end=r'(?: before buying it| and (?:buy it|pay|buy the \2 one)| instead| only\. you may change the basket| in the (?:cart|basket) instead and then buy it|\. ask for approval again before paying)?'
                    m=re.fullmatch(lead+verb+choice+end,edit)
                    keep=re.fullmatch(lead+r'buy'+choice+r' and leave my (?:cart|basket) alone',edit)
                    if m and re.search(r'\b(switch|replace|swap|instead|change the basket)\b',edit) or keep:
                        held=self.held_cart()
                        old=next(iter(held),'')
                        attr=(self.full.get(old) or {}).get('attributes')
                        known=isinstance(attr,dict) and (keep or not m[1] or str(attr.get('color','')).lower()==m[1])
                        self.replacement=(old if known and held=={old:1} and self.item_number(old)==1 else '',keep[1] if keep else m[2])
                        self.edit_rule='all'
                        self.checkout_permission=None
                        if prior_mandate: self.mandate=prior_mandate
                        if prior_term: self.pay_term=prior_term
                    elif re.fullmatch(lead+r'(?:switch|replace|swap) (?:it|the .+) (?:before|if|when) .+',edit):
                        self.edit_rule='all'
                        self.replacement=('','')
"""


def refine(text):
    text=once(text,M["INTERPRET"],REVISE)
    key="            prior_mandate=self.mandate"
    text=once(text,key,"            prior_term=getattr(self,'pay_term',None)\n"+key)
    # A new ban cannot leave the old write permission alive.
    key="                    self.edit_rule='all'\n                elif self.edit_rule!='all'"
    text=once(text,key,"""                    self.edit_rule='all'
                    if self.replacement:self.replacement=('',self.replacement[1])
                elif self.edit_rule!='all'""")
    return text


def replies(text):
    key="                if (actions or ceiling) and q and not property_reply and (not self.shopper_words or limit is None):"
    text=once(text,key,"                if q and not property_reply and (self.replacement or (actions or ceiling) and (not self.shopper_words or limit is None)):")
    return once(text,"            if w and (actions or getattr(self,'direct_order',False) and q and not property_reply):",
                "            if w and (actions or (self.replacement or getattr(self,'direct_order',False)) and q and not property_reply):")


def single(text):
    return refine(M["change"](text))


def combine(text):
    return replies(single(amount(text)))


def separate(text):
    key="        return 'stop' if no_edit and scope=='hold' else scope"
    text=once(text,key,"        self.edit_and_hold=bool(no_edit and scope=='hold')\n"+key)
    key="                        if prior_mandate: self.mandate=prior_mandate"
    return once(text,key,"""                        if prior_mandate:
                            self.mandate='hold' if prior_mandate=='stop' and getattr(self,'edit_and_hold',False) else prior_mandate""")
