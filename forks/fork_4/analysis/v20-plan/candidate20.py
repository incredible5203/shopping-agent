"""Materialize only disposable experiments from the committed v19 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='3e9116aa82dc2f0d79d0e2188871503ddd4a34da'
PIN='4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7'
LAB=Path('/tmp/oro-f4-v1/v20-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v19.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=874869,usable=25130)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('ACMFDTXBWQHZR')
    assert all(len(set(arm)&set(g))<=1 for g in ('XW','FQ','BH','CZ'))
    line='          claim=proposal.strip()'
    extra=''
    if 'A' in arm:
        extra+=r"""
          if re.fullmatch(r'the '+subject+r' costs '+money+r' and (?:includes|comes with) free (?:delivery|shipping)[.!] (?:do you want it|would you like it)\?',claim,re.I):break"""
    if 'C' in arm or 'Z' in arm:
        extra+=r"""
          tint=re.fullmatch(r'there is (?:a|an) ([a-z]+) '+re.escape(row['title'])+r' (?:at|for) '+money+r'[.!] (?:would you like it|do you want it)\?',claim,re.I)
          if tint:
            known=('red','orange','yellow','green','blue','purple','pink','brown','black','white','gray')
            seen,said=(tone.lower().replace('grey','gray') for tone in (row['color'],tint[1]))
            if seen in known and said in known and seen!=said:break"""
    if 'C' in arm:extra=extra.replace('said','offered_tone').replace('seen','listed_tone')
    text=swap(text,line,line+extra)
    if 'M' in arm:
        old="            if actual=='ceramic' and stated in metals or actual in metals and stated=='ceramic':break"
        text=swap(text,old,"""            kinds=(metals,('wood','wooden'),('ceramic',),('plastic',))
            if any(actual in group and stated not in group for group in kinds) and any(stated in group for group in kinds):break""")
    if set(arm)&set('FQ'):
        line="    if free:\n      self.free_delivery=row['sku']"
        bare=r"    if re.fullmatch(r'only if (?:shipping|delivery) is free[.!]?',reply):"
        text=swap(text,line,bare+("return True" if 'Q' in arm else "self.free_delivery=row['sku']")+'\n    el'+line.lstrip())
    if 'D' in arm:
        before,tail=text.split('  def deferred_offer(',1)
        body,after=tail.split('  def display_row(',1)
        assert body.count('[0-9]{1,9}')==3
        body=body.replace('[0-9]{1,9}','[0-9]{1,9}(?:[.][0-9]{1,2})?')
        body=swap(body,'int(cap[2])',"(float(cap[2]) if '.' in cap[2] else int(cap[2]))")
        marker=next(line for line in body.splitlines() if 'or (bound and bound[0]' in line)
        new=marker.replace("str(bound[2])",r"re.escape(str(bound[2]))")
        new=new.replace("re.escape(str(bound[2]))","amount")
        body=swap(body,marker,r"""      if bound:
        amount=re.escape(str(bound[2]))
        if type(bound[2]) is float:
          amount=(str(int(bound[2]))+r'(?:[.]00?)?' if bound[2].is_integer() else amount+('0?' if len(str(bound[2]).split('.')[1])==1 else ''))
"""+new)
        text=before+'  def deferred_offer('+body+'  def display_row('+after
    if set(arm)&set('XW'):
        old='price[2].upper()==self.money and float(price[1])>self.payable'
        foreign="price[2].upper()!=self.money"
        if 'X' in arm:
            foreign+=" and price[2].upper() in ('USD','EUR','GBP','CHF','CAD','AUD','NZD','JPY','CNY','INR','KRW','SEK','NOK','DKK')"
        text=swap(text,old,'('+old+' or '+foreign+')')
    if 'T' in arm:
        old="and ('step' in data or data['observation'].get('pending') is True or data['observation'].get('ok') is False)):"
        text=swap(text,old,old[:-3]+"""
               or self.retry_at==self.step==self.env.count and len(data['observation'])==1
                  and set(data['observation'])<={'status','notice','message'})):""")
    if set(arm)&set('BH'):
        pos="      if (name==buy and order and data and getattr(self,'retry_at',None) is not None"
        end="          and self.stale_checkout(data['observation'])"
        old=text[text.index(pos):text.index(end,text.index(pos))]
        delivered="""      if (data and len(self.tools) in (4,8) and data.get('replayed') is False and data.get('finished') is False
          and set(data)=={'step','observation','finished','replayed'} and type(data['step']) is int
          and data['step']==self.step==len(self.step_rows)+1==self.env.count==count+1
          and 1<=self.step<=min(3,self.max_steps) and getattr(self,'checkout_step',0)==self.step-1
          and name==(edit,ask,buy)[self.step-1]):
        self.checkout_step=self.step
"""
        old2=old.replace("and getattr(self,'retry_at'","and ((getattr(self,'retry_at'").rstrip()+"""
               or self.step==getattr(self,'checkout_step',None)==3 and self.msg_used==self.msg_limit==1
                  and self.consent and buy!=end and self.consent==self.order_key()
                  and isinstance(data['observation'],dict) and set(data['observation'])<={'status','notice','message','ok','pending'}
                  and set(data['observation'])&{'status','notice','message'})
"""
        old2=old2.replace("{'observation','finished'}))","{'observation','finished'})))")
        text=swap(text,old,delivered+old2)
        text=swap(text,"if 'step' in data and (type(data['step']) is not int or data['step']!=self.retry_at)",
             "if 'step' in data and (type(data['step']) is not int or data['step']!=getattr(self,'retry_at',self.step))")
        if 'H' in arm:
            text=swap(text,end,end.replace("self.stale_checkout(data['observation'])","(self.stale_checkout(data['observation']) or 'review' in _dump(data['observation']).lower())"))
    if 'R' in arm:
        start="            and (self.direct_result(data) or len(self.step_rows)==getattr(self,'terminal_at',None)"
        extra=""" or (set(data)=={'step','observation','finished','replayed'} and data['replayed'] is False
                 and data['finished'] is False and type(data['step']) is int
                 and data['step']==edit_step==self.step==self.env.count==len(self.step_rows)+1==count+1
                 and getattr(self,'checkout_step',None)==3 and self.consent and self.consent==self.order_key())"""
        text=swap(text,start,start.replace('self.direct_result(data)','self.direct_result(data)'+extra))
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
