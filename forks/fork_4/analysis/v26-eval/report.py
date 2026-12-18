"""Audit one completed paid run, replay both sides, and export paired outcomes offline."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
import lzma
from math import comb
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate as e
from evaluate import audit,runner

DATA=HERE/'evidence.json.xz'
REPORT=HERE/'results.json'
PAIRS=HERE/'paired.csv'
SHARE=Decimal('0.0067')


def charge(records):
    payments=[p for trial in records for p in trial['inference']]
    reported=sum((Decimal(str(p[3])) for p in payments if p[4]),Decimal())
    reserve=sum((Decimal(str(p[6] if p[5] else p[3])) for p in payments if not p[4]),Decimal())
    return dict(reported=str(reported),unconfirmed_allowance=str(reserve),
                models=dict(Counter(p[1] for p in payments)),
                statuses=dict(Counter(str(p[2] if p[2] else p[5]) for p in payments)))


def projected(rows):
    observed=sum((r['usd'] for r in rows),Decimal())
    def estimate(n,x,limit):
        total=x+n*SHARE
        return dict(n=n,agent_usd=str(x),validator_usd=str(n*SHARE),total_usd=str(total),
                    limit_usd=limit,within=total<=limit)
    ceiling=Decimal('0.048855')
    return dict(episode_ceiling=str(ceiling),above_ceiling=[r['task'] for r in rows if r['usd']>ceiling],
                mean_30=estimate(30,observed*30/len(rows),2),
                mean_90=estimate(90,observed*90/len(rows),5),
                max_observed_30=estimate(30,sum(sorted(r['usd'] for r in rows)[-30:]),2),
                by_race={str(n):estimate(90,sum(r['usd'] for r in rows if r['race']==n),5)
                         for n in sorted({r['race'] for r in rows})})


def load_trials(data,rev,fixtures):
    assert set(data)==set(e.BATCHES)
    groups={}
    all_rows={}
    for name,(first,stop,workers,cap) in e.BATCHES.items():
        group=data[name]
        plan=group['plan']
        cases=list(fixtures.values())[first:stop]
        assert plan['paid'] is True and plan['pins']=={k:list(v) for k,v in e.PINS.items()}
        assert plan['commit']==rev and plan['cases_sha256']==runner.FROZEN
        assert (plan['first'],plan['stop'],plan['workers'],plan['cap'])==(first,stop,workers,cap)
        assert plan['tasks']==[c['task'] for c in cases] and plan['wording']==[c['wording'] for c in cases]
        assert plan['hashes']=={p.name:runner.digest(p) for p in (
            e.SIM/'run.py',e.SIM/'shop.py',e.SIM/'build.py',Path(runner.pe.__file__))}
        assert set(group['source_sha256'])=={'plan.json','settled.json','episodes.jsonl','calls.jsonl'}
        assert all(len(bytes.fromhex(d))==32 for d in group['source_sha256'].values())
        missing=set(plan['tasks'])
        rows=[]
        for trial in group['records']:
            k=trial['result']['task']
            missing.remove(k)
            assert k not in all_rows and trial['result']['label']==e.LABEL
            row=audit.replay(trial,fixtures[k])
            rows.append(row)
            all_rows[k]=row
        settled=group['settled']
        assert not missing and not settled['refused']
        stats=audit.stats(rows)
        cost=charge(group['records'])
        assert Decimal(stats['usd'])==Decimal(cost['reported'])+Decimal(cost['unconfirmed_allowance'])
        assert stats['requests']==settled['calls'] and abs(float(stats['usd'])-settled['total'])<1e-7
        assert Decimal(stats['usd'])<=cap and plan['start']<=settled['end']
        groups[name]=dict(**stats,**cost,start=plan['start'],end=settled['end'])
    assert groups['pilot']['end']<=groups['main']['start'] and all_rows.keys()==fixtures.keys()
    return all_rows,groups


def compare(keys,before,after):
    a,b=([side[k] for k in keys] for side in (before,after))
    win=sum(not p['passed'] and q['passed'] for p,q in zip(a,b))
    loss=sum(p['passed'] and not q['passed'] for p,q in zip(a,b))
    both=sum(p['passed'] and q['passed'] for p,q in zip(a,b))
    n=win+loss
    tail=sum(comb(n,k) for k in range(min(win,loss)+1))
    return dict(v20=audit.stats(a),v26=audit.stats(b),gained=win,lost=loss,retained=both,
                both_failed=len(keys)-n-both,net=win-loss,delta_pp=round(100*(win-loss)/len(keys),4),
                paired_exact_p=round(min(1,2*tail/2**n),6),
                transitions=dict(Counter(x['verdict']+' -> '+y['verdict'] for x,y in zip(a,b))))


def cohorts(before):
    def load(name,pin):
        path=HERE.parent/'v26-plan/out'/(name+'.json')
        assert runner.digest(path)==pin
        rows=audit.read(path)['tasks']
        assert before.keys()==rows.keys()
        return rows
    branch=load('branch26','989c83421f2e1bae2e507fe318a3b25728b856851ae3d7802f23a57ca0376c6f')
    windows=load('before26','c32d6843ddbe21c6490f18f1447fe393f428f1da5fec135b98ba98e73e63663f')
    assert all(r['control']==before[k]['verdict'] for k,r in branch.items())
    items=[k for k,r in branch.items() if r['control']=='item_or_quantity' and 'early' in r['branches']]
    lost=[k for k in items if windows[k]['blocked']]
    assert len(items)==95 and len(lost)==26
    assert all(windows[k]['group']=='item_or_quantity' and 'late' not in branch[k]['branches'] for k in lost)
    result=dict(earlier_alternative=items,lost_last_contact=lost)
    for name in ('empty','mismatch','fit'):
        result['false_decline_'+name]=[k for k,r in windows.items() if r['group']==name]
    assert sum(len(v) for k,v in result.items() if k.startswith('false_decline'))==72
    return result


def cart_state(c,r):
    # Score the actual terminal cart with procedure flags fixed, then restore them.
    # This never changes the observed verdict or claims an unobserved action.
    if r['verdict']!='false_decline':
        return r['verdict']
    from shop import evaluate
    if not r['cart']:return 'decline_empty'
    material=evaluate(c,'order',r['cart'],True,True,False)
    if material!='correct_order':return 'decline_'+material
    actual=evaluate(c,'order',r['cart'],r['asked'],r['approval'],r['messages']>3)
    return 'decline_fit_'+('ready' if actual=='correct_order' else actual)


def terminal(fixtures,side):
    states={k:cart_state(fixtures[k],r) for k,r in side.items()}
    refusals=[k for k in states if side[k]['verdict']=='false_decline']
    metrics=dict(states=dict(Counter(states.values())),false_declines=len(refusals),
                 required_approval=sum(fixtures[k]['approval'] for k in refusals),
                 approved=sum(fixtures[k]['approval'] and side[k]['approval'] for k in refusals),
                 needs_question=sum(fixtures[k]['hidden'] is not None and not side[k]['asked'] for k in refusals),
                 last_message_used=sum(side[k]['messages']>=3 for k in refusals),
                 final_step_used=sum(side[k]['steps']==55 for k in refusals))
    return states,metrics


def summarize(data,encoded):
    rev=e.pin()
    fixtures={c['task']:c for c in runner.schedule()}
    before={k:audit.replay(t,fixtures[k]) for k,t in e.prior().items()}
    assert len(before)==len(fixtures)==540 and audit.stats(list(before.values()))['requests']==8453
    after,batches=load_trials(data,rev,fixtures)
    old_states,old_metrics=terminal(fixtures,before)
    new_states,new_metrics=terminal(fixtures,after)
    output=io.StringIO()
    writer=csv.writer(output,lineterminator='\n')
    fields=['verdict','calls','usd','steps','messages','errors']
    writer.writerow(['task','race','family','mode','wording','change','v20_state','v26_state']+
                    [s+'_'+k for s in ('v20','v26') for k in fields])
    for k,c in fixtures.items():
        old,new=before[k],after[k]
        outcome=('kept' if old['passed'] else 'gained') if new['passed'] else ('lost' if old['passed'] else 'missed')
        writer.writerow([k,c['race'],c['family'],c['mode'],c['wording'],outcome,old_states[k],new_states[k]]+[r[f] for r in (old,new) for f in fields])
    paired=output.getvalue().encode()
    records=[t for group in data.values() for t in group['records']]
    report=dict(freeze=rev,agent_sha256=e.PIN,inputs=e.INPUTS,evidence_sha256=sha256(encoded).hexdigest(),
                pairs_sha256=sha256(paired).hexdigest(),schedule_sha256=runner.FROZEN,
                batches=batches,billing=charge(records),projection=projected(list(after.values())),
                overall=compare(list(fixtures),before,after))
    report['terminal']=dict(v20=old_metrics,v26=new_metrics,
        transitions=dict(Counter(old_states[k]+' -> '+new_states[k] for k in fixtures)))
    for label in ('mode','race','wording','family'):
        split={str(val):compare([k for k,c in fixtures.items() if c[label]==val],before,after)
               for val in sorted({x[label] for x in fixtures.values()})}
        assert sum(d['v26']['n'] for d in split.values())==540
        report['by_'+label]=split
    for label,group in [('lines',lambda c:len(c['lines'])),('approval',lambda c:c['approval']),
                        ('clarification',lambda c:c['hidden'] is not None)]:
        report['by_'+label]={str(val):compare([k for k,c in fixtures.items() if group(c)==val],before,after)
                             for val in sorted({group(c) for c in fixtures.values()})}
    report['v20_cohorts']={key:compare(ids,before,after) for key,ids in cohorts(before).items()}
    raw=(json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
    return raw,paired


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect',type=Path)
    args=parser.parse_args()
    if args.collect:
        data=audit.collect(args.collect)
        raw=json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'))
        assert not runner.pe.KEY_PATTERN.search(raw)
        encoded=lzma.compress(raw.encode(),preset=5)
    else:
        encoded=DATA.read_bytes()
        data=json.loads(lzma.decompress(encoded))
    result,paired=summarize(data,encoded)
    for path,raw in ((DATA,encoded),(REPORT,result),(PAIRS,paired)):
        if args.collect and not path.exists():
            with path.open('xb') as f:f.write(raw)
        assert path.read_bytes()==raw
    print(json.dumps(json.loads(result)['overall'],indent=2))


if __name__=='__main__':main()
