"""Plan-only changes to checkout evidence and authority on disposable v13 copies."""


def apply(text, flags):
    if not flags or set(flags)-set('DKA') or len(set(flags))!=len(flags):
        raise ValueError('Select D, K or A once')

    def replace(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)

    end="      if getattr(self,'pending_lines',None) is not None:"
    if 'D' in flags:
        start="  def payment_warning(self,o,financial=True,early=False,omitted=False):"
        first=text.index(start)
        tail=text.index("    if not isinstance(o,dict) or set(o)-",first)
        old=text[first:tail]
        replace(old,r"""  def permanent_stock_loss(self,o):
    if (isinstance(o,dict) and len(o)==3 and o.get('ok') is False and isinstance(o.get('detail'),str)
        and re.fullmatch(r'(?:gone (?:forever|for good)|permanently (?:gone|removed|unavailable|discontinued))[.!]?',o['detail'].strip(),re.I)):
      record={k:v for k,v in o.items() if k!='detail'}
      return self.stale_checkout(record) and any(isinstance(v,str) and 'discontinued' in v.lower() for v in record.values())
    return False

  def payment_warning(self,o,financial=True,early=False,omitted=False):
    if ((financial or omitted) and not (getattr(self,'early_terms',()) or getattr(self,'unknown_terms',False))
        and self.permanent_stock_loss(o)):
      self.stale_order=self.cart_lines.copy()
      return
""")
        replace(end,"""          elif self.permanent_stock_loss(data['observation']):
            self.stale_order=self.cart_lines.copy()
"""+end)

    if 'K' in flags:
        marker='  def payment_recorded(self,o):'
        replace(marker,r"""  def required_payment_exit(self,o):
    if (not isinstance(o,dict) or len(o)!=2 or o.get('ok') is not False
        or set(o)-{'ok','error','status','notice','message'}):return False
    note=next(v for k,v in o.items() if k!='ok')
    progress=r'(?:the |your )?(?:transaction|payment|transfer|charge|order) (?:is )?in progress'
    retry=r'(?:please )?(?:do not|never) (?:retry|re-?submit|attempt payment again)'
    failed=r'(?:the |your )?(?:payment|checkout|transaction) failed'
    finish=r'you must (?:now )?(?:exit|close|leave)(?: the store| the session| this session| safely)?'
    return isinstance(note,str) and re.fullmatch('(?:'+progress+r'[.!;] '+retry+'|'+failed+r')[.!;] '+finish+r'[.!]?',note.strip(),re.I)

"""+marker)
        replace(end,"""          elif self.required_payment_exit(data['observation']):
            self.stale_order=self.cart_lines.copy()
"""+end)

    if 'A' in flags:
        marker='  def message_evidence(self, text, obs, direct=False):'
        replace(marker,r"""  def charge_conflict(self,text,direct):
    if (self.step!=2 or self.msg_used!=self.msg_limit or len(self.items)!=1 or len(self.cart_lines)!=1
        or type(getattr(self,'cart_seen_at',None)) is not int or self.cart_seen_at!=1
        or not self.simple_tools() or not self.direct_order(self.items[0])
        or [r[3] for r in self.step_rows]!=[self.cart_tool,self.ask_tool]):return False
    q=self.unit_question(text,self.items[0])
    i,n=next(iter(self.cart_lines.items()))
    row=self.rows.get(i,{})
    units={'USD','CAD','AUD','NZD','SGD','HKD','GBP','EUR','JPY','CHF','CNY','KRW','INR'}
    if (not q or n!=1 or type(n) is not int or not isinstance(row,dict) or set(row)-{'sku','title','category','price','stock','currency'}
        or not self.simple_view(row) or row.get('currency')!=q[2].upper() or q[2].upper() not in units
        or not isinstance(self.money,str) or self.money not in units or self.money==row['currency']
        or row.get('sku')!=i or not isinstance(self.cart_view,dict) or type(row.get('price')) not in (int,float)
        or type(row.get('stock')) is not int or row['stock']<1 or not isinstance(row.get('title'),str)
        or row['title'].lower()!=self.items[0].name.lower()):return False
    name=self.items[0].name.lower()
    if 'category' in row and str(row['category']).lower() not in (name,name+'s'):return False
    v=float(q[1])
    expected=dict(ok=True,cart=[dict(sku=i,qty=1)],currency=self.money,total=v)
    if getattr(self,'delivered_at',None)==2 and not direct:
      terms=self.cart_view.get('terms')
      expected['terms']=terms
    elif (direct and not getattr(self,'unknown_terms',False) and not getattr(self,'early_clock',False)
          and len(getattr(self,'early_terms',()))==1):
      terms=self.early_terms[0]
    else:return False
    if (not isinstance(terms,str) or self.cart_view!=expected or self.cart_view['ok'] is not True
        or type(self.cart_view['cart'][0]['qty']) is not int or type(self.cart_view['total']) not in (int,float)
        or not (v>0 and v==row['price']==self.cart_total()==self.payable)):return False
    charge=r'(?:you will be charged|we will charge (?:you|your card)|the (?:only |final )?(?:charge|payment) (?:will be|is)) '
    fixed=r'(?:[.!] no (?:other|alternative) (?:payment )?currency is (?:accepted|available))?[.!]?'
    m=re.fullmatch(charge+ORDER_AMOUNT+fixed,terms.strip().lower())
    return bool(m and m[2].upper()==self.money and float(m[1])==v)

"""+marker)
        accepted="          self.consent, self.denied_key = key,''"
        replace(accepted,"""          if obs==dict(reply=words) and self.direct_reply(reply) and self.charge_conflict(text,direct):
            self.consent,self.denied_key='',key
            return
"""+accepted)
    return text
