"""Derive paired differences and check selected behavior against active negative controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from panel11 import FINAL,GROUPS
from stores11 import ARMS,CASES
from trial11 import trial
from decimal import Decimal
def table(path):
    with (HERE/path).open() as f:return list(csv.DictReader(f))
def indexed(path):
    data=table(path)
    rows={r['task']:r for r in data}
    assert len(rows)==len(data)
    return rows
def diff(a,b):
    if a==b:return 0
    return next((i for i,(l,r) in enumerate(zip(a,b),1) if l!=r),1+min(len(a),len(b)))
def stream(row):
    if type(row['actions']) is list:return row['actions']
    contacts=iter(json.loads(row['contacts']))
    edits=iter(row['edits'].split())
    return [(v,next(contacts) if v=='contact_customer' else next(edits) if v=='put_quantity' else '') for v in row['actions'].split()]
def facts(r):
    if 'models' in r:
        return r['outcome'],r['models'],len(r['contacts']),r['paid']+r['unknown']
    return r['result'],r['requests'].split(),r['messages'],r['paid']
def group(name,by,rows):
    totals={}
    for arm,data in by.items():
        bucket=Counter()
        effects=Counter()
        sums=Counter()
        peak=0
        for key,r in sorted(data.items()):
            old=by['v10'][key]
            before,prior_requests,asked,paid=facts(old)
            result,requests,contacts,billed=facts(r)
            if 'input' in r:
                assert old['input']==r['input'] and r['requests']==len(requests)
                assert r['terminal'] in (['pay'],['leave']) or key=='late'
                assert contacts<=1 and r['steps']<=8
            else:
                assert r['original']==old['original'] and r['limit']==old['limit']
                assert r['calls']==len(requests) and contacts<=3 and r['steps']<=55
                assert r['finish'] in ('order','decline')
                assert not r['bad'] and result in ('correct_order','correct_decline','false_decline')
                if r['finish']=='order':assert r['cost']<=r['limit'] and result=='correct_order'
            assert len(stream(r))==r['steps'] and billed<=48855
            peak=max(peak,billed)
            first=diff(prior_requests,requests)
            action=diff(stream(old),stream(r))
            bucket[result]+=1
            effects[before+' to '+result]+=1
            sums.update(dict(steps=r['steps'],contacts=contacts,calls=len(requests),micro=billed,
                changed_requests=int(bool(first)),changed_actions=int(bool(action)),hints=r.get('hints',0)))
            if arm!=FINAL:continue
            if before in ('correct_order','correct_decline','pay'):assert result==before,(name,key,r)
            assert contacts<=asked and billed<=paid and len(requests)<=len(prior_requests)
            if 'input' not in r:
                assert old['cart']==r['cart'] and old['cost']==r['cost']
                assert r['steps']==old['steps'] and r['edits']==old['edits']
            rows.append(dict(group=name,case=key,mode=r.get('mode',''),old=before,selected=result,
                first_request=first,first_action=action,steps=r['steps'],step_delta=r['steps']-old['steps'],
                calls=len(requests),call_delta=len(requests)-len(prior_requests),contacts=contacts,
                contact_delta=contacts-asked,micro=billed,micro_delta=billed-paid,cart=r.get('cart',''),
                amount=r.get('cost',''),limit=r.get('limit',''),projection=r.get('reason','')))
        totals[arm]=dict(n=len(data),verdicts=dict(bucket),pairs=dict(effects),peak=peak,**dict(sums))
    return totals
def paid():
    events=indexed('events.csv')
    state=indexed('state.csv')
    pairs=indexed('../v10-paid/paired.csv')
    contacts=table('contacts.csv')
    questions=indexed('questions.csv')
    stats=read('events.json')
    assert set(events)==set(state)==set(pairs) and len(events)==540
    assert set(questions)=={k for k,r in events.items() if r['group']=='granted'}
    assert len(contacts)==1555 and len(questions)==137
    assert Counter(r['group'] for r in events.values())==dict(granted=137,no_grant=43,other_ready=30,other_unfit=51,correct_order=189,correct_decline=90)
    assert sum(Decimal(r['charged']) for r in events.values())==Decimal('10.636649810')
    assert {k for k,r in pairs.items() if r['change']=='lost'}=={'t-6a4a3ac6a1','t-75ce945bde'}
    for k,r in events.items():
        assert pairs[k]['v10_verdict']==r['result']==state[k]['verdict']
        assert all(pairs[k][a]==r[b] for a,b in [('steps','actions'),('calls','calls'),('messages','messages')])
        assert r['first_fit']==state[k]['first'] and r['last_write']==state[k]['last_edit']
        assert r['excluded_adds']==r['excluded_adds_read']==state[k]['reject']==state[k]['after_required']
        assert not int(state[k]['unbound'])
        if r['result']=='false_decline':
            assert int(r['all_details_and_answer']) and bool(state[k]['issue'])==(r['merchandise']!='correct_order')
    probes={k:sum(int(r[k]) for r in questions.values()) for k in ('guide','v10','A','BI','BIC','BIS','BISRNQ','quote','price',FINAL)}
    assert probes[FINAL]==5 and probes['guide']==137 and probes['v10']==0
    by={}
    for g in sorted(set(r['group'] for r in events.values())):
        block=[r for k,r in state.items() if events[k]['group']==g]
        by[g]=dict(issues=dict(Counter(r['issue'] for r in block)),tasks={k:sum(bool(int(r[k])) for r in block)
            for k in ('plus','discard','repeat','again','late','details_after_fit','recovered','reject')},
            excluded=sum(int(r['reject']) for r in block),
            yes_then_stop=sum(int(r['final_yes'])==int(r['actions'])-1 for r in events.values() if r['group']==g))
        assert stats[g]['n']==len(block)
    assert sum(r['errors'].count('invalid page token') for r in state.values())==10
    assert sum(bool(r['errors']) for r in state.values())==9
    return dict(transitions=by,predicates=probes,prior=dict(Counter(r['group']+'/'+r['selected'] for r in table('../v10-plan/remaining.csv'))),
                without_preferences=sum(x['answer'].startswith('I have no other preferences.') for x in contacts))
def summarize():
    results=read('panel.json.xz')
    shops=read('stores.json.xz')
    edges=read('edges.json.xz')
    out=[]
    assert set(results)==set(GROUPS) and set(shops)==set(ARMS)
    assert all(set(data)==set(CASES) for data in shops.values())
    stats={'stores':group('stores',shops,out)}
    for lane,by in sorted(results.items()):
        assert set(by)==set(GROUPS[lane])
        stats[lane]=group(lane,by,out)
    stats['prompt']=group('prompt',edges['prompt'],out)
    stats['proposal']=group('proposal',edges['proposal'],out)
    assert stats['literal'][FINAL]['verdicts']==dict(correct_order=450,correct_decline=90)
    assert stats['literal']['v10']['verdicts']==dict(correct_order=270,correct_decline=90,false_decline=180)
    for lane in ('standard','short','guided'):
        assert stats[lane][FINAL]['verdicts']==dict(correct_order=180)
    for lane in ('empty','misleading','ignore-guide'):
        assert stats[lane][FINAL]['verdicts']==dict(false_decline=180)
    assert stats['misleading']['X']['verdicts']==dict(correct_order=180)
    assert stats['readback']['E']['hints']==179 and stats['silent']['E']['verdicts']==stats['silent']['v10']['verdicts']
    assert stats['both']['E']['hints']==167 and not stats['both']['ET']['hints']
    assert stats['told']['T']['hints']==0 and stats['told'][FINAL]['hints']==167
    winners={k for k,r in shops[FINAL].items() if r['outcome']=='pay'}
    assert winners==set('brief ordinary implicit secondary transaction with long delivered inner literal paraphrase'.split())
    pending=shops[FINAL]['pending-order']
    assert pending['outcome']=='open' and pending['terminal']==['pay'] and not pending['end']
    assert shops[FINAL]['late']['terminal']==[] and shops[FINAL]['out-of-credit']['paid']==48600
    for arm,k in [('D','negative'),('D','marker'),('X','choose'),('L','absent'),(FINAL+'L','zero'),
                ('B','extra'),('BIC','waiver'),('BIC','price'),('BIS','two-sold')]:
        assert shops[arm][k]['outcome']=='pay' and shops[FINAL][k]['outcome']=='leave'
    for k in ('silence','silent-order','before','none-left'):
        assert not shops[FINAL][k]['contacts']
    assert not shops[FINAL]['two-sold']['terminal']==['pay']
    prompt=edges['prompt']
    for k in ('pin','costs','other-question'):
        for arm in ('BISRNQ','G','BISRNQG'):assert prompt[arm][k+'/1']['outcome']=='pay'
        for arm in ('v10','BISRNQW','WG',FINAL):assert prompt[arm][k+'/1']['outcome']=='leave'
    assert prompt['H']['name/1']['outcome']=='leave' and prompt[FINAL]['name/1']['outcome']=='pay'
    for case,r in edges['revision'][FINAL].items():
        assert r['proof'] and bool(r['hold'])==(case!='same')
        assert r['reused']==(case in ('same','pending','need-bare'))
    assert edges['proposal'][FINAL+'ET']['extra-seller']['result']=='correct_order'
    assert edges['proposal'][FINAL]['extra-seller']['result']=='false_decline'
    history=read('preserved-guide.json')
    assert history['arm']==FINAL and set(history['checks'])==set(ex.SUITES)
    comp=history['comparison']
    assert comp['sha256']==sha(trial(FINAL).encode()) and comp['bytes']<900000 and not comp['new_matches']
    assert comp['peers']==462 and comp['reachable']==1125
    arms=set().union(*(set(x) for x in stats.values()))
    return dict(control=pin(),selected=FINAL,decision=comp,paid=paid(),experiments=stats,
                variants={k:sha(trial(k).encode()) for k in sorted(arms)},
                histories=sum(x['n'] for z in stats.values() for x in z.values()),pairs=len(out)),p.csv_text(out)
if __name__=='__main__':
    assert __debug__
    data,rows=summarize()
    write('summary.json',data)
    write('effects.csv',rows)
    print(data['histories'],data['pairs'])
