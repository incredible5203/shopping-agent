"""Verify actual paid items, remaining review, counterexamples and internal observations."""
import csv,io
from collections import Counter

def contrasts(v):
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('policy arm case v35 proposed contact_before contact_after wrong_edit_before wrong_edit_after first_request steps_delta models_delta paid_delta order_before order_after unproven_before unproven_after votes_before votes_after'.split())
    n=0
    for policy,size in [('single',320),('double',320),('judgment',240)]:
        def load(arm):return v.read(f'cross/{policy}-{arm}.json.xz')
        base=load('v35')
        assert len(base)==size
        report=summary[policy]={'v35':v.measures(base)}
        arms=('HGNFWS','HGNI','HGNB','HGNSA','HGNFW',v.FINAL)
        for arm in arms:
            trial=load(arm)
            assert base.keys()==trial.keys()
            results=report[arm]=dict(**v.measures(trial),changes=v.outcome(base,trial),cases={},adverse=Counter(),different=0)
            for k,r in trial.items():
                a=base[k]
                v.stable(a,r)
                assert a['inventory']==r['inventory'] and a['test_input']==r['test_input']
                assert not r['unknown'] and not r['fees'] and not r['stray_writes']
                assert r['steps']<=r['limit'] and len(r['terminal'])==1 and r['paid']<=48855
                x,y=a['result'],r['result']
                tag=k.split('/')[0]
                results['cases'].setdefault(tag,Counter())[x+' to '+y]+=1
                results['different']+=r!=a
                for field in ('bad_edit','bad_contact','unproven_payment'):
                    if r[field] and not a[field]:results['adverse'][field]+=1
                if y=='wrong' and r['actual']!=a['actual']:results['adverse']['different_wrong']+=1
                if x in ('correct','held') and x!=y:results['adverse']['lost_'+x]+=1
                if arm==v.FINAL:
                    v.check_case('cross36',k,a,r)
                    if r!=a:assert r['complete'] and not r['bad_edit'] and not r['bad_contact'],k
                table.writerow([policy,arm,k,x,y,a['contacts'],r['contacts'],int(a['bad_edit']),int(r['bad_edit']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual'],int(a['unproven_payment']),int(r['unproven_payment']),len(a['votes']),len(r['votes'])])
                n+=1
    for policy in ('single','double'):
        panel=summary[policy]
        assert panel['HGNFWS']['adverse']['different_wrong']==16
        assert panel['HGNI']['adverse']['different_wrong']==32
        assert panel['HGNB']['adverse']['different_wrong']>0
    for p in summary.values():assert not p[v.FINAL]['adverse']
    assert n==5280
    votes=Counter()
    for k,r in v.read('cross/judgment-'+v.FINAL+'.json.xz').items():
        votes[(k.split('/')[-1]+'/'+str(len(r['votes']))+'/'+r['result'])]+=1
        if r['result']=='miss':assert len(r['votes'])==1 and not r['votes'][0]['reply']['ok']
    assert votes['negative/1/miss']==votes['budget/1/miss']==32
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary,votes=votes)

def branches(v):
    scores=v.read('evidence.json.xz')
    counts={}
    for arm,records in scores.items():
        assert len(records)==34
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            choices=[e['decision'] for e in events if e['method']=='stated_fit']
            changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit')
            ranked=any(e['after']['ranked'] for e in events)
            conflicts={sku:[e['decision'] for e in events if e['method']=='property_conflict' and e['input'][0]==sku] for sku in ('XC-510','XC-511','XC-512','XC-514')}
            counts[arm][key]=dict(changes=changes,ranked=ranked,phases=phases,choices=choices,conflicts=conflicts)
    base,result=counts['v35'],counts[v.FINAL]
    for kind,old in [('store','XC-514'),('property','XC-510')]:
        case_id=kind+'/yes/0/4/one/revise'
        key='sources36/'+case_id
        for arm,item,status in [('v35',old,'wrong'),(v.FINAL,'XC-511','correct')]:
            rec=v.recording(arm,'sources36')[case_id]
            assert not rec['proposals'] and rec['result']==status
            assert rec['actual']=={item:1} and item in counts[arm][key]['choices']
        assert result[key]['ranked'] and result[key]['phases']['eligible_price']
    for k in ('missing/open/0/4/one','invisible/open/0/4/one','stale/yes/1/4/one','vendor/open/0/4/pair','sameKey/yes/1/4/pair','condition/open/1/4/pair'):
        assert not result['guards36/'+k+'/revise']['ranked'],k
    assert not base['sources36/store/yes/0/4/one/revise']['ranked']
    assert base['sources36/property/yes/0/4/one/revise']['ranked']
    assert base['sources36/property/yes/0/4/one/revise']['conflicts']['XC-510'][0] is False
    assert result['sources36/property/yes/0/4/one/revise']['conflicts']['XC-510'][0] is True
    assert result['planner36/store/open/1/12/one/rigid']['changes']==36
    assert result['planner36/sold/yes/0/12/one/late16']['changes']==16
    return counts

def state(v):
    summary={}
    def seen(table):return any(row[1]=='weave' for row in table)
    base=v.old('carry35')
    assert base==v.get('HGN','carry35') and base['before']!=base['after']
    for arm in ('v35','HGN','D','F',v.FINAL):
        legacy=v.recording(arm,'carry35')
        rows=v.recording(arm,'spell36')
        assert len(rows)==12
        for field in ('before','prior','unchanged_store'):assert legacy[field]==base[field]
        if arm in ('F','D',v.FINAL):assert legacy['before']==legacy['after'] and not legacy['spellings']
        by=summary[arm]=dict(changed=0,lost=0,decoded_changed=0)
        for k,r in rows.items():
            previous=v.old('spell36')[k]
            assert previous['original']==r['original'] and previous['before']==r['before']
            assert r['copy']==r['joined']
            if arm!='D':assert r['joined']==previous['joined']
            by['changed']+=r['before']!=r['same_text']
            by['lost']+=seen(r['original']) and not seen(r['joined'])
            by['decoded_changed']+=r['before']!=r['decoded']
            if arm in ('F','D',v.FINAL):assert not r['spellings']
        assert by['changed']==by['decoded_changed']==(4 if arm in ('v35','HGN') else 0)
        assert by['lost']==(4 if arm=='D' else 0)
    controls=v.read('cross/influence-v35.json.xz')
    for arm in ('v35','F','HGND',v.FINAL):
        trials=v.read(f'cross/influence-{arm}.json.xz')
        assert set(trials)==set(controls)=={'question','named','unrelated'}
        stats=summary.setdefault(arm,{})['histories']={}
        for k,r in trials.items():
            before=r['initial']
            after=r['after']
            assert before==r['unrelated']==controls[k]['initial'] and after==r['repeat']
            fields=sorted(f for f in before if before[f]!=after[f])
            diffs=sorted(f for f in before['record'] if before['record'][f]!=after['record'][f])
            assert fields==(['observed','plans','record'] if arm=='v35' else [])
            assert diffs==(['models'] if arm=='v35' else [])
            stats[k]=dict(changed=fields,changed_record=diffs,first_request=v.change(before['record'],after['record']))
    return summary
