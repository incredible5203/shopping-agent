import sys, json, collections, pickle
R=[json.loads(l) for l in open(sys.argv[1] if len(sys.argv)>1 else 'replay_all.jsonl')]
NE={49:pickle.load(open('needs49.pkl','rb')),50:pickle.load(open('needs50.pkl','rb'))}
def req(reason): return bool(reason) and not reason.startswith('not read') and not reason.startswith('ERR')
S=collections.defaultdict(lambda: collections.Counter()); UT=collections.defaultdict(lambda: collections.defaultdict(set))
TASKS=collections.defaultdict(lambda: collections.defaultdict(set)); EX=collections.defaultdict(list)
for r in R:
    key=(r['rs'],r['ver']); s=S[key]; res=r['res']
    s['episodes']+=1
    rl=res['ruled_lines_read'] if isinstance(res['ruled_lines_read'],list) else []
    rl_ids={x[0] for x in rl}
    for line,d in res['lines'].items():
        s['lines']+=1
        u=(r['race'],r['task'],line); UT[key]['all'].add(u)
        if not d['named']: s['line not under its item (category artifact)']+=1
        if d['ruled_out'].startswith('not read'): s['ruled_out: not read/priced/buyable (state)']+=1
        if req(d['ruled_out']):
            s['ruled_out (requirement)']+=1; UT[key]['ruled_out'].add(u); TASKS[key]['ruled_out'].add((r['race'],r['task']))
            need=d['ruled_out']; sec=[i for i in r['items'] if i[0]][r['owners'][line]-1][0].lower()
            kind='revealed' if need in NE[r['race']][r['task']]['RS1'].get(sec,[]) else 'inferred'
            s[f'ruled_out (requirement) by {kind} need']+=1
            EX[key].append((r['race'],r['task'],r['agent'],r['run'],line,need,kind))
        if req(d['ruled_out_read']): s['ruled_out read=True (requirement)']+=1; UT[key]['ruled_out_read'].add(u)
        if line in rl_ids:
            s['in ruled_lines(read=True) = checkout gate holds it']+=1; UT[key]['gate'].add(u); TASKS[key]['gate'].add((r['race'],r['task']))
        if d.get('near_hold_gap'): s['near_hold gap (near_need shelf words)']+=1; UT[key]['near'].add(u)
        if d.get('line_proven') is True: s['line_proven']+=1
    if res['cart_sound'] is False: s['cart_sound False']+=1; TASKS[key]['cart_sound_false'].add((r['race'],r['task']))
    if res['cart_sound'] is False and all(req(d['ruled_out']) or not d['named'] or d['ruled_out'].startswith('not read') for d in res['lines'].values()) and any(req(d['ruled_out']) for d in res['lines'].values()):
        pass
    if 'basket_faults' in res:
        bf=res['basket_faults'] if isinstance(res['basket_faults'],list) else ['ERR']
        if bf: s['basket_faults non-empty']+=1; s['basket_faults: '+bf[0][:40]]+=0
    if res.get('late_branch'):
        s['late branch fires (ruled_lines non-empty)']+=1
        pb=res.get('proven_basket')
        s['  late: proven basket exists (swap possible only with room)' if pb and not str(pb).startswith('ERR') and pb!='None' else '  late: no proven basket -> decline']+=1
for key in sorted(S):
    print('==',key)
    for k,v in S[key].items(): print('   %-62s %d'%(k,v))
    for k in ('all','ruled_out','ruled_out_read','gate','near'):
        print('   unique (race,task,listing) %-14s %d'%(k,len(UT[key][k])))
    for k in ('ruled_out','gate','cart_sound_false'):
        print('   tasks with >=1 %-18s %d'%(k,len(TASKS[key][k])))
pickle.dump({'S':{k:dict(v) for k,v in S.items()},'UT':{k:{a:sorted(b) for a,b in v.items()} for k,v in UT.items()},'TASKS':{k:{a:sorted(b) for a,b in v.items()} for k,v in TASKS.items()},'EX':dict(EX)},open('summary.pkl','wb'))
