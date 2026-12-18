"""Materialize only disposable experiments from the committed v26 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='bdfc15084c807f6897f746c89b7941d6e031a935'
PIN='e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec'
LAB=Path('/tmp/oro-f4-v1/v27-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v26.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=896722,usable=3277)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('RDAWZFGL')
    if 'D' in arm: # An unqualified relaxation, including failed writes and ambiguous reads.
        text=swap(text,"reply=data['observation'] if current and data['step']==self.step==self.env.count==len(self.step_rows) else None","reply=data['observation'] if current and data['step']==self.step==len(self.step_rows) else None")
    if 'R' in arm:
        mark="      if group and status in (400, 422):\n        self.groups=False"
        text=swap(text,mark,mark+"""
        if self.safe_read and self.step+1==self.count:self.rejected_read=self.count""")
        mark="reply=data['observation'] if current and data['step']==self.step==self.env.count==len(self.step_rows) else None"
        text=swap(text,mark,"""reply=data['observation'] if (current and data['step']==self.step==len(self.step_rows) and (self.step==self.env.count
                 or self.env.count==self.step+1 and data.get('replayed') is False and not self.env.unused
                 and 0<getattr(self.env,'rejected_read',0)<self.step)) else None""")
    if 'A' in arm or 'W' in arm:
        old=r"""and re.fullmatch(r'(?:do you approve purchasing (?:this|the) (?:basket|cart)|shall i place the (?:full )?basket(?: as it stands(?: now)?)?)\?(?: reply yes to approve\.)?',proposal.strip(),re.I)):"""
        extra=r"""(?:do you approve (?:this|the) (?:basket|cart)|(?:your (?:basket|cart) is ready[.] )?do you approve (?:purchasing|buying) it)\?(?: please reply yes to confirm[.])?"""
        if 'W' in arm:extra=r'.*\bapprove\b.*\?.*'
        text=swap(text,old,"and ("+old[4:-2]+"\n                 or re.fullmatch(r'"+extra+"',proposal.strip(),re.I))):")
    if 'Z' in arm:
        text=swap(text,'(?:no(?:pe)?|(?:no[,!] )?',r'(?:i (?:revoke|withdraw|rescind) my (?:approval|permission|consent)|(?:please )?(?:wait for my confirmation|wait until (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|hold off for (?:a|one) day)|no(?:pe)?|(?:no[,!] )?')
    if 'G' in arm:
        # Keep the prior same-SKU event trial separate.
        import importlib.util
        spec=importlib.util.spec_from_file_location('old26',HERE.parent/'v26-plan/candidate26.py')
        old=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        trial=old.variant('NJSUQPIXHTG')
        start=trial.index("        if (not hasattr(self,'confirming_key') and not self.gate_due('end') and len(self.cart_lines)==1")
        end="        if ((not hasattr(self,'confirming_key')"
        text=swap(text,end,trial[start:trial.index(end,start)]+end)
    if 'F' in arm:
        text=swap(text,"'nylon','hemp','leather')","'nylon','hemp','leather','jute')")
        mark="          if (deferred and need_value and self.named_terms.get(cat)==term"
        text=swap(text,mark,r"""          if (deferred and term[0].casefold()=='fabric' and (offer:=re.fullmatch(r'\s*would (?:a |an )?([a-z]{3,30}) fabric be acceptable\?\s*',text,re.I))
              and offer[1].casefold() in fabrics and offer[1].casefold()!=next(iter(self.named_rows.values()))[1]):need_value=True
"""+mark)
        mark="              or not answer.strip() or re.fullmatch"
        text=swap(text,mark,r"""              or term[0].casefold()=='fabric' and (pair:=re.fullmatch(r'\s*([a-z]+) or ([a-z]+)[.!]?\s*',answer,re.I))
              and {s.casefold() for s in pair.groups()}<=set(fabrics)-{next(iter(self.named_rows.values()))[1]}
"""+mark)
    if 'L' in arm:
        text=swap(text,"if not terms or ident not in self.named_rows:return False","if not terms:return False\n    if ident not in self.named_rows:return True")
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
