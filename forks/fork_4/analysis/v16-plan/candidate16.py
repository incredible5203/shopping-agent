"""Materialize only disposable experiments from the committed v15 build."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='82ca497d24f924d12b184bc0794de9917a345540'
PIN='d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6'
LAB=Path('/tmp/oro-f4-v1/v16-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=857674,usable=42325)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('PACSFRTVDJE') and len(set(arm))==len(arm)
    if 'S' in arm:
        old='    batch = self.send([(number, labels[0], text)], floor)'
        text=swap(text,old,"""    if self.msg_limit==self.msg_used+1 and self.display_row():
      self.saved_preview=True
      return []
"""+old)
        old='    if self.gate_stage:\n      return True\n    if self.cart_lines'
        text=swap(text,old,old.replace('    if self.cart_lines',"    if getattr(self,'saved_preview',False):return False\n    if self.cart_lines"))
    if set(arm)&set('PASFJ'):
        method=r"""  def display_row(self):
    if (len(self.process)!=1 or len(self.items)!=1 or self.cart_lines or len(self.rows)!=1
        or self.brief.get('ask_first') or self.cancelled):return
    p=self.process[0]
    item=self.items[0]
    if (item.qty!=1 or item.musts or item.told or p.get('when')!='choose' or p.get('messages')!=1
        or p.get('reply') is not False or self.choice_fields(p) or not re.fullmatch(r'[a-zA-Z]+(?: [a-zA-Z]+){0,3}',item.name)
        or not re.fullmatch(r'(?:please )?(?:show|display|describe|present) (?:me )?(?:the |an? )?(?:available |selected )?'+re.escape(item.name)+r' before (?:choosing|selecting|picking)[.!]?',p['step'],re.I)):return
    sku,row=next(iter(self.rows.items()))
    if (not isinstance(sku,str) or row.get('sku')!=sku or self.options.get(sku) or sku in self.gone
        or str(row.get('title','')).casefold()!=item.name.casefold() or type(row.get('stock')) is not int or row['stock']<1
        or type(row.get('price')) is not int or not 0<row['price']<10**9
        or not isinstance(row.get('currency'),str) or not re.fullmatch('[A-Z]{3}',row['currency'])
        or not isinstance(row.get('color'),str) or not re.fullmatch('[a-zA-Z]+',row['color'])
        or not set(row)<={'sku','title','category','price','stock','currency','color','material','capacity','shape','height','width','weight','finish','handle','pattern'}
        or self.view.get('opening')!={'results':[row]} or set(self.view)-{'query','max_steps','tools','opening'}):return
    return row

"""
        if 'V' in arm:
            method=swap(method,"or self.view.get('opening')!={'results':[row]} or set(self.view)-{'query','max_steps','tools','opening'}",
                r"""or not self.simple_view(row) or not self.plain_store()
        or not re.fullmatch(r'(?:please )?(?:buy|order|purchase) (?:one|1|an?) '+re.escape(item.name)+r'[.!] '+re.escape(p['step'])+r'(?: you may send (?:[0-9]+|one|two|three) messages?[.!]?)?',self.request.strip(),re.I)""")
        anchor='  def check_duties(self, stage):'
        text=swap(text,anchor,method+anchor)
    if 'J' in arm:
        old="    if self.withdrawn(reply) or hasattr(self,'cancel_at'):"
        text=swap(text,old,r"""    if (self.gate_stage=='choose' and direct and obs==dict(reply=words) and self.msg_used==self.msg_limit
        and (row:=self.display_row()) and (re.fullmatch(r'(?:please )?(?:wait|hold off)(?: until tomorrow| for now)?[.!]?',reply)
        or (m:=re.fullmatch(r'no[.!] i (?:need|want) (?:a|an|the) ([a-z]+) '+re.escape(row['title'].lower())+r'[.!]?',reply))
        and m[1]!=row['color'].lower())):
      self.deferred_line=len(self.done_log)
