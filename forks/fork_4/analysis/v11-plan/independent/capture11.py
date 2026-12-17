"""Plan-only transformation for affirmative, direct payment evidence."""
ANCHOR = "        self.payment_warning(data['observation'])\n"
ADDITION = """        if (len(self.step_rows)+1==self.step==data['step'] and not getattr(self,'unknown_terms',False)
            and not getattr(self,'early_terms',()) and self.payment_recorded(data['observation'])):
          self.stale_order=self.pending_lines=self.cart_lines.copy()
"""
METHOD = '''  def payment_recorded(self,o):
    if not isinstance(o,dict):return False
    if set(o)=={'payment_status'}:return o['payment_status'] in ('captured','settled')
    if set(o)=={'paid','receipt'}:return o['paid'] is True and o['receipt']=='accepted'
    return (o.get('ok') is True and o.get('charged') is True and
            (len(o)==2 or set(o)=={'ok','charged','order_id'} and isinstance(o['order_id'],str)
             and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',o['order_id']) is not None))

'''
def apply(source):
    anchor = '  def stale_checkout(self,o):\n'
    assert source.count(ANCHOR)==source.count(anchor)==1 and 'def payment_recorded(' not in source
    return source.replace(ANCHOR, ANCHOR+ADDITION).replace(anchor,METHOD+anchor)
