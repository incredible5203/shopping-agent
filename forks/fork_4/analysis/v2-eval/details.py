"""Diagnostic contrasts from completed R20 records. Only compact counts, IDs and action indices leave the recording."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import CELLS, PINS, read


def coverage(world, ids):
    results = {}
    observations = world['canonical_observations']
    actions = world['canonical_calls']
    assert len(observations)==len(actions)
    for sku in ids:
        found = [i for i,o in enumerate(observations,1) if sku in str(o)]
        details = [i for i,c in enumerate(actions,1) if c['name'] in ('detail_product','contrast_products')
                   and sku in str(c['args'])]
        receipts = [[i,o['qty']] for i,(c,o) in enumerate(zip(actions,observations),1)
                    if c['name']=='put_quantity' and isinstance(o,dict) and o.get('id')==sku and type(o.get('qty')) is int]
        results[sku] = dict(first_seen=found[0] if found else None, inspected=details, edits=receipts)
    return results


def analyse(base):
    providers = {v:defaultdict(lambda: [0,Decimal(0)]) for v in PINS}
    purposes = {v:defaultdict(lambda: [0,Decimal(0)]) for v in PINS}
    errors, changes, events, empty, basket_declines = [], [], [], [], []
    counters = {v:Counter() for v in PINS}
    for cell in CELLS:
        by_task = defaultdict(dict)
        for v in PINS:
            folder = base/f'{cell}-{v}-s0'
            with (folder/'calls.jsonl').open() as receipts:
                for line in receipts:
                    receipt = json.loads(line, parse_float=Decimal)
                    assert receipt['cost_reported'] and not receipt.get('capped')
                    entry = providers[v][receipt['model']]
                    entry[0] += 1
                    entry[1] += receipt['cost']
                    choice = (receipt['response'].get('choices') or [{}])[0]
                    message = choice.get('message') or {}
                    if not (message.get('content') or message.get('tool_calls')):
                        empty.append(dict(cell=cell,version=v,episode=receipt['episode'],call=receipt['call'],
                                          finish=choice.get('finish_reason'),status=receipt['status'],
                                          limit=receipt['request'].get('max_tokens'),
                                          used=receipt['response']['usage']['completion_tokens']))
            for row in map(json.loads,(folder/'episodes.jsonl').read_text().splitlines()):
                key = row['task']
                filename = 'X0-'+key+'.json'
                world = read(folder/'worlds'/filename)
                trace = read(folder/'events'/filename)
                end = next(t for t in reversed(trace) if t.get('kind')=='end')
                brief = next((t['brief'] for t in trace if t.get('kind')=='brief'),{})
                counters[v]['terminal_trace_finished'] += int(bool(end.get('finished')))
                counters[v]['extra_actual_calls'] += row['inference_calls'] - end['calls']
                counters[v]['reported_overrun'] += int(bool(end.get('overrun')))
                counters[v]['unpriced_us'] += end.get('unpriced_us',0)
                models = [m for e in trace if e['kind']=='calls' for m in e['model']]
                assert len(models)==row['inference_calls']
                for m in models:
                    entry = purposes[v][m['call']]
                    entry[0] += 1
                    entry[1] += Decimal(str(m.get('usd') or 0))
                counters[v]['budget_cut_calls'] += end.get('cuts',0)
                counters[v]['skipped_requests'] += end.get('skips',0)
                faults = [(i,e) for i,e in enumerate(trace) if e['kind'] in
                          ('env_fail','llm_fail','fault','crash','soft_crash')]
                holds = Counter(str(e.get('reason'))[:64] for e in trace if e['kind']=='blocked')
                issues = Counter(e['kind'] for i,e in faults)
                if faults:
                    errors.append(dict(cell=cell,version=v,task=key,counts=issues,
                                       status=Counter(str(e['status']) for i,e in faults if 'status' in e),
                                       verdict=row['verdict']['category']))
                order = row['orders'][0] if row['orders'] else {}
                outcome = dict(credited=row['verdict']['correct'],category=row['verdict']['category'],
                               pick=brief.get('pick'),duties=Counter(e.get('when') for e in brief.get('process',[])),
                               holds=holds,issues=issues,charged=order.get('charged'),
                               outcome='ordered' if order else 'declined' if row['declines'] else 'unfinished',
                               messages=len(world['messages']),skipped=end.get('skips'),cuts=end.get('cuts'),
                               heavy_by_purpose=Counter(m['call'] for m in models if 'sonnet' in m['model']))
                by_task[key][v] = (world,order,outcome,trace)
        for key,pair in sorted(by_task.items()):
            assert set(pair)==set(PINS)
            a,b = [pair[v][2] for v in PINS]
            if a['credited']!=b['credited']:
                details = {}
                for self_v,other_v in (('v0','v2'),('v2','v0')):
                    world,order,outcome,_ = pair[self_v]
                    ids = [line['id'] for line in pair[other_v][1].get('lines',[])]
                    details[self_v] = dict(outcome,other_order_evidence=coverage(world,ids))
                changes.append(dict(cell=cell,task=key,**details))
            if CELLS[cell][0]>1 and a['outcome']=='ordered' and b['outcome']=='declined':
                world,_,_,trace = pair['v2']
                calls = world['canonical_calls']
                edits = [(i,c['args'],o) for i,(c,o) in enumerate(zip(
                    calls,world['canonical_observations'],strict=True),1) if c['name']=='put_quantity']
                failed = [dict(step=i,article=args.get('article'),quantity=args.get('count_needed'),
                               issue=obs['issue']) for i,args,obs in edits if isinstance(obs,dict) and 'issue' in obs]
                basket_declines.append(dict(cell=cell,task=key,holds=b['holds'],messages=b['messages'],
                                            writes=len(edits),failed_edits=failed,
                                            short_cart_sizes=[len(t['lines']) for t in trace if t['kind']=='short_cart_refused'],
                                            forced_refuse=any(t['kind']=='forced_refuse' for t in trace),
                                            checkouts=sum(c['name']=='submit_purchase' for c in calls)))
            if 'checkout_events' in CELLS[cell][-1]:
                events.append(dict(cell=cell,task=key,**{v:pair[v][2] for v in PINS}))
    def compact(totals):
        return {v:{k:dict(calls=n,usd=str(fee)) for k,(n,fee) in sorted(counts.items())}
                for v,counts in totals.items()}
    return dict(notes=['Provider totals use receipts. Purpose costs use rounded trace entries.',
                       'Other order evidence lists observations, detail/compare calls and acknowledged quantity edits for IDs ordered by the other version.',
                       'Presence of an ID does not imply the agent recognized every relevant requirement.',
                       'Cuts, skips, overruns and unpriced costs are explicitly instrumented only in v2.'],
                providers=compact(providers),purpose=compact(purposes),trace=counters,
                issues=errors,changes=changes,event_panel=events,empty_model_messages=empty,
                basket_order_to_decline=basket_declines)


if __name__=='__main__':
    print(json.dumps(analyse(Path(sys.argv[1])),indent=2))
