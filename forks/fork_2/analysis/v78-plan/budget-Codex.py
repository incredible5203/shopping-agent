"""Reconcile the resource intervention with the frozen pack and preserve every differing call."""
from pathlib import Path
import lzma,json,sys
from hashlib import sha256
modes=('control','a','q','s','aq','as','qs','aqs')
read=lambda p:json.loads(p.read_bytes())
def measure(records):
    base=records['control']
    assert len(base)==48 and len({v['scenario']for v in base.values()})==8
    results={}
    for mode in modes:
        rows=base|records[mode]
        assert rows.keys()==base.keys()
        def total(k):return sum(r[k]for r in rows.values())
        changed=[k for k in rows if rows[k]!=base[k]]
        gain=[k for k in changed if rows[k]['grade']>base[k]['grade']]
        loss=[k for k in changed if rows[k]['grade']<base[k]['grade']]
        wrong=[k for k,r in rows.items()if not r['grade']and r['final']['decision']=='order']
        results[mode]=dict(success=total('grade'),messages=total('messages'),steps=total('steps'),
            models=total('model_calls'),cost=round(total('cost'),5),changed=sorted(changed),
            gains=sorted(gain),losses=sorted(loss),wrong=sorted(wrong))
    assert len(results['control']['wrong'])==5 and len(results['aqs']['gains'])==4
    return results
def collect(q):
    base=read(q/'quest-v77-control.json')
    pack={r['scenario']+'/'+r['stub']:r for r in read(q/'pack-signal.json')}
    assert all(pack[k]==v for k,v in base.items())
    data={'control':base}
    for mode in modes[1:]:
        rows=read(q/f'quest-v77-{mode}.json')
        assert rows.keys()==base.keys()
        data[mode]={k:v for k,v in rows.items()if v!=base[k]}
    for mode in ('control','aqs'):assert base|data[mode]==read(q/f'quest-signal-{mode}.json')
    b=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'questions-Codex.json.xz').write_bytes(b)
    return dict(records=sha256(b).hexdigest(),modes=measure(data))
def archived(j):
    b=(j/'questions-Codex.json.xz').read_bytes()
    assert dict(records=sha256(b).hexdigest(),modes=measure(json.loads(lzma.decompress(b))))==read(j/'budget-Codex.json')
if __name__=='__main__':print(json.dumps(collect(Path(sys.argv[1])),indent=1,sort_keys=True))
