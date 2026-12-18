"""Materialize only disposable experiments from the committed v18 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='9a40ae3729f1ea871260305fdafa0b5b4ff60e23'
PIN='c0889712259b84373abde7f1557c78396050f10e7cfa76cff50036888515180b'
LAB=Path('/tmp/oro-f4-v1/v19-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v18.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=871136,usable=28863)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('AMXDLGURSPNVIT')
    assert all(len(set(arm)&set(group))<=1 for group in ('MX','LG','DN'))
    assert 'U' not in arm or 'D' in arm
    assert 'V' not in arm or 'D' in arm
    assert 'P' not in arm or 'S' in arm
    anchor="          claim=proposal.strip()"
    extra=''
    if 'A' in arm:
        extra+=r"""
          if re.fullmatch(r'the '+subject+r' costs '+money+r' and (?:includes|comes with) (?:a|an) free [a-z]+(?: [a-z]+)?[.!] (?:do you want it|would you like it)\?',claim,re.I):break"""
    if set(arm)&set('MX'):
        extra+=r"""
          material=re.fullmatch(r'(?:i found|i have) (?:an?|the) '+re.escape(row['color'])+r' ([a-z]+) '+re.escape(row['title'])+r' (?:at|for) '+money+r'[.!] (?:would you like it|do you want it)\?',claim,re.I)"""
        if 'X' in arm:
            extra+="""
          if material and material[1].lower()!=str(row.get('material')).lower():break"""
        else:
            extra+="""
          if material:
            actual=str(row.get('material')).lower()
            stated=material[1].lower()
            metals=('steel','stainless steel','aluminum','aluminium','metal')
            if actual=='ceramic' and stated in metals or actual in metals and stated=='ceramic':break"""
    if 'S' in arm:
        old='    batch = self.send([(number, labels[0], text)], floor)'
        text=swap(text,old,"""    if self.msg_limit==self.msg_used+1 and self.display_row() and self.gate_due('choose'):
      self.saved_preview=True
      return []
"""+old)
        old='    if self.gate_stage:\n      return True\n    if self.cart_lines'
        text=swap(text,old,old.replace('    if self.cart_lines',"    if getattr(self,'saved_preview',False):return False\n    if self.cart_lines"))
        extra+=r"""
          if getattr(self,'saved_preview',False) and not re.fullmatch(r'(?:(?:i found|i have) (?:an? |the )'+subject+r' (?:at|for) |the '+subject+r' (?:costs |is priced at |is ))'+money+r'[.!] (?:would you like (?:it|the '+subject+r')|do you want it|does it work for you)\?',claim,re.I):break"""
        if 'P' in arm:
            old="        if stage=='choose' and self.msg_used>=self.msg_limit and getattr(self,'offer_deferred',False):break"
            text=swap(text,old,r"""        if stage=='choose' and getattr(self,'saved_preview',False):
          row=self.display_row()
          if not (row and getattr(self,'offer_subject',None) and self.offer_subject[0]==self.msg_used
              and isinstance(self.last_message,str) and re.fullmatch(r'(?:yes[,.!]? )?(?:please )?(?:get|pick|choose|take|select|buy) the '+re.escape(row['color']+' '+row['title'])+r'(?: now)?[.!]?',self.last_message.strip(),re.I)):
            self.offer_deferred=True
"""+old)
    text=swap(text,anchor,anchor+extra)
    if 'L' in arm:
        old=next(line for line in text.splitlines() if 'still suitable|right for you|right for your' in line)
        text=swap(text,old,old+'\n    else:self.offer_subject=(self.msg_used,key)')
    if 'G' in arm:
        text=swap(text,"getattr(self,'offer_subject',None)!=(self.msg_used-1,key)","not getattr(self,'offer_subject',None)")
    old=next(line for line in text.split('  def deferred_offer(',1)[1].splitlines() if '    cap=re.fullmatch' in line)
    extra=''
    if 'R' in arm:
        extra+=r"""    if re.fullmatch(r'(?:that one is (?:much )?too (?:small|large) for me|i have decided to buy something else|could you get me a (?:smaller|larger) (?:one|'+re.escape(row['title'].lower())+r') instead)[.?!]?',reply):return True
    if re.fullmatch(r'no[.!] the '+re.escape((row['color']+' '+row['title']).lower())+r' would clash with (?:the|my) [a-z]+[.!]?',reply):return True
