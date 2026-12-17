"""Disposable alternatives for additional concurrent shopper messages."""
PIN='07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f'
ANCHOR='        if self.withdrawn(reply):\n'
CANCEL=r"""        if answer is not None and any(k.lower() in ('reply','answer','response') and isinstance(v,str) and v!=words and re.fullmatch(r"(?:no[,! ]+)?(?:please )?(?:cancel (?:my |the |this )?(?:order|purchase)|(?:do not|don't|never) (?:place (?:the |my |this )?order|check ?out|order|buy|purchase|proceed))[.!]*",v.strip().replace('’',"'"),re.I) for k,v in obs.items()):
            self.cancelled=True
"""
SCOPED=CANCEL.replace('no[,! ]+', 'no[.,! ]+').replace('(?:place (?:the |my |this )?order|check ?out|order|buy|purchase|proceed)', 'place (?:an? |the |my |this )?order')
BLANKET="""        if answer is not None and len(obs)>1:
            self.cancelled=True
"""
ALL_TEXT="""        if answer is not None and any(isinstance(v,str) and v!=words and self.withdrawn(v.lower()) for v in obs.values()):
            return
"""


FIELDS="""        if answer is not None and any(isinstance(v,dict) and isinstance(v.get('sku'),str) and v['sku'] in self.cart_lines and (v.get('stock')==0 or 'price' in v and v['price']!=self.basket_price(v['sku'])) for v in (obs,obs.get('event'))):
            self.cancelled=True
"""


def variant(src,arm):
    assert src.count(ANCHOR)==1
    edit={'v4':'','blanket':BLANKET,'all_text':ALL_TEXT,'cancel':CANCEL,'fields':FIELDS,'both':SCOPED+FIELDS,'scoped':SCOPED}[arm]
    return src.replace(ANCHOR,edit+ANCHOR)


def change(src: str) -> str:
    return variant(src,'scoped')


def skip_end(src: str) -> str:
    branch=SCOPED.replace('in obs.items()):', "in obs.items()) and not self.gate_due('end'):")
    assert src.count(ANCHOR)==1 and len(branch)>len(SCOPED)
    return src.replace(ANCHOR,branch+ANCHOR)

def guarded(src: str) -> str:
    branch=SCOPED.replace('self.cancelled=True','self.order_cancelled=True')
    stop='return self.cancelled or bool(self.denied_key'
    previous='        if self.withdrawn(reply):'
    assert src.count(stop)==src.count(previous)==1
    src=src.replace(stop,"return self.cancelled or getattr(self,'order_cancelled',False) or bool(self.denied_key")
    src=src.replace(previous,branch+previous)
    return src.replace(previous,"        if self.withdrawn(reply) or getattr(self,'order_cancelled',False):\n            self.consent=''")