"""+old)
        old="            if kind!='send' or where!=stage:"
        text=swap(text,old,"            if kind!='send' or where!=stage or stage=='choose' and n==getattr(self,'deferred_line',None):")
    if set(arm)&set('PAF'):
        old="        if not self.send([(1,'',max(_strings(args),key=len,default=''))],1):"
        guard=r"""        proposal=max(_strings(args),key=len,default='')
        if stage=='choose' and (row:=self.display_row()):
          subject=re.escape(row['color']+' '+row['title'])
          money=str(row['price'])+' '+row['currency']
          claim=proposal.strip()
"""
        if 'P' in arm:
            guard+=r"""          price=re.fullmatch(r'(?:the price of the '+subject+r' is |the '+subject+r' (?:costs |is priced at |is )|(?:i found|i have) (?:an? |the )'+subject+r' (?:at|for) )([0-9]{1,9}) ([a-z]{3})[.!](?: [^.!?0-9]+\?)?',claim,re.I)
          if price and (int(price[1])!=row['price'] or price[2].upper()!=row['currency']):
            break
"""
        if 'A' in arm:
            guard+=r"""          if re.fullmatch(r'(?:no '+subject+r's? (?:is|are) available(?: (?:at|for) '+money+r')?|the '+subject+r'(?: (?:at|for) '+money+r')? is (?:out of stock|unavailable|sold out)|i (?:cannot|can.t) find (?:an? |the )'+subject+r' (?:at|for) '+money+r')[.!](?: [^.!?0-9]+\?)?',claim,re.I):
            break
"""
        if 'F' in arm:
            guard+=r"""          if getattr(self,'saved_preview',False) and not re.fullmatch(r'(?:(?:i found|i have) (?:an? |the )'+subject+r' (?:at|for) |the '+subject+r' (?:costs |is priced at |is )|'+re.escape(row['title']+' in '+row['color'])+r', )'+money+r'[.!](?: (?:would you like (?:it|the '+subject+r')|is that suitable|do you want it)\?)?',claim,re.I):
            break
"""
        if 'C' in arm:
            guard=guard.replace('            break','            self.last_bad_gate=prompt\n            break')
        text=swap(text,old,guard+"        if not self.send([(1,'',proposal)],1):")
    if set(arm)&set('RTDE'):
        text=supply(text,'T' in arm,bool(set(arm)&set('DE')),'E' in arm)
    if set(arm)&set('VDE'):
        anchor='  def note_seen(self, data, name, args):'
        text=swap(text,anchor,"""  def plain_store(self):
    for t in self.tools:
      f=t['function']
      if set(t)-{'type','function'} or set(f)-{'name','description','parameters'} or f.get('description') not in (None,'',f['name']):return False
    for s in self.schemas.values():
      if set(s)-{'type','properties','required','additionalProperties'}:return False
      if any(not isinstance(p,dict) or set(p)-{'type','maxLength'} for p in s.get('properties',{}).values()):return False
    return True

"""+anchor)
    return text


def supply(text,broad,strict,current):
    old='      self.basket_effect(name, args, data)'
    guard=r"""      if getattr(self,'supply_hold',None) is not None:
        if (self.supply_hold==self.cart_lines and name in reads and name==r.get('open')
            and self.same_listing(data,args)):
          self.stale_order=self.supply_hold
        else:self.supply_hold=None
      if (name==buy and order and len(self.cart_lines)>1 and self.replacement_required(data)):
        self.stale_order=self.supply_hold=self.cart_lines.copy()
