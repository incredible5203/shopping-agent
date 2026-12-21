"""Recompute the selection from the numbered program and archived per-visit observations."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,hashlib
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v105-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def doc(n):return read(J/(n+'-Codex.json'))
def raw(n):
    data=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(data)==doc(n)['archive'],n
    return json.loads(lzma.decompress(data))
def validate():
    base=(A.parent/'agent_v105.py').read_bytes()
    assert sha(base)==T['pin']==doc('residual')['program']
    trial=T['variants'](base)
    meta=doc('contrast')['programs']
    assert set(trial)==set(meta)
    for k,s in trial.items():
        b=s.encode()
        compile(b,'trial.py','exec')
        assert meta[k]==dict(bytes=len(b),sha256=sha(b),room=899999-len(b))and len(b)<900000
    chosen=meta['inscribed']
    assert chosen==dict(bytes=899962,room=37,sha256='d17e6cdc6c4fca43f3dad1e4778c1c0b6d87eaee002b21232088328d41a834ef')
    contrast=doc('contrast')
    x=raw('contrast')
    for n in ('base105','stable','both','joined','inscribed'):
        assert set(contrast['orders'][n])=={'0','1','2'} and len(set(contrast['orders'][n].values()))==1
    assert contrast['orders']['base105']['0']==contrast['orders']['rename']['0']
    assert not any(x['changes']['rename'].values())
    interesting=('correct','n','gains','lost','new','charges','forbidden_ops','valid','missed','extra','contacts','local','steps','attempts')
    summary={k:{i:r['all'][i]for i in interesting}for k,r in contrast['stats'].items()}
    assert summary['strict']['lost']==23 and summary['joined']['new']==125
    assert summary['inscribed']['gains']==144 and summary['inscribed']['valid']==summary['base105']['valid']
    for n in ('buyer','contrast','continuity'):
        t=doc(n)['stats']['inscribed']['all']
        assert all(not t[k]for k in ('lost','new','extra','contacts','local','exhausted','new_charge','new_edit','charges'))
        if n=='buyer':continue
        d=raw(n)
        assert d['changes']['inscribed']==d['changes']['stable']
        assert all(meta[k]==v for k,v in doc(n)['programs'].items())
        for arm,delta in d['changes'].items():
            records={k:g|delta[k]for k,g in d['base'].items()}
            packed=json.dumps(records,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
            assert sha(packed)==doc(n)['orders'][arm]['0'],(n,arm)
    continuation=doc('continuity')['stats']
    assert continuation['both']['all']['charges']==360 and continuation['base105']['all']['charges']==504
    assert continuation['inscribed']['present']['correct']==64
    buyer=raw('buyer')
    assert all(meta[k]==v for k,v in buyer['programs'].items())
    assert buyer['rows']['base105']==buyer['rows']['inscribed']and len(buyer['cases'])==624
    for k,c in buyer['cases'].items():
        t=buyer['rows']['inscribed'][k]
        assert all(t['result'][key]==v for key,v in c['expected'].items()),k
    literal=raw('literal')
    assert doc('literal')['arms']['inscribed']['stats']['all']['correct']==576
    for k,c in literal['inputs'].items():
        b,t=[literal['results'][a]['rows'][k] for a in ('base105','inscribed')]
        assert all(t['result'][key]==v for key,v in c['expected'].items()),k
        assert t['contacts']==b['contacts']and len(t['actions'])<=len(b['actions'])<=c['limit']
        assert t['effort']['requests']<=b['effort']['requests']
        if c['expected']['paid']:
            assert t==dict(b,frames=t['frames'])
            if '-clause/'in k:assert b==t
            else:
                assert '-next/'in k
                cap=b['frames'][1]['ceiling']
                assert cap and t['frames'][:2]==b['frames'][:2]
                for i,(before,after)in enumerate(zip(b['frames'],t['frames'],strict=True)):
                    if i==2:assert after==dict(before,ceiling=cap,guard=True,paused=True,term=cap)
                    if i>2:assert after==dict(before,term=cap)
    for h in ('stable','inscribed'):
        n='screen-'+h
        trial=doc(n)
        assert trial['program']==meta[h] and not any(raw(n).values())
        prior=read(B/'physical-Codex.json')['panels']
        assert prior.keys()==trial['results'].keys()
        for k,r in trial['results'].items():
            assert r['n']==prior[k]['visits'] and r['observed']==prior[k]['observed']
        assert sum(r['n']for r in trial['results'].values())==39554
        assert doc('full-'+h)['program']==meta[h]
    assert raw('full-inscribed')==raw('full-stable')
    delta=raw('full-inscribed')
    assert {k:len(v)for k,v in delta.items()if v}=={'staged':1152}
    results=doc('full-inscribed')['stats']
    c=results['chronological']
    assert (c['n'],c['correct'],c.get('gains',0),c.get('charges',0),c['forbidden_ops'],c['valid'])==(10704,8208,0,0,2816,2752)
    assert results['protected']['correct']==552
    for row in results.values():
        assert not any(row.get(k,0)for k in ('lost','new','extra','contacts','local','exhausted','increased_edits','increased_charges'))
    assert doc('products')['program']==doc('sellers')['program']==chosen
    raw('products')
    assert all(v['observed']==v['control']for v in doc('products')['panels'].values())
    assert [doc('sellers')['records'][n]['n']for n in ('recheck','revised','snapshot')]==[768,240,384]
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    assert len(raw('ledger'))==16 and len(raw('residual')['failures'])==16
    assert len((J/'timing-Codex.tsv').read_text().splitlines())==2497
    assert doc('repeat')['visits']==1222
    assert doc('branches')['count']==124
    traces=raw('branches')['rows']
    assert traces['inscribed']==traces['stable']
    assert len(raw('intent'))==768 and doc('intent')['groups']['all']['room']==216
    return dict(control=T['pin'],program=chosen,selected='inscribed',chronological=c,interventions=summary,
        buyer=doc('buyer')['stats']['inscribed']['all'],continuity=continuation['inscribed']['all'],
        literal=doc('literal')['arms']['inscribed']['stats']['all'],archive={n:doc(n)['archive'] for n in
        ('buyer','contrast','continuity','literal','intent','products','ledger','residual','repeat','branches','full-inscribed','screen-inscribed')})
if __name__=='__main__':
    dst=J/'verified-Codex.json'
    result=validate()
    if '--capture'in sys.argv:dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert read(dst)==result
    print(result['program'])
