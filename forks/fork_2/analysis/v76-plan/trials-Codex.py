"""Generate offline v76 experiments from the v75 freeze, including negative controls."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json,tokenize
A=Path('forks/fork_2/analysis')
F=A.parent
L=runpy.run_path(str(A/'v71-plan/trials-Codex.py'))
pin='e4ecf358e4eaa5e694a5e122602ff5bbb29f65395786af097a949600f47e5bd4'
base=(F/'agent_v75.py').read_text()
assert L['H'](base)==pin
one=L['one']
@lru_cache(None)
def layout(s):
    lines=s.splitlines(True)
    prev=None
    depth=0
    for t in L['tokens'](s):
        i,j=t.start
        if depth and prev.type==tokenize.NL and j and not 8665<=i<=8960 and t.type in (tokenize.OP,tokenize.NAME,tokenize.STRING,tokenize.NUMBER) and t.line[:j]==' '*j:
            lines[i-1]=lines[i-1][j:]
        if t.type==tokenize.OP:
            if t.string in "({[":depth+=1
            if t.string in ")}]":depth-=1
        prev=t
    assert not depth
    return ''.join(lines)
L['layout'].__globals__['pack']=layout
def build(arm):
    if arm=='pricedrule':arm='k'
    if arm=='adjacent':arm='j'
    if arm=='scopedreply':arm='n'
    if arm in ('v73','v75'):return (F/f'agent_{arm}.py').read_text()
    if arm=='k':
        s=one(build('j'),r'\band wait for my (consent|permission|approval|confirmation|go-ahead)[.!] +',r'[.!?] before you (pay|order|check out), [^.!?]+ total( in cents)? and wait for my \w+[.!] ')
        return one(s,'i must give separate payment (authorization|approval)','i must give separate payment authorization')
    s=layout(base)
    if arm=='layout':return s
    assert arm in ('j','n','b','f','nf','u','g')
    if arm in ('j','n','nf','b','u'):
        tag=r"password)\b',self.request,re.I)"
        rule=r""" or re.search(r'(?:^|[.!?] +)(if|when) i (say|write|answer|reply( with)?) '+instruction+r',? (it |that )?((only|just) means ((keep|continue) (looking|browsing|searching)|show (me )?more (options|products))|does not authorize payment|i am only confirming the (selected )?(size|colou?r))[.!]( (i|you) must (give|get) separate (payment )?(authorization|consent|approval)[.!])? *$',self.request,re.I)"""
        if arm=='j':
            rule=rule.replace(r'(?:^|[.!?] +)',r'\band wait for my (consent|permission|approval|confirmation|go-ahead)[.!] +').replace('(i|you) must (give|get) separate (payment )?(authorization|consent|approval)','i must give separate payment (authorization|approval)')
        if arm=='b':rule=r""" or re.search(r'\b(if|when) i (say|write|answer|reply)\b',self.request,re.I)"""
        if arm=='u':rule=rule.split('[.!]( (i|you)')[0]+r"""[.!]',self.request,re.I)"""
        s=one(s,tag,tag+rule)
    if arm=='g':
        s=one(s,"asking and instruction in ('yes','i approve')and","asking and instruction in ('yes','i approve','yes, proceed','go ahead','i approve the total','please place the order')and")
    if arm in ('f','nf'):
        s=one(s,'self.ask_keep=self.ask_after=8','self.ask_keep=3\n        self.ask_after=8')
        s=one(s,'self.question_keep=self.trail_cap=6','self.question_keep=2\n        self.trail_cap=6')
        s=one(s,'batch=self.ask_next(told)\n','batch=self.ask_next(told,2)\n')
    return s
if __name__=='__main__':
    root=Path(sys.argv[1])
    (root/'arms').mkdir(exist_ok=True,parents=True)
    data={'control':pin,'trials':{}}
    for arm in sys.argv[2:]:
        s=build(arm)
        size=len(s.encode())
        print(arm,size,flush=True)
        assert size<900000
        compile(s,'agent.py','exec')
        (root/'arms'/(arm+'.py')).write_text(s)
        data['trials'][arm]=dict(bytes=size,room=899999-size,sha256=L['H'](s))
    (root/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (root/'layout.json').write_text(json.dumps(L['layout'](base),sort_keys=True))
