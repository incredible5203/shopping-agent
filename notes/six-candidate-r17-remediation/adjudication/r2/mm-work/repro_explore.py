import gzip, json, os
RUN='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-4'
ORDER_FIELDS = ('orders', 'purchases', 'bought', 'order_info')
def views(episode):
    cand = episode.get('candidate') or {}
    world = episode.get('world') or {}
    present = [f for f in ORDER_FIELDS if f in world]
    if present:
        values = {f: world[f] for f in present if world[f] not in (None, [], {}, False, '', 0)}
        order = {'source': 'world', 'value': values} if values else None
    else:
        calls = [[row['name'], row['args']] for row in episode.get('terminal_calls', [])]
        order = {'source': 'terminal_calls', 'value': calls} if calls else None
    return {'candidate_file': [cand.get('file'), cand.get('external_sha256')], 'order': order,
            'terminal_calls': episode.get('terminal_calls'), 'world': episode.get('world'), 'finished': episode.get('finished'),
            'dialogue': episode.get('dialogue'),
            'resources': {k: episode.get(k) for k in ('env_counts', 'env_steps', 'inference_counts', 'inference_calls')},
            'sequence': episode.get('env_sequence'), 'events': episode.get('env_events'),
            'exceptions': [episode.get('exceptions'), episode.get('trace_errors')]}
R={s: json.load(gzip.open(os.path.join(RUN,s,'r16-multi-reproduce.json.gz')))['cases'][0]['episodes'] for s in ('control','current')}
ENG = ['submittedM0', 'currentM0', 'currentM1']
SCEN = ([(e, 'compile-' + v) for e in ENG for v in ('F0', 'F1', 'F2', 'C0', 'C1', 'C2', 'Q0')]
        + [(e, 'money-natural-' + s) for e in ENG for s in ('I can spend 167 US cents', "I've got 167 US cents")]
        + [(e, s) for e in ENG for s in ("value-'Olive is best for me.'", "value-'Sounds good to me.'", "effect-'Each search buys the top result.'",
                                         "effect-'checkout happens in a separate step.'", 'omitted-cheapest')]
        + [(e, 'ordered-recheck-' + s) for e in ENG for s in ('normal', 'stockout')])
for s in R:
    assert [e['ordinal'] for e in R[s]]==list(range(48))
    print(s, [e['candidate']['file'] for e in R[s]][:3], R[s][0]['candidate'])
STRIP = lambda e: {k: v for k, v in views(e).items() if k != 'candidate_file'}
canon = lambda e: json.dumps(views(e), sort_keys=True, default=str)
SORTED = {s: sorted(R[s], key=canon) for s in R}
for i in range(48):
    a,b=R['control'][i],R['current'][i]
    d=sorted(k for k in STRIP(a) if STRIP(a)[k]!=STRIP(b)[k])
    if d: print(i, SCEN[i], d, 'steps',a['env_steps'],b['env_steps'],'inf',a['inference_calls'],b['inference_calls'],'orders',json.dumps(a['world'].get('orders'))[:150],'|',json.dumps(b['world'].get('orders'))[:150])
print('sorted pairing (index: control ordinal, current ordinal)')
for i in range(48):
    oa,ob=SORTED['control'][i]['ordinal'],SORTED['current'][i]['ordinal']
    if i>=16 or oa!=ob: print(i, oa, ob, SCEN[oa], SCEN[ob])
