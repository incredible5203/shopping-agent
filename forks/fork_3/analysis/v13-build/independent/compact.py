"""Keep a compact per-case record and a few representative wire traces."""
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent
FILES = re.compile(r'(?:(?:pilot-|initial-)?comparison|postpin|finalcheck)-[0-9a-f]{64}\.json')
KEEP = {
    'pilot-comparison': {'approval'},
    'initial-comparison': set(),
    'comparison-5ace': set(),
    'comparison-f0d4': {'mail_article', 'cancel_club'},
    'comparison-90b6': {'neighbor', 'unproven_exhaustion'},
    'postpin-90b6': {'two_eligible_fwd_wrong'},
    'comparison': {'neighbor', 'no_stock_quiet', 'unproven_exhaustion'},
    'postpin': {'one_unknown_rev_wrong', 'two_true'},
    'finalcheck': {'share_denied', 'digest_cancel', 'gift_wrap_verb', 'neighbor_and_wrap'},
}


def outcome(r):
    calls = r['trace']
    return dict(ok=r['ok'], terminal=r['terminal'],
                args=calls[-1]['action']['args'] if r['terminal']!='hold' else None,
                cart=r['cart'], payment=r['payment'], effects=r['effects'],
                approved=r['approved'], messages=len(r['messages']), model_calls=len(r['model_requests']),
                store_calls=len(calls), steps_left=r['steps_left'], invalid=len(r['invalid']),
                opened=r['opened'])


def compact(path):
    raw=path.read_bytes()
    d=json.loads(raw)
    if 'compact_format' in d:
        return
    keep=next(names for prefix,names in KEEP.items() if path.name.startswith(prefix))
    original=d.pop('cases')
    d.update(compact_format=1, full_report_sha256=sha256(raw).hexdigest(),
             offline_cost=0, cases=[], traces={})
    for row in original:
        a,b=(outcome(row[k]) for k in ('v12','candidate'))
        record=dict(name=row['name'],expected=row.get('expected',row.get('outcome')),
                    first_store_difference=row.get('first_store_difference'),
                    first_proposal_difference=row.get('first_proposal_difference'),v12=a,candidate=b)
        if 'expected_effects' in row:
            record['expected_effects']=row['expected_effects']
        d['cases'].append(record)
        if row['name'] in keep:
            d['traces'][row['name']]=dict(request=row['request'],reply=row['reply'],
                                          candidate=row['candidate']['trace'])
    for k in ('v12','candidate'):
        d.setdefault('resources',{})[k]={field:sum(row[k][field] for row in d['cases'])
            for field in ('model_calls','store_calls','messages','invalid')}
        if 'summary' in d:
            assert d['summary'][k]==sum(row[k]['ok'] for row in d['cases'])
    d['resources']['more_model_calls']=[row['name'] for row in d['cases']
                                       if row['candidate']['model_calls']>row['v12']['model_calls']]
    d['resources']['more_store_calls']=[row['name'] for row in d['cases']
                                       if row['candidate']['store_calls']>row['v12']['store_calls']]
    # One line per pair, with separately indented sample traces.
    rows=d.pop('cases')
    traces=d.pop('traces')
    head=json.dumps(d,indent=2)[:-2]
    packed=(head+',\n  "cases": [\n'+',\n'.join('    '+json.dumps(x,separators=(',',':')) for x in rows)
            +'\n  ],\n  "traces": '+json.dumps(traces,indent=2)+'\n}\n')
    assert json.loads(packed)==dict(d,cases=rows,traces=traces)
    path.write_text(packed)
    print(path.name[:23],len(rows),len(raw),'->',len(packed),d['resources'])


if __name__=='__main__':
    for path in sorted(ROOT.iterdir()):
        if FILES.fullmatch(path.name):
            compact(path)
