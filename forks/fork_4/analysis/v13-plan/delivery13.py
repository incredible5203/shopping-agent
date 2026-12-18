"""Plan-only delivery flag tests. The narrow experiment never enables consent."""
def apply(text, mode='T'):
    assert mode in ('T','U','wide')
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    cue='      data = self.env.call(name, args)\n'
    if mode=='wide':
        once(cue,cue+"""      if data and data.get('replayed') is False:data={k:w for k,w in data.items() if k!='replayed'}
""")
        return text
    once(cue,cue+"""      if (data and len(self.tools)==4 and data.get('replayed') is False and data.get('finished') is False
          and set(data)=={'step','observation','finished','replayed'} and type(data['step']) is int
          and data['step']==self.step==len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and 1<=self.step<=min(3,self.max_steps) and getattr(self,'delivered_at',0)==self.step-1
          and name==(edit,ask,buy)[self.step-1]):
        self.delivered_at=self.step
        if (self.step==3 and order and getattr(self,'delivered_order',False) and self.consent
            and self.consent==self.order_key() and self.payment_recorded(data['observation'])):
          self.stale_order=self.pending_lines=self.cart_lines.copy()
""")
    once('def simple_sale(self,question,bound=None,scope=None,receipt=False):',
         'def simple_sale(self,question,bound=None,scope=None,receipt=False,delivered=False):')
    once("or not getattr(self,'direct_edit',False) or self.step!=2:",
         "or not (delivered or getattr(self,'direct_edit',False)) or self.step!=2:")
    once("          if (direct and self.step==2 and obs==dict(reply=words) and not getattr(self,'_once',False)",
         "          if ((direct or getattr(self,'delivered_at',None)==2) and self.step==2 and obs==dict(reply=words) and not getattr(self,'_once',False)")
    once('            if self.simple_sale(text):self.retry_at=self.step+1',"""            if not direct:
              self.delivered_order=self.simple_sale(text,delivered=True) or self.simple_sale(text,receipt=True,delivered=True)
            elif self.simple_sale(text):self.retry_at=self.step+1""")
    if mode=='U':
        # The next branch invalidates pending lines on every non-edit, including this payment.
        once("and self.payment_recorded(data['observation'])):\n          self.stale_order=self.pending_lines=self.cart_lines.copy()\n      if getattr(self,'pending_lines',None) is not None:",
             "and self.payment_recorded(data['observation'])):\n          self.stale_order=self.cart_lines.copy()\n      if getattr(self,'pending_lines',None) is not None:")
    return text
