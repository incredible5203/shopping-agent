"""Materialize only disposable experiments from the committed v17 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='57f67dcd48aa3663c5a51a7feadc981963b58528'
PIN='434661872a8388a73974fbcbed2c7cee798a0fcd6b25e7db61c22cf8eeef919c'
LAB=Path('/tmp/oro-f4-v1/v18-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v17.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=866561,usable=33438)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('RFTEXKGHWSUZ')
    assert 'U' not in arm or 'T' in arm
    assert all(len(set(arm)&set(group))<=1 for group in ('EHWZ','FG','TK','RX'))
    if set(arm)&set('FG'):
        old=next(line for line in text.split('  def deferred_offer(',1)[1].splitlines() if 'if not re.fullmatch' in line)
        new=old.replace('if not re.fullmatch','if re.fullmatch').replace('do you want it','do you want it|does it work for you').split(':return False')[0]
        new=r"""    key=tuple(row[k] for k in ('sku','title','color','price','currency'))
"""+new+r""":
      self.offer_subject=(self.msg_used,key)
    elif (getattr(self,'offer_subject',None)!=(self.msg_used-1,key)
          or not re.fullmatch(r'is (?:this|that|the) (?:'+re.escape(row['title'])+'|'+re.escape(row['title'].split()[-1])+r') (?:still suitable|right for you|right for your (?:kitchen|bedroom|office|living room))\?',text.strip(),re.I)):return False"""
        if 'G' in arm:
            new=new.split('    elif (getattr')[0]+"    elif not text.strip().endswith('?'):return False"
        text=swap(text,old,new)
    anchor="    if other and re.fullmatch(colors,color) and other[1].replace('grey','gray')!=color.replace('grey','gray'):return True"
    extra=''
    if 'X' in arm:
        extra+=r"""
    if re.match(r'(?:no|wait|stop|hold|only|please wait)\b',reply):return True"""
    if 'R' in arm:
        extra+=r"""
    if re.fullmatch(r'(?:please )?(?:put (?:this|the) decision off until i get back|not yet(?:, please)?|i need more time before you buy it|leave it for another day|no thanks, i already have one)[.!]?',reply):return True
    change=re.fullmatch(r'i (?:want|need) it in '+colors+r', not '+colors+r'[.!]?',reply.replace('grey','gray'))
    if change and change[1]!=change[2]==color.replace('grey','gray'):return True"""
    if 'S' in arm:
        extra+=r"""
    if re.fullmatch(r'(?:i (?:need|want)|please (?:get|pick)(?: me)?) a (?:smaller|larger) (?:one|'+re.escape(row['title'].lower())+r') instead[.!]?',reply):return True"""
    if set(arm)&set('TK'):
        extra+=r"""
    cap=re.fullmatch(r'only if the total is (below|under|less than|at most|no more than) ([0-9]{1,9}) ([a-z]{3})[.!]?',reply)"""
        if 'K' in arm:
            extra+="""
    if cap and (row['price']>int(cap[2]) or row['price']==int(cap[2]) and cap[1] not in ('at most','no more than')):return True"""
        else:
            extra+="""
    if cap:self.choice_ceiling=(row['sku'],cap[3].upper(),int(cap[2]),cap[1] in ('at most','no more than'))
    elif getattr(self,'choice_ceiling',None) and re.fullmatch(r'i withdraw the total limit[.!] (?:please )?buy it now[.!]?',reply):self.choice_ceiling=None"""
            if 'U' in arm:
                extra=extra.split('    elif getattr')[0]+r"""    elif (getattr(self,'choice_ceiling',None) and self.choice_ceiling[0]==row['sku']
          and re.fullmatch(r'(?:i changed my mind[.!] )?(?:i withdraw|remove|drop) (?:the|that|my) (?:total |price |spending )?limit(?:[.!] | and )(?:please )?(?:buy|order|get) (?:it|the '+re.escape(row['title'].lower())+r')(?: now)?[.!]?',reply)):
      self.choice_ceiling=None"""
            old="      if self.gate_due('order' if order else 'end'):"
            text=swap(text,old,"""      if order and getattr(self,'choice_ceiling',None):
        sku,unit,limit,inclusive=self.choice_ceiling
        cost=self.cart_total()
        if (self.cart_lines!={sku:1} or self.rows.get(sku,{}).get('currency')!=unit
            or self.money and self.money!=unit or cost is None or not 0<=cost<=limit or not inclusive and cost==limit):
          return self.blocked('choice total unverified')
