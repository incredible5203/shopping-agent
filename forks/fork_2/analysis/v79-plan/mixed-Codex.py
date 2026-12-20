"""Reconcile the observed callers and the mixed-task experiments with the full reference records."""
from pathlib import Path
import runpy,lzma,json
J=Path(__file__).parent
arms='read-test broad narrow paired single last joined jointlast'.split()
def verify(v,q=None):
    prev=v['V']['prior']['pack']
    ref=prev['v75']|prev['k']
    name='mixed-Codex.json.xz'
    if q is None:
        data=json.loads(lzma.decompress((J/name).read_bytes()))
    else:
        data={n:v['read'](q/f'{n}.json')for n in [*arms,'repeats','disclosures']}
        (q/name).write_bytes(lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4))
    trace=data['repeats']
    cases=trace['pairs']
    assert trace['summary']==runpy.run_path(str(J/'repeats-Codex.py'))['summarize'](cases,ref)
    latest=[r for group in cases.values()for r in group.values()if r['tool']=='ListMyItems']
    assert len(latest)==170
    assert all(r['quote']['quote_lines']==[13750,False]and r['quote']['roles'][1:]==[['amount'],True,True]for r in latest)
    assert sum(r['quote']['roles'][0]=='amount'for r in latest)==145
    qty=runpy.run_path(str(J/'quantity-Codex.py'))
    results={}
    for arm in arms:
        entry=data[arm]
        assert all(v!=ref[k]for k,v in entry['delta'].items())
        records=ref|entry['delta']
        if arm=='read-test':m=qty['A']['measure'](ref,records)
        else:m=qty['measure'](ref,records,arm)
        assert m==entry['summary']
        results[arm]=m
    assert data['narrow']['delta']==data['broad']['delta']==data['paired']['delta']
    answers=data['disclosures']
    errors={k for k,r in data['paired']['delta'].items()if not r['grade']and r['final']['decision']=='order'}
    assert len(errors)==6 and set(answers)==errors|{'R59-03-tight-messages/good_choose'}
    for k,d in answers.items():
        assert d['required']=='ips lcd'
        if k in errors:
            assert d['observed'] in ('amoled','oled') and not any(d['needs'])
            assert d['words'][0].startswith('One question at a time')
        else:assert d['observed']==d['required']and d['needs']==[['screen type: ips lcd']]
    return dict(records=v['digest'](data),traces=trace['summary'],experiments=results,disclosures=answers)
