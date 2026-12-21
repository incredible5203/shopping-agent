"""Reconstruct all 6,156 earlier dialogues from their complete original rows and verify every delta."""
from pathlib import Path
from functools import lru_cache
import sys,runpy,json
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v82-plan/verify-Codex.py'))
G=runpy.run_path(str(A/'v73-plan/inventory-Codex.py'))
def changed(old,new):
    states=[s[:]for s in old['states']]
    assert states[0][2]=='hold'
    cap=states[0][3]
    assert cap[0]>0 and cap[1]is False
    for s in states:
        if s[1]==1:
            assert s[2:4]==['',None]
            s[2:4]=['hold',cap]
    assert new==dict(old,states=states)and old!=new
def check(q=None):
    f='histories-Codex.json.xz'
    if q is None:data=V['unpack'](J/f)
    else:
        data=V['read'](q/'retained-priced/histories.json')
        (q/f).write_bytes(V['pack'](data))
    frozen=V['unpack'](A/'v83-plan'/f)
    raw=G['dialogs']()
    assert len(raw)==28 and data.keys()==frozen.keys()==raw.keys()
    first,latest={},{}
    records=[]
    total=correct=0
    for n,rows in raw.items():
        assert set(data[n])=={'priced'}
        prior=frozen[n]['mqwax']
        now=data[n]['priced']
        old=rows|prior['changes']
        new=rows|now['changes']
        assert old.keys()==new.keys()==rows.keys()
        assert G['M']['compare'](rows,old)==prior and G['M']['compare'](rows,new)==now
        first[n]=dict(bpqcsr=prior)
        latest[n]=dict(bpqcsr=now)
        total+=len(rows)
        correct+=now['correct']
        assert prior['correct']==now['correct']
        for k,r in old.items():
            if r==new[k]:continue
            assert k.split('/')[0]in ('now','ownthenyes','personal','first')
            changed(r,new[k])
            records.append(n+'/'+k)
    assert (total,correct,len(records))==(6156,5880,56)
    before=V['digest'](first)
    assert before==V['read'](A/'v84-build/validation-Codex.json')['retained']['normalized_results']['histories']
    result=dict(original=before,normalized=V['digest'](latest),cases=total,correct=correct,public_changes=0,held=sorted(records))
    if q is None:assert result==V['read'](J/'histories-Codex.json')
    return result
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])if len(sys.argv)>1 else None),indent=1,sort_keys=True))
