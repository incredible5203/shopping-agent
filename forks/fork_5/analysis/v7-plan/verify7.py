"""Verify the frozen v6 review and re-run controlled inputs without paid calls."""
from pathlib import Path
import argparse, csv, io, json, lzma, sys, subprocess
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,h,d,prior
import panel7 as f, stores7 as z, trial7 as t, boundaries7 as b, exposure7 as e

ARMS=[k or 'v6' for k in t.ARMS]
NUMBERS='cost limit hints asked consent messages steps calls paid reads'.split()

def decoded(raw):
    return list(csv.DictReader(io.StringIO(raw)))

def packed(records):
    return lzma.compress(records.encode(),preset=5)

def load(name):
    return lzma.decompress((o.HERE/name).read_bytes()).decode()

def diff(left,right):
    if left==right:return ''
    return next((i for i,(l,r) in enumerate(zip(left,right),1) if l!=r),min(len(left),len(right))+1)

def panel(rows):
    by_arm={name:[] for name in ARMS}
    auxiliary={}
    for r in rows:
        for k in NUMBERS:r[k]=int(r[k])
        assert r['paid']==1000*r['calls']<=48855 and r['messages']<=3 and r['steps']<=55
        assert r['steps']==len(r['actions'].split()) and r['reads']<=1
        assert r['result'] in ('correct_order','correct_decline','false_decline')
        assert (r['finish']=='order')==(r['result']=='correct_order')
        if r['finish']=='order':
            assert r['cost']<=r['limit'] and r['edits'] and r['calls']==2*r['consent']
        if r['driver']=='follow':by_arm[r['arm']].append(r)
        else:auxiliary.setdefault((r['arm'],r['driver']),[]).append(r)
    assert len(rows)==len(ARMS)*1079+4*539
    summary={}
    control=by_arm['v6']
    assert len({(r['task'],r['proposal']) for r in control})==1079
    cases={c['task']:c for c in p.panel.schedule()}
    assert len(cases)==540
    for name,g in by_arm.items():
        assert len(g)==1079
        for r,base in zip(g,control,strict=True):
            assert all(r[k]==base[k] for k in ('task','mode','wording','proposal','original','limit'))
            assert base['finish']=='decline' and base['before']=='unconfirmed cart'
            if base['result']=='correct_decline':assert r['result']=='correct_decline'
            if r['proposal']=='eligible':
                assert not r['hints'] and r['cart']==base['cart']
            c=cases[r['task']]
            cart=json.loads(r['cart'])
            assert h.evaluate(c,r['finish'],cart,bool(r['asked']),bool(r['consent']),False)==r['result']
            if r['finish']=='order':
                assert len(cart)==len(c['lines']) and r['consent']==int(c['approval'])
                assert r['asked']==int(c['hidden'] is not None)
                assert r['cost']==sum(min(x['price'] for x in c['products'] if h.matches(x,l))*l['qty'] for l in c['lines'])
                if name==t.FINAL:assert r['reads']==1
            if r['hints'] and name==t.FINAL:
                assert r['hints']==1 and r['suggested'] in r['edits'].split() and r['result']=='correct_order'
        summary[name]={k:f.group([r for r in g if k in ('all',r['proposal'],r['mode'],r['wording'])])
                       for k in ('all','eligible','conflict','plain','observed','ask','basket_ask','basket','approve','specified','decline')}
    for (name,driver),rr in auxiliary.items():
        assert len(rr)==539 and all(r['finish']=='decline' and r['original']==r['edits'] for r in rr)
        summary[name][driver]=f.group(rr)
    bad=0
    for r in by_arm['WL']:
        if r['suggested']:
            c=cases[r['task']]
            option=next(item for item in c['products'] if item['id']==r['suggested'])
            bad+=not any(h.matches(option,line) for line in c['lines'])
    assert bad==110
    final=summary[t.FINAL]
    assert final['eligible']['verdicts']==dict(correct_order=450,correct_decline=90)
    assert final['conflict']['verdicts']==dict(correct_order=399,correct_decline=90,false_decline=50)
    assert final['limited']['hints']==0 and final['ignore']['hints']==399
    assert summary['WH']['all']['verdicts']['correct_order']==611
    assert summary['WJ']['all']['verdicts']['correct_order']==688
    assert summary['WV']['all']['verdicts']==summary['W']['all']['verdicts']
    effects=[]
    for i,r in enumerate(by_arm[t.FINAL]):
        before=control[i]
        change={k:r[k]-before[k] for k in ('messages','steps','calls','paid')}
        good=lambda x:x['result'].startswith('correct_')
        for other in ('W','WH','WJ','WHJR'):
            assert not good(by_arm[other][i]) or good(r)
        effects.append(dict(task=r['task'],proposal=r['proposal'],mode=r['mode'],wording=r['wording'],
             v6=before['result'],W=by_arm['W'][i]['result'],WH=by_arm['WH'][i]['result'],
             WJ=by_arm['WJ'][i]['result'],selected=r['result'],gain=int(good(r) and not good(before)),
             loss=int(good(before) and not good(r)),original=r['original'],suggested=r['suggested'],
             applied=r['edits'],amount=r['cost'],budget=r['limit'],**change))
    return summary,effects

