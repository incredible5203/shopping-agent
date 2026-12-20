"""Reconcile the new product, dialogue, alias and state probes with all 138 original decisions."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).parent
N=J.parent/'v79-plan'
B=runpy.run_path(str(J/'basket-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def diff(ref,data):
    assert ref.keys()==data.keys()
    return {k:v for k,v in data.items()if v!=ref[k]}
def disclosures(q):
    ref=read(q/'basket-v79.json')
    changes=diff(ref,read(q/'basket-paired.json'))
    (q/'paired.json').write_text(json.dumps(dict(delta=changes)))
    return runpy.run_path(str(N/'disclosures-Codex.py'))['run'](q)
def verify(v,q=None):
    prev=v['V']['V']['prior']['pack']
    ref=prev['v75']|prev['k']
    name='mixed-Codex.json.xz'
    if q is None:
        data=json.loads(lzma.decompress((J/name).read_bytes()))
    else:
        assert read(q/'basket-v79.json')==ref==B['index'](read(q/'pack-ftnvp.json'))
        data={k:read(q/f'{k}.json')for k in ('repeats','schema','disclosures','facts')}
        for arm in B['arms']:
            assert (q/f'arms/{arm}.py').read_text()==B['source'](arm)
            data[arm]=diff(ref,read(q/f'basket-{arm}.json'))
        (q/name).write_bytes(lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4))
    trace=data['repeats']
    cases=trace['pairs']
    assert set(cases)=={k for k,r in ref.items()if any(a==b for a,b in zip(r['acts'],r['acts'][1:]))}
    assert trace['summary']==runpy.run_path(str(N/'repeats-Codex.py'))['summarize'](cases,ref)
    latest=[r for group in cases.values()for r in group.values()if r['tool']=='ListMyItems']
    assert len(latest)==170
    assert all(r['quote']['quote_lines']==[13388,False]and r['quote']['roles'][1:]==[['amount'],True,True]for r in latest)
    assert sum(r['quote']['roles'][0]=='amount'for r in latest)==145
    results={}
    for arm in B['arms']:
        changes=data[arm]
        assert all(v!=ref[k]for k,v in changes.items())
        d=B['measure'](ref,ref|changes,arm)
        d['bytes']=len(B['source'](arm).encode())
        results[arm]=d
    assert data['parse']==data['paired']
    # Normalizing the second quantity alias changes the resource trace on one visit.
    for left,right in [('parse','reconcile'),('together','guarded')]:
        x,y=ref|data[left],ref|data[right]
        k='R59-06-redirected-value/good_store_words'
        assert set(diff(x,y))=={k}
        assert x[k]['cost']==0.0365 and x[k]['model_calls']==18
        assert y[k]==dict(x[k],cost=0.0387,model_calls=19)
    assert len(results['paired']['new_wrong'])==6
    g=results['guarded']
    assert len(g['gains'])==22 and not g['losses'] and not g['new_wrong']
    assert len(g['increased']['cost'])==6 and len(g['increased']['model_calls'])==3
    answers=data['disclosures']
    errors=set(results['paired']['new_wrong'])
    assert set(answers)==errors|{'R59-03-tight-messages/good_choose'}
    for k,d in answers.items():
        assert d['required']=='ips lcd'
        if k in errors:
            assert d['observed'] in ('amoled','oled') and not any(d['needs'])
            assert d['words'][0].startswith('One question at a time')
        else:assert d['observed']==d['required']and d['needs']==[['screen type: ips lcd']]
    accept={arm:sorted(k for k,t in d.items()if t)for arm,d in data['schema'].items()}
    assert not accept['v79'] and not accept['ftnvp'] and accept['reconcile']==['read/agrees','read/single']
    assert len(accept['parse'])==7
    f=runpy.run_path(str(J/'facts-Codex.py'))
    assert data['facts'].keys()==f['cases'].keys()
    for k,(events,expected)in f['cases'].items():
        e=data['facts'][k]
        assert f['model'](events)==expected and e['expected']==list(map(list,expected))
        assert e['correct']==(e['states'][-1]['requirements']==e['expected'])
        assert len(events)==len(e['states'])
    assert sum(v['correct']for v in data['facts'].values())==4
    diag=runpy.run_path(str(N/'diagnostics-Codex.py'))
    baseline=diag['check'](v['V'])
    if q:assert baseline==diag['report'](read(q/'pack-ftnvp.json'),read(q/'stress-ftnvp.json'))
    assert baseline==read(N/'diagnostics-Codex.json')
    return dict(records=v['digest'](data),traces=trace['summary'],experiments=results,disclosures=answers,
                facts=data['facts'],schema=accept,diagnostics=v['digest'](baseline))
if __name__=='__main__':
    print(json.dumps(disclosures(Path(sys.argv[1]).parent),sort_keys=True))
