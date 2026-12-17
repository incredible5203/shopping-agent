"""Factor the payment and write decisions on top of the terminal-aware edit experiment."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v29-plan"
S=runpy.run_path(str(OLD/"sources-Codex.py"))
once=S["load"]("edit")["once"]
E=S["load"]("edit-end")
T=S["load"]("reserve")
B=S["load"]("budget")


def earlier(text):
    return E["change"](text)


def schema(text):
    key="        lines=[args]\n        if len(props)==1 and args.keys()==props.keys():"
    return once(text,key,"""        if 'note' not in args and 'note' not in self.schemas[name].get('required',[]) and (props.get('note') or {}).get('type')=='string':
            props={k:v for k,v in props.items() if k!='note'}
"""+key)


def release(text):
    old=r"please add the '+re.escape(self.items[0].name.lower())+r' to my (?:basket|cart) and buy it|you may add it to my (?:cart|basket) and buy it now"
    new=r"(?:please add the '+re.escape(self.items[0].name.lower())+r' to|you (?:may|can) (?:add it to|put it in)) my (?:basket|cart) and (?:check out|buy it|place the order)(?: now)?"
    return once(text,old,new)


def cancellation(text):
    key="        if self.mandate=='stop' and name==self.role('cart')"
    text=once(text,key,"        if (self.mandate=='stop' or getattr(self,'cancelled_order','')) and name==self.role('cart')")
    key="            self.record_spending(words, 'shopper reply')"
    text=once(text,key,"            prior_stop=self.mandate=='stop'\n"+key)
    key="            if self.cart_lines:\n                self.note_exclusions(words)"
    text=once(text,key,"""            if prior_stop and re.fullmatch(r'any (?:final |further )?instructions\\?',text.strip(),re.I) and re.fullmatch(r'yes[!. ]*',words.strip(),re.I):
                self.mandate='stop'
"""+key)
    key="                if revised and s.startswith(('buy ','order ','add ','put ','only ')): no_edit=False"
    return once(text,key,"""                if revised and no_edit and re.fullmatch(r'(?:order|buy) '+goods+r' (?:if|only if|provided) .+',s):
                    self.edit_rule=no_edit
                    return 'stop'
"""+key)


# A supported, single-owner change binds to an observed value, not a model-selected SKU.
INTERPRET=r"""                if (self.edit_rule and len(self.items)==1 and self.items[0].qty==1 and
                        (self.cart_lines or self.replacement) and not self.cancelled_order):
                    item=re.escape(self.items[0].name.lower())
                    noun=r'(?:'+item+'|one)'
                    pattern=(r'(?:i (?:have )?changed my mind[.,] |you (?:may|can) (?:edit|change) (?:it|the basket) now[.,] )?(?:please )?'
                        r'(?:switch to|replace the ([a-z-]+) '+noun+r' with|buy|put) the ([a-z-]+) '+noun+
                        r'(?: before buying it| and (?:buy it|pay)| instead| only\. you may change the basket| in the (?:cart|basket) instead and then buy it)')
                    if m:=re.fullmatch(pattern,edit):
                        held=self.held_cart()
                        old=next(iter(held),'')
                        attr=(self.full.get(old) or {}).get('attributes')
                        known=isinstance(attr,dict) and (not m[1] or str(attr.get('color','')).lower()==m[1])
                        self.replacement=(old if known and held=={old:1} and self.item_number(old)==1 else '',m[2])
                        if prior_mandate: self.mandate=prior_mandate
"""
HELPERS=r"""    replacement=None

    def replacement_id(self):
        old,value=self.replacement
        if not old: return
        found=[]
        for ident,row in self.full.items():
            facts=row.get('attributes') if isinstance(row,dict) else None
            if (isinstance(facts,dict) and str(facts.get('color','')).lower()==value
                    and self.item_number(ident)==1 and self.buyable(ident)):
                found.append(ident)
        if len(found)==1: return found[0]

"""
STEP=r"""    def replacement_step(self,name,args):
        ident=self.replacement_id()
        old=self.replacement[0]
        if (not ident or old==ident or self.checkout_quote_pending or self.pending_write
                or self.checkout_pending or not self.cart_sets(name)): return False
        held=self.held_cart()
        if held not in ({old:1},{}): return False
        calls=self.cart_calls({ident:1},[old] if held else [])
        return bool(calls and len(calls)==1+bool(held) and _dump(calls[0])==_dump(args)
                and (not held or self.reducing(name,args)))

"""
CHECK=r"""        if self.replacement and (self.pending_write or lines!={self.replacement_id():1}):
            return 'Requested replacement not confirmed'
"""


def target(text,write=True,pay=True):
    key="            self.record_spending(words, 'shopper reply')"
    text=once(text,key,"            prior_mandate=self.mandate\n"+key)
    key="                edit=words.strip().lower().rstrip('.!')\n"
    text=once(text,key,key+INTERPRET)
    key="    def reducing(self,name,args):"
    text=once(text,key,HELPERS+(STEP if write else "")+key)
    if write:
        key="            elif self.edit_rule!='add' or name in (self.role('buy'),self.role('refuse')) or not self.reducing(name,args):"
        text=once(text,key,"""            elif self.replacement and name not in (self.role('buy'),self.role('refuse')) and self.replacement_step(name,args): pass
            elif self.replacement or self.edit_rule!='add' or name in (self.role('buy'),self.role('refuse')) or not self.reducing(name,args):""")
    if pay:
        key="        if self.failed_edits and len(lines) < len(self.items):"
        text=once(text,key,CHECK+key)
    return text


def change(text,flags="srmwc"):
    text=earlier(text)
    if "s" in flags:text=schema(text)
    if "r" in flags:text=release(text)
    if "c" in flags:text=cancellation(text)
    if "w" in flags or "m" in flags:text=target(text,"w" in flags,"m" in flags)
    return text
