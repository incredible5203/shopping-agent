"""Generate disposable v13 payment-evidence experiments from the v12 source."""


def apply(text, flags='CNQ'):
    if not flags or set(flags)-set('CNQ') or len(set(flags))!=len(flags):
        raise ValueError('Select C, N or Q once')
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    # Retain ordinary limits and require precisely one departure from the usual
    # cart. This switch is never set by the conditional permission reader.
    variants=[]
    if 'C' in flags:
        variants.append("""      if (self.money!=u and isinstance(self.money,str) and re.fullmatch(r'[A-Z]{3}',self.money)
          and self.cart_view==dict(expected,currency=self.money) and type(self.cart_view['cart'][0]['qty']) is int):matched=True""")
    if 'N' in flags:
        variants.append("""      if (self.money is None and self.cart_view=={k:w for k,w in expected.items() if k!='currency'}
          and type(self.cart_view['cart'][0]['qty']) is int):matched=True""")
    if 'Q' in flags:
        variants.append("""      if self.money==u and self.cart_view==expected and type(self.cart_view['cart'][0]['qty']) is float:matched=True""")
    once('def simple_sale(self,question,bound=None,scope=None):',
         'def simple_sale(self,question,bound=None,scope=None,receipt=False):')
    once("""    if not (v>0 and v==self.cart_total()==self.payable and self.money==row.get('currency')==u and getattr(self,'cart_seen_at',None)==self.step-1 and self.cart_view==dict(ok=True,cart=[dict(sku=i,qty=1)],currency=u,total=v) and self.cart_view['ok'] is True and type(self.cart_view['cart'][0]['qty']) is int):return False""",
         """    if not (v>0 and v==self.cart_total()==self.payable and row.get('currency')==u and getattr(self,'cart_seen_at',None)==self.step-1):return False
    expected=dict(ok=True,cart=[dict(sku=i,qty=1)],currency=u,total=v)
    if receipt:
      matched=False
"""+'\n'.join(variants)+"""
      if not matched or self.cart_view['ok'] is not True:return False
    elif not (self.money==u and self.cart_view==expected and self.cart_view['ok'] is True and type(self.cart_view['cart'][0]['qty']) is int):return False""")
    once(""",reply)
              and self.simple_sale(text)):
            self.retry_at=self.step+1""",
         """,reply)):
            if self.simple_sale(text):self.retry_at=self.step+1
            elif self.simple_sale(text,receipt=True):self.receipt_at=self.step+1""")
    marker="      if (name==buy and order and data and len(self.step_rows)==3 and self.direct_result(data)"
    once(marker,"""      elif (name==buy and order and data and self.step==len(self.step_rows)+1==getattr(self,'receipt_at',None)
            and self.consent==self.order_key() and not getattr(self,'unknown_terms',False) and not getattr(self,'early_terms',())
            and (self.direct_result(data) and data['step']==self.step or set(data)=={'observation','finished'} and data['finished'] is False)):
        observation=data['observation']
        if self.payment_recorded(observation):self.stale_order=self.pending_lines=self.cart_lines.copy()
        elif isinstance(observation,dict) and 'detail' in observation:self.payment_warning(observation)
"""+marker)
    return text
