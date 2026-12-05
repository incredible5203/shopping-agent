"""Preserve compositional closed appraisals; correct the new variant oracle."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def edit(s,a,b):
 assert s.count(a)==1,(a[:70],s.count(a));return s.replace(a,b)
p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=edit(s,"    if permission:return {'role':'authorization','arguments':['current_proposal']} if vote else None", "    if re.fullmatch(command+r' away',core):permission=True\n    if permission:return {'role':'authorization','arguments':['current_proposal']} if vote else None")
s=edit(s,"    personal=re.fullmatch(r'i am (not )?([a-z]+) (?:with|about|for|by|at) '+deictic,core)","    personal=re.fullmatch(r'(?:i am )?(not )?([a-z]+) (?:with|about|for|by|at) (?:'+deictic+r'|(?:the|this|that) choice)',core)")
s=edit(s,"(?:that|this|it)(?: one)? works (?:perfectly|nicely|well)',core)","(?:that|this|it)(?: one)? works (?:perfectly|nicely|well)|(?:that|this|it) will work',core)")
p.write_text(s)
p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=edit(s,"stance=re.fullmatch(r'i am (not )?([a-z]+) (?:about|with|for|by|at) (.+)',body)","stance=re.fullmatch(r'(?:i am )?(not )?([a-z]+) (?:about|with|for|by|at) (.+)',body)")
s=edit(s,"if stance and stance[3] in objects:","if stance and stance[3] in objects|{'the choice','this choice','that choice'}:")
s=edit(s,"(?:this|that|it)(?: one)? works (?:perfectly|nicely|well)',body)","(?:this|that|it)(?: one)? works (?:perfectly|nicely|well)|(?:this|that|it) will work',body)")
s=edit(s,"if head in commands and (not argument or argument in objects) or operation in", "if head in commands and (not argument or argument in objects or argument=='away') or operation in")
p.write_text(s)
p=ROOT/'tests/test_multi_r11_remediation_interfaces.py';s=p.read_text()
s=edit(s,"        if purpose=='relate':return harness.ideal_relate(ctx)",'''        if purpose=='relate':
            raw=ctx['observation'];out=harness.ideal_relate(ctx)
            # M0 requires the actual exact-SKU membership/value witnesses;
            # the published M1-only adapter supplied the parent only.
            for variant in raw.get('variants',[]):
                child=harness.ideal_relate({**ctx,'observation':{**raw,**variant}})
                for key in ('meanings','values'):out[key].extend(child[key])
            return out''')
p.write_text(s)
