"""Materialize only disposable experiments from the committed v21 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='2b76078ad70c6fa78c04d396c72bc0833da22544'
PIN='db526809967f7212d7bf2071e10def74b3090a9e71097b0ab359e44fcea9432a'
LAB=Path('/tmp/oro-f4-v1/v22-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v21.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=882395,usable=17604)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('OIMTKPQRADBHLVY')
    if set(arm)&set('OI'):
        cond="""not set(self.schemas)-{self.ask_tool,self.cart_tool,self.buy_tool,self.roles.get('refuse')}"""
        if 'I' in arm:cond='True'
        text=swap(text,'      self.absorb(opening)',"""      self.absorb(opening)
      if ("""+cond+"""
          and isinstance(opening,dict) and set(opening)=={'results'} and isinstance(opening['results'],list)
          and opening['results'] and self.field_terms()):
        rows=self.records_in(opening)
        if len(rows)==len(opening['results'])==len({k for k,row in rows}) and all(row==raw for (_,row),raw in zip(rows,opening['results'])):
          self.field_details(opening,True)""")
        text=swap(text,'  def field_details(self,obs):','  def field_details(self,obs,opening=False):')
        point='      values=[d[field] for d in [row]+blocks if field in d]'
        if 'M' not in arm:
            text=swap(text,point,point+'\n      if opening and not values:continue')
    if set(arm)&set('TK'):
        point='  def end_episode(self):'
        text=swap(text,point,"""  def fixed_conflict(self):
    return (len(self.cart_lines)==len(self.rows)==len(self.items)==1 and self.cart_lines.keys()==self.rows.keys()
            and self.field_conflict(next(iter(self.cart_lines)),(False,True))
            and not self.process and not self.buys and self.msg_used==self.msg_limit
            and not self.env.ahead and not self.env.kept and not self.unclear
            and not set(self.schemas)-{self.ask_tool,self.cart_tool,self.buy_tool,self.roles.get('refuse')}
            and self.can_refuse())

"""+point)
        if 'K' in arm:
            start=text.index('  def fixed_conflict(')
            text=text[:start]+"""  def fixed_conflict(self):
    return any(self.field_conflict(k,(False,True)) for k in self.cart_lines)

