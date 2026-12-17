"""Experimental warning guards in disposable private sources."""


def apply(text, flags='UBW'):
    assert flags and set(flags)<=set('SUBWF') and not {'S','U'}<=set(flags)
    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    mark="      if (name==buy and len(self.step_rows)+1==getattr(self,'terminal_at',None)"
    once(mark,"""      elif (name==buy and order and data and getattr(self,'early_clock',False)
            and self.consent and self.consent==self.order_key() and self.msg_used==self.msg_limit==1
            and [r[3] for r in self.step_rows]==[edit,ask] and self.simple_tools()
            and data.get('finished') is False and set(data)-{'step'}=={'observation','finished'}
            and self.current_warning()):
        self.payment_warning(data['observation'],financial=False,early=True)
"""+mark)
    if 'W' in flags:
        once(mark,"""      if (name==buy and order and data and len(self.step_rows)==3 and self.direct_result(data)
          and data['step']==4 and getattr(self,'reversal_notice',None) is not None
          and data['observation']==self.reversal_notice and data['observation'].get('pending') is True):
        self.decline_at=4
"""+mark)
        once("      if len(self.step_rows)==getattr(self,'terminal_at',None):\n",
             "      if len(self.step_rows)==getattr(self,'terminal_at',None) or decline and len(self.step_rows)==getattr(self,'decline_at',None):\n")
    mark="  def payment_warning(self,o,financial=True"
    once(mark,"""  def current_warning(self):
    if (getattr(self,'unknown_terms',False) or getattr(self,'early_terms',())
        or len(self.items)!=1 or len(self.cart_lines)!=1 or not self.direct_order(self.items[0])):return False
    row=self.rows.get(next(iter(self.cart_lines)))
    return (isinstance(row,dict) and not set(row)-{'sku','title','category','price','stock','currency'}
            and self.simple_view(row))

"""+mark+",early=False")
    once("      if o.get('ok') is False and 'pending' not in o:", "      if not early and o.get('ok') is False and 'pending' not in o:")
    once("      if 'retry' in tags and not tags & {'stop','forbid'}:", "      if not early and 'retry' in tags and not tags & {'stop','forbid'}:")
    mark="""    elif 'stop' in tags or financial and 'forbid' in tags and o.get('pending') is True:
      self.hold_exit=True"""
    if 'U' in flags:
        anchor="    if o.get('pending',True) is not True or o.get('ok',False) is not False:return\n"
        once(anchor,anchor+"""    if early and ('terms' in o or o.get('pending') is not True and o.get('ok') is not False):return
""")
    if not set(flags)&{'S','U'}:
        once("      if re.fullmatch(progress+r'[.!;] '","      if not early and re.fullmatch(progress+r'[.!;] '")
        result=mark.replace("elif 'stop'","elif not early and 'stop'")
    else:result=mark
    if 'B' in flags or 'F' in flags:
        result+="""
    elif (not financial and tags=={'state','retry','forbid'} and o.get('pending') is True
          and 'terms' not in o and self.current_warning()):
      self.terminal_at=len(self.step_rows)+1"""
        if 'F' in flags:result=result.replace("tags=={'state','retry','forbid'}","'forbid' in tags")
    if 'W' in flags:
        result+="""
    elif (not financial and tags=={'state','forbid'} and o.get('pending') is True
          and set(o) in ({'pending','status','message'},{'pending','status','notice'})
          and re.fullmatch(state+r'[.!]?',o['status'].strip(),re.I)
          and re.fullmatch(action+' '+effect+r'[.!]?',o.get('message',o.get('notice')).strip().replace('_',' '),re.I)
          and self.current_warning()):
      self.reversal_notice=o.copy()"""
    once(mark,result)
    return text
