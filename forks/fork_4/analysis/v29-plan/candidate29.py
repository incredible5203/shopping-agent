"""Build disposable v29 experiments from the v28 archive. Never touch the working agent."""
from functools import cache
from pathlib import Path
import json,sys,tempfile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='328b968c628b1f4b8fa84424a1e4badc6107b1f5'
PIN='4ad23332e2882977f048467f2f6f5b75f54173dd58881958015eb34a72beacdc'
LAB=Path('/tmp/oro-f4-v1/v29-plan')

@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v28.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=898942,usable=1057)
    return raw.decode()

def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

@cache
def compact(text):
    saved=LAB/'K.py'
    if saved.is_file() and text==base():
        s=saved.read_text()
        if c.info(s)['sha256']=='bbf74e1bbc150294ebb65049eebf332eb22ef2c9853af2afef0f040710177906':return s
    return compact_tokens(text)

def compact_tokens(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(c.tokens(text))):
        if token.type!=c.t.OP or token.string!='=':continue
        row,col=token.start
        line=lines[row-1]
        if col and line[col-1:col+2]==' = ' and line[:col-1].strip() and line[col+2:].strip():
            lines[row-1]=line[:col-1]+'='+line[col+2:]
    return ''.join(lines)

@cache
def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('KVFXRCAWUYEHDBQL')
    if 'K' in arm:text=compact(text)
    if 'V' in arm or 'W' in arm:
        old='i (?:revoke|withdraw|rescind) my (?:approval|permission|consent)|'
        new=(r"i (?:revoke|withdraw|rescind|take back) my (?:approval|permission|consent|authori[sz]ation)|"
             r"(?:on second thought,? |actually,? )?(?:please )?(?:wait(?: for my (?:response|reply))?|"
             r"(?:put (?:my|this|the) purchase on hold|hold (?:my|this|the) (?:purchase|order) until i (?:reply|confirm)))|")
        text=swap(text,old,r'.*(?:wait|hold|revoke|withdraw|rescind).*|' if 'W' in arm else new)
    if 'F' in arm:
        text=swap(text,"'jute','bamboo')","'jute','bamboo','flax','sisal','ramie','modal','lyocell')")
    if 'X' in arm:
        anchor="      if (name==buy and order and data and set(data)=={'step','observation','finished','replayed'}\n          and type(data['replayed']) is bool"
        text=swap(text,anchor,"""      if (self.step in (1,2) and name==(edit,ask)[self.step-1] and data and self.direct_result(data)
          and data['step']==self.step==self.env.count==len(self.step_rows)+1==count+1==getattr(self,'plain_prefix',0)+1):
        self.plain_prefix=self.step
"""+anchor)
        old="and getattr(self,'checkout_step',0)==(2 if data['replayed'] else 3)"
        text=swap(text,old,"""and (getattr(self,'checkout_step',0)==(2 if data['replayed'] else 3)
              or not data['replayed'] and getattr(self,'plain_prefix',0)==2)""")
    if 'Y' in arm:
        old="or self.required_payment_exit(data['observation']))):"
        text=swap(text,old,"or self.required_payment_exit(data['observation']) or data['observation'].get('payment_status') in ('settled','captured','pending'))):")
    if 'R' in arm:
        text=swap(text,"self.safe_read and not self.grouped and self.step+1==self.count and len(group)==len(seen)>1",
             """self.safe_read and not self.unused and (gap:=getattr(self,'read_extra',0)) is not None
        and self.step+1==self.count+gap and len(group)==len(seen)>1""")
        text=swap(text,"      self.read_extra=len(group)-1","      self.read_extra=gap+len(group)-1\n    else:self.read_extra=None")
        text=swap(text,"self.env.grouped==1 and not self.env.unused and not self.env.kept","self.env.grouped and not self.env.unused and not self.env.kept")
        text=swap(text,"self.step==self.env.count+getattr(self.env,'read_extra',0)","self.step==self.env.count+(getattr(self.env,'read_extra',0) or 0)")
    if 'L' in arm:
        assert 'R' in arm
        text=swap(text,"    else:self.read_extra=None","    else:self.read_extra=last-self.count")
    if 'D' in arm:
        text=swap(text,"and self.step>self.env.count and self.step==self.env.count+getattr(self.env,'read_extra',0)","and self.step>self.env.count")
    if 'C' in arm or 'A' in arm or 'U' in arm:
        anchor="and data['step']==self.step==self.env.count==len(self.step_rows)==count+1):"
        extras=[]
        if 'C' in arm:
            extras.append("not self.env.grouped and 0<getattr(self.env,'rejected_read',0)<self.step and self.env.count==self.step+1")
        if 'A' in arm:
            extras.append("self.env.grouped==1 and self.step>self.env.count and self.step==self.env.count+(getattr(self.env,'read_extra',0) or 0)")
        adjusted="""and data['step']==self.step==len(self.step_rows) and self.env.count==count+1
            and (self.step==self.env.count or data.get('replayed') is False and not self.env.unused and not self.env.kept
                 and ("""+" or\n                      ".join(extras)+"))):"
        if 'Q' in arm:
            adjusted=adjusted.replace("and not self.env.kept", """and not self.env.kept
                 and self.confirming_key==self.order_key() and self.msg_used==2 and len(self.cart_lines)==len(self.items)==1
                 and len(self.step_rows)>=5 and [r[3] for r in self.step_rows[-3:]]==[ask,edit,ask]
                 and all(r[3]==self.roles.get('open') for r in self.step_rows[:-3])
                 and len(self.field_terms())==1 and (need:=next(iter(self.named_terms.items())))[1][1]
                 and self.named_rows.get((unit:=next(iter(self.cart_lines))))==(need[0],need[1][1])
                 and self.rows.get(unit,{}).get(self.stock_key) is True and self.basket_ok()""")
        text=swap(text,anchor,"and data['step']==self.step==len(self.step_rows)):" if 'U' in arm else adjusted)
    if 'E' in arm or 'H' in arm:
        old="not self.gate_due('end') and isinstance(obs,dict) and any(k in ('value'"
        feasible="(not self.gate_due('end') or self.msg_used<self.msg_limit and self.left()>=2 and self.remaining_sends('end')==1)"
        text=swap(text,old,("" if 'E' in arm else feasible+" and ")+"isinstance(obs,dict) and any(k in ('value'")
    if 'B' in arm:
        anchor="    if stage=='end' and getattr(self,'notice_phase',None)=='due' and self.send_cancel_notice(steps):return True,''"
        text=swap(text,anchor,anchor+"""
    if (stage=='end' and self.denied_key==self.order_key() and self.denied_key and self.ask_tool and self.can_refuse()
        and self.msg_used<self.msg_limit and self.left()>=2 and len(steps)==1 and steps[0]['messages']==1
        and not self.no_contact and not self.forbidden and not self.buys and not self.cancelled
        and not hasattr(self,'ending_try') and (step:=steps[0]['step']) in self.request
        and re.fullmatch(r'(?i)(?:please )?(?:notify|tell|inform) me when ending without a purchase[.!]?',step)):
      key=self.order_key()
      self.ending_try=True
      msg=self.message_args('I am ending without a purchase.')
      old=len(self.done_log)
      data=msg and self.act(self.ask_tool,msg)
      if (data and (self.direct_result(data) or set(data)=={'observation','step','finished','replayed'}
          and data['replayed'] is False and data['finished'] is False and type(data['step']) is int)
          and data['step']==self.step==self.env.count==len(self.step_rows) and self.order_key()==key
          and self.duty_lines.get(old+1)==(key,'send','end') and self.last_message):
        self.verify_lines('end',{'steps':[dict(step=step,done=True,lines=[old+1])]})
      return not self.gate_due('end'),''
""")
    return text

def write(arm,folder=None):
    folder=LAB if folder is None else folder
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(arm+'.py')
    text=variant(arm)
    assert c.info(text)['usable']>=0
    compile(text,'agent.py','exec')
    if not path.exists() or path.read_bytes()!=text.encode():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:t.write(text.encode())
        Path(t.name).replace(path)
    return path

if __name__=='__main__':print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
