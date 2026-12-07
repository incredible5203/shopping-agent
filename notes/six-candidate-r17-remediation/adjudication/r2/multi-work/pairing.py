import json, gzip, sys
RUN='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-2/'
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
canon=lambda e: json.dumps(views(e), sort_keys=True, default=str)
pat=sys.argv[1]
D={}
for s in ('control','current'):
    for i in range(4):
        for l in gzip.open(RUN+f'{s}/shard-{i}.jsonl.gz','rt'):
            if pat in l:
                r=json.loads(l)
                if r.get('kind')=='node' and pat in r['node']: D[(s,r['node'])]=r['episodes']
c=json.load(open(RUN+'comparison.json'))
for node in sorted({k[1] for k in D}):
    sa=sorted(D[('control',node)],key=canon); sb=sorted(D[('current',node)],key=canon)
    n=len(sa)
    print(node.split('[')[-1], [(i, sa[i]['ordinal'], sb[i]['ordinal']) for i in range(n)], [(e['index'],e['category'],e['adjudication_required']) for e in c['changed'].get('pytest::'+node,{}).get('episodes',[])])
    for o in range(n):
        a=D[('control',node)][o]; b=D[('current',node)][o]
        va,vb=views(a),views(b)
        print('   exec ord',o,'diff',[k for k in va if va[k]!=vb[k]], 'orders', json.dumps(va['order'])[:150], '->', json.dumps(vb['order'])[:150])
