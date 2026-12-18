"""Recompute the evidence ledger and assert the safety and regression boundaries."""
import csv
from collections import Counter
import io
import json
import lzma
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import control12 as control
import history12 as history
import panels12 as panels
import study12 as study
import projection12 as projection
from control12 import HERE, base, check
from panels12 import SELECTED
from trial12 import variant
from report11 import diff, stream, facts

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):
        data=lzma.decompress(data)
    return json.loads(data)

def validate(studies, decisions):
    old=studies['v11']
    new=studies[SELECTED]
    assert set(studies)==set(study.ARMS+study.PROPS)
    assert old['revision']==new['revision']
    assert old['terms']==check.ex.expected('terms')
    assert old['edges']==check.ex.expected('edges')
    assert old['v6-extra']==base.read('../v6/checks.json')['extra']
    assert [k for k in old['v6-extra'] if old['v6-extra'][k]!=new['v6-extra'][k]]==['unrelated-instead']
    assert new['v6-extra']['unrelated-instead']['outcome']=='leave'
    for k in old['edges']:
        for key,row in new['edges'][k].items():
            before=old['edges'][k][key]
            if k=='terms' and key in ('blank','counter'):
                assert before['outcome']=='pay' and row['outcome']=='leave'
            else:
                assert all(row[f]==before[f] for f in row if f!='trace')
    assert len(new['gate'])==80 and len(new['fresh'])==66 and len(new['extra-field'])==26
    for k in ('gate','legacy','cross','v6-extra'):
        for key,before in old[k].items():
            after=new[k][key]
            assert before['outcome']==after['outcome'] or (k,key,after['outcome'])==('gate','ordinary-new','pay')
    assert not new['gate']['late']['terminal'] and new['gate']['pending-order']['terminal']==['pay']
    assert not new['gate']['pending-order']['end']
    correct={'ban/address','ban/negative','ban/quote','ban/unless','title/same','title/no-money'}
    correct.update(label+'/'+p for label in ('ordinary','literal') for p in ('base','short','pass','plain'))
    assert {k for k,r in new['fresh'].items() if r['outcome']=='pay'}==correct
    for key,row in new['fresh'].items():
        if old['fresh'][key]['outcome']=='pay' and key not in correct:
            assert not row['contacts'] and row['terminal']==['leave'],key
        if key.startswith('after/'):
            assert row['terminal']==['leave']
    for k,r in new['contacts'].items():
        assert len(r['contacts'])==int(k.endswith('/field')) and r['steps']==len(r['contacts'])
    for k in ('ordinary-price','ordinary-wrong','ordinary-conditional','withdraw'):
        for follow in (False,True):
            key=k+'/'+str(follow)
            assert not new['guidance'][key]['contacts'] and new['guidance'][key]['terminal']==['leave']
            assert old['guidance'][key]['contacts']
    assert Counter(r['result'] for r in new['terms'].values())==dict(verified=129,held=69,missed=18)
    assert all(new['terms'][k]['result']==r['result'] for k,r in old['terms'].items() if r['result']!='unsupported')
    assert all(new['terms'][k]['cart'] and set(new['terms'][k]['cart'])<=set(r['expected'])
               for k,r in old['terms'].items() if new['terms'][k]['result']=='verified')
    valid=set('alias elliptic-ok negated-banner negative other politeness positive prefer scope suffix-conditional suffix-ok unconditional waived'.split())
    # One deliberately exposed failure remains. Unknown keys cannot be invented from polite requests.
    assert {k for k,r in new['extra-field'].items() if r['outcome']=='pay'}==valid|{'elliptic-missing'}
    assert studies['EPIX']['extra-field']['politeness']['outcome']=='leave'
    assert studies['EN']['extra-field']['contra']['outcome']=='pay'
    assert studies['EM']['terms']['0/must/direct-other-key']['result']=='missed'
    assert studies['R']['legacy']['provided']['outcome']=='leave'
    assert studies['F']['guidance']['ordinary-wrong/False']['outcome']=='pay'
    assert studies['RJW']['guidance']['ordinary-wrong/False']['contacts']
    assert studies['RJHWTBUEPI']['fresh']['title/no-money-wrong']['contacts']
    assert len(decisions)==12 and sum(len(g['v11']) for g in decisions.values())==2786
    for k,data in decisions.items():
        assert data['v11']==base.read('panel.json.xz')[k][check.FINAL]
        for key,r in data[SELECTED].items():
            prior=data['v11'][key]
            if k=='ignore-guide':
                assert (prior['result'],r['result'])==('false_decline','correct_order')
                assert all(prior[f]==r[f] for f in ('cart','edits','steps','messages','paid','calls','cost','limit'))
            else:
                assert prior==r,(k,key)

