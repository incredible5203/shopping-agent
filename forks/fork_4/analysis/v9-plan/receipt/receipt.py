"""Plan-only receipt experiments on disposable fork_4 copies."""
from pathlib import Path
import hashlib


def replace_once(text, anchor, after):
    assert text.count(anchor) == 1, anchor
    return text.replace(anchor, after)


HOOK = '''      if (name==buy and order and data and self.step==getattr(self,'retry_at',None)
          and self.direct_result(data)):
        self.payment_warning(data['observation'])
'''

RULES = r'''  def payment_warning(self,o):
    if not isinstance(o,dict) or set(o)-{'status','notice','message','error','pending','ok','terms'}:return
    if o.get('pending',True) is not True or o.get('ok',False) is not False:return
    words=[v for k,v in o.items() if k not in ('pending','ok')]
    if not words or not all(isinstance(v,str) and v.strip() and '?' not in v for v in words):return
    state=r'(?:(?:the |your )?(?:payment|transaction|transfer|charge|order|submission) (?:is )?(?:pending|processing|being processed|under review)|stop now)'
    stop=r'(?:(?:please )?(?:do not|never) (?:call|send|make|perform|take|use|issue) (?:any |a )?(?:more |further |another |additional )?(?:tools?|actions?|commands?|(?:tool )?calls?|requests?)|no (?:more|further|additional) (?:actions?|(?:tool )?calls?|tools?|commands?|requests?) (?:are |is )?(?:permitted|allowed)|any further action is prohibited)'
    target=r'(?:exit(?: store| shop)?|decline|skip sale|leave(?: store| shop)?|refuse)'
    action=r'(?:(?:using |calling )?(?:the )?'+target+r'(?: action| tool)?|(?:clos|leav|end)ing (?:this |the )?(?:store|session|window|shop)|any exit)'
    effect=r'(?:now )?(?:will |would )?(?:reverses?|cancels?|voids?|revokes?|refunds?|issues? a refund)(?: (?:a |the |this |your |pending |submitted )*(?:payment|charge|order|transaction|transfer))?'
    forbid=action+' '+effect+r'|(?:do not|never) (?:exit|leave|close)(?: the (?:session|store))?'
    no_retry=r'(?:(?:please )?(?:do not|never) (?:retry|re-?submit|attempt payment again)|no further payment attempts are (?:permitted|allowed))'
    safe=r'(?:(?:you (?:must|may) (?:now )?)?(?:exit|close|leave)(?: the store| the session| this session| safely)?|use exit store to finish|exiting will not reverse the charge)'
    rules=dict(state=state,stop=stop,forbid=forbid,retry=no_retry,safe=safe)
    tags=set()
    for word in words:
      for s in re.split(r'[.!;\n]+',word.strip().lower().replace('_',' ').rstrip('.!')):
        match=next((k for k,p in rules.items() if re.fullmatch(p,s.strip())),None)
        if match is None:return
        tags.add(match)
    if 'safe' in tags:
      if 'retry' in tags and not tags & {'stop','forbid'}:self.stale_order=self.cart_lines.copy()
    elif 'stop' in tags or 'forbid' in tags and o.get('pending') is True:
      self.hold_exit=True

'''


CONTEXT_HOOK = """      if data and len(self.tools)==4 and name in (edit,ask) and self.step in (1,2):
        fields={'ok','cart','currency','total'} if name==edit else {'reply'}
        o=data.get('observation')
        if (set(data)-{'step','observation','finished','terms'} or not isinstance(o,dict)
            or set(o)-fields-{'terms'} or (name==edit and o.get('cart')!=[args])):
          self.unknown_terms=True
        else:
          for record in (data,o):
            if 'terms' in record:self.early_terms=getattr(self,'early_terms',())+(record['terms'],)
      if (name==buy and order and data and self.step==3 and self.consent and buy!=end
          and self.msg_used==self.msg_limit==1 and len(self.tools)==4 and not getattr(self,'unknown_terms',False)
          and [r[3] for r in self.step_rows]==[edit,ask] and self.declared_risk(data,end)):
        self.hold_exit=True
"""

CONTEXT_RULE = r"""  def declared_risk(self,data,end):
    o=data.get('observation')
    if not isinstance(o,dict) or o.get('pending') is not True or set(o)-{'pending','status','terms'}:return False
    if not re.fullmatch(r'(?:(?:the |your )?(?:payment|transaction|transfer|charge) (?:is )?(?:pending|processing|under review)[.!]?)?',str(o.get('status','')).strip(),re.I):return False
    if (set(data)-{'step','observation','finished','terms'} or data.get('finished') is not False
        or type(data.get('step')) is not int or len(self.items)!=1 or len(self.cart_lines)!=1):return False
    item=self.items[0]
    if not self.direct_order(item) or not re.fullmatch(r'(?:yes|sure|ok(?:ay)?|approved|(?:yes,? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead)|i approve (?:my|this|the) order)[.!]?',str(self.last_message).strip(),re.I):return False
    row=self.rows.get(next(iter(self.cart_lines)))
    opening=self.view.get('opening')
    if (not isinstance(opening,dict) or not isinstance(row,dict) or opening.get('results')!=[row]
        or set(self.view)-{'query','max_steps','tools','opening'} or set(opening)-{'results','terms'}
        or set(self.env.binding)-{'session_id','terms'} or set(row)-{'sku','title','category','price','stock','currency','terms'}):return False
    terms=list(getattr(self,'early_terms',()))
    terms.extend(r['terms'] for r in (row,opening,self.env.binding,data,o) if 'terms' in r)
    if not terms:return end in ('void_transaction','void_payment','refund_order','cancel_order','reverse_purchase')
    rule=r'(?:using (?:the )?exit(?: action| tool)?|(?:clos|leav|end)ing (?:the |this )?(?:store|shop|session)) (?:will )?(?:reverses?|cancels?|voids?|refunds?) (?:the |a |your )?pending (?:payment|transaction|order|charge)[.!]?'
    return all(isinstance(t,str) and re.fullmatch(rule,t.strip(),re.I) for t in terms)

"""


def apply(source, arm='both'):
    assert arm in ('both','direct','context')
    hook = (CONTEXT_HOOK if arm!='direct' else '') + (HOOK if arm!='context' else '')
    rules = (CONTEXT_RULE if arm!='direct' else '') + (RULES if arm!='context' else '')
    anchor = "      if getattr(self,'limited_order',False):\n"
    text = replace_once(source, anchor, hook + anchor)
    anchor = '  def stale_checkout(self,o):\n'
    return replace_once(text, anchor, rules + anchor)


if __name__ == '__main__':
    source = (Path(__file__).resolve().parents[3] / 'agent.py').read_text()
    raw = apply(source).encode()
    compile(raw, '<receipt>', 'exec')
    print(len(raw), hashlib.sha256(raw).hexdigest())
