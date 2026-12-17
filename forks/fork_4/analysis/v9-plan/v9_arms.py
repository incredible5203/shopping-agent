"""Disposable v9 experiments. The verified v8 input is read only from Git."""
from functools import cache
from pathlib import Path
import runpy
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v8-plan'))
import capacity as c
BASE='d5f63d8919983198191370a284746f9736676d64'
PIN='8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f'
LAB=Path('/tmp/oro-f4-v1/v9-plan')

@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=828657,usable=71342)
    return raw.decode()

def change(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def apply(text,arm):
    if 'W' in arm:
        text=change(text,"r'(?:yes|(?:yes,? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead)|i approve (?:my|this|the) order)[.!]?',reply)",
             "r'(?:(?:yes|sure|ok(?:ay)?|approved|absolutely)(?:,? please)?|(?:yes,? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead)|i approve (?:my|this|the) order)[.!]?',reply)")
    if 'C' in arm:
        text=change(text,"(?:yes,? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead)|i approve (?:my|this|the) order)[.!]?',reply)",
             "(?:(?:yes|sure|ok(?:ay)?|absolutely)[,!]? )?(?:please )?(?:place (?:my|this|the) order|proceed|go ahead(?: and place (?:my|this|the) order)?)|i approve (?:my|this|the) order)[.!]?',reply)")
    if set(arm)&set('ST'):
        trigger="""      if (name==buy and order and data and self.step==getattr(self,'retry_at',None)
          and self.direct_result(data) and self.stale_checkout(data['observation'])):"""
        text=change(text,trigger,"""      if (name==buy and order and data and len(self.step_rows)==2 and getattr(self,'retry_at',None)==3
          and self.direct_result(data) and self.stale_checkout(data['observation'])):
        if self.step!=self.retry_at:self.hold_exit=True""")
    if 'T' in arm:
        text=change(text,"and self.direct_result(data) and self.stale_checkout(data['observation'])):\n        if self.step!=self.retry_at:self.hold_exit=True",
                "and data.get('finished') is False and set(data)=={'step','observation','finished'} and self.stale_checkout(data['observation'])):\n        if type(data['step']) is not int or data['step']!=self.retry_at:self.hold_exit=True")
    if 'U' in arm:
        text=change(text,"""      if (name==buy and order and data and self.step==getattr(self,'retry_at',None)
          and self.direct_result(data) and self.stale_checkout(data['observation'])):""","""      if (name==buy and order and data and getattr(self,'retry_at',None) is not None
          and (self.step==self.retry_at and self.direct_result(data)
               or len(self.step_rows)+1==self.retry_at and data.get('finished') is False and set(data)=={'step','observation','finished'})
          and self.stale_checkout(data['observation'])):
        if type(data['step']) is not int or data['step']!=self.retry_at:self.hold_exit=True""")
    if set(arm)&set('EAP'):
        marker="""      data = self.env.call(name, args)
"""
        text=change(text,marker,marker+"""      if getattr(self,'pending_lines',None) is not None:
        if (name==edit and data and self.direct_result(data) and self.cart_lines==self.pending_lines
            and args==dict(sku=next(iter(self.pending_lines)),qty=1) and type(args['qty']) is int
            and data['observation']==self.cart_view and data['observation']['ok'] is True
            and type(data['observation']['cart'][0]['qty']) is int and type(data['observation']['total']) in (int,float)):
          self.stale_order=self.pending_lines
        else:self.pending_lines=None
""")
        mark='        self.stale_order=self.cart_lines.copy()\n'
        chosen="data['observation'].get('pending') is True"
        if 'P' in arm:
            chosen="(data['observation'].get('pending') is True or re.search(r'\\b(?:pending|processing|progress|review|awaiting|waiting)\\b',_dump(data['observation']),re.I))"
        if 'A' in arm:
            chosen="True"
        text=change(text,mark+"      if getattr(self,'limited_order',False):",
              mark+"        if "+chosen+":self.pending_lines=self.stale_order\n      if getattr(self,'limited_order',False):")
    if 'L' in arm:
        mark='        self.stale_order=self.cart_lines.copy()\n'
        text=change(text,mark+"      if getattr(self,'limited_order',False):",
              mark+"        self.prior_attempt=self.stale_order\n      if getattr(self,'limited_order',False):")
        text=change(text,'if order and (self.stale_order==self.cart_lines or',
              "if order and (getattr(self,'prior_attempt',None)==self.cart_lines or self.stale_order==self.cart_lines or")
    return text

def variant(arm):
    if arm=='base':
        return base()
    assert set(arm)<=set('STUPEWALRCBHDG') and len(set(arm)&set('EAPL'))<=1 and len(set(arm)&set('STU'))<=1
    text=apply(base(),arm)
    if 'B' in arm:
        text=runpy.run_path(str(HERE/'approval/extend_cap.py'))['extend_cap'](text)
    if 'R' in arm:
        text=runpy.run_path(str(HERE/'receipt/receipt.py'))['apply'](text)
    if 'D' in arm:
        text=runpy.run_path(str(HERE/'receipt/receipt.py'))['apply'](text,'direct')
    if 'G' in arm:
        text=runpy.run_path(str(HERE/'receipt/guarded.py'))['apply'](text)
    if 'H' in arm:
        text=runpy.run_path(str(HERE/'approval/hold.py'))['guard'](text)
    return text

def write(arm,folder=LAB):
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/(arm+'.py')
    src=variant(arm)
    assert c.info(src)['usable']>=0
    compile(src,'agent.py','exec')
    if not path.exists() or path.read_bytes()!=src.encode():
        path.write_bytes(src.encode())
    return path

if __name__=='__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
