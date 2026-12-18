"""Temporary post-event partial permissions only. No additional read or price parser."""
POINT = "            if limit=='' and order_turn and re.fullmatch("
RULE = r"""            if linked and not self.cancelled_order and len(self.items)==1 and self.items[0].qty==1:
                item=re.escape(self.items[0].name.lower())
                if re.fullmatch(r'please put the '+item+r' in (my|the) (basket|cart) only|(please switch to another '+item+r'|you may update (my|the) (basket|cart) only)\. do not pay',instruction):self.mandate='hold'
"""


def apply(text):
    assert text.count(POINT)==1 and RULE not in text
    return text.replace(POINT,RULE+POINT)


def wide(text):
    # A deliberately weak alternative for comparison only.
    rule=r"""            if linked and re.match(r'(please (put|switch)|you may update) ',instruction):self.mandate='hold'
"""
    assert text.count(POINT)==1
    return text.replace(POINT,rule+POINT)