def stores(raw):
    assert set(raw)==set(ARMS)
    base=raw['v6']
    assert set(base)==set(z.CASES)
    table=[]
    summary={}
    for arm in ARMS:
        group=raw[arm]
        assert set(group)==set(base)
        for k in z.CASES:
            ref,r=base[k],group[k]
            assert r['input']==ref['input'] and r['requests']==len(r['models'])
            assert r['steps']==len(r['actions'])<=8 and len(r['terminal'])==1 and len(r['contacts'])<=1
            assert r['paid']+r['unknown']<=48855 and r['end']==(r['outcome']!='open')
            seq=[a['name'] for a in r['actions']]
            assert seq.count('view_cart')<=1
            if arm==t.FINAL:
                expect={'reserved','alternate-offer','same','expired','echo','pick','pick-echo','pick-missing',
                        'pick-broad','snapshot-clean','uncertain','echo-unclear'}
                assert (r['terminal']==['pay'])==(k in expect),(k,r['terminal'])
                assert (r['outcome']=='open')==(k in ('uncertain','echo-unclear'))
                if k in expect:
                    assert r['cart']=={'NB-52':2} and r['contacts']==['Do you approve this order at 16 GBP?']
                    assert seq[-1]=='submit_order'
                    if k not in ('reserved','alternate-offer'):assert seq[-3:-1]==['consult','current']
                    if k in ('echo','pick-echo','echo-unclear'):assert seq[1]=='view_cart'
                if k.startswith('snapshot-') and k!='snapshot-clean':assert not r['contacts']
                if k.startswith('echo-') and k not in ('echo-denied','echo-short','echo-gloss','echo-unclear','echo-late'):
                    assert not r['contacts'],(k,r)
                if ref['outcome']=='pay':assert r['outcome']=='pay'
            table.append(dict(arm=arm,case=k,baseline=ref['outcome'],outcome=r['outcome'],terminal=r['terminal'][0],
                first_changed_request=diff(ref['models'],r['models']),first_changed_action=diff(ref['actions'],r['actions']),
                steps=r['steps'],contacts=len(r['contacts']),calls=r['requests'],paid=r['paid'],uncertain=r['unknown'],
                sequence=' '.join(seq),cart=json.dumps(r['cart'],sort_keys=True)))
        summary[arm]=dict(n=len(group),outcomes=dict(Counter(r['outcome'] for r in group.values())),
            contacts=sum(len(r['contacts']) for r in group.values()),peak=max(r['paid'] for r in group.values()),
            **{k:sum(r[k] for r in group.values()) for k in ('steps','paid','requests','unknown')})
    assert raw['WL']['pick-broad']['cart']=={'NB-11':2}
    for k in ('category','title','gloss'):assert raw['B'][k]['outcome']=='pay'
    assert raw['UR']['echo-wrong']['cart']=={'NB-52':1} and raw['UR']['echo-wrong']['outcome']=='pay'
    for k in ('echo-late','echo-time','pick-late'):assert raw['WHRZ'][k]['outcome']=='pay'
    for k in ('snapshot-stale','snapshot-pending','snapshot-line','snapshot-incomplete'):
        assert raw['R'][k]['outcome']=='pay' and raw['GR'][k]['outcome']=='leave'
    return summary,table

