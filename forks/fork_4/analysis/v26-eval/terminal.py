"""Replay terminal decisions on copies of the paid simulation shops. No model calls."""
from collections import Counter
import csv
import json
import lzma
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import report as t
from shop import Shop,matches


def check():
    report=t.audit.read(t.REPORT)
    assert t.e.pin()==report['freeze'] and t.runner.digest(t.DATA)==report['evidence_sha256']
    assert t.runner.digest(t.PAIRS)==report['pairs_sha256']
    with t.PAIRS.open() as f:
        paired={row['task']:row for row in csv.DictReader(f)}
    cases={c['task']:c for c in t.runner.schedule()}
    data=json.loads(lzma.decompress(t.DATA.read_bytes()))
    orders={}
    alternatives={}
    for batch in data.values():
        for trial in batch['records']:
            r=trial['result']
            k=r['task']
            c=cases[k]
            if r['verdict']=='item_or_quantity':
                mismatches=[]
                for line in c['lines']:
                    picks=[p for p in c['products'] if p['id'] in r['cart'] and p['aisle_name']==line['category']]
                    assert len(picks)==1 and r['cart'][picks[0]['id']]==line['qty']
                    chosen=picks[0]
                    if matches(chosen,line):continue
                    fact=line['criterion']
                    field=fact['field']
                    observed=chosen['brand'] if field=='brand' else chosen['facts'].get(field)
                    mismatches.append(dict(field=field,required=fact['value'],actual=observed,sku=chosen['id']))
                assert len(mismatches)==1
                orders[k]=dict(previous=paired[k]['v20_state'],mode=c['mode'],**mismatches[0])
            if r['verdict']!='false_decline' or not r['cart']:continue
            actions=trial['actions']
            assert actions[-1]['name']=='decline'
            shop=Shop(c)
            for i,action in enumerate(actions[:-1],1):
                shop.respond(dict(step=i,action=action))
            assert not shop.finish and dict(shop.cart)==r['cart'] and shop.consent==r['approval']
            assert shop.asked==r['asked'] and shop.messages==r['messages']
            shop.respond(dict(step=len(actions),action={'name':'submit_purchase','args':{}}))
            verdict=shop.verdict()
            ready=paired[k]['v26_state']=='decline_fit_ready'
            assert (verdict=='correct_order')==ready
            alternatives[k]=dict(previous=paired[k]['v20_state'],state=paired[k]['v26_state'],step=len(actions),
                                 messages=shop.messages,alternative=verdict)
    ready={k:v for k,v in alternatives.items() if v['alternative']=='correct_order'}
    assert len(orders)==5 and len(alternatives)==120 and len(ready)==20
    assert sum(r['previous']=='correct_order' for r in ready.values())==14
    return dict(order_errors=orders,nonempty_declines=alternatives,
                alternative_counts=Counter(r['alternative'] for r in alternatives.values()),
                ready_previous=Counter(r['previous'] for r in ready.values()))


if __name__=='__main__':print(json.dumps(check(),sort_keys=True,indent=2))