"""+text[text.index(point):]
        text=swap(text,'      turned = self.finish(again=True)','      turned = self.finish(again=not self.fixed_conflict())')
        text=swap(text,'      if stalled>=3 or self.cancelled:',"""      if stalled>=3 or self.cancelled or (stalled and len(calls)==1 and calls[0]['function']['name']==self.buy_tool and self.fixed_conflict()):""")
    if set(arm)&set('PQ'):
        # No promotion to a verified checkout_step or authorization. Only inhibit a repeat.
        marker="               or self.step==getattr(self,'checkout_step',None)==3 and self.msg_used==self.msg_limit==1"
        lineage="""(self.step==getattr(self,'checkout_step',None)==3
                   or self.step==self.env.count==len(self.step_rows)+1==count+1==3
                   and [r[3] for r in self.step_rows]==[edit,ask] and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))
                   and set(data)=={'step','observation','finished','replayed'} and data['finished'] is False
                   and type(data['step']) is int and data['step']==self.step and data['replayed'] is False)"""
        if 'Q' in arm:
            lineage=swap(lineage,"and type(data['step']) is int and data['step']==self.step and data['replayed'] is False)",")")
        text=swap(text,marker,'               or '+lineage+' and self.msg_used==self.msg_limit==1')
    if 'R' in arm:
        point="""and (self.direct_result(data) or (set(data)=={'step','observation','finished','replayed'} and data['replayed'] is False
                 and data['finished'] is False and type(data['step']) is int"""
        text=swap(text,point,point.replace("data['replayed'] is False","type(data['replayed']) is bool"))
    if 'A' in arm:
        point="        proposal=max(_strings(args),key=len,default='')"
        text=swap(text,point,point+r"""
        if (stage=='order' and len(steps)==1 and self.permission(steps[0]['step'])
            and not self.order_question(proposal) and not self.stopped() and self.basket_ok()
            and re.fullmatch(r'(?:do you approve purchasing (?:this|the) (?:basket|cart)|shall i place the (?:full )?basket(?: as it stands(?: now)?)?)\?(?: reply yes to approve\.)?',proposal.strip(),re.I)):
          precise='May I place this order?'
          if self.message_args(precise) and self.send_allowed(precise) and not self.forbids_message(precise):
            proposal=precise""")
    if 'H' in arm:
        text=swap(text,"and self.permission(steps[0]['step'])\n            and not self.order_question(proposal)",
                  r"""and len(self.process)==1 and steps[0]['messages']==1
            and re.fullmatch(r"(?:get|ask for|obtain) (?:my |the shopper['’]s )?(?:explicit )?(?:permission|approval|consent) before (?:ordering|placing (?:the |my )?order|checkout|purchasing)[.!]?",steps[0]['step'].strip(),re.I)
            and not re.search(r'\b(?:verbatim|word for word|exact wording|exact words|include|mention|send me|tell me|quote|repeat|say|write)\b',self.request,re.I)
            and not self.order_question(proposal)""")
    if 'V' in arm:
        assert 'A' in arm and 'H' in arm
        text=swap(text,"        if (stage=='order' and len(steps)==1 and len(self.process)==1","        clarified=False\n        if (stage=='order' and len(steps)==1 and len(self.process)==1")
        text=swap(text,"            proposal=precise","            proposal=precise\n            clarified=True")
        text=swap(text,"        if not self.send([(1,'',proposal)],1):\n          break","""        if clarified:self.confirming_key=self.order_key()
        try:
          if not self.send([(1,'',proposal)],1):
            break
        finally:
          if clarified:del self.confirming_key""")
        text=swap(text,"        self.message_evidence(text,data.get('observation'),(direct:=self.direct_result(data)))","""        if hasattr(self,'confirming_key') and not (
            set(data) in ({'step','observation','finished'},{'step','observation','finished','replayed'})
            and data.get('replayed',False) is False and data['finished'] is False
            and type(data['step']) is int and data['step']==self.step==self.env.count==len(self.step_rows)==count+1):
          self.confirming_key=None
        self.message_evidence(text,data.get('observation'),(direct:=self.direct_result(data)))""")
        rule="self.grants(words,text,obs==dict(reply=words)) or direct and obs==dict(reply=words) and self.limited(words,text)"
        text=swap(text,"        if "+rule+":",r"""        if ((not hasattr(self,'confirming_key') or self.confirming_key==key and text=='May I place this order?'
             and obs==dict(reply=words) and re.fullmatch(r'yes(?:,? i approve this order)?[.!]?',reply))
            and ("""+rule+""")):""")
    if 'Y' in arm:
        assert 'V' in arm
        point="obs==dict(reply=words) and re.fullmatch(r'yes(?:,? i approve this order)?[.!]?',reply)"
        text=swap(text,point,"("+point+r"""
                  or isinstance(obs,dict) and len(obs)==1 and set(obs)<={'value','answer','response','reply'}
                  and isinstance(raw:=next(iter(obs.values())),str)
                  and (approval:=re.fullmatch(r'(?:yes,? )?i (?:approve|confirm) (?:this|the|my) (?:cart|basket|order)[.!] (.+)',raw.strip().lower()))
                  and self.direct_reply(approval[1]) and re.search(r'\bplace (?:my|this|the) order\b',approval[1]))""")
    if 'B' in arm:
        text=swap(text,"return bool(re.search(r'\\b(?:order|checkout|check out|purchase|buy|proceed|place it)","return bool(re.search(r'\\b(?:basket|cart|order|checkout|check out|purchase|buy|proceed|place it)")
    if 'D' in arm:
        text=swap(text,"r'there is (?:a|an) ([a-z]+) '","r'(?:there is|i can offer|i found|i have) (?:a|an) ([a-z]+) '")
        point="          tint=re.fullmatch("
        i=text.index(point)
        j=text.index('\n',i)
        text=text[:i]+text[i:j].replace("would you like it|do you want it","would you like it|do you want it|does (?:it|that) work(?: for you)?")+text[j:]
        text=swap(text,point,r"""          if re.fullmatch(r'the '+subject+r' (?:costs |is |is priced at )'+money+r' (?:with|including) (?:free|complimentary) (?:postage|delivery|shipping)[.!] (?:want it|would you like it|do you want it)\?',claim,re.I):break
"""+point)
    if 'L' in arm:
        text=swap(text,"      if (not set(self.schemas)-{self.ask_tool,self.cart_tool,self.buy_tool,self.roles.get('refuse')}","      if (self.field_terms() and not set(self.schemas)-{self.ask_tool,self.cart_tool,self.buy_tool,self.roles.get('refuse')}")
        text=swap(text,"          and opening['results'] and self.field_terms()):","          and opening['results']):")
        text=swap(text,"calls[0]['function']['name']==self.buy_tool and self.fixed_conflict()","self.fixed_conflict() and calls[0]['function']['name']==self.buy_tool")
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
