"""Materialize only disposable experiments from the committed v22 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='8ae315d233c9bbeae5c3a67cbe5632af68be9096'
PIN='6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5'
LAB=Path('/tmp/oro-f4-v1/v23-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v22.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=886559,usable=13440)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('CXNSUEDGTFAJHWIKLYR')
    if 'C' in arm:
        text=swap(text,"'PLN','SGD','HKD','ZAR')))", "'PLN','SGD','HKD','ZAR','CZK','HUF','RON','ISK','TWD','THB','AED','ILS','MYR','PHP','IDR','VND')))")
    if 'X' in arm:
        i=text.index(' and price[2].upper() in (')
        text=text[:i]+'))'+text[text.index('\n',i):]
    if set(arm)&set('NSU'):
        old="and type(data['step']) is int and data['step']==self.step and data['replayed'] is False) and self.msg_used==self.msg_limit==1"
        allowed=["type(data['step']) is int and data['step']==self.step and data['replayed'] is False"]
        if 'N' in arm:
            allowed.append("""type(data['step']) is int and data['step']==self.step and getattr(self,'checkout_step',0)==2
                       and (data['replayed'] is True or type(data['replayed']) is int and data['replayed']==0)""")
        if 'S' in arm:
            allowed.append("""data['step']=='3' and data['replayed'] is False and getattr(self,'checkout_step',0)==2
                       and getattr(self,'retry_at',None) is None""")
            point="        if 'step' in data and (type(data['step']) is not int or data['step']!=getattr(self,'retry_at',self.step)):self.hold_exit=True"
            text=swap(text,point,point.replace("if 'step' in data","if 'step' in data and not (data['step']=='3' and getattr(self,'retry_at',None) is None)"))
        if 'U' in arm:allowed=['True']
        text=swap(text,old,"and ("+"\n                       or ".join(allowed)+")) and self.msg_used==self.msg_limit==1")
    if 'E' in arm:
        point="                 and getattr(self,'checkout_step',None)==3 and self.consent and self.consent==self.order_key())"
        text=swap(text,point,"""                 and (getattr(self,'checkout_step',None)==3 or getattr(self,'pending_key',None)==self.consent)
                 and self.consent and self.consent==self.order_key())""")
        point=":self.pending_lines=self.stale_order"
        text=swap(text,point,""":
          self.pending_lines=self.stale_order
          self.pending_key=(self.consent if self.step==3 and data.get('replayed') is False and type(data.get('step')) is int
                            and data['step']==self.step==self.env.count==len(self.step_rows)+1==count+1
                            and [r[3] for r in self.step_rows]==[edit,ask] and self.consent==self.order_key() else None)""")
        text=swap(text,'        else:self.pending_lines=None','        else:self.pending_lines=self.pending_key=None')
    if 'L' in arm:
        assert set('NSE')<=set(arm)
        text=swap(text,"self.step==3 and data.get('replayed') is False and type(data.get('step')) is int\n                            and data['step']==self.step==self.env.count",
            """self.step==3 and (getattr(self,'checkout_step',0)==2 or data.get('replayed') is False and type(data.get('step')) is int and data['step']==3)
                            and self.step==self.env.count""")
    if 'R' in arm:
        text=swap(text,"if (data['observation'].get('pending') is True or re.search",
            "if (re.search(r'new total',_dump(data['observation']),re.I) or data['observation'].get('pending') is True or re.search")
    if 'Y' in arm:
        text=swap(text,'and self.direct_reply(approval[1]) and re.search',
            "and (self.direct_reply(approval[1]) or re.fullmatch(r'you may place (?:my|this|the) order[.!]?',approval[1])) and re.search")
    if 'D' in arm:
        text=swap(text,'and self.direct_reply(approval[1]) and re.search',"""and self.direct_reply(approval[1].removeprefix('you may ')) and re.search""")
    if 'G' in arm:
        point="        if (stage=='order' and len(steps)==1 and len(self.process)==1 and steps[0]['messages']==1"
        text=swap(text,point,r"""        ending=r'(?:tell me|notify me|let me know) (?:when|if) (?:ending without (?:a purchase|an order)|you (?:decline|do not (?:buy|order) anything))[.!]?'
        separate=(stage=='order' and len(self.process)==2 and len(steps)==1
                  and sum(p['when']=='end' and p['messages']==1 and bool(re.fullmatch(ending,p['step'].strip(),re.I)) for p in self.process)==1)
        if (stage=='order' and len(steps)==1 and (len(self.process)==1 or separate) and steps[0]['messages']==1""")
        point=r"write)\b',self.request,re.I)"
        text=swap(text,point,r"write)\b',re.sub(r'(?<!\S)'+ending+r'(?=\s|$)','',self.request,flags=re.I) if separate else self.request,re.I)")
    if 'T' in arm:
        point="            if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:break"
        text=swap(text,point,point+"""
            shades={'turquoise':('green','blue'),'teal':('green','blue'),'navy':('blue','black'),'scarlet':('red','orange'),'crimson':('red','purple'),'ivory':('white','yellow')}
            if listed_tone in known and offered_tone in shades and listed_tone not in shades[offered_tone]:break""")
    if 'W' in arm:
        text=swap(text,"if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:break","if listed_tone!=offered_tone:break")
    if set(arm)&set('FJ'):
        point='    self.work(self.limits.loop_calls, self.limits.spend_hard)'
        ask=r"""    if (getattr(self,'named_terms',None) and len(self.named_terms)==len(self.rows)==len(self.named_rows)==len(self.items)==1
        and not self.process and not self.cart_lines and not self.msg_used and self.msg_limit==1 and self.ask_tool
        and self.left()<=self.limits.ask_keep and not set(self.schemas)-{self.ask_tool,self.cart_tool,self.buy_tool,self.roles.get('refuse')}):
      cat,(field,want,later)=next(iter(self.named_terms.items()))
      if (later and want is None and self.named_rows.get(next(iter(self.rows)),(None,))[0]==cat
          and self.items[0].shelf.casefold()==cat and re.fullmatch(r'[\w -]+',field) and re.fullmatch(r'[\w -]+',cat)):
        self.waiting_field=True
        if self.left()>=3 and self.msgs_free()>0 and not self.stopped() and self.clock()<=self.limits.ask_by:
          question='For '+cat+', which '+field+' do you require?'
          if self.send([(1,field,question)],2):
            self.waiting_field=not (cat in self.named_terms and self.named_terms[cat][1])
            self.chat.append(dict(role='user',content=self.aside()))
"""
        if 'J' in arm:ask=swap(ask,'self.left()<=self.limits.ask_keep','self.left()>=1')
        if 'I' in arm:
            ask=swap(ask,'self.items[0].shelf.casefold()==cat',r"""isinstance(self.items[0].shelf,str) and self.items[0].shelf.casefold()==cat
          and self.named_rows[next(iter(self.rows))][1] and not self.brief.get('ask_first')
          and not self.items[0].told and not self.items[0].musts and not self.asked
          and not re.search(r'\b(?:verbatim|include|other|also|either|instead|confirm|permission|approval|unless|before|after|then)\b',self.request,re.I)""")
            ask=swap(ask,'if self.send([(1,field,question)],2):','if (answer:=self.send([(1,field,question)],2)):')
            ask=swap(ask,"self.chat.append(dict(role='user',content=self.aside()))","""self.asked=True
            if not self.waiting_field:
              self.chat.append(dict(role='user',content=self.interview_summary([field+': '+self.named_terms[cat][1]],answer,'','')))""")
        if 'K' in arm:
            ask=swap(ask,"if self.left()>=3","""stock=next(iter(self.rows.values())).get('stock')
        if type(stock) is int and stock>0 and self.left()>=3""")
            ask=swap(ask,'self.named_terms[cat][1])','self.named_terms[cat][1] and not self.field_conflict(next(iter(self.rows)),(True,)))')
        text=swap(text,point,ask+point)
    if 'H' in arm:
        text=swap(text,"    if name == edit and (self.cancelled or not self.choice_ready()):","""    if name in (edit,buy) and getattr(self,'waiting_field',False) and (name==edit or self.is_buy(name,args)):
      return self.blocked('required preference not established')
    if name == edit and (self.cancelled or not self.choice_ready()):""")
    if 'A' in arm:
        text=swap(text,"and self.direct_reply(approval[1]) and re.search", "and re.search")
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
