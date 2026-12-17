"""Disposable mixed instruction trials. The p package is the input, with optional unrelated changes."""
PIN="70486cc67d171fa559a05ff04ceab8820adc8c692fcd38a15e068a2dc1ce4836"
CART=r"leave (the|my) (cart|basket) alone|do not add anything to (the|my) (cart|basket)"
START="                entries = [p for p in entries if not re.fullmatch("
GATE="            if (actions or ceiling) and (w:=words.strip().lower().rstrip('.!')):"
AMOUNT="                if q and not property_reply and (not self.shopper_words or limit is None):"
ACTION="            if actions and w:"
HOLD="                    if limit in (None,'wait','') and q: self.mandate='hold'"


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def intake(text):
    # The complete modifier grammar in request_scope. Unknown clauses must continue to fail validation.
    return once(text,START,START+"\n                    r'"+CART+"',p.removeprefix('please ')) and not re.fullmatch(")


def denial(text):
    text=once(text,GATE,"            if w:=words.strip().lower().rstrip('.!'):")
    text=once(text,AMOUNT,AMOUNT.replace("if q","if (actions or ceiling) and q"))
    text=once(text,ACTION,"            if w and (actions or q and not property_reply):")
    text=once(text,"                if q and re.fullmatch(r'(yes,? (but )?)?(only after|",
              "                if actions and q and re.fullmatch(r'(yes,? (but )?)?(only after|")
    return once(text,HOLD,HOLD+"""
                    if ceiling and q: self.pay_term=ceiling
                elif not actions: pass""")


def unbound(text):
    return denial(intake(text))


def context(text):
    gate="        if 'do not check out if' in raw or 'do not pay if' in raw:"
    text=once(text,gate,"""        self.direct_order=False
        if raw.startswith(('buy ','order ','please buy ','please order ')):""")
    key="                if terms and all(terms) and all(t[2] or self.spending_unit()=='US CENTS' for t in terms):"
    text=once(text,key,"""                self.direct_order=all(terms) and all(t[2] or self.spending_unit()=='US CENTS' for t in terms)
                if terms and self.direct_order:""")
    key="            if w and (actions or q and not property_reply):"
    text=once(text,key,key.replace("or q","or getattr(self,'direct_order',False) and q"))
    key='            if re.search(r"\\b(?:cancel|call off|stop|abort) '
    return once(text,key,"""            self.direct_order=bool(getattr(self,'direct_order',False) and w and q and not property_reply and w in ('yes','yes, proceed','yes proceed','go ahead','i approve'))
"""+key)


def change(text):
    return context(unbound(text))


def later(text):
    """Optional experiment on a validated follow-up to an otherwise unambiguous order."""
    k=" and q and not property_reply and (not self.shopper_words or limit is None):"
    return once(text,k,k[:-2]+" or getattr(self,'direct_order',False)):")