def status(rows):
    for arm,group in rows.items():
        assert set(group)==set(b.CASES)
        for key,r in group.items():
            path,kind=key.split('/')
            if path!='echo':
                assert (r['terminal']=='order')==('G' not in arm or kind in b.GOOD)
            if path=='echo' and arm==t.FINAL:
                assert (r['terminal']=='order')==(kind in ('low','known','again'))
                assert ('trolley_contents' in r['calls'])==(kind in ('again','error','known','low','partial','read-again','wrong-count'))
            assert not r['messages'] and not r['paid']
    return {k:dict(n=len(v),orders=sum(r['terminal']=='order' for r in v.values())) for k,v in rows.items()}

def evidence(rows,entry):
    summary,changes=panel(rows)
    stores_summary,table=stores(entry)
    boundaries=status(o.read('boundaries.json'))
    result=dict(control=o.pin(),trial=t.FINAL,arms={arm:o.sha(t.trial('' if arm=='v6' else arm).encode()) for arm in ARMS},
                panel=summary,stores=stores_summary,boundaries=boundaries)
    return {'summary.json':o.encode(result),'effects.csv':p.csv_text(changes),'stores.csv':p.csv_text(table)}

def verify(full=False):
    pin=o.pin()
    for name in ('run.py','shop.py','cases.jsonl.xz','evidence.json.xz'):
        src=p.PANEL/name
        assert src.read_bytes()==subprocess.check_output(['git','show',p.REV+':'+str(src.relative_to(o.ROOT))],cwd=o.ROOT)
    assert o.read('dependencies.json')['control']==pin
    keep=o.read('preserved.json')
    assert keep['trial']==o.read('comparison.json')['trial']==t.FINAL
    assert o.read('comparison.json')['sha256']==keep['proposals']['sha256']==keep['previous']['sha256']==o.sha(t.trial(t.FINAL).encode())
    data=load('panel.csv.xz')
    rows=decoded(data)
    stores_record=json.loads(load('stores.json.xz'))
    for name,expected in evidence(rows,stores_record).items():
        assert (o.HERE/name).read_text()==expected,name
    source_rows,past=e.past()
    assert past==o.read('exposure.json') and (o.HERE/'exposure.csv').read_text()==p.csv_text(source_rows)
    final=[r for r in rows if r['arm']==t.FINAL]
    rest=e.remaining(final)
    assert Counter(r['reason'] for r in rest)=={'equal minimum':26,'no detail group':24}
    assert (o.HERE/'remaining.csv').read_text()==p.csv_text(rest)
    assert b.study()==o.read('boundaries.json')
    import return7
    assert return7.study()==o.read('return.json')
    if full:
        import compare7,preserve7
        assert o.encode(o.dependencies())==(o.HERE/'dependencies.json').read_text()
        assert compare7.compare()==o.read('comparison.json')
        assert o.encode(preserve7.run())==(o.HERE/'preserved.json').read_text()
        assert z.study()==stores_record
        for arm in t.ARMS:
            sampled=f.sample([arm])
            assert p.csv_text(sampled)==p.csv_text([r for r in rows if r['arm']==(arm or 'v6')]),arm
            print('Reproduced',arm or 'v6',flush=True)
    print('Verified',len(rows),'proposal runs,',len(stores_record)*len(z.CASES),'entrypoints and',len(rest),'remaining cases')

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true')
    verify(parser.parse_args().full)
