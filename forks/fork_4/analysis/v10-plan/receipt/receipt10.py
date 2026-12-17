"""Plan-only deltas for locally ordered receipt evidence. No agent output is written."""
def once(text, anchor, after):
    assert text.count(anchor) == 1, anchor
    return text.replace(anchor, after)


def apply(source, arm='both'):
    if arm=='terminal':
        return terminal(apply(source,'shared'))
    if arm=='strict':
        return strict(source)
    if arm in ('shared','shared_terms'):
        return shared(apply(source,'declared' if arm=='shared_terms' else 'both'))
    if arm in ('scoped','terms'):
        return scoped(apply(source,'declared' if arm=='terms' else 'both'))
    if arm in ('earlier','extended'):
        return earlier(apply(source,'declared' if arm=='earlier' else 'both'))
    assert arm in ('both', 'declared', 'payment', 'blind')
    text = source
    if arm in ('both', 'declared', 'blind'):
        text = once(text,
            """if (not data or type(data.get('step')) is not int or data['step']!=len(self.step_rows)+1
            or data.get('finished') is not False""",
            """if (not data or data.get('finished') is not False""")
        text = once(text, 'and data and self.step==3 and self.consent and buy!=end',
                    'and data and self.consent and buy!=end')
        text = once(text, "or type(data.get('step')) is not int or len(self.items)!=1 or len(self.cart_lines)!=1",
                    "or len(self.items)!=1 or len(self.cart_lines)!=1")
    if arm in ('both', 'payment', 'blind'):
        text = once(text,
            """if (name==buy and order and data and self.step==getattr(self,'retry_at',None)
          and self.direct_result(data)):
        self.payment_warning(data['observation'])""",
            """if (name==buy and order and data and getattr(self,'retry_at',None) is not None
          and (self.step==self.retry_at and self.direct_result(data)
               or len(self.step_rows)+1==self.retry_at and data.get('finished') is False
                  and set(data)-{'step'}=={'observation','finished'})):
        self.payment_warning(data['observation'])""")
    if arm == 'blind':
        text = once(text, "and len(self.tools)==4 and not getattr(self,'unknown_terms',False)",
                    "and len(self.tools)==4")
    return text


def earlier(text):
    text = once(text, "          for record in (data,o):",
        """          if type(data.get('step')) is not int or data['step']!=len(self.step_rows)+1:
            self.early_clock=True
          for record in (data,o):""")
    text = once(text, '  def simple_sale(self,question,bound=None,scope=None):',
        """  def simple_sale(self,question,bound=None,scope=None):
    if (self.step!=2 or getattr(self,'cart_seen_at',None)!=self.step-1
        or not getattr(self,'direct_edit',False)):return False
    return self.simple_evidence(question,bound,scope)

  def simple_evidence(self,question,bound=None,scope=None):""")
    text = once(text," and getattr(self,'cart_seen_at',None)==self.step-1 and self.cart_view==", " and self.cart_view==")
    text = once(text,"if self.left()<2 or not getattr(self,'direct_edit',False) or self.step!=2 or len(self.tools)!=4",
        "if self.left()<2 or len(self.tools)!=4")
    text = once(text,
        "          if (direct and self.step==2 and obs==dict(reply=words) and not getattr(self,'_once',False)",
        "          if (obs==dict(reply=words) and not getattr(self,'_once',False)")
    text = once(text, """',reply)
              and self.simple_sale(text)):
            self.retry_at=self.step+1""",
        """',reply)):
            if direct and self.simple_sale(text):
              self.retry_at=self.step+1
            elif (getattr(self,'early_clock',False) and not getattr(self,'early_terms',())
                  and not getattr(self,'unknown_terms',False) and self.simple_evidence(text)):
              self.warning_key=key""")
    text = once(text,
        """        self.payment_warning(data['observation'])
      if getattr(self,'limited_order',False):""", """        self.payment_warning(data['observation'])
      elif (name==buy and order and data and len(self.step_rows)==2 and self.consent
            and self.consent==getattr(self,'warning_key',None)==self.order_key()
            and data.get('finished') is False and set(data)-{'step'}=={'observation','finished'}):
        self.payment_warning(data['observation'])
      if getattr(self,'limited_order',False):""")
    return text


