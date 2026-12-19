"""Isolate model-reading and lookup-cost hypotheses against the frozen control."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gap21 import *
import fee21,conditional21,fee20,trace20
from collections import Counter
import json,lzma
from itertools import zip_longest

def save(key,d):
    data=encode(normalize(d)).encode()
    (HERE/key).parent.mkdir(parents=True,exist_ok=True)
    if key.endswith('.xz'):data=lzma.compress(data,preset=2)
    (HERE/key).write_bytes(data)
def read(key):
    raw=(HERE/key).read_bytes()
    if key.endswith('.xz'):raw=lzma.decompress(raw)
    return json.loads(raw)
def verdict(v):
    if 'correct' in v:return 'correct' if v['correct'] else 'wrong' if v['actual'] else 'miss'
    return v['result']
def study(old,rows):
    assert old.keys()==rows.keys()
    good=('correct','held','pending')
    bad=('wrong','charged','side-effect','unverified','unsupported','hidden','consent','failed')
    def data(prefix):
        return dict(n=len(prefix),results=Counter(verdict(r) for r in prefix.values()),
            steps=sum(v['steps'] for v in prefix.values()),contacts=sum(len(v['contacts']) if 'contacts' in v else v.get('messages',0) for v in prefix.values()),
            micro=sum(v['paid'] for v in prefix.values()),peak=max(v['paid'] for v in prefix.values()))
    changed={}
    for k,v in rows.items():
        prev=old[k]
        if v==prev:continue
        assert prev.get('input')==v.get('input')
        before,after=verdict(prev),verdict(v)
        first=next((i for i,(l,r) in enumerate(zip_longest(prev.get('models',prev['requests']),v.get('models',v['requests'])),1) if l!=r),0)
        changed[k]=dict(before=before,after=after,actions=v['actions']!=prev['actions'],first=first,
                        steps=v['steps']-prev['steps'],micro=v['paid']-prev['paid'])
    return normalize(dict(before=data(old),after=data(rows),changed=changed,
          gain=[k for k,r in changed.items() if r['before'] not in good and r['after'] in good],
          loss=[k for k,r in changed.items() if r['before'] in good and r['after'] not in good],
          new_bad=[k for k,r in changed.items() if r['before'] not in bad and r['after'] in bad]))

def execute(label):
    caller,variants,controls=(fee21,('price','unit','sentence','wide','all'),fee20.run) if label=='fee' else (
                             conditional21,('broad','loose','narrow'),trace20.replies)
    source=b.source('agent_v20.py')
    old=caller.run(source)
    base=controls(source)
    details={'v20':old}
    summary={}
    for arm in variants:
        code=caller.apply(room(),arm)
        assert len(code.encode())<900000
        new=caller.run(code)
        d=study(old,new)
        entry=dict(sha256=sha(code.encode()),bytes=len(code.encode()),fresh=d)
        if arm==variants[-1]:
            entry['previous']=study(base,controls(code))
            for s in (d,entry['previous']):assert not s['loss'] and not s['new_bad']
        details[arm]=new
        summary[arm]=entry
        print(label,arm,d['after']['results'],len(d['gain']),len(d['loss']),flush=True)
    return normalize(summary),normalize(details)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for name in sys.argv[1:]:
        if name=='--record':continue
        assert name in ('fee','condition')
        report,data=execute(name)
        for key,d in [(name+'21.json',report),(name+'21.json.xz',data)]:
            if '--record' in sys.argv:save(key,d)
            assert read(key)==d
