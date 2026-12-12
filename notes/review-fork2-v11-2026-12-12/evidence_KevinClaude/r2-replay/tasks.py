import json, collections, pickle, sys
R=[json.loads(l) for l in open('replay_all.jsonl')]
def req(x): return bool(x) and not x.startswith('not read') and not x.startswith('ERR')
acc=collections.defaultdict(set); eps_t=collections.Counter(); ag_t=collections.defaultdict(set)
for r in R:
    if r['ver']=='v0' and r['rs']=='RS1':
        for l in r['cart']: acc[(r['race'],r['task'])].add(l)
        eps_t[(r['race'],r['task'])]+=1; ag_t[(r['race'],r['task'])].add(r['agent'])
print('tasks with >=1 field-accepted order: race49',sum(1 for k in acc if k[0]==49),'race50',sum(1 for k in acc if k[0]==50),'| unique accepted (task,listing):',sum(len(v) for v in acc.values()))
for rs in ('RS1','RS2'):
    print('=====',rs)
    T=collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(set)))
    inst=collections.defaultdict(collections.Counter); einst=collections.defaultdict(collections.Counter)
    for r in R:
        if r['rs']!=rs: continue
        key=(r['race'],r['task'])
        gl={x[0] for x in r['res']['ruled_lines_read']} if isinstance(r['res']['ruled_lines_read'],list) else set()
        hit=False
        for l,d in r['res']['lines'].items():
            if req(d['ruled_out']): T[key][r['ver']]['ruled'].add(l); inst[key][r['ver']]+=1
            if l in gl: T[key][r['ver']]['gate'].add(l); hit=True
        if hit: einst[key][r['ver']]+=1
    tot=collections.Counter(); 
    for key in sorted(T):
        a=acc[key]
        row=[f"{key[0]} {key[1]} accepted={len(a)} pass_eps={eps_t[key]} agents={len(ag_t[key])}"]
        for v in ('v0','v8','v11'):
            g=T[key][v]['gate']; ru=T[key][v]['ruled']
            allr = a<=ru
            row.append(f"{v}: ruled {len(ru)}/{len(a)}{' ALL' if allr else ''} gate-held eps {einst[key][v]}")
            tot[(v,'tasks')]+=bool(ru); tot[(v,'all_accepted_ruled')]+=allr; tot[(v,'eps_gate_held')]+=einst[key][v]
        print(' | '.join(row))
    print('  totals',dict(tot))
