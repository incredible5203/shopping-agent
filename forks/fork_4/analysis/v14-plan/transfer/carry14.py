"""Plan-only changes for a confirmed payment and acknowledged action counts."""


def apply(text, flags):
    assert flags and set(flags)<=set('HXL') and len(set(flags))==len(flags)
    assert not {'H','X'}<=set(flags)
    if 'H' in flags or 'X' in flags:
        start="""          if self.payment_recorded(data['observation']):
            self.stale_order=self.cart_lines.copy()"""
        assert text.count(start)==1
        text=text.replace(start,start+"""
            self.paid_delivery=self.step,self.consent""")
        mark="""      if (name==buy and order and data and getattr(self,'retry_at',None) is not None"""
        assert text.count(mark)==1
        text=text.replace(mark,"""      if (name==edit and data and getattr(self,'paid_delivery',None)==(count,self.consent)
          and data.get('replayed') is False and data.get('finished') is False
          and set(data)=={'step','observation','finished','replayed'} and type(data['step']) is int
          and data['step']==edit_step==self.step==len(self.step_rows)+1==self.env.count==count+1<=self.max_steps
          and self.msg_used==self.msg_limit==1 and self.consent==self.order_key() and not self.stopped()
          and len(self.cart_lines)==1
          and args==dict(sku=next(iter(self.cart_lines)),qty=1) and type(args['qty']) is int
          and (row:=self.rows.get(args['sku'])) and row.get('currency')==self.money
          and type(row.get('price')) in (int,float) and row['price']==self.payable==self.cart_total()
          and (o:=data['observation'])==self.cart_view==dict(ok=True,cart=[args],currency=self.money,total=self.payable)
          and o['ok'] is self.cart_view['ok'] is True and type(o['cart'][0]['qty']) is type(self.cart_view['cart'][0]['qty']) is int
          and type(o['total']) is type(self.cart_view['total']) in (int,float)):
        self.paid_delivery=self.step,self.consent
        self.stale_order=self.cart_lines.copy()
"""+mark)
        if 'X' in flags:
            # First trial, before the contact allowance was rechecked after payment.
            guarded="""          and self.msg_used==self.msg_limit==1 and self.consent==self.order_key() and not self.stopped()
          and len(self.cart_lines)==1"""
            assert text.count(guarded)==1
            text=text.replace(guarded,"""          and self.consent==self.order_key() and not self.stopped() and len(self.cart_lines)==1""")
    if 'L' in flags:
        old="""      if (name==buy and order and data and data.get('finished') is False
          and self.step < self.max_steps==len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and [r[3] for r in self.step_rows]==[edit,ask] and len(self.tools)==4
          and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))):
        self.order_budget_spent=True"""
        new="""      if count<2 and data and data.get('replayed',False) is not False:self.uncounted_prefix=True
      if (name in (buy,edit) and data and data.get('finished') is False
          and self.step < len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and (name==buy and order and [r[3] for r in self.step_rows]==[edit,ask] and len(self.tools)==4
               and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))
               or name==edit and getattr(self,'delayed_order_step',None)==count)):
        if name==buy and self.env.count==self.max_steps:self.order_budget_spent=True
        elif (data.get('replayed',False) is False and 'observation' in data
              and not getattr(self,'uncounted_prefix',False)):
          self.delayed_order_step=self.env.count
          if self.env.count==self.max_steps:self.order_budget_spent=True"""
        assert text.count(old)==1
        text=text.replace(old,new)
    return text
