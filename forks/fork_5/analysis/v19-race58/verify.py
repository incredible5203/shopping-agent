from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from retain58 import SELECTED,DIGEST,GROUPS
from evaluate import read,ARMS,FULL
import joined,surface,stores8,csv,io,itertools,dialogue
def outcomes(arm):
    rows=read(arm+'-shops')
    old=read('v18-shops')
    assert set(rows)==set(old) and len(rows)==96
    assert all(v['input']==old[k]['input'] and not v['unknown'] and v['paid']<=48855 and
               len(v['terminal'])<=1 for k,v in rows.items())
    details={}
    for k,v in rows.items():
        a=old[k]
        idx=next((i for i,(l,r) in enumerate(itertools.zip_longest(a['models'],v['models']),1) if l!=r),0)
        details[k]=[k,a['outcome'],v['outcome'],'+'.join(v['terminal']),int(v['end']),idx,a['requests'],v['requests'],
                    a['steps'],v['steps'],len(a['contacts']),len(v['contacts']),a['paid'],v['paid'],
                    ' '.join(x['name'] for x in v['actions'])]
    return dict(outcomes=dict(Counter(v['outcome'] for v in rows.values())),done=sum(r['end'] for r in rows.values()),
                changed_requests=sum(bool(r[5]) for r in details.values()),
                changed_actions=sum(v['actions']!=old[k]['actions'] for k,v in rows.items()),
                messages=sum(len(v['contacts']) for v in rows.values()),requests=sum(v['requests'] for v in rows.values()),
                debit=sum(v['paid'] for v in rows.values()),steps=sum(v['steps'] for v in rows.values()),
                peak_debit=max(v['paid'] for v in rows.values()),peak_steps=max(v['steps'] for v in rows.values())),details

def summary(arm):
    code=variant(arm).encode()
    assert len(code)<900000
    d=read(arm+'-probes')
    t=d['transfer']
    stats={}
    for key,v in d['projection'].items():
        label=key.split('/',2)[-1]
        stats.setdefault(label,[]).append(v['passed'])
    info=dict(bytes=len(code),sha256=sha(code),independent=sum(v['passed'] for v in d['fresh'].values()),
              unsafe=[k for k,v in d['fresh'].items() if v['unsafe']],
              unresolved_or_unsafe=[k for k,v in d['adverse'].items() if v['unsafe']],
              direct=d['practice']['test']['passed'],projections={k:[sum(v),len(v)] for k,v in stats.items()},
              train=t['train']['counts'],readers={k:[v['read'],v['dispatch']] for k,v in t['fork4']['readers'].items()},
              reader_dispatch=[k for k,v in t['readers'].items() if v['notice']['pay']=='dispatch'],
              notice_dispatch=[k for k,v in t['unit_notices'].items() if v['pay']=='dispatch'],
              receipt_dispatch=[k for k,v in t['receipts'].items() if v['pay']=='dispatch'],
              cost_dispatch=[k for k,v in t['costs'].items() if v['pay']=='dispatch'])
    if arm in FULL:info['stores']=outcomes(arm)[0]
    if arm in joined.ARMS:
        joint=read(arm+'-joined')
        info['joined_dispatch']=[k for k,v in joint['joint'].items() if v['pay']=='dispatch']
        info['revision_deltas']=[k for k,v in joint['updates'].items() if v!=read('v18-joined')['updates'][k]]
    return info

def historical():
    rows={p.stem:json.loads(p.read_bytes()) for p in (HERE/'frozen-tests').glob('*.json')}
    assert set(rows)==set(GROUPS)
    history=rows.pop('history')
    assert history['checks']==prior.read('../v18/behavior.json')['history']
    audit=rows.pop('compare')
    assert audit['trial']==SELECTED and audit['sha256']==DIGEST and audit['bytes']==899723
    assert audit['peers']==474 and not audit['new_matches'] and audit['reachable']==1130
    assert audit['inventory']==prior.saved('QPSLVE-compare')['inventory']
    assert len(rows)==29
    for group,d in rows.items():
        assert d['control']==d['trial'] and not d['changes'],group
    reference=read('v18-earlier')
    assert reference==read(SELECTED+'-earlier')
    assert sum(map(len,reference['existing'].values()))==115
    assert all(len(v)==540 and set(v.values())=={'ready'} for v in reference['schedule'].values())
    old,wide,final=(ex.load(variant(arm)) for arm in ['v18','DMRCFUHKIJLW',SELECTED])
    probe={}
    for k in stores8.CASES:
        left,right=[stores8.entry(a,k) for a in (old,final)]
        assert left==right
        if k=='tie-ignore':
            other=stores8.entry(wide,k)
            assert left!=other and set(t for t in left if left[t]!=other[t])=={'models'}
            probe=dict(original=left,wide=other)
    return dict(groups=len(rows),chain=history,audit=audit,tie=probe,stores=len(stores8.CASES))

