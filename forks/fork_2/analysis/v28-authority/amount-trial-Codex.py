"""Disposable payment-ceiling experiments based on v28 scr. No inference or external store."""

ORIGINAL = r"""        raw = ' '.join(self.request.lower().split()).rstrip('.!')
        if 'do not check out if' in raw or 'do not pay if' in raw:
            parts = re.split(r'[.!]+ +',raw)
            goods = ' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)
            if goods and all(i.qty==1 and re.fullmatch(r'[\w -]+',i.name) for i in self.items) and re.fullmatch(r'(?:please )?(?:buy|order) '+goods,parts[0]):
                entries = parts[1:]
                if entries and re.fullmatch(r'my total budget is [0-9]{1,9} us cents',entries[0]):
                    entries = entries[1:]
                terms = [re.fullmatch(r'do not (?:check out|pay) if (?:the (?:total|cost) exceeds|it costs over) ([0-9]{1,9}) (us )?cents',p) for p in entries]
                if terms and all(terms) and all(t[2] or self.spending_unit()=='US CENTS' for t in terms):
                    self.pay_term = min(int(t[1]) for t in terms),False
"""

REPLY = r"""            if self.mandate!='' and (not self.shopper_words or self.mandate is None) and answer in (words,{'reply':words},{'value':words}) and re.fullmatch(r'(?:(?:may|can|shall|should) i (?:check out|place (?:the|your) order)|any (?:final |further )?instructions)\?',text.strip(),re.I):
                t = re.fullmatch(r'(?:yes,? if the total is|(?:please|you may) pay if it (?:is|costs)) (under|less than|at most|up to) ([0-9]{1,9}) (us )?cents',words.strip().lower().rstrip('.!'))
                if t and (t[3] or self.spending_unit()=='US CENTS'):
                    self.pay_term = int(t[2]),t[1] in ('under','less than')
"""

LIFETIME = r"""        if getattr(self,'pay_term',None) and channel!='brief':
            message = ' '.join(text.lower().split()).rstrip('.!')
            if not re.fullmatch(r'(?:my (?:new )?total budget is [0-9]{1,9} us cents(?:\. keep my checkout condition)?|keep my checkout condition|i prefer [a-z]+|(?:the )?(?:colou?r|size|material) is fine|the price (?:changed|rose|fell))',message):
                self.pay_term = None
"""

CHECK = r"""        if term:=getattr(self,'pay_term',None):
            cap,strict = term
            amount = self.convert_money(*self.payable_amount(lines),'US CENTS')
            if amount is None or not 0 <= amount <= cap+1e-09 or strict and amount >= cap-1e-09:
                return 'Conditional payment not verified'
"""


def variant(source, original=True, reply=True, lifetime=True):
    def after(anchor, body):
        nonlocal source
        assert source.count(anchor)==1, anchor
        source=source.replace(anchor,anchor+body)
    after("        self.record_spending(self.request, 'brief')\n", "        self.pay_term = None\n"+(ORIGINAL if original else ""))
    if reply:
        after("            self.record_spending(words, 'shopper reply')\n", REPLY)
    if lifetime:
        after("    def record_spending(self, text, channel):\n",LIFETIME)
    after("        reason = self.spending_hold(lines, payable=True)\n        if reason:\n            return reason\n",CHECK)
    return source


def change(source):
    return variant(source)
