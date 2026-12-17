"""Plan-only transform of the four-space v7 working source. No store inputs are required."""
from pathlib import Path
import sys


def replace_once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


# Classify only direct nonterminal receipts. Do not infer rejection from a missing result.
RECEIPT = r'''    def stale_checkout(self,o):
        if not isinstance(o,dict) or not o:return False
        if o.get('pending',True) is not True or o.get('ok',False) is not False:return False
        if o=={'pending':True}:return True
        keys=set(o)-{'ok','pending','source'}
        if len(keys)!=1 or not keys<={'status','notice','message','error'}:return False
        text=o[next(iter(keys))]
        if not isinstance(text,str):return False
        text=text.strip().lower()
        subject=r'(?:(?:the |your )?(?:payment|transaction|transfer|charge|order) )'
        state=r'(?:(?:is |remains )?(?:pending|processing|in (?:progress|review)|under review|awaiting (?:confirmation|approval)))'
        waiting=r'waiting (?:for|on) (?:the )?payment (?:processor|provider|service|confirmation)'
        sent=r'(?:sent|submitted) to (?:the |your )?(?:acquiring )?bank'
        stop=r'(?:please )?(?:do not|never) (?:retry|resubmit|pay again|charge again|try again|submit a second payment)'
        if 'source' not in o:
            if re.fullmatch('(?:'+subject+state+'|'+waiting+')(?:[.,;!] '+stop+')?[.!]?',text):return True
            failed=subject+r'(?:was |has been )?(?:rejected|declined|refused)'
            if re.fullmatch('(?:(?:'+sent+'|'+failed+')[.,;!] )?'+stop+'[.!]?',text):return True
        if o.get('ok') is not False or 'pending' in o:return False
        if 'source' in o and o['source'] not in ('discontinued item','discontinued product'):return False
        article=r'(?:(?:the |this |your )?(?:selected )?(?:listing|item|product))'
        gone=r'(?:(?:is |has been )discontinued|is no longer (?:available|for sale))'
        if re.fullmatch(article+' '+gone+'[.!]?',text):return True
        change=r'(?:(?:the )?(?:price|total) (?:has )?(?:changed|increased)|cannot proceed at the specified price)'
        price=re.fullmatch(change+r'[.,;!] (?:the )?new total(?: is|:)? '+ORDER_AMOUNT+r'[.!]?',text)
        return bool('source' not in o and price and price[2].upper()==self.money and float(price[1])>self.payable)

'''


def apply(source):
    """Reuse the existing v7 contract proof without changing ordinary or limited grants."""
    field = "        amount=r'([0-9]{1,9}(?:\\.[0-9]{1,2})?) ([a-z]{3})'\n"
    text = replace_once(source, field, "        amount=ORDER_AMOUNT\n")
    text = replace_once(text, "\nORDER_PERMISSION=", "\nORDER_AMOUNT=" + field.strip().split("=", 1)[1] + "\nORDER_PERMISSION=")
    split = "        if not (bound or scope or receipt):return False\n"
    text = replace_once(text, split, split + '''        if not self.simple_sale(question,bound,scope):return False
        self._once=self.limited_order=True
        return True

    def simple_sale(self,question,bound=None,scope=None):
        amount=ORDER_AMOUNT
''')
    old = "        self._once=self.limited_order=True\n        return True\n\n    def grants"
    text = replace_once(text, old, "        return True\n\n" + RECEIPT + "    def grants")
    grant = "                    self.consent, self.denied_key = key,''\n"
    text = replace_once(text, grant, grant + r'''                    if (direct and self.step==2 and obs==dict(reply=words) and not getattr(self,'_once',False)
                        and re.fullmatch(r'(?:yes|(?:yes,? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead)|i approve (?:my|this|the) order)[.!]?',reply)
                        and self.simple_sale(text)):
                        self.retry_at=self.step+1
''')
    entry = "            data = self.env.call(name, args)\n            if getattr(self,'limited_order',False):"
    return replace_once(text, entry, '''            data = self.env.call(name, args)
            if (name==buy and order and data and self.step==getattr(self,'retry_at',None)
                and self.direct_result(data) and self.stale_checkout(data['observation'])):
                self.stale_order=self.cart_lines.copy()
            if getattr(self,'limited_order',False):''')


def build(with_issue=False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import capacity
    import economy
    text = capacity.adjust(apply(capacity.control()), 2)
    if with_issue:
        text = economy.apply(text, 'issue')
    compile(text, '<retry-trial>', 'exec')
    return text


if __name__ == '__main__':
    from hashlib import sha256
    for option in (False, True):
        raw = build(option).encode('utf-8')
        print('retry+issue' if option else 'retry', len(raw), sha256(raw).hexdigest())
