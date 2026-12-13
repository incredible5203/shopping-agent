import json, glob, collections
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
CONF={'run68':{'t-e0ee1dc390','t-e622afe641','t-fa3dff6e42','t-fc0b16b797'},'run69':{'t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48'}}
SETS={'v14':['run68','run70','run69','run71'],'v15':['run72','run73']}
def eps(run):
    d=glob.glob(E+run+'-*')[0]
    for l in open(d+'/episodes.jsonl'):
        ep=json.loads(l)
        if ep['task'] in CONF.get(run,()): continue
        ev=json.load(open(glob.glob(d+'/events/*-'+ep['task']+'.json')[0]))
        yield ep, ev
for v, runs in SETS.items():
    tot=collections.Counter(); unused=[]; n=0
    for run in runs:
        for ep, ev in eps(run):
            n+=1
            brief=[e for e in ev if e['kind']=='brief'][0]['brief']
            limit=brief.get('messages')
            ask_tool=brief['roles'].get('ask')
            sent=sum(1 for c in ep['world_calls'] if c==ask_tool)
            asks=[e for e in ev if e['kind']=='ask']
            gate_texts=set()
            for e in ev:
                if e['kind']=='gate' and isinstance(e.get('call'),dict) and e['call'].get('tool')==ask_tool:
                    gate_texts.add(max([str(x) for x in (e['call'].get('args') or {}).values()], key=len, default=''))
                if e['kind']=='code_gate': gate_texts.add(e.get('text'))
            late=[e['q'] for e in ev if e['kind']=='late_ask']
            g=[a for a in asks if a['q'] in gate_texts or any(a['q'].startswith((t or '')[:150]) and t for t in gate_texts)]
            la=[a for a in asks if a['q'] in late and a not in g]
            prop=[a for a in asks if a not in g and a not in la]
            gates=sum(1 for e in ev if e['kind'] in ('gate','code_gate') and e.get('stage')=='choose')
            tot['episodes']+=1; tot['ask_events']+=len(asks); tot['world_msgs']+=sent; tot['gate_msgs']+=len(g); tot['late_asks']+=len(la); tot['prop_questions']+=len(prop); tot['choose_gate_events']+=gates
            if isinstance(limit,int) and sent<limit: unused.append((run, ep['task'][:40], sent, limit))
    print(v, dict(tot), 'episodes leaving a message unused', unused)
