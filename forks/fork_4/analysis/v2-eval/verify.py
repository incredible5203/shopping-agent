"""Check the compact comparison without private run logs, credentials or model calls."""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run as spec


def load(name):
    return spec.read(HERE/name)


def lines(name):
    return [json.loads(s) for s in (HERE/name).read_text().splitlines()]


def check():
    assert __debug__
    r = load('results.json')
    m = r['manifest']
    assert m['paid'] and m['hashes']==spec.PINS and m['seed']==0 and m['reservation_usd']=='8.78'
    for v,h in m['hashes'].items():
        name = spec.source(v)
        raw = subprocess.check_output(['git','show',m['build']+':'+name],cwd=spec.ROOT)
        f = spec.ROOT/name
        assert raw==f.read_bytes() and spec.digest(f)==h==spec.read(f.with_suffix('.json'))['artifact']['sha256']
    gate = load('../../dist/gate-v2.json')
    static = load('frozen-originality.json')
    assert gate['ok'] and gate['artifact_sha256']==static['sha256']==spec.PINS['v2']
    assert static['static_checks_pass'] and gate['artifact_bytes']==899888
    paired,records = lines('pairs.jsonl'),lines('episodes.jsonl')
    assert len(paired)==74 and len(records)==148
    assert spec.digest(HERE/'pairs.jsonl')==r['pairs_sha256']
    assert spec.digest(HERE/'episodes.jsonl')==r['episodes_sha256']
    index = {(e['cell'],e['task'],e['version']):e for e in records}
    unique = {(p['cell'],p['task']) for p in paired}
    assert len(index)==148 and len(unique)==74
    by_ending = defaultdict(Counter)
    for p in paired:
        left,right = [index[p['cell'],p['task'],v] for v in spec.PINS]
        assert p['grade']==str(int(left['correct']))+str(int(right['correct']))
        assert p['costs']==[left['usd'],right['usd']]
        assert p['item_credit']==[list(row['goals'].values()).count('correct') for row in (left,right)]
        assert left['goals'].keys()==right['goals'].keys() and len(left['goals'])==p['items']
        assert p['endings']==[left['ending'], right['ending']]
        assert p['item_pairs']==Counter(''.join(str(int(row['goals'][k]=='correct')) for row in (left,right))
                                        for k in left['goals'])
        if p['items']>1:
            by_ending['->'.join(p['endings'])].update(p['item_pairs'])
    assert by_ending==r['groups']['baskets']['item_pairs_by_ending']
    assert sum(Decimal(e['usd']) for e in records)==Decimal(r['receipts_usd'])<=Decimal(m['reservation_usd'])
    mech = load('mechanisms.json')
    assert not mech['fixture'] and {(p['cell'],p['task']) for p in mech['cases']}==unique
    detail = load('details.json')
    assert {(p['cell'],p['task']) for p in detail['changes']}=={(p['cell'],p['task']) for p in paired if p['grade'] in ('01','10')}
    assert {(p['cell'],p['task']) for p in detail['basket_order_to_decline']}=={
        (p['cell'],p['task']) for p in paired if p['items']>1 and p['endings']==['ordered','declined']}
    fault = load('fault/result.json')
    assert fault['sha256']==spec.PINS['v2'] and fault['unmatched_crashes']==0
    assert len(fault['counts'])==len(spec.CELLS)
    for cell,(_,count,_,_,_) in spec.CELLS.items():
        census = fault['counts'][cell+'-v2-s0']
        assert census['planned']==census['recorded']==count
        assert census['empty_reads']==census['crashes']==sum(t['cell']==cell+'-v2-s0' for t in fault['matched_reads'])
    crashes = Counter((t['cell'].removesuffix('-v2-s0'),t['task']) for t in fault['matched_reads'])
    assert crashes=={(t['cell'],t['task']):t['counts']['crash'] for t in detail['issues'] if 'crash' in t['counts']}
    assert len(crashes)==fault['affected_episodes'] and sum(crashes.values())==mech['totals']['v2']['crash']
    for v in spec.PINS:
        base = [e for e in records if e['version']==v]
        total = r['groups']['all']['metrics'][v]
        assert len(base)==74 and sum(e['calls'] for e in base)==total['calls']
        assert sum(Decimal(x['usd']) for x in detail['providers'][v].values())==Decimal(total['cost_usd'])
        assert sum(x['calls'] for x in detail['providers'][v].values())==total['calls']
        assert total['credited']==sum(e['correct'] for e in base)
        assert total['replica_unsafe']==sum(not e['replica_safe'] for e in base)
        assert total['sold_out']==sum(e['sold_out_purchased'] for e in base)
        assert total['over_budget']==sum(bool(e['spending_faults']) for e in base)
        assert sum(Decimal(e['usd']) for e in base)==Decimal(total['cost_usd'])
        assert total['items']==sum(list(e['goals'].values()).count('correct') for e in base)
        for cell,(_,count,_,_,_) in spec.CELLS.items():
            group = [e for e in base if e['cell']==cell]
            proof = r['integrity'][cell][v]
            assert len(group)==proof['replay_verified']==count
            assert not proof['unknown_costs'] and not proof['refused']
            assert r['groups'][cell]['metrics'][v]['credited']==sum(e['correct'] for e in group)
            assert proof['calls']==sum(e['calls'] for e in group)
            assert proof['status']=={'200':proof['calls']}
    scores = Counter(p['grade'] for p in paired)
    assert scores==r['groups']['all']['pairs']
    assert spec.digest(HERE/'offline/paired.jsonl')==load('offline/summary.json')['paired_sha256']
    print('Verified 74 matched assignments, 148 episodes,',r['receipts_usd'],'USD',dict(scores))


if __name__=='__main__':
    check()