"""
    if 'I' in arm:
        extra+=r"""    included=re.fullmatch(r'only if (?:shipping|delivery) is included and (?:the total is|i pay) ((?:below|under|less than|at most|no more than) [0-9]{1,9} [a-z]{3})[.!]?',reply)
    if included:reply='only if the total is '+included[1]
"""
    if set(arm)&set('DN'):
        extra+=r"""    free=re.fullmatch(r'only if (?:shipping|delivery) is free and (?:the total is|i pay) ((?:below|under|less than|at most|no more than) [0-9]{1,9} [a-z]{3})[.!]?',reply)
    if free:
      self.free_delivery=row['sku']
      reply='only if the total is '+free[1]
"""
        if 'U' in arm:
            extra+=r"""    elif getattr(self,'free_delivery',None)==row['sku']:
      bound=getattr(self,'choice_ceiling',None)
      accept=r'i (?:will|can) pay (?:for )?(?:shipping|delivery)'
      if re.fullmatch(accept+r'[.!]?',reply) or (bound and bound[0]==row['sku'] and re.fullmatch(accept+r'[.!] keep the '+str(bound[2])+' '+bound[1].lower()+r' limit and (?:get|buy|order) (?:it|the '+re.escape(row['title'].lower())+r')[.!]?',reply)):
        self.free_delivery=None
"""
        first="      if order and getattr(self,'choice_ceiling',None):"
        guard="""      if order and getattr(self,'free_delivery',None):
        receipt=self.cart_view
        sku=self.free_delivery
        if (self.cart_lines!={sku:1} or not getattr(self,'direct_edit',False)
            or getattr(self,'cart_seen_at',None)!=self.step or self.step!=self.env.count or self.step!=len(self.step_rows)
            or not isinstance(receipt,dict) or not isinstance(receipt.get('cart'),list) or len(receipt['cart'])!=1
            or not isinstance(receipt['cart'][0],dict) or receipt['cart'][0].get('sku')!=sku
            or set(receipt['cart'][0])-{'sku','qty','quantity','price','stock','currency'}
            or set(receipt)-{'ok','cart','total','currency','discount','tax','shipping','delivery','shipping_fee','delivery_fee'}
            or not (fees:=[receipt[k] for k in ('shipping','delivery','shipping_fee','delivery_fee') if k in receipt])
            or any(type(f) not in (int,float) or f!=0 for f in fees)):
          return self.blocked('delivery charge unverified')
"""
        if 'V' in arm:
            guard=guard.replace("'discount','tax'","'discount','tax','service_fee','platform_fee'")
            guard=guard.replace("type(f) not in (int,float) or f!=0",r"""not (type(f) in (int,float) and f==0 or isinstance(f,str) and re.fullmatch(r'0(?:[.]0+)?(?: '+self.rows[sku]['currency']+r')?',f.strip()) and self.price_figure(f)==0)""")
        if 'N' in arm:
            guard="""      if order and getattr(self,'free_delivery',None) and self.charges>0:
        return self.blocked('delivery charge unverified')
"""
        text=swap(text,first,guard+first)
    if 'T' in arm:
        assert 'D' in arm
        first="""set(data)=={'step','observation','finished','replayed'} and data['replayed'] is False
                  and data['finished'] is False and type(data['step']) is int"""
        line="          self.offer_deferred=bool(self.direct_result(data)"
        text=swap(text,line,"          self.offer_deferred=bool((self.direct_result(data) or ("+first+"))")
        line="        if name==edit:self.direct_edit=self.direct_result(data)"
        text=swap(text,line,line+"""
        if name==edit and getattr(self,'free_delivery',None):
          self.delivery_step=data['step'] if ("""+first+""") else None""")
        text=swap(text,"self.cart_lines!={sku:1} or not getattr(self,'direct_edit',False)",
                  "self.cart_lines!={sku:1} or not (getattr(self,'direct_edit',False) or getattr(self,'delivery_step',None)==self.step)")
    return swap(text,old,extra+old)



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
