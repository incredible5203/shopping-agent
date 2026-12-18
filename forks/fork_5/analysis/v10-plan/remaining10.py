"""Index unresolved outcomes and paired alternatives without pooling the populations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
import trial10 as t

def index():
    rows=[]
    def add(group,key,outcome,cause,reference='',original='',budget='',cost=''):
        rows.append(dict(group=group,case=key,selected=outcome,cause=cause,comparison=reference,
                         proposal=original,budget=budget,cart_cost=cost))
    terms=json.loads(pack('terms.json.xz'))[t.FINAL]
    for key,r in sorted(terms.items()):
        if r['result'] not in ('missed','unsupported'):continue
        i,form,mode=key.split('/')
        if r['result']=='unsupported':
            cause='shortened request' if form=='elliptic' else 'no matching key'
        else:
            cause='stale summary value' if mode=='stale-brief' else 'extra summary duty blocks alternative'
        add('terms',key,r['result'],cause,r['instruction'],r['menu'][-1]['sku'])
    data=records('effects.csv')
    old={(r['driver'],r['task']):r for r in data if r['arm']=='HJKRPVWG' and r['driver']=='price'}
    selected=[r for r in data if r['arm']==ex.ARM and r['driver'] in ('price','lost')]
    assert len(selected)==703
    for r in selected:
        outcome=r['outcome']
        if outcome.startswith('correct_'):continue
        task=r['task']
        if r['driver']=='lost':
            assert outcome=='false_decline' and r['v8']=='line_count'
            cause,alternative='first edit absent in complete read','v8 paid with missing product'
        else:
            assert r['proposal']=='dearer'
            other=old['price',task]
            assert other['original']==r['original']
            if other['outcome']=='correct_order':
                cause='qualifying proposal above minimum'
                alternative='rejected price advice recovered this task'
            else:
                cause='higher price on category-only line'
                alternative='rejected price advice also missed'
        add(r['driver'],task,outcome,cause,alternative,r['original'],r['budget'],r['cost'])
    assert Counter((r['group'],r['selected']) for r in rows)=={
        ('terms','missed'):18,('terms','unsupported'):15,('lost','false_decline'):163,
        ('price','false_decline'):81,('price','not_cheapest'):61}
    assert len({(r['group'],r['case']) for r in rows})==len(rows)
    assert sum(r['cause']=='qualifying proposal above minimum' for r in rows)==135
    return p.csv_text(rows)
if __name__=='__main__':
    assert __debug__
    assert index()==(obs.HERE/'remaining.csv').read_text()
    print('Verified 33 property outcomes, 142 price outcomes and 163 missing-line refusals')
