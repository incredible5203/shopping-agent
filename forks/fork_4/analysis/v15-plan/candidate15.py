"""Materialize only disposable experiments from the committed v14 build."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='dca2881422fc79aa2a818427d2d6b8c66ea0b6d3'
PIN='7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654'
LAB=Path('/tmp/oro-f4-v1/v15-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=857045,usable=42954)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('KOTUCLBF') and len(set(arm))==len(arm)
    for code,condition in (('K',"len(self.step_rows)+1==self.step==data['step']"),('O','omitted')):
        if code in arm:
            prefix="        if ("+condition+" and not getattr(self,'unknown_terms',False)\n            and not getattr(self,'early_terms',())"
            old=prefix+""" and self.payment_recorded(data['observation'])):
          self.stale_order=self.pending_lines=self.cart_lines.copy()"""
            if code=='O':
                old=old.replace("False)\n            and","False) and").replace("()) and self.payment", "())\n            and self.payment")
            new=prefix+"""):
          if self.payment_recorded(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()
          elif self.required_payment_exit(data['observation']):self.stale_order=self.cart_lines.copy()"""
            text=swap(text,old,new)
    if 'U' in arm:
        anchor="      if delivery:\n        if (('pending' in o)"
        text=swap(text,"        prefix=progress+r'[.!;] '+no_retry+r'[.!;] '\n","")
        text=swap(text,anchor,"      prefix=progress+r'[.!;] '+no_retry+r'[.!;] '\n"+anchor)
        text=swap(text,"if re.fullmatch(progress+r'[.!;] '+no_retry+r'[.!;] '+blanket","if re.fullmatch(prefix+blanket")
    if 'T' in arm:
        old="or len(words)==1 and re.fullmatch(progress+r'[.!;] '+no_retry+r'[.!;] '+blanket+r'[.!]?',words[0],re.I)"
        new=r"""or len(words)==1 and re.fullmatch('(?:'+state+'|'+progress+r'[.!;] '+no_retry+r')[.!;] (?:'+stop+'|'+blanket+r')[.!]?',words[0],re.I)"""
        if 'U' in arm:
            new=r"""or len(words)==1 and re.fullmatch('(?:'+state+r'[.!;] |'+prefix+')(?:'+stop+'|'+blanket+r')[.!]?',words[0],re.I)"""
        text=swap(text,old,new)
    if 'U' in arm:
        old="      if not early and o.get('ok') is False and 'pending' not in o:"
        new="""      if ((financial or omitted) and ('pending' in o)!=('ok' in o)
          and self.step==len(self.step_rows)+1==getattr(self,'retry_at',None)
          and re.fullmatch(prefix+stop+r'[.!]?',words[0].strip(),re.I) and self.current_warning()):
        self.terminal_at=self.step
        return
"""
        text=swap(text,old,new+old)
    if 'C' in arm:
        old="getattr(self,'paid_delivery',None)==(count,self.consent)"
        text=swap(text,old,"("+old+" or getattr(self,'delivery_stop',None)==count)")
        old="""        self.paid_delivery=self.step,self.consent
        self.stale_order=self.cart_lines.copy()"""
        text=swap(text,old,"""        if getattr(self,'delivery_stop',None)==count:self.delivery_stop=self.step
        else:
          self.paid_delivery=self.step,self.consent
          self.stale_order=self.cart_lines.copy()""")
    if 'B' in arm:
        text=swap(text,"          self.delivery_stop=self.step\n","          self.hold_exit=True\n")
    if 'F' in arm:
        old="          elif self.required_payment_exit(data['observation']):"
        text=swap(text,old,"          elif 'failed' in str(data['observation']).lower() or self.required_payment_exit(data['observation']):")
    if 'L' in arm:
        text=swap(text,'    return self.max_steps - self.step\n','    return max(0,self.max_steps - self.step)\n')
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
