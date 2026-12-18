"""Materialize only disposable experiments from the committed v23 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='c56f3c01bbc3241a8106b87a5d308e47383e1bf9'
PIN='8a88e83eb0a0f68ccdaa954737fa94b70beb723a74aff6fd20677dce879d9318'
LAB=Path('/tmp/oro-f4-v1/v24-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v23.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=889890,usable=10109)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('CRFLJXTWAUG')
    if 'C' in arm or 'R' in arm:
        point="if (data['observation'].get('pending') is True or re.search"
        predicate=r"""(quote:=re.search(r'\bnew total(?: is|:)? '+ORDER_AMOUNT+r'[.!]?$',str(next((v for k,v in data['observation'].items() if k in ('message','status','notice','error')),'')).strip(),re.I))
            and quote[2].upper()!=self.money"""
        if 'R' in arm:predicate="re.search(r'new total',_dump(data['observation']),re.I)"
        text=swap(text,point,"if (data['observation'].get('pending') is True or "+predicate+"\n            or re.search")
    if 'G' in arm:
        assert 'F' in arm or 'L' in arm
        point="  def field_answer(self,obs):"
        text=swap(text,point,r"""  def field_halt(self,answer):
    stop=r'abort|back|cancel|clear|decline|delay|deny|discard|drop|end|exit|forget|halt|hold|ignore|later|leave|maybe|never|no|none|nope|not|nothing|pass|pause|postpone|quit|reject|remove|retract|return|revoke|skip|stop|undo|unsure|wait|withdraw'
    return bool(re.fullmatch(r'\s*(?:please )?(?:'+stop+r')(?:,? please)?[.!]?\s*',answer,re.I)
                or re.match(r'\s*(?:no|not|never|do not|don.t)\b',answer,re.I)
                or re.search(r'\?|\b(?:unless|if|cancel|wait|stop|withdraw|revoke|pause)\b',answer,re.I))

"""+point)
    if 'F' in arm or 'X' in arm:
        point="    for cat,(field,value,later) in terms.items():\n      m=re.fullmatch(r'for '"
        extra=r"""      if (later and value is None and getattr(self,'waiting_field',False) and len(terms)==len(self.named_rows)==1
          and (actual:=next(iter(self.named_rows.values())))[0]==cat and re.fullmatch(r'[a-z]{3,30}',actual[1] or '')
          and actual[1] not in ('yes','never','cancel','wait','stop','none','skip','pass','hold','please','later','unsure','either','any','nothing','nope','decline')
          and re.fullmatch(re.escape(actual[1])+r'(?:,? please)?[.!]?',words,re.I)):
        terms[cat]=(field,actual[1],True)
        return
"""
        if 'G' in arm:
            extra=swap(extra,"actual[1] not in ('yes','never','cancel','wait','stop','none','skip','pass','hold','please','later','unsure','either','any','nothing','nope','decline')",
                 "actual[1] not in ('yes','please','either','any') and not self.field_halt(words)")
        if 'X' in arm:extra=swap(extra,r"re.fullmatch(re.escape(actual[1])+r'(?:,? please)?[.!]?',words,re.I)",r"re.search(re.escape(actual[1]),words,re.I)")
        text=swap(text,point,point.replace("      m=re.",extra+"      m=re."))
    if 'L' in arm or 'U' in arm:
        point="          self.field_answer(data['observation'] if current and data['step']==self.step==self.env.count==len(self.step_rows) else None)"
        replacement=r"""          reply=data['observation'] if current and data['step']==self.step==self.env.count==len(self.step_rows) else None
          deferred=(not hasattr(self,'waiting_field') and self.msg_used==self.msg_limit==1 and not self.process and not self.cart_lines
                    and len(self.items)==len(self.rows)==len(self.named_rows)==len(self.named_terms)==1
                    and not set(self.schemas)-{ask,edit,buy,end} and (term:=next(iter(self.named_terms.values())))[1:]==(None,True)
                    and (cat:=next(iter(self.named_terms)))==next(iter(self.named_rows.values()))[0]
                    and isinstance(self.items[0].shelf,str) and self.items[0].shelf.casefold()==cat and term[0].casefold() in text.casefold())
          self.field_answer(reply)
          if (deferred and not self.named_terms and (not isinstance(reply,dict) or len(reply)!=1
              or not set(reply)<={'value','answer','response','reply'} or not isinstance((answer:=next(iter(reply.values()))),str)
              or re.match(r'\s*for [^,\n]+, I (?:need|require|want) ',answer,re.I))):
            self.waiting_field=True"""
        if 'G' in arm:
            replacement=swap(replacement,r"or re.match(r'\s*for [^,\n]+, I (?:need|require|want) ',answer,re.I)",
                r"""or self.field_halt(answer) or re.fullmatch(r'\s*for [^,\n]+, I (?:need|require|want) [^.\n]+ exactly "[^"\n]+"[.!]?\s*',answer,re.I)""")
        if 'U' in arm:
            replacement=replacement[:replacement.index('          if (deferred')]+"          if deferred and not self.named_terms:self.waiting_field=True"
        text=swap(text,point,replacement)
    if 'J' in arm:
        text=swap(text,'self.left()<=self.limits.ask_keep and not set(self.schemas)-','self.left()>=1 and not set(self.schemas)-')
    if 'T' in arm:
        text=swap(text,"'ivory':('white','yellow')}","'ivory':('white','yellow'),'burgundy':('red','purple','brown'),'magenta':('pink','red','purple')}")
    if 'W' in arm:
        text=swap(text,'if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:break','if listed_tone!=offered_tone:break')
    if 'A' in arm:
        text=swap(text,"if opening and not values:continue","if opening and not values:values=[None]")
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
