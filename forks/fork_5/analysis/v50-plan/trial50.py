"""Evaluate scoped corrections, polite suffixes and opening a second turn on frozen v49."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R9=HERE.parent/'v49'
YY=R9.parent/'v49-plan'
F=R9.parents[1]
sys.path.insert(0,str(R9))
import build49 as rel
from build49 import sha
BASE=rel.source('agent_v49.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v49.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
sys.path[:0]=[str(YY),str(R9.parent/'v38-plan'),str(R9.parent/'v46-plan')]
ARMS='B E F EF U T EFUT S EFS EFUTS'.split()
FINAL='EF'
@lru_cache(None)
def trial(a):
    assert a in ARMS
    s=BASE
    if 'E' in a:
        t='separate=(paired or clash) and len(self.items)==1'
        s=sub(s,t,'separate=(paired or clash or not any(heard.values())) and len(self.items)==1')
    if 'F' in a:
        t='(rev:=re.fullmatch(part+'
        s=sub(s,t,'(rev:=re.fullmatch(r"not "+part+r"[.] (?:my|the) "+re.escape(field)+r" must be "+part+r"[.!]?",words,re.I) or re.fullmatch(part+')
    if 'U' in a or 'T' in a:
        t='          words=batch[0][2].strip()'
        modes=[]
        if 'U' in a:modes.append(r'(?:(?:actually,? )use '+ '"+part+"'+r' instead[.!]?)')
        if 'T' in a:modes.append(r'(i need "+part+r" for (?:the|my) "+re.escape(field)+r")[.] no rush[.!]?')
        # Make an explicit one-topic sentence for the existing anchored parser.
        if len(modes)==2:
            result="'I need '+u[1]+' for the '+field if u[1] else u[2]"
        elif 'U' in a:result="'I need '+u[1]+' for the '+field"
        else:result="u[1]"
        t='          hit=re.fullmatch(r"(?:i (?:need|require|must have) "+part+'
        s=sub(s,t,'          if not paired and not item.told and not getattr(self,"closed_questions",False) and not getattr(self,"held_topic",False) and (u:=re.fullmatch(r"'+'|'.join(modes)+'",words,re.I)):words='+result+'\n'+t)
    if 'S' in a:
        t='(?:ask me a single|one) question per (?:turn|message)'
        more=r'|(?:ask|take)(?: me)? (?:one|just one) (?:thing|question|topic) at a time|(?:do|take) (?:these|those|them) one at a time|go one question at a time'
        s=sub(s,t,t+more)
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
