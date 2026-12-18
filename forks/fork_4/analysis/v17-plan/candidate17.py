"""Materialize only disposable experiments from the committed v16 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='2d1798417503a681f54d2015e2e0544dac5581ba'
PIN='e5b6af880504eab1e17ec9c720c599212505a4e26533e50516ba18d87414038e'
LAB=Path('/tmp/oro-f4-v1/v17-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v16.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=863741,usable=36258)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('BGLDNXQKTU')
    assert len(set(arm)&set('BGL'))<=1
    if set(arm)&set('BGL'):
        old="        and 1<=data['step']==self.step==self.env.count==len(self.step_rows)<=self.max_steps"
        check=old.replace('self.env.count==','')
        if 'L' in arm:
            check+="\n        and self.step==self.env.count+self.env.grouped"
        if 'B' in arm:
            anchor='    self.grouped += 1'
            guard="""    extra=getattr(self,'supply_extra',0)
    if (extra is not None and not self.unused and self.safe_read and self.step+1==self.count+extra
        and set(data)=={'step','observations','finished','replayed'} and data['finished'] is False
        and data['replayed'] is False and type(data['step']) is int and last==self.step+len(group)
        and len(group)==len(seen)>1 and all(action.get('name')==group[0]['name']
            and isinstance(row,dict) and isinstance(row.get('sku'),str) and action.get('args')==dict(sku=row['sku'])
            and not set(row)-{'sku','title','category','price','stock','currency'}
            and type(row.get('price')) in (int,float) and type(row.get('stock')) is int
            for action,row in zip(group,seen))):
      self.supply_extra=extra+len(group)-1
    else:self.supply_extra=None
"""
            text=swap(text,anchor,guard+anchor)
            check+="""\n        and (self.step==self.env.count or not self.env.unused and getattr(self.env,'supply_extra',None)
             and self.step==self.env.count+self.env.supply_extra-len(self.env.kept))"""
        text=swap(text,old,check)
    if set(arm)&set('DNXK'):
        old="        self.message_evidence(text,data.get('observation'),self.direct_result(data))"
        more=r"""
        if (self.gate_stage=='choose' and self.direct_result(data)
            and 1<=data['step']==self.step==self.env.count==len(self.step_rows)<=self.max_steps
            and isinstance(self.last_message,str) and data['observation']==dict(reply=self.last_message)
            and (row:=self.display_row()) and self.deferred_offer(text,row,self.last_message.strip().lower())):
          if not hasattr(self,'declined_displays'):self.declined_displays=set()
          self.declined_displays.add(len(self.done_log))"""
        if 'U' in arm:
            assert 'T' not in arm
            more="""
        if self.gate_stage=='choose' and self.last_message is not None:
          self.offer_deferred=bool(self.direct_result(data)
              and 1<=data['step']==self.step==self.env.count==len(self.step_rows)<=self.max_steps
              and isinstance(self.last_message,str) and data['observation']==dict(reply=self.last_message)
              and (row:=self.display_row()) and self.deferred_offer(text,row,self.last_message.strip().lower()))"""
        if 'T' in arm:
            prefix=more.split(' and self.deferred_offer(')[0]
            more=prefix+"""
            and (block:=self.deferred_offer(text,row,self.last_message.strip().lower())) is not None):
          if block:
            self.declined_displays={n for n,(_,k,s) in self.duty_lines.items() if k=='send' and s=='choose'}
          elif getattr(self,'declined_displays',None):self.declined_displays.clear()"""
        text=swap(text,old,old+more)
        anchor='  def display_row(self):'
        method=r"""  def deferred_offer(self,text,row,reply):
    subject=re.escape(row['color']+' '+row['title'])
    price=str(row['price'])+' '+row['currency']
    if not re.fullmatch(r'(?:(?:i found|i have) (?:an? |the )'+subject+r' (?:at|for) |the '+subject+r' (?:costs |is priced at |is ))'+price+r'[.!] (?:would you like (?:it|the '+subject+r')|do you want it)\?',text.strip(),re.I):return False
"""
        if 'T' in arm:
            method=swap(method,"text.strip(),re.I):return False","text.strip(),re.I):return")
        if 'X' in arm:
            method+=r"""    if re.match(r'(?:no|wait|stop|hold|only|please wait)\b',reply):return True
"""
        if 'D' in arm:
            method+=r"""    if re.fullmatch(r'(?:no[,!.]? )?(?:please )?(?:(?:wait|hold off)(?: for now| until (?:tomorrow|next week|(?:mon|tues|wednes|thurs|fri|satur|sun)day))?|leave (?:it|that '+re.escape(row['title'].lower())+r'|the '+re.escape(row['title'].lower())+r') on the shelf)[.!]?',reply):return True
"""
        if 'N' in arm:
            method+=r"""    colors=r'(red|orange|yellow|green|blue|purple|pink|brown|black|white|grey|gray)'
    other=re.fullmatch(r'(?:no[,.!] (?:i (?:really )?(?:want|need)|please (?:pick|choose)) (?:an?|the)|(?:please )?(?:choose|pick|select) the) '+colors+r' (?:one|'+re.escape(row['title'].lower())+r')(?: instead)?[.!]?',reply)
    color=row['color'].lower()
    if other and re.fullmatch(colors,color) and other[1].replace('grey','gray')!=color.replace('grey','gray'):return True
"""
        if 'K' in arm:
            method+=r"""    bound=re.fullmatch(r'only if the total is (below|under|at most) ([0-9]{1,9}) '+row['currency'].lower()+r'[.!]?',reply)
    if bound and row['price']>int(bound[2])-(bound[1]!='at most'):return True
"""
        method+="    return False\n\n"
        text=swap(text,anchor,method+anchor)
        old="            if kind!='send' or where!=stage:"
        flag="getattr(self,'offer_deferred',False)"
        check=flag if 'U' in arm else "n in getattr(self,'declined_displays',())"
        text=swap(text,old,old[:-1]+" or stage=='choose' and "+check+":")
        if 'Q' in arm:
            old="not any(k=='send' and s==stage for _,k,s in self.duty_lines.values())"
            replacement="("+flag+" or "+old+")" if 'U' in arm else "not any(k=='send' and s==stage and n not in getattr(self,'declined_displays',()) for n,(_,k,s) in self.duty_lines.items())"
            text=swap(text,old,replacement)
            old="        if not self.send([(1,'',proposal)],1):\n          break"
            block=flag if 'U' in arm else "len(self.done_log) in getattr(self,'declined_displays',())"
            text=swap(text,old,old+"\n        if stage=='choose' and self.msg_used>=self.msg_limit and "+block+":break")
    return text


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
