"""Plan-only delivered stop and repeated financial warning variants for fork_4."""
from textwrap import indent

ANCHOR = "      if getattr(self,'pending_lines',None) is not None:"
START = "    if len(words)==1 and 'terms' not in o and not (getattr(self,'early_terms',()) or getattr(self,'unknown_terms',False)):"
PROGRESS = "      if re.fullmatch(progress+r'[.!;] '+no_retry+r'[.!;] '+blanket+r'[.!]?',words[0].strip().lower()):"
HEADER = '  def payment_warning(self,o,financial=True,early=False,omitted=False):'
DELIVER = """          elif (self.cart_view.get('currency')==self.money==self.rows[next(iter(self.cart_lines))].get('currency')
                and type(self.cart_view['cart'][0]['qty']) is int):
            self.payment_warning(data['observation'],financial=False,delivery=True)
"""
STOP = """if (('pending' in o)!=('ok' in o) and 'terms' not in o
    and (len(words)==2 and any(re.fullmatch(state+r'[.!]?',w,re.I) for w in words)
         and any(re.fullmatch(stop+r'[.!]?',w,re.I) for w in words)
         or len(words)==1 and re.fullmatch(progress+r'[.!;] '+no_retry+r'[.!;] '+blanket+r'[.!]?',words[0],re.I))):
  self.hold_exit=True
"""
WARN = """if (o.get('pending') is True and set(o) in ({'pending','status','message'},{'pending','status','notice'})
    and re.fullmatch(state+r'[.!]?',o['status'],re.I)
    and re.fullmatch(action+' '+effect+r'[.!]?',o.get('message',o.get('notice')),re.I)):
  self.delivered_warning=o.copy()
  self.warning_at=self.step
  self.warning_key=self.order_key()
"""
BOTH = """if (o.get('pending') is True and re.fullmatch(state+r'[.!]?',o.get('status',''),re.I)
    and (set(o) in ({'pending','status','message'},{'pending','status','notice'})
         and re.fullmatch(action+' '+effect+r'[.!]?',o.get('message',o.get('notice')),re.I)
         or set(o)=={'pending','status','message','notice'}
         and any(re.fullmatch(action+' '+effect+r'[.!]?',o[k],re.I) and re.fullmatch(no_retry+r'[.!]?',o[j],re.I)
                 for k,j in (('message','notice'),('notice','message'))))):
""" + WARN[WARN.index('  self.delivered_warning='):]
FOLLOW = """      if (len(self.step_rows)==getattr(self,'warning_at',None) and name in (edit,buy)
          and data and data.get('replayed') is False and data.get('finished') is False
          and set(data)=={'step','observation','finished','replayed'} and type(data['step']) is int
          and data['step']==self.step==len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and self.consent and self.consent==self.order_key()==self.warning_key and not self.stopped()):
        o=data['observation']
        if (name==edit and type(args.get('qty')) is int and args==dict(sku=next(iter(self.cart_lines)),qty=1)
            and o==self.cart_view and o['ok'] is True and o['cart']==[args] and type(o['cart'][0]['qty']) is int
            and type(o['total']) in (int,float) and o['total']==self.payable==self.cart_total() and o['currency']==self.money):
          self.warning_at+=1
        if name==buy and order and o==self.delivered_warning and o['pending'] is True:
          self.decline_at=self.step
"""


def change(text, old, new):
    assert text.count(old)==1, old
    return text.replace(old,new)


def apply(text, flags='TV'):
    assert flags and set(flags)<=set('BTVR') and not set('BT')<=set(flags)
    assert 'R' not in flags or 'V' in flags
    text=change(text,HEADER,HEADER[:-2]+',delivery=False):')
    text=change(text,START,START.replace('if len','if delivery or len'))
    checks=STOP if 'B' in flags else ''
    if 'T' in flags:
        checks=STOP.replace('self.hold_exit=True','self.delivery_stop=self.step')
        gate="if len(self.step_rows)==getattr(self,'terminal_at',None) or decline"
        text=change(text,gate,"if len(self.step_rows)==getattr(self,'delivery_stop',None) or "+gate[3:])
    if 'V' in flags:
        checks+=BOTH if 'R' in flags else WARN
    text=change(text,PROGRESS,'      if delivery:\n'+indent(checks,'        ')+'        return\n'+PROGRESS)
    return change(text,ANCHOR,DELIVER+(FOLLOW if 'V' in flags else '')+ANCHOR)
