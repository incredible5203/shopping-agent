"""Ablate question repair, later authorization and within-message correction on v48."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
RR=HERE.parent/'v48'
Y=RR.parent/'v48-plan'
F=RR.parents[1]
sys.path.insert(0,str(RR))
import build48 as rel
from build48 import sha
BASE=rel.source('agent_v48.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v48.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
sys.path[:0]=[str(Y),str(RR.parent/'v38-plan'),str(RR.parent/'v46-plan')]
ARMS='B A C AC S R SR ACS ACR ACSR Z W'.split()
FINAL='ACR'
@lru_cache(None)
def trial(a):
    assert a in ARMS
    s=BASE
    if 'A' in a:
        t='|ask me before you charge me)[.!]?'
        s=sub(s,t,r'|ask me before you charge me|(?:never|do not|don[’\x27]t) charge (?:me|my card) without my (?:approval|permission)|i must approve (?:this|the) (?:purchase|order) before you pay)[.!]?')
    if 'C' in a:
        s=sub(s,'(?:(?:i want to )?(?:cancel|call off) (?:this|the|my) (?:order|purchase)|forget','(?:(?:i (?:want|would like) to )?(?:cancel|call off) (?:this|the|my) (?:order|purchase)(?: now)?|forget')
    if 'S' in a or 'W' in a:
        t='(?:ask me a single|one) question per (?:turn|message)'
        more=r'|(?:ask|take)(?: me)? (?:one|just one) (?:thing|question|topic) at a time|(?:do|take) (?:these|those|them) one at a time|go one question at a time'
        if 'W' in a:more=r'|.*(?:one|separately).*'
        s=sub(s,t,t+more)
    if 'R' in a:
        t='          if hit:\n              v=next(x for x in hit.groups() if x)'
        s=sub(s,t,r'''          if (not hit and not paired and (rev:=re.fullmatch(part+r"\? (?:actually,? |no, )(?:make that|use) "+part+r"[.!]?",words,re.I))
           and rev[1] in values and rev[1].lower()!=rev[2].lower() and not item.told and separate
           and not getattr(self,'closed_questions',False) and not getattr(self,'held_topic',False)):
              hit=re.fullmatch(part,rev[2])
'''+t)
    if 'Z' in a:
        t="            phrase=' '.join(said.split())"
        s=sub(s,t,t+r"""
            if re.search(r'\b(?:cancel|call off)\b',phrase,re.I):phrase='Cancel my order.'
            if re.search(r'\b(?:without|before)\b.*\b(?:permission|approval|pay)\b',phrase,re.I):phrase='Ask me before paying.'""")
    return s
def check():
    results={}
    for arm in ARMS:
        s=trial(arm)
        compile(s,'<agent>','exec',dont_inherit=True)
        results[arm]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        assert results[arm]['bytes']+89<900000,(arm,results[arm])
    return results
def setup(directory):
    turns,reader,store=old.setup(directory)
    store.trial=trial
    return turns,reader,store

def read(name):return json.loads((HERE/name).read_bytes())
def rows(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def packed(name):return json.loads(lzma.decompress((HERE/name).read_bytes()))
def write(name,d):
    f=HERE/name
    if name.endswith('.xz'):f.write_bytes(lzma.compress(json.dumps(d,sort_keys=True).encode()))
    elif name.endswith('.json'):f.write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    else:f.write_text(d)
def table(rs):
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rs)
    return f.getvalue()
if __name__=='__main__':
    d=check()
    print(d)
    if '--record' in sys.argv:write('sizes.json',d)
    assert read('sizes.json')==d