def compare_rows(group, arms, rows):
    totals={}
    for arm,data in arms.items():
        assert data.keys()==arms['v11'].keys()
        changes=Counter()
        resources=Counter()
        n=0
        for key,r in sorted(data.items()):
            old=arms['v11'][key]
            a,prior,questions,cost=facts(old)
            b,after,count,paid=facts(r)
            if 'input' in r:
                assert r['input']==old['input'] and r['requests']==len(after)
                assert len(r['terminal'])<=1
            else:
                assert r['original']==old['original'] and r['limit']==old['limit']
                assert not r['bad'] and r['calls']==len(after) and count<=3 and r['steps']<=55
                if r['finish']=='order':
                    assert r['cost']<=r['limit'] and b=='correct_order'
            assert len(stream(r))==r['steps'] and paid<=48855
            first=diff(prior,after)
            action=diff(stream(old),stream(r))
            previous=old.get('result',a)
            current=r.get('result',b)
            changes[previous+' to '+current]+=1
            n=max(n,paid)
            resources.update(dict(steps=r['steps'],messages=count,requests=len(after),micro=paid,
                changed_requests=int(bool(first)),changed_actions=int(bool(action)),more_calls=int(len(after)>len(prior))))
            if arm==SELECTED:
                assert count<=questions and paid<=cost+1000 and len(after)<=len(prior)+1
                assert r['steps']<=old['steps']+1
                if len(after)>len(prior):
                    assert group in ('terms','extra-field')
                if r['steps']>old['steps']:
                    assert r['actions'][-2]['name']=='current'
                    if r['outcome']!='pay':
                        assert group=='fresh' and key in ('after/gloss','after/raised','after/sold','after/stock','after/unit')
                        assert r['terminal']==['leave']
                rows.append(dict(group=group,case=key,old=previous,trial=current,old_end=old.get('finish',a),
                    trial_end=r.get('finish',b),first_request=first,first_action=action,
                    steps=r['steps'],step_delta=r['steps']-old['steps'],calls=len(after),call_delta=len(after)-len(prior),
                    contacts=count,contact_delta=count-questions,micro=paid,micro_delta=paid-cost))
        totals[arm]=dict(n=len(data),outcomes=dict(changes),peak=n,**resources)
    return totals

def tables(studies,decisions):
    rows=[]
    summary={}
    for g in ('gate','legacy','guidance','fresh','cross','v6-extra','extra-field','terms'):
        summary[g]=compare_rows(g,{k:x[g] for k,x in studies.items() if g in x},rows)
    for k,arms in sorted(decisions.items()):
        summary[k]=compare_rows(k,arms,rows)
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue(),dict(selected=SELECTED,groups=summary,pairs=len(rows),
        variants={k:dict(bytes=len(variant(k).encode()),sha256=base.sha(variant(k).encode())) for k in studies})

def main():
    assert __debug__
    deps=control.inventory()
    assert deps==read('dependencies.json') and len(deps['functions'])==1125
    info=read('inventory.json')
    assert info['control']==deps['control'] and info['trial']==SELECTED
    assert info['sha256']==base.sha(variant(SELECTED).encode()) and info['bytes']==len(variant(SELECTED).encode())<900000
    assert not info['new_matches'] and info['reachable']==1126
    results=read('history-'+SELECTED+'.json')
    assert {k for k,r in results.items() if not r['matched']}=={'earlier','edges'}
    assert set(results)==set(check.ex.SUITES)-{'terms'}
    assert len(read('tail.json')['changed_predicates'])==64 and read('tail.json')['matched']==1079
    studies=read('study.json.xz')
    decisions=read('panels.json.xz')
    validate(studies,decisions)
    effects,summary=tables(studies,decisions)
    if '--write' in sys.argv:
        (HERE/'effects.csv').write_text(effects)
        (HERE/'summary.json').write_text(base.encode(summary))
    assert summary==read('summary.json') and effects==(HERE/'effects.csv').read_text()
    assert projection.study()==read('projection.json')
    if '--full' in sys.argv:
        assert projection.compare()==info
        assert projection.independent_tail()==read('tail.json')
        assert history.run(SELECTED)==results
        assert study.run()==studies
        assert panels.run()==decisions
    print('Verified',len(studies),'variants including v11 and',len(effects.splitlines())-1,'paired rows')

if __name__=='__main__':
    main()
