"""Recompute the selection from the numbered program and archived per-visit observations."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,hashlib
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v104-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def doc(n):return read(J/(n+'-Codex.json'))
def raw(n):
    data=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(data)==doc(n)['archive'],n
    return json.loads(lzma.decompress(data))
def validate():
    base=(A.parent/'agent_v104.py').read_bytes()
    assert sha(base)==T['pin']==doc('residual')['program']
    trial=T['variants'](base)
    meta=doc('contrast')['programs']
    assert set(trial)==set(meta)
    for k,s in trial.items():
        b=s.encode()
        compile(b,'trial.py','exec')
        assert meta[k]==dict(bytes=len(b),sha256=sha(b),room=899999-len(b))and len(b)<900000
    chosen=meta['scoped']
    assert chosen['sha256']=='622ce3f7767ae352fdfeb38d9cc1aab14afb6da4493549fd6aefc706ceb45cb7'
    contrast=doc('contrast')
    x=raw('contrast')
    for n in ('base104','scoped','guarded','joint'):
        assert set(contrast['orders'][n])=={'0','1','2'} and len(set(contrast['orders'][n].values()))==1
    assert contrast['orders']['base104']['0']==contrast['orders']['rename']['0']
    assert not any(x['changes']['rename'].values())
    interesting=('correct','n','gains','lost','new','charges','forbidden_ops','valid','missed','extra','contacts','local','steps','attempts')
    summary={k:{i:r['all'][i]for i in interesting}for k,r in contrast['stats'].items()}
    assert summary['wide']['lost']==19 and summary['joint']['new']==79
    assert summary['scoped']['gains']==222 and summary['scoped']['valid']==summary['base104']['valid']
    for n in ('buyer','contrast'):
        t=doc(n)['stats']['scoped']['all']
        assert all(not t[k]for k in ('lost','new','extra','contacts','local','exhausted','new_charge','new_edit'))
    buyer=raw('buyer')
    assert all(meta[k]==v for k,v in buyer['programs'].items())
    assert doc('buyer')['stats']['guarded']['extra/combined']['lost']==48
    for k,c in buyer['cases'].items():
        b,t=[buyer['rows'][n][k]for n in ('base104','scoped')]
        assert all(t['result'][key]==v for key,v in c['expected'].items()),k
        assert t['contacts']==b['contacts']and len(t['actions'])<=len(b['actions'])<=c['limit']
        assert t['effort']['requests']<=b['effort']['requests']
        if c['expected']['paid']:assert b['actions']==t['actions']and b['result']==t['result']
    assert len(buyer['cases'])==624
    for h in ('guarded','scoped'):
        n='screen-'+h
        trial=doc(n)
        assert trial['program']==meta[h] and not any(raw(n).values())
        prior=read(B/'physical-Codex.json')['panels']
        assert prior.keys()==trial['results'].keys()
        for k,r in trial['results'].items():
            assert r['n']==prior[k]['visits'] and r['observed']==prior[k]['observed']
        assert sum(r['n']for r in trial['results'].values())==39554
        assert doc('full-'+h)['program']==meta[h]
    assert raw('full-scoped')==raw('full-guarded')
    delta=raw('full-scoped')
    assert {k:len(v)for k,v in delta.items()if v}=={'adverse':144}
    counts=Counter()
    for k,t in delta['adverse'].items():
        counts[k.split('/')[1]]+=1
        assert t['result']['end']=='refuse' and not t['result']['writes'] and not t['result']['paid']
        assert not any(a['role']in ('cart','buy')for a in t['actions'])
    assert counts==dict(question=48,reported=48,ambiguous=48)
    results=doc('full-scoped')['stats']
    c=results['chronological']
    assert (c['n'],c['correct'],c['gains'],c['charges'],c['forbidden_ops'],c['valid'])==(10704,8208,144,864,2816,2752)
    assert results['protected']['correct']==552
    for row in results.values():
        assert not any(row.get(k,0)for k in ('lost','new','extra','contacts','local','exhausted','increased_edits','increased_charges'))
    assert doc('products')['program']==doc('sellers')['program']==chosen
    raw('products')
    assert all(v['observed']==v['control']for v in doc('products')['panels'].values())
    assert [doc('sellers')['records'][n]['n']for n in ('recheck','revised','snapshot')]==[768,240,384]
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    assert len(raw('ledger'))==16 and len(raw('residual')['failures'])==16
    assert len((J/'timing-Codex.tsv').read_text().splitlines())==2641
    assert doc('repeat')['visits']==1222
    assert doc('branches')['count']==124
    raw('branches')
    return dict(control=T['pin'],program=chosen,selected='scoped',chronological=c,interventions=summary,
        buyer=doc('buyer')['stats']['scoped']['all'],archive={n:doc(n)['archive'] for n in
        ('buyer','contrast','products','ledger','residual','repeat','branches','full-scoped','screen-scoped')})
if __name__=='__main__':
    dst=J/'verified-Codex.json'
    result=validate()
    if '--capture'in sys.argv:dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert read(dst)==result
    print(result['program'])
