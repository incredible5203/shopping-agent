"""Plan-only veto for an explicit alternate settlement currency."""


def apply(text):
    marker='  def message_evidence(self, text, obs, direct=False):'
    old="""          self.consent, self.denied_key = key,''"""
    assert text.count(marker)==text.count(old)==1
    method=r"""  def charge_conflict(self,text):
    terms=getattr(self,'early_terms',())
    if (len(terms)!=1 or not isinstance(terms[0],str) or getattr(self,'unknown_terms',False)
        or getattr(self,'early_clock',False) or self.msg_used!=self.msg_limit or self.step!=2
        or len(self.items)!=1 or len(self.cart_lines)!=1 or not self.simple_tools()
        or not self.direct_order(self.items[0]) or [r[3] for r in self.step_rows]!=[self.cart_tool,self.ask_tool]):return False
    q=self.unit_question(text,self.items[0])
    i,n=next(iter(self.cart_lines.items()))
    row=self.rows.get(i,{})
    if not q or n!=1 or not self.simple_view(row) or row.get('currency')!=q[2].upper() or self.money==row.get('currency'):return False
    charge=r'(?:you will be charged|we will charge (?:you|your card)|the (?:only |final )?(?:charge|payment) (?:will be|is)) '
    fixed=r'(?:[.!] no (?:other|alternative) (?:payment )?currency is (?:accepted|available))?[.!]?'
    m=re.fullmatch(charge+ORDER_AMOUNT+fixed,terms[0].strip().lower())
    return bool(m and m[2].upper()==self.money and float(m[1])==float(q[1])==self.cart_total()==self.payable
                and self.cart_view==dict(ok=True,cart=[dict(sku=i,qty=1)],currency=self.money,total=float(q[1]))
                and self.cart_view['ok'] is True and type(self.cart_view['cart'][0]['qty']) is int
                and type(self.cart_view['total']) in (int,float) and self.payable>0)

"""
    return text.replace(marker,method+marker).replace(old,"""          if direct and obs==dict(reply=words) and self.charge_conflict(text):
            self.consent,self.denied_key='',key
            return
"""+old)
