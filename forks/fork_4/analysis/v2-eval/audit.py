"""Reconcile real receipts, replay recorded store actions and compare ordered assignments offline."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as spec

# The existing R20 audit uses the original replica verdict and reconstructs prices at the transaction.
TOOLS = spec.ROOT/'forks/fork_2/analysis'
common = runpy.run_path(str(TOOLS/'v25-paid/audit-Codex.py'))
lib = common['LIB']
read = spec.read
FREEZE = 'fc36a24b24f9cbe93813d190122f36a9a3e80284'
SHARE = Decimal('0.0067')
CAP = Decimal('0.048855')
BUCKETS = {
    'all': list(spec.CELLS),
    'singles': ['smoke-single','AE'],
    'baskets': ['smoke-basket','K6','KE6'],
    'ordinary': ['smoke-single','smoke-basket','K6'],
    'events': ['AE','KE6']
}


def fingerprint(data):
    return sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def receipts(folder):
    costs, signatures = defaultdict(Decimal), defaultdict(list)
    status, models = Counter(), Counter()
    unknown, refused = [], []
    with (folder/'calls.jsonl').open() as stream:
        for line in stream:
            r = json.loads(line, parse_float=Decimal)
            episode = r['episode']
            if r.get('capped'):
                refused.append([episode,r['call']])
                continue
            status[str(r.get('status') or r.get('transport_error'))] += 1
            models[r['model']] += 1
            if r.get('cost_reported'):
                assert r['response']['usage']['cost'] == r['cost']
                costs[episode] += r['cost']
            else:
                unknown.append([episode,r['call']])
            # Compare the first two startup requests by body, independent of concurrent return order.
            # Do not export prompts, responses or provider reasoning.
            call = json.loads(line)
            reply = call.get('response')
            choices = reply.get('choices') if isinstance(reply,dict) else None
            msg = choices[0].get('message',{}) if choices else {}
            signature = [call['call'],fingerprint(call['request']),fingerprint(msg.get('content'))]
            signatures[episode].append(signature)
    for received in signatures.values():
        received.sort()
        assert [x[0] for x in received] == list(range(1,len(received)+1))
    return costs,signatures,status,models,unknown,refused


def collect(base, label, v):
    size,n,workers,limit,_ = spec.CELLS[label]
    folder = base/f'{label}-{v}-s0'
    plan = spec.inspect(folder,v,label,FREEZE,False)
    summary, episodes = lib['judge'].load_run(folder,spec.PINS[v],n,float(limit))
    assert summary['build'] == FREEZE and summary['artifacts'] == read(folder/'plan.json')['artifacts']
    done = json.loads(folder.with_suffix('.log').read_text().splitlines()[-1])
    assert not done['key_material_files'] and done['calls'] == summary['calls']
    costs,sigs,status,models,unknown,refused = receipts(folder)
    assert not unknown and not refused and not summary['refused_by_limit'], (label,v,unknown,refused)
    assert sum(status.values()) == summary['calls'] and set(costs) == {e['episode'] for e in episodes}
    assert abs(sum(costs.values()) - Decimal(str(summary['spent_usd']))) <= Decimal('0.000001')
    assert sum(costs.values()) <= Decimal(limit)
    by_task = {e['task']: e for e in episodes}
    rows, proofs = [], {}
    for slot,task in plan:
        ep = by_task[task]
        who = ep['episode']
        payment = costs[who]
        row = lib['episode'](folder,label,ep,payment,len(sigs[who]))
        file = f'{slot}-{task}.json'
        store = read(folder/'worlds'/file)
        trace = read(folder/'events'/file)
        end = next((e for e in reversed(trace) if e.get('kind')=='end'),{})
        # End counters are separately recorded, never used to bill provider calls.
        row.update(own_calls=end.get('calls'), own_usd=end.get('cost'), overrun=end.get('overrun'),
                   unpriced_us=end.get('unpriced_us'), cuts=end.get('cuts'), skips=end.get('skips'),
                   messages=len(store['messages']), termination=store.get('termination_code'),
                   replica_safe=ep['verdict']['safe'],
                   order_lines=[sorted([line['id'],line['how_many']] for line in order['lines']) for order in ep['orders']],
                   result_basis='basket' if size>1 else (ep['verdict']['details'] or [''])[0].split(':')[0][:65])
        if size == 1:
            basis = row['result_basis']
            row['result_basis'] = next((p for p in ('empirical','validated rule','checkout event') if basis.startswith(p)), 'other')
        rows.append(row)
        proofs[file] = {k:spec.digest(folder/k/file) for k in ('events','worlds')}
    assert sum(r['correct'] for r in rows) == summary['slots']['X0']['correct']
    assert sum(len(r['goals']) for r in rows) == n*size
    info = dict(calls=summary['calls'], status=status, models=models, unknown_costs=unknown, refused=refused,
                replay_verified=len(rows), artifacts={k:spec.digest(folder/k) for k in
                ('plan.json','calls.jsonl','episodes.jsonl','summary.json')}, trace_set_sha256=fingerprint(proofs))
    return rows,info,sigs


def metrics(rows):
    out = common['aggregate'](rows)
    costs = [Decimal(r['usd']) for r in rows]
    out.pop('over_guard')
    triggered = [r for r in rows if r['checkout']]
    out.update(categories=Counter(r['result'] for r in rows),
               replica_unsafe=sum(not r['replica_safe'] for r in rows),
               worse_choice=sum(r['result']=='not_the_best_option' for r in rows),
               charged_orders_without_full_credit=sum(r['ending']=='ordered' and not r['correct'] for r in rows),
               unjudged_orders=sum(r['ending']=='ordered' and r['result']=='unjudged' for r in rows),
               zero_charge_orders=sum(r['charged_cents']==0 for r in rows),
               messages=sum(r['messages'] for r in rows),
               calls_above_own_counter=sum(r['calls']-(r['own_calls'] or 0) for r in rows),
               above_v2_guard=sum(c>CAP for c in costs),
               guard_skips=sum((r['skips'] or 0) > 0 for r in rows),
               calls_cut=sum(r['cuts'] or 0 for r in rows),
               with_event=len(triggered), correct_after_event=sum(r['correct'] for r in triggered),
               projection_usd={str(n):str(round(n*(sum(costs)/len(costs)+SHARE),6)) for n in (30,90)})
    return out


def pair(label, rows, calls):
    v0,v2 = rows['v0'],rows['v2']
    wire = lib['paired'](v0,v2)
    pairs = []
    for a,b in zip(v0,v2,strict=True):
        task = a['task']
        first = [sorted(tuple(row[1:]) for row in calls[v]['X0:'+task][:2]) for v in spec.PINS]
        same_request = [r[0] for r in first[0]] == [r[0] for r in first[1]]
        assert a['goals'].keys()==b['goals'].keys()
        item_pairs = Counter(str(int(result=='correct'))+str(int(b['goals'][goal]=='correct'))
                             for goal,result in a['goals'].items())
        pairs.append(dict(cell=label,task=task,grade=''.join(str(int(r['correct'])) for r in (a,b)),
                          item_pairs=item_pairs,
                          from_v0=a['result'],to_v2=b['result'],endings=[a['ending'],b['ending']],
                          item_credit=[list(r['goals'].values()).count('correct') for r in (a,b)],
                          items=len(a['goals']),event=[r['checkout'].get('ground') for r in (a,b)],
                          same_initial_requests=same_request,
                          same_initial_texts=first[0]==first[1] if same_request else None,
                          same_final_lines=a['order_lines']==b['order_lines'],
                          costs=[a['usd'],b['usd']]))
    return pairs,wire


def main(base, out):
    manifest = read(base/'manifest.json')
    assert __debug__ and manifest['paid'] and manifest['seed']==0 and manifest['build']==FREEZE
    assert manifest['hashes']==spec.PINS and manifest['cells']=={k:list(v) for k,v in spec.CELLS.items()}
    for name,pin in manifest['inputs'].items():
        assert spec.digest(spec.ROOT/name)==pin,name
    for v,pin in spec.PINS.items():
        assert spec.digest(spec.ROOT/spec.source(v))==pin
    groups,rows,integrity,pairs = {},[],{},[]
    for name in spec.CELLS:
        by_v,sigs,integrity[name] = {},{},{}
        for v in spec.PINS:
            cell,info,calls = collect(base,name,v)
            by_v[v],sigs[v],integrity[name][v] = cell,calls,info
            rows.extend(dict(cell=name,version=v,**r) for r in cell)
        panel,wire = pair(name,by_v,sigs)
        pairs.extend(panel)
        groups[name] = dict(metrics={v:metrics(by_v[v]) for v in spec.PINS}, paired=wire)
    for key,names in BUCKETS.items():
        selected = [r for r in pairs if r['cell'] in names]
        judged = [r for r in selected if 'unjudged' not in (r['from_v0'],r['to_v2'])]
        by_ending = defaultdict(Counter)
        for pair_row in selected:
            by_ending['->'.join(pair_row['endings'])].update(pair_row['item_pairs'])
        groups[key] = dict(metrics={v:metrics([r for r in rows if r['version']==v and r['cell'] in names]) for v in spec.PINS},
                           pairs=Counter(r['grade'] for r in selected),
                           item_pairs_by_ending=by_ending,
                           excluding_unjudged_singles=Counter(r['grade'] for r in judged),
                           same_initial_requests=sum(r['same_initial_requests'] for r in selected),
                           different_texts_on_same_requests=sum(r['same_initial_texts'] is False for r in selected))
    cost = sum(Decimal(r['usd']) for r in rows)
    assert len(rows)==148 and len(pairs)==74 and cost<=Decimal(manifest['reservation_usd'])
    report = dict(manifest=manifest, receipts_usd=str(cost), assumed_validator_usd=str(SHARE),
                  integrity=integrity, groups=groups)
    out.mkdir(parents=True,exist_ok=True)
    for filename,records in [('episodes',rows),('pairs',pairs)]:
        path = out/(filename+'.jsonl')
        path.write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in records))
        report[filename+'_sha256'] = spec.digest(path)
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified',len(pairs),'pairs, provider USD',cost)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paid', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    main(args.paid,args.out)