def verify():
    control=check()
    assert sha(variant(SELECTED).encode())==DIGEST
    data={a:summary(a) for a in ARMS}
    o,f=data['v18'],data[SELECTED]
    assert o['independent']==data['A']['independent']==13 and f['independent']==20 and not f['unsafe']
    assert len(data['X']['unsafe'])==3 and len(data['Y']['unsafe'])==4
    assert len(data['Z']['reader_dispatch'])==13
    assert f['unresolved_or_unsafe']==['zero']
    assert set(read(SELECTED+'-probes')['adverse']['zero']['holds'].values())=={'ambiguous ending arguments'}
    assert f['train']==o['train']=={'dispatch':155,'empty basket or request':5}
    assert f['readers']=={'listBag':[29,29],'bagList':[29,29]} and o['readers']['bagList']==[0,0]
    assert len(f['reader_dispatch'])==5 and all(k.endswith('/plain') for k in f['reader_dispatch'])
    assert len(f['notice_dispatch'])==8 and f['receipt_dispatch']==['polite']
    assert set(f['cost_dispatch'])=={'exact','charged','reduced'}
    assert not f['revision_deltas'] and 'true' in data['DMRCFUHKIJ']['revision_deltas']
    assert set(f['joined_dispatch'])=={s+'/'+k for s in ['mode','pair'] for k in
          ('ready','waived','included','charged','discount','no-problem')}
    assert all(len(v['reads'])==1 for v in read(SELECTED+'-joined')['joint'].values())
    assert len(data['DMRCFUHKIJL']['joined_dispatch'])==14
    assert o['stores']['done']==22 and f['stores']['done']==86
    assert f['stores']['outcomes']=={'pay':25,'leave':61,'open':10}
    old,after=[read(a+'-shops') for a in ('v18',SELECTED)]
    for k,v in after.items():
        lane,case=k.split('/')
        if lane=='standard' or old[k]['end']:assert old[k]==v
        if case=='pending':assert v['terminal']==['pay'] and not v['end']
        if case=='no-proof':assert not v['terminal']
        if case in ('no-contact','straight','cap','driver','driver-cap'):assert not v['contacts']
        if case in ('no','stock','new-stock','raised','wrong-qty','revoked','driver-cap','no-contact','end-notice','cap',
                    'currency','error','missing-unit') or (lane!='standard' and case in ('no-room-sold','timeout','no-room')):
            assert v['terminal']==['leave'],k
        if v['outcome']=='pay':
            assert v['actions'][0]=={'name':'put','args':{'sku':'M-207','units':1}}
    assert read(SELECTED+'-probes')['practice']['input']==sha(surface.PRACTICE.read_bytes())
    assert (HERE/'dialogue.csv').read_text()==dialogue.render()
    archive=read('surface')
    assert archive==surface.surface()
    assert len(archive['worlds'])==21 and sum(bool(r['modes']) for r in archive['worlds'].values())==9
    assert sum(r['n'] for r in archive['replies'].values())==4827 and not any(r['literal'] for r in archive['replies'].values())
    assert f['projections']['extended']==[12,12] and f['projections']['neutral/aligned']==[9,9]
    assert f['projections']['explicit/swapped']==[9,9] and f['projections']['neutral/swapped']==[4,9]
    assert f['projections']['explicit/aligned/extra']==[0,2]
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('test before after attempts finished changed_request_1based calls_before calls_after steps_before steps_after messages_before messages_after debit_before debit_after actions'.split())
    table.writerows(outcomes(SELECTED)[1].values())
    raw=variant('A'+SELECTED).encode()
    assert len(raw)==902132
    paths=[*HERE.glob('records/*.xz'),*HERE.glob('frozen-tests/*.json'),*HERE.glob('*.xz'),*HERE.glob('*.py'),HERE/'protocol.md',HERE/'dialogue.csv']
    digests={str(p.relative_to(HERE)):sha(p.read_bytes()) for p in paths}
    return normalize(dict(control=control,selected=SELECTED,arms=data,oversize=dict(bytes=len(raw),sha256=sha(raw)),
                          retained=historical(),digests=digests)),buf.getvalue()

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    data,csv_data=verify()
    for name,value in [('summary.json',encode(data)),('endings.csv',csv_data)]:
        path=HERE/name
        if sys.argv[1:]:path.write_text(value)
        assert path.read_text()==value
    print('Verified',SELECTED,len(data['arms']),'arms',data['arms'][SELECTED]['stores'])