def scoped(text):
    text = once(text, "          for record in (data,o):",
        """          if type(data.get('step')) is not int or data['step']!=len(self.step_rows)+1:
            self.early_clock=True
          for record in (data,o):""")
    return once(text, """  def declared_risk(self,data,end):
    o=data.get('observation')""",
        """  def declared_risk(self,data,end):
    if getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3:
      if (self.buy_tool not in ('pay','purchase','buy','order','checkout','place_order','check_out')
          or end not in ('decline','refuse','skip_sale','leave_shop','leave_store','exit_store','exit_shop')
          or self.cart_tool not in ('set_bag','set_cart','set_line','set_quantity','update_cart')
          or self.ask_tool not in ('message_customer','ask_customer','contact_customer','message_shopper','ask_shopper')
          or any(self.schemas[t].get('properties')!={} for t in (self.buy_tool,end))):return False
    o=data.get('observation')""")


def shared(text):
    text = once(text, "          for record in (data,o):",
        """          if type(data.get('step')) is not int or data['step']!=len(self.step_rows)+1:
            self.early_clock=True
          for record in (data,o):""")
    # Keep one ordinary tool contract for granting the existing v9 path and inspecting warnings.
    start = text.index("    if self.left()<2 or not getattr(self,'direct_edit',False) or self.step!=2 or len(self.tools)!=4")
    end = text.index('  def declared_risk(self,data,end):', start)
    old = text[start:end]
    schema = old[old.index('len(self.tools)!=4'):old.index('    if not (self.simple_view(row)')]
    item = old[old.index('    if not (self.simple_view(row)'):old.index("    if not re.fullmatch(r'(?:ask|contact|message)")]
    names = old[old.index("    if not re.fullmatch(r'(?:ask|contact|message)"):]
    names = once(names, "type(self.cart_view['total']) not in (int,float) or ", '')
    text = once(text, old, old[:old.index(' or len(self.tools)!=4')] + ':return False\n' + item +
        """    return type(self.cart_view['total']) in (int,float) and self.simple_tools()

  def simple_tools(self):
    if """ + schema + names)
    return once(text, """  def declared_risk(self,data,end):
    o=data.get('observation')""",
        """  def declared_risk(self,data,end):
    if ((getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3)
        and not self.simple_tools()):return False
    o=data.get('observation')""")


def strict(text):
    text = once(text, """        self.payment_warning(data['observation'])
      if getattr(self,'limited_order',False):""",
        """        self.payment_warning(data['observation'])
      elif (name==buy and order and data and len(self.step_rows)+1==getattr(self,'retry_at',None)
            and data.get('finished') is False and set(data)-{'step'}=={'observation','finished'}):
        self.payment_warning(data['observation'],financial=False)
      if getattr(self,'limited_order',False):""")
    text = once(text, '  def payment_warning(self,o):', '  def payment_warning(self,o,financial=True):')
    return once(text, "elif 'stop' in tags or 'forbid' in tags and o.get('pending') is True:",
        "elif 'stop' in tags or financial and 'forbid' in tags and o.get('pending') is True:")


def terminal(text):
    """Diagnostic only. Preserve an intervening operation after a newly recognized financial hazard."""
    text = once(text, "    if self.finished or self.broke or self.left() < 1 or getattr(self,'hold_exit',False):",
        """    if name in (buy,end) and len(self.step_rows)==getattr(self,'terminal_at',None):
      self.hold_exit=True
    if self.finished or self.broke or self.left() < 1 or getattr(self,'hold_exit',False):""")
    text = once(text,
        """          and self.declared_risk(data,end)):
        self.hold_exit=True""",
        """          and self.declared_risk(data,end)):
        if getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3:
          self.terminal_at=len(self.step_rows)+1
        else:self.hold_exit=True""")
    text = once(text, """        self.payment_warning(data['observation'])
      if getattr(self,'limited_order',False):""",
        """        self.payment_warning(data['observation'],self.step==self.retry_at and self.direct_result(data))
      if getattr(self,'limited_order',False):""")
    text = once(text, '  def payment_warning(self,o):', '  def payment_warning(self,o,direct=True):')
    return once(text, """    elif 'stop' in tags or 'forbid' in tags and o.get('pending') is True:
      self.hold_exit=True""",
        """    elif 'stop' in tags or 'forbid' in tags and o.get('pending') is True:
      if direct or 'stop' in tags:self.hold_exit=True
      else:self.terminal_at=len(self.step_rows)+1""")
