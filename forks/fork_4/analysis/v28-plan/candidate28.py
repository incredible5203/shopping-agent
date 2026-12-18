"""Materialize only disposable experiments from the committed v27 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='0dfe6d008cf4d968fe0533af45950f63cb4cfc38'
PIN='ec474d6658ab4fb96af2c5dfbeb14dec18eb80a4b3081d812955ca0c007a7abf'
LAB=Path('/tmp/oro-f4-v1/v28-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v27.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=897749,usable=2250)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('VEPXFRKWDYCU')
    if 'V' in arm or 'W' in arm:
        extra=(r'i (?:revoke|withdraw|rescind) my (?:approval|permission|consent)|(?:please )?(?:wait for my confirmation|wait until (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|next week)|hold off for (?:a|one) day|put (?:my|this|the) order on hold|wait a minute, please)'
               if 'W' not in arm else r'.*(?:wait|hold|revoke|withdraw|rescind).*')
        text=swap(text,'(?:no(?:pe)?|(?:no[,!] )?',r'(?:'+extra+'|no(?:pe)?|(?:no[,!] )?')
    if 'E' in arm:
        text=swap(text,"and not self.gate_due('end') and isinstance(obs,dict) and any(k in ('value','reply','answer','response')","and isinstance(obs,dict) and any(k in ('value','reply','answer','response')")
    if 'K' in arm:
        text=swap(text,"return max(self.remaining_sends(s) for s in ('order','end'))","return sum(self.remaining_sends(s) for s in ('order','end'))")
    if 'P' in arm:
        text=swap(text,"no longer (?:available|for sale)[.!]?$",r"(?:discontinued|no longer (?:available|for sale))[.!]?$")
    if 'X' in arm or 'Y' in arm:
        anchor="""and data['replayed'] is True and data['finished'] is False and type(data['step']) is int
          and self.step==data['step']==self.env.count==len(self.step_rows)+1==count+1==3 and getattr(self,'checkout_step',0)==2"""
        text=swap(text,anchor,anchor.replace("data['replayed'] is True","type(data['replayed']) is bool").replace("==2","==(2 if data['replayed'] else 3)"))
        anchor="and self.permanent_stock_loss(data['observation'])):"
        more=" or self.payment_recorded(data['observation'])" if 'Y' in arm else ""
        text=swap(text,anchor,"and (data['replayed'] and self.permanent_stock_loss(data['observation']) or self.required_payment_exit(data['observation'])"+more+")):")
    if 'F' in arm:
        text=swap(text,"'leather','jute')","'leather','jute','bamboo')")
        text=swap(text,r"([a-z]{3,30}) fabric be acceptable",r"([a-z]{3,30})(?: or ([a-z]{3,30}))? fabric be acceptable")
        text=swap(text,"offer[1].casefold() in fabrics and offer[1].casefold()!=next(iter(self.named_rows.values()))[1]",
            "{s.casefold() for s in offer.groups() if s}<=set(fabrics)-{next(iter(self.named_rows.values()))[1]}")
    if 'R' in arm:
        anchor="    self.grouped += 1"
        text=swap(text,anchor,"""    if (self.safe_read and not self.grouped and self.step+1==self.count and len(group)==len(seen)>1
        and set(data)=={'step','observations','finished','replayed'} and data['finished'] is False
        and data['replayed'] is False and type(data['step']) is int and last==self.step+len(group)
        and all(a['name']==group[0]['name'] and isinstance(r,dict) and isinstance(r.get('id'),str)
            and isinstance(a.get('args'),dict) and list(a['args'].values())==[r['id']] for a,r in zip(group,seen))):
      self.read_extra=len(group)-1
"""+anchor)
        text=swap(text,"or self.env.count==self.step+1 and data.get('replayed') is False","""or self.env.grouped==1 and not self.env.unused and not self.env.kept and data.get('replayed') is False
                 and self.step>self.env.count and self.step==self.env.count+getattr(self.env,'read_extra',0)
                 or self.env.count==self.step+1 and data.get('replayed') is False""")
    if 'C' in arm or 'U' in arm:
        clock="and data['step']==self.step==self.env.count==len(self.step_rows)==count+1):"
        adjusted="""and data['step']==self.step==len(self.step_rows) and self.env.count==count+1
            and (self.step==self.env.count or data.get('replayed') is False and not self.env.unused and not self.env.kept
                 and not self.env.grouped and 0<getattr(self.env,'rejected_read',0)<self.step
                 and self.env.count==self.step+1)):"""
        text=swap(text,clock,adjusted if 'C' in arm else "and data['step']==self.step==len(self.step_rows)):")
    if 'D' in arm:
        text=swap(text,"and (self.step==self.env.count\n                 or self.env.count==self.step+1","and (True\n                 or self.env.count==self.step+1")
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
