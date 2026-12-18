"""Plan-only exit experiments on disposable copies of the v12 private source.

V keeps the existing declaration rules and checks a repeated response for
additional approved replies. M carries reversal evidence through exact cart
responses. G, F, E, X and L are diagnostics. Z and Y require M and remain
outside the selected transformation.
"""


def apply(text, flags='VM'):
    selected=set(flags)
    if (not flags or len(selected)!=len(flags) or selected-set('GEFXVMZYL')
            or len(selected&set('VGF'))>1 or len(selected&set('MEX'))>1):
        raise ValueError('Invalid receipt experiment')

    def once(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)

    # Share the exact existing expression with the receipt marker. The CNQ
    # experiment closes the enclosing condition on the same line.
    if selected&{'G','F','V'}:
        mark="              and re.fullmatch(r'(?:(?:yes|sure|ok(?:ay)?|approved|absolutely)"
        row=next(line for line in text.splitlines() if line.startswith(mark))
        expression,ending,suffix=row.split('and ',1)[1].partition(',reply)')
        assert ending and suffix in ('','):')
        check=expression+ending
        once(row,"              and self.direct_reply(reply)"+suffix)
        anchor="  def declared_risk(self,data,end):"
        once(anchor,"  def direct_reply(self,reply):\n    return "+check+"\n\n"+anchor)
        old="    if ((getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3)\n        and ('terms' in data"
        once(old,"    irregular=getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3\n    if (irregular and ('terms' in data")
        mark="    if not self.direct_order(item) or not re.fullmatch(r'(?:yes|sure|ok(?:ay)?|approved|"
        row=next(line for line in text.splitlines() if line.startswith(mark))
        test=row.split(' or not ',1)[1].split(':return False')[0]
        if 'V' in flags:
            once(anchor,"  def prior_reply(self):\n    return "+test+"\n\n"+anchor)
            test="self.prior_reply()"
            once("          and self.declared_risk(data,end)):\n        if getattr(self,'early_clock',False)","          and self.declared_risk(data,end)):\n        if not self.prior_reply():self.reversal_notice=data['observation'].copy()\n        elif getattr(self,'early_clock',False)")
        scope="irregular and " if 'F' not in flags else ""
        once(row,"    if not self.direct_order(item) or not ("+test+"\n        or "+scope+"self.direct_reply(str(self.last_message).strip().lower())):return False")

    # Neither the matching edit nor the second payment acquires a veto.
    # Only a decline after the second identical warning can be withheld.
    if selected&{'E','X','M'}:
        old="""      if (name==buy and order and data and len(self.step_rows)==3 and self.direct_result(data)
          and data['step']==4 and getattr(self,'reversal_notice',None) is not None
          and data['observation']==self.reversal_notice and data['observation'].get('pending') is True):
        self.decline_at=4"""
        track="""      if (name==edit and data and len(self.step_rows)==getattr(self,'reversal_at',None)
          and self.direct_result(data) and data['step']==len(self.step_rows)+1
          and self.consent and self.consent==self.order_key()==self.reversal_key and not self.stopped()
          and self.current_warning() and self.simple_tools() and type(args.get('qty')) is int
          and args==dict(sku=next(iter(self.cart_lines)),qty=1)
          and isinstance(self.cart_view,dict) and set(self.cart_view)=={'ok','cart','currency','total'}
          and (o:=data['observation'])==self.cart_view and o['ok'] is True
          and o['cart']==[args] and type(o['cart'][0]['qty']) is int
          and type(o['total']) in (int,float) and o['total']==self.cart_total()==self.payable
          and o['currency']==self.money):
        self.reversal_at+=1
"""
        where="len(self.step_rows)==getattr(self,'reversal_at',None)"
        if 'M' in flags:
            track=track.replace("          and type(o['total']) in (int,float)", "          and self.cart_view['ok'] is True and type(self.cart_view['cart'][0]['qty']) is int\n          and type(self.cart_view['total']) in (int,float) and type(o['total']) in (int,float)")
        if 'V' in flags:
            where="(len(self.step_rows)==3 or "+where+")"
        if 'X' in flags:
            track=''
            where='len(self.step_rows)>=3'
        else:
            once("      self.reversal_notice=o.copy()", """      self.reversal_notice=o.copy()
      self.reversal_at=len(self.step_rows)+1
      self.reversal_key=self.order_key()""")
        once(old,track+"""      if (name==buy and order and data and """+where+""" and self.direct_result(data)
          and data['step']==len(self.step_rows)+1 and getattr(self,'reversal_notice',None) is not None
          and data['observation']==self.reversal_notice and data['observation'].get('pending') is True):
        self.decline_at=len(self.step_rows)+1""")
    if selected&{'Z','Y'}:
        assert 'M' in flags and not {'Z','Y'}<=set(flags)
        hook="      if (name==edit and data and len(self.step_rows)==getattr(self,'reversal_at',None)"
        once(hook,"""      if (name==buy and order and data and len(self.step_rows)+1==getattr(self,'terminal_at',None)
          and isinstance(self.cart_view,dict) and 'terms' in self.cart_view
          and getattr(self,'early_terms',())==(self.cart_view['terms'],) and len(self.cart_lines)==1
          and (known:=self.rows.get(next(iter(self.cart_lines)))) and self.simple_view(known)
          and known.get('currency')==self.money and type(known.get('price')) in (int,float)
          and known['price']==self.cart_view.get('total') and set(data['observation'])=={'pending','status'}):
        self.embedded_warning=True
        self.reversal_notice=data['observation'].copy()
        self.reversal_at=len(self.step_rows)+1
        self.reversal_key=self.order_key()
"""+hook)
        once("          and self.current_warning() and self.simple_tools() and type(args.get('qty')) is int",
             "          and (self.current_warning() or getattr(self,'embedded_warning',False)) and self.simple_tools() and type(args.get('qty')) is int")
        once("""          and isinstance(self.cart_view,dict) and set(self.cart_view)=={'ok','cart','currency','total'}
          and (o:=data['observation'])==self.cart_view and o['ok'] is True""",
             """          and isinstance(self.cart_view,dict) and (o:=data['observation'])==(
              {k:v for k,v in self.cart_view.items() if k!='terms'} if getattr(self,'embedded_warning',False) else self.cart_view)
          and set(o)=={'ok','cart','currency','total'} and o['ok'] is True""")
        if 'Y' in flags:
            once("        self.reversal_at+=1","""        self.reversal_at+=1
        if getattr(self,'embedded_warning',False):self.terminal_at=self.reversal_at""")
    if 'L' in flags:
        assert flags=='L'
        once("""        if getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3:
          self.terminal_at=len(self.step_rows)+1
        else:self.hold_exit=True""","""        self.terminal_at=len(self.step_rows)+1""")
        once("""    elif 'stop' in tags or financial and 'forbid' in tags and o.get('pending') is True:
      self.hold_exit=True""","""    elif 'stop' in tags or financial and 'forbid' in tags and o.get('pending') is True:
      if 'stop' in tags:self.hold_exit=True
      else:self.terminal_at=len(self.step_rows)+1""")
    return text
