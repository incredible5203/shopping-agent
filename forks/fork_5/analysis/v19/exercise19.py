"""Replay each store on the actual artifact with scripted, offline model replies."""
import argparse
import json
import lzma
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import build19 as b
from build19 import HERE, SHA, SIZE, retained, trial, ex, predecessor, reference, source
from trial import sha, encode, normalize, Counter
sys.path[:0] = [str(HERE),str(trial.HERE)]
import evaluate as lab, joined, shops, stores8, hold19

ARM = retained.SELECTED
DIRECT = ('probes','shops','earlier','joined')
GROUPS = (*retained.GROUPS,*DIRECT,'oldstores','prices','traces','reasons')

def replay(key,code):
    if key in retained.GROUPS:
        # Retain the old fixtures and their oracles. Only the candidate and the
        # location of v18's mutable files move to the release and the Git pin.
        with patch.object(retained,'variant',lambda _:code),patch.object(retained,'DIGEST',SHA),\
             patch.object(trial.prior,'pin',predecessor):
            return retained.execute(key)
    if key=='joined':
        with patch.object(joined,'variant',lambda _:code):
            return joined.run(ARM)
    if key=='prices':
        return {name:hold19.run(text) for name,text in
                [('v18',trial.SOURCE.decode()),('proposal',trial.variant(ARM)),('release',code)]}
    if key=='reasons':return hold19.reasons(trial.variant(ARM),code)
    if key=='traces':
        import trace19
        return trace19.run(code)
    a = ex.load(code)
    if key=='probes':return lab.probes(a)
    if key=='shops':return shops.entry(a)
    if key=='earlier':return lab.extra(ARM,a)
    assert key=='oldstores'
    old = ex.load(trial.SOURCE.decode())
    result = {}
    for case in stores8.CASES:
        left,right = [stores8.entry(model,case) for model in (old,a)]
        assert left==right,case
        result[case] = sha(encode(normalize(right)).encode())
    return result

def saved(key):
    return json.loads(lzma.decompress((HERE/'results'/(key+'.json.xz')).read_bytes()))

def check(key,data):
    if key in retained.GROUPS:
        expected = reference(key)
        if key=='history':
            import history19
            assert history19.snapshot(trial.variant(ARM))==expected
            expected = history19.snapshot(source('agent.py'))
        if key=='compare':
            expected.update(bytes=SIZE,sha256=SHA,changed=sorted(expected['changed']+['CartCheck.note_offer_change']))
    elif key in DIRECT:
        expected = lab.read(ARM+'-'+key)
    elif key=='oldstores':
        assert len(data)==57 and set(data)==set(stores8.CASES)
        return
    elif key=='reasons':
        assert len(data)==6 and all(v['first']==7 for v in data.values())
        return
    elif key=='prices':
        for name,rows in data.items():
            assert len(rows)==78
            attempts = sorted(k for k,v in rows.items() if v.get('over_budget_attempt'))
            assert attempts==dict(v18=['legacy/hard'],proposal=['decide/hard','legacy/hard','pair/hard'],release=[])[name]
        assert hold19.check(data['release'])==dict(pay=18,leave=50,open=10)
        return
    else:
        assert key=='traces' and data
        assert set().union(*(set(row['events']) for row in data.values()))==set(b.delta()['changed'])
        return
    assert data==expected,(key,list(retained.differences(expected,data))[:5])

def execute(target,keys,record):
    code = source(target)
    for key in keys:
        assert key in GROUPS
        data = normalize(replay(key,code))
        check(key,data)
        if record:
            assert target=='dist/agent.py'
            dest = HERE/'results'/(key+'.json.xz')
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(lzma.compress(encode(data).encode(),preset=3))
        assert saved(key)==data and source(target)==code,key
        print('Reproduced',key,flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==b.ROOT
    parser = argparse.ArgumentParser()
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--source',choices=b.SOURCES,default='dist/agent.py')
    parser.add_argument('groups',nargs='*')
    args = parser.parse_args()
    execute(args.source,args.groups or GROUPS,args.record)
