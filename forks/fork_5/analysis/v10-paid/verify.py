"""Reconcile paid inference and replay the recorded orders without provider access."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evaluate as ev
sys.path.insert(0,str(ev.PANEL))
import audit as panel
from shop import evaluate as grade

DATA = HERE/'evidence.json.xz'
BASELINE = ev.PANEL/'evidence.json.xz'
SHARE = Decimal('0.0067')

def lines(path, live):
    if live and not path.exists():
        return []
    raw = path.read_bytes()
    assert live or raw.endswith(b'\n')
    assert not ev.runner.pe.KEY_PATTERN.search(raw.decode())
    return [json.loads(row) for row in raw.splitlines(keepends=True) if row.endswith(b'\n')]

def collect(base, live=False):
    plan = panel.read(base/'plan.json')
    settled = panel.read(base/'settled.json') if (base/'settled.json').exists() else None
    assert live or settled
    episodes = lines(base/'episodes.jsonl',live)
    logs = lines(base/'calls.jsonl',live)
    charges = defaultdict(list)
    ids = set()
    for r in logs:
        assert not set(r).intersection({'request','response','system_head','capped'})
        if r.get('response_id'):
            assert r['response_id'] != 'dry' and r['response_id'] not in ids
            ids.add(r['response_id'])
        charges[r['episode']].append([r['call'],r['model'],r.get('status'),r.get('cost'),
                                     r.get('cost_reported',False),r.get('transport_error'),r['reserved']])
    trials = []
    for r in episodes:
        entry = panel.read(base/'actions'/(r['episode']+'.json'))
        assert r == entry['result']
        entry['inference'] = charges.pop(r['episode'],[])
        trials.append(entry)
    if not live:
        assert not charges and len(list((base/'actions').glob('*.json'))) == len(trials)
        assert len(logs) == settled['calls']
    return dict(plan=plan,settled=settled,records=sorted(trials,key=lambda t:t['result']['task']),
                response_ids=len(ids),source_sha256={f.name:ev.digest(f) for f in base.glob('*.json*')} if not live else {})

def baseline(fixtures):
    old = json.loads(lzma.decompress(BASELINE.read_bytes()))
    trials = [r for g in old.values() for r in g['records'] if r['result']['label']=='f5v5']
    rows = {r['result']['task']:panel.replay(r,fixtures[r['result']['task']]) for r in trials}
    assert len(rows) == len(trials) == 540 and rows.keys() == fixtures.keys()
    assert panel.stats(list(rows.values())) == panel.read(ev.PANEL/'results-Codex.json')['by_agent']['f5v5']
    return rows

def compare(pairs):
    old, new = zip(*pairs,strict=True)
    stats = {'v5':panel.stats(old), 'v10':panel.stats(new)}
    for rows, label in ((old,'v5'),(new,'v10')):
        stats[label]['wrong_order'] = sum(r['finish']=='order' and not r['passed'] for r in rows)
        stats[label]['mean_usd'] = str(round(Decimal(stats[label]['usd']) / len(rows),9))
        stats[label]['steps'] = sum(r['steps'] for r in rows)
        stats[label]['messages'] = sum(r['messages'] for r in rows)
        stats[label]['over_agent_ceiling'] = sum(r['usd'] > Decimal('0.048855') for r in rows)
    stats['gains'] = sum(not a['passed'] and b['passed'] for a,b in pairs)
    stats['losses'] = sum(a['passed'] and not b['passed'] for a,b in pairs)
    stats['delta_pp'] = round((stats['gains']-stats['losses'])*100/len(pairs),2)
    assert stats['gains']-stats['losses'] == stats['v10']['passed']-stats['v5']['passed']
    return stats

def money(charges):
    reported = sum((Decimal(str(c[3])) for c in charges if c[4]),Decimal())
    reserve = sum((Decimal(str(c[6] if c[5] else c[3] or 0)) for c in charges if not c[4]),Decimal())
    status = Counter(str(c[2] if c[2] is not None else c[5]) for c in charges)
    return dict(requests=len(charges),reported_usd=str(reported),unconfirmed_usd=str(reserve),
                statuses=dict(sorted(status.items())),without_cost=sum(not c[4] for c in charges))

def outcomes(records, fixtures):
    """Partition missed orders by observed events, without inferring the agent's intent."""
    partitions = Counter()
    remaining = Counter()
    ready = Counter()
    for trial in records:
        row = trial['result']
        if row['verdict'] != 'false_decline':
            continue
        case = fixtures[row['task']]
        tools = [a['name'] for a in trial['actions']]
        if not row['cart']:
            partitions['empty_after_edit_attempt' if 'put_quantity' in tools else 'no_edit_attempt'] += 1
            continue
        partitions['cart_present'] += 1
        result = grade(case,'order',row['cart'],row['asked'],row['approval'],row['messages']>3)
        remaining[result] += 1
        if result == 'correct_order':
            ready[row['mode']] += 1
    assert sum(partitions.values()) == sum(t['result']['verdict']=='false_decline' for t in records)
    assert sum(remaining.values()) == partitions['cart_present']
    return dict(last_cart=dict(sorted(partitions.items())),hypothetical_order=dict(sorted(remaining.items())),
                passing_if_ordered_by_mode=dict(sorted(ready.items())))

