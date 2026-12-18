"""Verify the frozen v14 review, including rejected proposals. Full replay is offline."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import boundaries15 as bounds, feedback15 as feedback, probes15 as probes, moves15 as moves, contacts15
from boundaries15 import *
TRIALS=('CT','S','DTS',FINAL)
RAW=('pilot','long-brand','no-read','raw-read','orders','refined','joint','contexts','moves','inspected','boundaries','probes','contacts','individual')
def individual():
    with patch.object(price14,'variant',variant):
        return price14.run({'price':['D','DT','I','B','BI',FINAL]},workers=3)
def saved(name):
    return read(name+'.json.xz')

def earlier(history):
    expected=tests.saved('history')
    initial=read('../v13/behavior.json')['history']
    failures={k for k in initial if not history[k]['matched']}
    assert failures=={'earlier','edges','panel'} and len(history)==32
    for k in set(initial)-failures:
        assert history[k]['matched'] and len(history[k]['digest'])==64
        expected[k]['digest']=history[k]['digest']
    expected['legacy'][prev.FINAL]['additional']=history['additional']
    expected['tail']['digests']['previous']=history['tail']['digests']['previous']
    for dct in (expected,history):
        for row in dct['traces'][prev.FINAL].values():
            for e in row['trace']:del e['line']
    assert expected==history,[k for k in expected if expected[k]!=history[k]]
    assert len(history['exclusions'])==74 and len(history['independent'])==34
    assert sum(len(v) for k,v in history.items() if k.startswith('panel/'))==2786
    assert Counter(r['result'] for r in history['study']['terms'].values())==dict(verified=135,held=69,missed=12)
    return dict(groups=len(history),strict_failures=sorted(failures),matched=len(initial)-len(failures),
                decisions=history['tail']['matched'],predicates=len(history['tail']['changed_predicates']))

def regression(arm):
    code=variant(arm).encode()
    report=saved(arm+'-compare')
    assert report['trial']==arm and len(code)==report['bytes']<900000 and sha(code)==report['sha256']
    assert report['peers']==469 and not report['new_matches'] and report['reachable']==1128
    for key in ('stress','stores'):assert saved(arm+'-'+key)==tests.saved(key),key
    x=saved(arm+'-controls')
    y=tests.saved('controls')['v14']['cases']
    assert len(x)==len(y)==27
    for group in (x,y):
        for row in group.values():
            for e in row['events']:del e['line']
    assert x==y
    return dict(audit=report,earlier=earlier(saved(arm+'-history')))

def metrics(old,rows,kind):
    assert old.keys()==rows.keys()
    gain=[k for k,v in rows.items() if v['correct'] and not old[k]['correct']]
    loss=[k for k,v in rows.items() if not v['correct'] and old[k]['correct']]
    info=dict(n=len(rows),correct=sum(v['correct'] for v in rows.values()),gain=gain,loss=loss,
              changed=sum(v['actions']!=old[k]['actions'] for k,v in rows.items()),
              steps=sum(v['steps'] for v in rows.values()),peak=max(v['steps'] for v in rows.values()))
    if kind=='orders':
        for k,r in rows.items():
            assert len(r['actions'])==r['steps']<=55 and r['messages']<=2 and r['paid']<=48855
            assert len(r['requests'])*1000==r['paid']
            assert r['correct']==(r['expected']==r['actual'])
            assert r['actions'][-1]['name']==('submit_purchase' if r['actual'] else 'decline')
            if k.startswith('duty/') and r['actual']:assert r['consent']
            if r['actual']:assert r['actual']==r['cart'] and sum(z['price']*r['actual'].get(z['id'],0) for z in r['products'])<=20
        info.update(wrong=sum(bool(r['actual']) and not r['correct'] for r in rows.values()),
                    missed=sum(not r['actual'] and not r['correct'] for r in rows.values()),
                    messages=sum(v['messages'] for v in rows.values()),paid=sum(v['paid'] for v in rows.values()),
                    requests=sum(len(v['requests']) for v in rows.values()),
                    changed_requests=sum(v['requests']!=old[k]['requests'] for k,v in rows.items()))
    else:
        for k,r in rows.items():
            assert len(r['actions'])==r['steps']<=r['limit'] and r['extra']<=1
            assert r['correct']==(r['expected']==r['paid']) and (r['correct'] or not r['paid'])
        info.update(reads=sum(r['extra'] for r in rows.values()))
    return info
def outcomes():
    aggregate={}
    ledger=[]
    initial=saved('orders')
    refined=saved('refined')
    chosen=saved('joint')
    assert refined['S']==initial['S'] and refined['I']==chosen['I']
    joint={**initial,**refined,**chosen}
    groups=dict(orders=joint,**saved('contexts'),moves=saved('moves'),inspected=saved('inspected'))
    for lane,group in groups.items():
        kind='moves' if lane in ('moves','inspected') else 'orders'
        old=group['v14']
        data={arm:metrics(old,rows,kind) for arm,rows in group.items()}
        aggregate[lane]=data
        assert not data[FINAL]['loss'] and not data[FINAL].get('wrong')
        for k,r in group[FINAL].items():
            control=old[k]
            assert control['expected']==r['expected']
            item='actual' if kind=='orders' else 'paid'
            line=dict(group=lane,key=k,target=json.dumps(r['expected']),v14=json.dumps(control[item]),
                      chosen=json.dumps(r[item]),before=int(control['correct']),after=int(r['correct']),
                      actions_changed=int(control['actions']!=r['actions']),steps_delta=r['steps']-control['steps'])
            for col in ('messages','paid'):
                line[col+'_delta']=r[col]-control[col] if kind=='orders' else 0
            ledger.append(line)
    x=aggregate['orders']
    assert x['v14']['correct']==19 and x['v14']['wrong']==28 and x[FINAL]['correct']==45
    assert len(x['S']['loss'])==4 and x['B']['wrong']==2 and x['I']['correct']==19
    assert len(x[FINAL]['gain'])==26 and x[FINAL]['missed']==2
    assert chosen['BI']==chosen[FINAL] and joint['v14']==joint['DT']
    assert aggregate['inspected'][FINAL]['correct']==7 and aggregate['moves'][FINAL]['correct']==4
    assert aggregate['inspected'][FINAL]['reads']==5
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(ledger[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(ledger)
    return aggregate,buf.getvalue()

def branches():
    pre=saved('probes')
    end=saved('boundaries')
    data={}
    for arm,group in {**pre,**end}.items():
        if 'reader' not in group:continue
        pages=group.get('pages') or group['search']
        data[arm]=dict(mismatch=sum(r['kept']!=r['expected'] for r in group['reader'].values()),
                       substituted=[k for k,r in pages.items() if r['wrong']],
                       missed=[k for k,r in pages.items() if r['expected'] and not r['answer']])
        assert len(group['reader'])==50 and len(pages)==12
    assert data[FINAL]==dict(mismatch=0,substituted=[],missed=[])
    assert [data[k]['mismatch'] for k in ('v14','S','N','A','J')]==[25,0,18,9,3]
    assert data['CT']['missed']==['offset']
    assert [len(data[k]['substituted']) for k in ('v14','D','T','DT')]==[6,2,4,0]
    assert pre['v14']['questions']['repeat'] and not pre['F']['questions']['repeat']
    assert end['v14']['public']==end[FINAL]['public'] and sum(v['count'] for v in end[FINAL]['public'].values())==543
    assert not any(v['hits'] for v in end[FINAL]['public'].values())
    assert {k for k,r in end[FINAL]['claims'].items() if not r['claim']}=={'other','foreign','second','ambiguous','other-record','same-name'}
    price=saved('pilot')['price']
    assert price['v14']==tests.saved('stress')['price'][tests.CHOSEN]
    assert all(v==price['v14'] for k,v in price.items() if k!='W')
    assert all(v==price['v14'] for v in saved('individual')['price'].values())
    contacts=saved('contacts')
    assert contacts['B']==contacts['BI']==contacts[FINAL]
    assert contacts[FINAL]['seller']==contacts['v14']['seller']
    assert contacts[FINAL]['seller']['later-only']['outcome']=='pay'
    assert contacts[FINAL]['seller']['initial']['outcome']=='leave'
    assert contacts[FINAL]['hearing']['reader-omitted']['states']
    assert {k for k,v in contacts[FINAL]['hearing'].items() if not v['states']}=={'shade','fine','deny','avoid'}
    assert all(v['states'] for v in contacts['v14']['hearing'].values())
    for label in ('long-brand','no-read','raw-read'):
        assert all(not x['actual'] for g in saved(label).values() for x in g.values())
    exposures={k:[i for i,v in row['price'].items() if v['offers']] for k,row in end.items() if 'price' in row}
    assert exposures[FINAL]==exposures['v14']==['plain'] and {'prefix','suffix','spaced','late'}<=set(exposures['W'])
    assert Counter(v['result'] for v in price['W'].values())==dict(correct_order=359,correct_decline=90,false_decline=51,not_cheapest=40)
    return dict(arms=data,offered=exposures)

def summary():
    pin()
    assert normalize(inventory())==saved('dependencies')
    assert len(saved('dependencies')['functions'])==1128 and len(saved('dependencies')['fields'])==518
    table,observed,info=feedback.analyze(saved('public'))
    assert observed==saved('observations') and info==read('observations.json')
    assert table==(HERE/'episodes.csv').read_text() and info['pairs']=={'2':23,'1':6,'0':1}
    cases,csv_text=outcomes()
    assert csv_text==(HERE/'effects.csv').read_text()
    regress={arm:regression(arm) for arm in TRIALS}
    assert set(regress[FINAL]['audit']['changed'])=={'CatalogPages.call_mark','SearchHunt.same_view_page','Interview.store_form','CartFit.states_needs'}
    arms=set(TRIALS)|set(saved('pilot')['price'])|set(saved('probes'))|set(saved('boundaries'))|set(cases['orders'])
    records={arm:dict(bytes=len(variant(arm).encode()),sha256=sha(variant(arm).encode())) for arm in sorted(arms)}
    assert records['v14']['sha256']==SHA
    files={p.name:sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.suffix in ('.csv','.xz','.json','.md','.py') and p.name not in ('summary.json','README.md')}
    return normalize(dict(control=pin(),selected=FINAL,source=records,experiments=cases,checks=branches(),history=regress,digests=files))
def full():
    trials={'pilot':pilot,'individual':individual,'contacts':contacts15.run,'probes':probes.run,'orders':orders.run,'long-brand':lambda:orders.run(brand='Sample',readback=False),
            'no-read':lambda:orders.run(readback=False),'raw-read':lambda:orders.run(readback='raw'),
            'refined':lambda:orders.run(arms=('J','I','JI','S','SI','DTJI')),
            'joint':bounds.joint,'contexts':bounds.contexts,'boundaries':bounds.run,'moves':moves.run,'inspected':lambda:moves.run(True)}
    assert set(trials)==set(RAW)
    for k,f in trials.items():assert f()==saved(k),k
    for arm in TRIALS:
        for key in ('stress','history','controls','stores','compare'):
            assert collect(key,arm)==saved(arm+'-'+key),(arm,key)
if __name__=='__main__':
    assert __debug__
    if '--full' in sys.argv:full()
    if '--record' in sys.argv:
        write('effects.csv',outcomes()[1])
        write('summary.json',summary())
    assert summary()==read('summary.json')
    print('Verified',FINAL,'60 public episodes, 47 paired purchase histories, 7 inspected continuations, 2612 stress decisions, 32 historical groups.')
