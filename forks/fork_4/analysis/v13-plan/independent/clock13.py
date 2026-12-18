"""Offline v13 alternatives for repeated financial terms and a spent order budget."""


def apply(text, mode='EL'):
    assert mode in ('E', 'L', 'EL', 'unclocked', 'global', 'hold')
    at = "      data = self.env.call(name, args)\n      if getattr(self,'pending_lines',None) is not None:"
    price = "pending_item['price']==self.cart_view.get('total')"
    step = " and data.get('step')==len(self.step_rows)+1"
    if mode in ('E', 'EL', 'unclocked'):
        assert text.count(price+step)==1
        check = ''
        if mode!='unclocked':
            assert text.count(at)==1
            text = text.replace(at, '      edit_step=self.step+1 if name==edit else None\n'+at)
            check = """
                 and (data.get('step')==len(self.step_rows)+1
                      or self.env.count==count+1 and data.get('step')==edit_step and 1<=edit_step<=self.max_steps)"""
        text = text.replace(price+step, price+check)
    left = '    return self.max_steps - self.step\n'
    if mode in ('L', 'EL', 'hold'):
        anchor = '      if (name==buy and len(self.step_rows)+1==getattr(self,\'terminal_at\',None)\n'
        assert text.count(anchor)==1
        attr = 'hold_exit' if mode=='hold' else 'order_budget_spent'
        text = text.replace(anchor, """      if (name==buy and order and data and data.get('finished') is False
          and self.step < self.max_steps==len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and [r[3] for r in self.step_rows]==[edit,ask] and len(self.tools)==4
          and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))):
        self."""+attr+"""=True
"""+anchor)
        if mode!='hold':
            assert text.count(left)==1
            text = text.replace(left, "    if getattr(self,'order_budget_spent',False):return 0\n"+left)
    if mode=='global':
        assert text.count(left)==1
        text = text.replace(left, '    return self.max_steps - max(self.step,len(self.step_rows))\n')
    return text
