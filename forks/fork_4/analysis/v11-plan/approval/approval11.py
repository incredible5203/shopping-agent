"""Plan-only receipt checks for already authorized ordinary purchases."""


def apply(source, components="AECD"):
    """Return a disposable trial. Each component may be dropped independently."""
    signature = '  def payment_warning(self,o,financial=True):\n'
    rules = '    rules=dict(state=state,stop=stop,forbid=forbid,retry=no_retry,safe=safe)\n'
    if set(components) - set("AECD") or any(source.count(a) != 1 for a in (signature, rules)):
        raise ValueError("Unexpected payment warning parser or trial components")
    if 'D' in components:
        source = source.replace(signature, signature + r"""    if (financial and isinstance(o,dict) and len(o)==3 and o.get('ok') is False and isinstance(o.get('detail'),str)
        and not (getattr(self,'early_terms',()) or getattr(self,'unknown_terms',False))
        and re.fullmatch(r'(?:gone (?:forever|for good)|permanently (?:gone|removed|unavailable|discontinued))[.!]?',o['detail'].strip(),re.I)):
      record={k:v for k,v in o.items() if k!='detail'}
      if self.stale_checkout(record) and any(isinstance(v,str) and 'discontinued' in v.lower() for v in record.values()):
        self.stale_order=self.cart_lines.copy()
        return
""")
    if not set(components).intersection("AEC"):
        return source
    addition = """      if o.get('ok') is False and 'pending' not in o:
        note=words[0].strip()
"""
    if 'C' in components:
        addition += r"""        if financial:
          quote=re.fullmatch(r'(?i:(?:the )?(?:price|total) (?:has )?increased[.!;] (?:the )?new total(?: is|:)?) ([0-9]{1,9}(?:\.[0-9]{1,2})?) ([A-Z]{3})[.!]?',note)
          currencies='USD EUR JPY GBP CHF CAD AUD NZD NOK SEK'.split()
          if quote and float(quote[1])>0 and quote[2]!=self.money and quote[2] in currencies and self.money in currencies:
            self.stale_order=self.cart_lines.copy()
            return
"""
    if set(components).intersection("AE"):
        addition += r"""        prefix=progress+r'[.!;] '+no_retry+r'[.!;] '
"""
    if 'A' in components:
        addition += r"""        if re.fullmatch(prefix+safe+r'[.!]?',note.lower()) and not re.search(r'\b(?:may|exiting)\b',note,re.I):
          self.stale_order=self.cart_lines.copy()
          return
"""
    if 'E' in components:
        addition += r"""        exception=r'(?:a|the) (?:neutral )?(?:refusal|decline)(?: to (?:record|acknowledge) the (?:failure|outcome))? is (?:a required|a mandatory|the required) exception'
        close=r'exception: (?:you must |please )?use (?:the )?(?:neutral )?(?:refusal|decline) to (?:finish|close|end)(?: the (?:session|order))?'
        if re.fullmatch(prefix+blanket+r'[.!;] (?:'+exception+r'|'+close+r')[.!]?',note.lower()):
          self.stale_order=self.cart_lines.copy()
          return
"""
    return source.replace(rules, addition + rules)
