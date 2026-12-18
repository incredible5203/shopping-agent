"""Plan-only tests of a required close, an exclusive exception and broad cart reuse."""


def apply(text, flags):
    assert set(flags)<=set('KJDY') and flags
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    if 'K' in flags:
        cue="""          self.stale_order=self.cart_lines.copy()
          return
        exception="""
        once(cue,"""          self.stale_order=self.cart_lines.copy()
          if re.fullmatch(prefix+r'you must (?:now )?(?:exit|close|leave)(?: the store| the session| this session| safely)?[.!]?',note.lower()):
            self.close_key=self.order_key()
            self.pending_lines=self.stale_order
          return
        exception=""")
        cue="        if (name==edit and data and self.cart_lines==self.pending_lines\n"
        once(cue,cue+"""            and (not hasattr(self,'close_key') or self.consent==self.close_key==self.order_key()
                 and not self.stopped() and data.get('step')==len(self.step_rows)+1
                 and not getattr(self,'early_clock',False) and self.current_warning()
                 and self.cart_view.get('total')==self.payable==self.cart_total()
                 and self.cart_view.get('currency')==self.money)
""")
    if 'J' in flags:
        cue="""          self.stale_order=self.cart_lines.copy()
          return
    rules=dict(state=state"""
        once(cue,"""          self.stale_order=self.cart_lines.copy()
          self.only_end_at=len(self.step_rows)+1
          return
    rules=dict(state=state""")
        cue="    if name == edit and not self.gate_stage and self.gate_due('choose'):\n"
        once(cue,"""    if name!=end and len(self.step_rows)==getattr(self,'only_end_at',None):
      return self.blocked('only closure permitted')
"""+cue)
    if 'D' in flags:
        cue="""        self.stale_order=self.cart_lines.copy()
        return
    if not isinstance(o,dict) or set(o)-{'status'"""
        once(cue,cue.replace('self.stale_order=', 'self.stale_order=self.pending_lines='))
    if 'Y' in flags:
        cue="      if getattr(self,'limited_order',False):\n"
        once(cue,"""      if name==buy and order and self.stale_order==self.cart_lines:self.pending_lines=self.stale_order
"""+cue)
    return text