"""+old)
    text=swap(text,anchor,anchor+extra)
    if set(arm)&set('EHWZ'):
        old="        self.message_evidence(text,data.get('observation'),self.direct_result(data))"
        more=r"""
        if (self.cancelled and self.direct_result(data) and self.msg_used==data['step']==self.step==self.env.count==len(self.step_rows)
            and isinstance(self.last_message,str) and data['observation']==dict(reply=self.last_message)):
          if (self.gate_stage=='choose' and self.step==1
              and re.fullmatch(r'(?:please )?cancel (?:my |the |this )?(?:order|purchase)[.!]?',self.last_message.strip(),re.I)):
            self.notice_phase='due'
          if self.gate_stage=='end' and self.step==2 and getattr(self,'notice_phase',None)=='sending' and self.received:
            self.notice_phase='received'"""
        if 'Z' in arm:
            more=more.replace('self.cancelled and self.direct_result(data)','self.cancelled and direct')
            text=swap(text,old,old.replace('self.direct_result(data)','(direct:=self.direct_result(data))')+more)
        else:
            text=swap(text,old,old+more)
        old='  def check_duties(self, stage):\n    steps = list(self.due(stage))'
        method=r"""  def send_cancel_notice(self,steps):
    if (not self.cancelled or not self.ask_tool or self.no_contact or self.forbidden or self.cart_lines or self.buys
        or self.msg_used!=1 or self.msg_used>=self.msg_limit or self.step!=1 or self.left()<2 or len(self.items)!=1
        or len(self.process)!=2 or len(steps)!=1 or not self.plain_store() or self.env.binding
        or set(self.view)!={'query','max_steps','tools','opening'} or self.view.get('query')!=self.request
        or set(self.view.get('opening') or {})!={'results'}):return False
    first,last=self.process
    item=self.items[0].name
    if (steps[0]!=last or first['when']!='choose' or last['when']!='end'
        or any(p['messages']!=1 or p['reply'] is not False for p in self.process)
        or not re.fullmatch(r'[a-zA-Z]+(?: [a-zA-Z]+){0,3}',item)
        or not re.fullmatch(r'show me the available '+re.escape(item)+r' before choosing[.]',first['step'],re.I)
        or not re.fullmatch(r'tell me (?:when ending without a purchase|you will not purchase anything before declining)[.]',last['step'],re.I)
        or not re.fullmatch(r'buy one '+re.escape(item)+r'[.] '+re.escape(first['step']+' '+last['step'])+r' you may send '+str(self.msg_limit)+r' messages[.]',self.request.strip(),re.I)):return False
    self.notice_phase='sending'
    try:
      if self.send([(1,'','I will not purchase anything.')],1) and self.notice_phase=='received':
        self.proven.add(('end',last['step'],self.order_key()))
        return True
    finally:
      self.notice_phase='spent'
    return False

"""
        if 'Z' in arm:
            method=swap(method,"or set(self.view.get('opening') or {})!={'results'}", """or not isinstance(self.view.get('opening'),dict) or set(self.view['opening'])!={'results'}
        or len(self.rows)!=1 or not self.simple_view(next(iter(self.rows.values())))""")
        if 'W' in arm:
            method=method.split('    if (not self.cancelled')[0]+"    last=steps[0]\n    self.notice_phase='sending'"+method.split("self.notice_phase='sending'")[1]
        text=swap(text,old,method+old+"""
    if stage=='end' and getattr(self,'notice_phase',None)=='due' and self.send_cancel_notice(steps):return True,''""")
        if 'H' not in arm:
            start='    if self.no_contact or self.cancelled or any('
            text=swap(text,start,"    if self.no_contact or self.cancelled and not (self.gate_stage=='end' and getattr(self,'notice_phase',None)=='sending' and text=='I will not purchase anything.') or any(")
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