def pair_table(pairs):
    fp = io.StringIO()
    header = ('race','task','family','mode','wording','change','v5_verdict','v10_verdict','steps',
              'calls','messages','asked','approval','finish','v5_usd','v10_usd','non_200','without_cost')
    writer = csv.writer(fp,lineterminator='\n')
    writer.writerow(header)
    for a,b in pairs:
        change = ('kept' if b['passed'] else 'lost') if a['passed'] else ('gained' if b['passed'] else 'both_failed')
        writer.writerow([b[k] for k in header[:5]]+[change,a['verdict'],b['verdict']]+
                        [b[k] for k in header[8:14]]+[a['usd'],b['usd'],b['errors'],b['unconfirmed']])
    return fp.getvalue().encode()

def verify(data, live=False):
    _,cases = ev.stage()
    plan = data['plan']
    assert plan['paid'] and plan['cap'] == ev.LIMIT and plan['workers'] == ev.WORKERS and plan['per_episode']==160
    assert all(plan[k] == v for k,v in ev.inputs(cases).items())
    fixtures = {c['task']:c for c in cases}
    rows = {}
    charges = []
    actions = Counter()
    for trial in data['records']:
        result = trial['result']
        task = result['task']
        assert result['label'] == ev.LABEL and task in fixtures and task not in rows
        assert all(c[1] in ev.MODELS and c[6] > 0 for c in trial['inference'])
        rows[task] = panel.replay(trial,fixtures[task])
        charges.extend(trial['inference'])
        actions.update(a['name'] for a in trial['actions'])
    totals = panel.stats(list(rows.values()))
    if live:
        return totals
    settled = data['settled']
    assert not settled['refused'] and not settled['stopped']
    assert rows.keys()==fixtures.keys() and settled['completed']==len(rows)==540
    assert len(charges)==settled['calls']==totals['requests']
    assert sum(c[2]==200 and c[4] for c in charges)==settled['reported_success']
    assert abs(float(totals['usd'])-settled['total']) < 1e-7 and settled['total']<=plan['cap']
    ledger = money(charges)
    assert Decimal(ledger['reported_usd']) + Decimal(ledger['unconfirmed_usd']) == Decimal(totals['usd'])
    old = baseline(fixtures)
    pairs = [(old[k],rows[k]) for k in fixtures]
    summary = dict(version=ev.VERSION,sha256=ev.PIN,freeze=ev.FREEZE,cap=ev.LIMIT,
                   start=plan['start'],end=settled['end'],baseline_sha256=ev.digest(BASELINE),
                   cases_sha256=ev.runner.FROZEN,assignment_sha256=plan['assignment_sha256'],
                   billing=ledger,actions=dict(sorted(actions.items())),overall=compare(pairs))
    summary['models'] = {name:money([c for c in charges if c[1]==name]) for name in sorted(ev.MODELS)}
    summary['provider_exceptions'] = [
        dict(task=trial['result']['task'], call=c[0], model=c[1], http=c[2], cost_reported=c[4],
             transport_error=c[5], later_requests=trial['result']['calls']-c[0],
             final_verdict=trial['result']['verdict'])
        for trial in data['records'] for c in trial['inference'] if c[2]!=200 or not c[4]]
    summary['false_decline_details'] = outcomes(data['records'],fixtures)
    summary['costliest'] = [{k:str(r[k]) for k in ('task','mode','calls','verdict','usd')}
                            for r in sorted(rows.values(),key=lambda r:(-r['usd'],r['task']))[:10]]
    summary['transitions'] = {verdict:dict(sorted(Counter(b['verdict'] for a,b in pairs if a['verdict']==verdict).items()))
                              for verdict in sorted({a['verdict'] for a,b in pairs})}
    for key in ('race','mode','wording','family'):
        split = {str(k):compare([(a,b) for a,b in pairs if b[key]==k]) for k in sorted({b[key] for _,b in pairs})}
        assert sum(r['v10']['n'] for r in split.values())==540
        summary['by_'+key] = split
    summary['by_lines'] = {str(n):compare([(a,b) for a,b in pairs if len(fixtures[b['task']]['lines'])==n])
                           for n in (1,2,3)}
    average = Decimal(totals['usd'])/len(rows)
    summary['projection'] = dict(assumed_shopper_per_episode_usd=str(SHARE),
        qualifying_usd=str(round((average+SHARE)*30,9)),race_usd=str(round((average+SHARE)*90,9)),
        race_groups_usd={k:str(Decimal(v['v10']['usd'])+SHARE*90) for k,v in summary['by_race'].items()})
    return summary, pair_table(pairs)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--live',action='store_true')
    modes.add_argument('--collect',action='store_true')
    opts=parser.parse_args()
    if not __debug__:
        parser.error('Assertions must be enabled')
    if opts.live:
        print(verify(collect(ev.OUT,True),True))
        return
    if opts.collect:
        data = collect(ev.OUT)
        assert not DATA.exists()
    else:
        data = json.loads(lzma.decompress(DATA.read_bytes()))
    summary,table = verify(data)
    compressed = lzma.compress(ev.encode(data),preset=4) if opts.collect else DATA.read_bytes()
    summary['evidence_sha256'] = sha256(compressed).hexdigest()
    files = {DATA:compressed, HERE/'results.json':(json.dumps(summary,indent=2,ensure_ascii=False)+'\n').encode(),
             HERE/'paired.csv':table}
    for path,raw in files.items():
        assert not ev.runner.pe.KEY_PATTERN.search((ev.encode(data) if path==DATA else raw).decode())
        if opts.collect:
            with path.open('xb') as f:
                f.write(raw)
        else:
            assert path.read_bytes()==raw,path
    print(json.dumps(summary['overall'],indent=2))
    print('Verified',ev.PIN,summary['billing'])

if __name__ == '__main__':
    main()
