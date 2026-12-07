import gzip, json
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-4/'
pat='test_conjunction_or_negated_list_is_not_a_one_of_witness['
recs={}
for s in ('control','current'):
    with gzip.open(P+s+'/shard-3.jsonl.gz','rt') as f:
        for line in f:
            if pat not in line: continue
            rec=json.loads(line); recs[(s,rec['node'])]=rec
for (s,n),rec in sorted(recs.items()):
    if s!='control': continue
    a=rec; b=recs[('current',n)]
    for ea,eb in zip(a['episodes'],b['episodes']):
        ks=sorted(k for k in set(ea)|set(eb) if ea.get(k)!=eb.get(k) and k!='pid')
        print(n.split('[')[1], a['outcome'], b['outcome'], 'diff keys', ks, 'orders', ea['world'].get('orders'), eb['world'].get('orders'), ea['candidate'].get('identity'), eb['candidate'].get('identity'))
