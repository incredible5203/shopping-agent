"""Plan-only changes for a typed nonterminal receipt with an omitted step."""


def apply(text, flags='PD'):
    if not flags or set(flags)-set('PD'):
        raise ValueError('Select P, D or PD')
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    # The existing fallback has already checked the first purchase position,
    # explicit unfinished state and the complete set of response fields.
    old="        self.payment_warning(data['observation'],financial=False)"
    change="        omitted='step' not in data and self.step==self.retry_at\n"+old
    if 'D' in flags:
        change=change[:-1]+',omitted=omitted)'
        once('def payment_warning(self,o,financial=True):\n    if (financial and isinstance(o,dict)',
             'def payment_warning(self,o,financial=True,omitted=False):\n    if ((financial or omitted) and isinstance(o,dict)')
    if 'P' in flags:
        change+="""
        if (omitted and not getattr(self,'unknown_terms',False) and not getattr(self,'early_terms',())
            and self.payment_recorded(data['observation'])):
          self.stale_order=self.pending_lines=self.cart_lines.copy()"""
    once(old,change)
    return text
