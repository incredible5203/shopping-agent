"""Plan-only deltas for another cart receipt under a prior financial disclosure."""


def apply(text, mode='current'):
    assert mode in ('current','matched','exact','broad','unclocked')
    anchor = '        if (name==edit and data and self.direct_result(data) and self.cart_lines==self.pending_lines'
    assert text.count(anchor)==1
    clock = '' if mode=='unclocked' else " and data.get('step')==len(self.step_rows)+1"
    scope = "'terms' in data" if mode=='broad' else "isinstance(data.get('terms'),str) and data['terms'] in getattr(self,'early_terms',())"
    if mode=='matched':
        scope += "\n                 and self.rows.get(next(iter(self.pending_lines)),{}).get('currency')==self.cart_view.get('currency')"
    if mode=='current':
        scope += """
                 and len(self.pending_lines)==1 and self.msg_used==self.msg_limit==1
                 and not getattr(self,'unknown_terms',False) and self.consent and self.consent==self.order_key() and not self.stopped()
                 and (pending_item:=self.rows.get(next(iter(self.pending_lines))))
                 and pending_item.get('currency')==self.money==self.cart_view.get('currency')
                 and type(pending_item.get('price')) in (int,float) and pending_item['price']==self.cart_view.get('total')"""
    return text.replace(anchor, """        if (name==edit and data and self.cart_lines==self.pending_lines
            and (self.direct_result(data) or len(self.step_rows)==getattr(self,'terminal_at',None)
                 and """+scope+clock+"""
                 and self.direct_result({k:v for k,v in data.items() if k!='terms'}))""")