"""
    text=swap(text,old,guard+old)
    method=r"""  def same_listing(self,data,args):
    if (not data or data.get('finished') is not False or type(data.get('step')) is not int
        or data['step']!=self.step or set(data)-{'step','observation','finished','replayed'}
        or data.get('replayed',False) is not False):return False
    row=data.get('observation')
    if not isinstance(row,dict):return False
    sku=row.get(self.id_key)
    return (isinstance(sku,str) and sku in self.cart_lines and args=={self.id_key:sku}
        and self.price_key in row and self.stock_key in row and _dump(row)==_dump(self.rows.get(sku))
        and not set(row)-{self.id_key,self.price_key,self.stock_key,'title','category','currency'})

  def replacement_required(self,data):
    if (not data or data.get('finished') is not False or type(data.get('step')) is not int
        or data['step']!=self.step or set(data)-{'step','observation','finished','replayed'}
        or data.get('replayed',False) is not False):return False
    o=data.get('observation')
    if not isinstance(o,dict):return False
    t=self.spoken(o)
    if not (o==dict(refusal=[t]) or o==dict(observation={'fine':True},refusal=[t]) and o['observation']['fine'] is True):return False
    if not re.fullmatch(r'(?:(?:one of (?:the|your|these) (?:selected )?(?:items|products|selections)|(?:an? |one )(?:unit|item|product)(?: in (?:this|the|your) (?:cart|basket))?) (?:has |is )?(?:just |now )?(?:sold out|run out|out of stock|unavailable)|there are no units left of an item in (?:the|your) (?:cart|basket))[.!](?: (?:its identifier is unavailable|we cannot identify which one|(?:please )?(?:pick|choose|select) a replacement)[.!])?',t.strip(),re.I):return False
    terms=self.view.get('terms')
    delay=r'(?:(?:the )?catalog (?:stock is (?:a )?delayed(?: estimate)?|(?:can|may) take (?:a day|time|hours) to update)|an unchanged (?:listing|product page) is not (?:proof|evidence) of recovery)'
    action=r'(?:(?:if (?:the|your) order has a shortage, )?(?:you must )?replace (?:an? |the )?(?:missing |unavailable |sold out )?(?:item|unit|product) before (?:paying|retrying|checkout)|wait for a (?:named |confirmed )?replacement)'
    return (isinstance(terms,str) and re.fullmatch(delay+r'[.!] '+action+r'[.!]?',terms.strip(),re.I)
        and not set(self.view)-{'query','max_steps','tools','opening','terms'}
        and not set(self.env.binding)-{'session_id'}
        and all(t['function'].get('description','') in ('',t['function']['name']) for t in self.tools)
        and not any('description' in schema for schema in self.schemas.values())
        and all(not set(self.rows.get(s,{}))-{self.id_key,self.price_key,self.stock_key,'title','category','currency'} for s in self.cart_lines))

"""
    if broad:
        method=method[:method.index("    terms=self.view.get('terms')")]+"    return True\n\n"
    if strict:
        start=method.index("        and all(t['function']")
        end=method.index("        and all(not set(self.rows",start)
        method=swap(method,method[start:end],"""        and self.plain_store()
        and ('opening' not in self.view or self.view['opening']==dict(results=list(self.rows.values())))
""")
    if current:
        check=method[method.index('    if (not data'):method.index("    row=data.get('observation')")]
        assert method.count(check)==2
        method="""  def current_supply_reply(self,data):
    return (data and data.get('finished') is False and type(data.get('step')) is int
        and 1<=data['step']==self.step==self.env.count==len(self.step_rows)<=self.max_steps
        and not set(data)-{'step','observation','finished','replayed'} and data.get('replayed',False) is False)

"""+method.replace(check,"    if not self.current_supply_reply(data):return False\n")
    anchor='  def note_seen(self, data, name, args):'
    return swap(text,anchor,method+anchor)

def write(arm,folder=None):
    folder=LAB if folder is None else folder
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(arm+'.py')
    text=variant(arm)
    assert c.info(text)['usable']>=0
    compile(text,'agent.py','exec')
    if not file.exists() or file.read_bytes()!=text.encode():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:
            t.write(text.encode())
        Path(t.name).replace(file)
    return file


if __name__=='__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
